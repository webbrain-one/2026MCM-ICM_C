import pandas as pd
import numpy as np
import os
import re
import matplotlib.pyplot as plt
import time
import warnings
from datetime import datetime

warnings.filterwarnings('ignore')

# ================= 配置区域 =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(BASE_DIR, '../data/cleaned_data.csv')
RESULTS_DIR = os.path.join(BASE_DIR, '../results')
FIGURES_DIR = os.path.join(BASE_DIR, '../figures')

# 核心参数 (Task 1)
N_SIMULATIONS = 20000   
PRIOR_STRENGTH = 5.0    
JUDGE_WEIGHT = 2.0      
EWMA_ALPHA = 0.5
RANDOM_SEED = 2026
JITTER_SCALE = 1e-9     # tie-breaking noise
FEASIBLE_Q = 0.05       # quantile for feasible interval
OUTPUT_FILE = os.path.join(RESULTS_DIR, 'final_fan_votes_task1.csv')
REPORT_FILE = os.path.join(RESULTS_DIR, 'task1_report.md')
PAPER_REPORT_FILE = os.path.join(BASE_DIR, '../paper/task1_report.md')

RNG = np.random.default_rng(RANDOM_SEED)
os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(FIGURES_DIR, exist_ok=True)
# ===========================================

# ---------------------------------------------------------
# 1. 数据准备
# ---------------------------------------------------------
def get_elimination_week(result_str):
    if pd.isna(result_str): return 99
    result_str = str(result_str).strip()
    match = re.search(r'Eliminated Week (\d+)', result_str, re.IGNORECASE)
    if match: return int(match.group(1))
    if any(x in result_str.lower() for x in ['winner', 'place', 'runner']): return 99
    return 99

def prepare_data(file_path):
    print(f"[1/6] Reading Data...")
    df = pd.read_csv(file_path)
    long_rows = []
    
    cols = df.columns
    week_cols = [c for c in cols if 'week' in c.lower() and 'judge' in c.lower()]
    max_weeks = 11
    if week_cols:
        weeks = [int(re.search(r'week(\d+)', c, re.IGNORECASE).group(1)) for c in week_cols]
        max_weeks = max(weeks)

    for _, row in df.iterrows():
        season = row['season']
        contestant = row['celebrity_name']
        elim_week = get_elimination_week(row['results'])
        
        for w in range(1, max_weeks + 1):
            scores = []
            for j in range(1, 5):
                col = f'week{w}_judge{j}_score'
                if col in df.columns and pd.notna(row[col]):
                    scores.append(row[col])
            if not scores: continue 
            
            status = 'Safe'
            if w == elim_week: status = 'Eliminated'
            elif w > elim_week: continue 
            
            long_rows.append({
                'Season': season, 'Week': w, 'Contestant': contestant,
                'Judge_Avg': np.mean(scores), 'Status': status
            })
    return pd.DataFrame(long_rows)

# ---------------------------------------------------------
# 2. 核心引擎 (Task 1: Constraint + Dynamic Prior)
# ---------------------------------------------------------
def calculate_scores_vectorized(season, judge_avgs, fan_shares_batch):
    n_sims = fan_shares_batch.shape[0]
    
    if (season <= 2) or (season >= 28): # Rank Rule
        j_ranks = pd.Series(-judge_avgs).rank(method='min').values
        j_ranks_batch = np.tile(j_ranks, (n_sims, 1))
        
        # Vectorized Rank
        temp = np.argsort(-fan_shares_batch, axis=1)
        f_ranks_batch = np.argsort(temp, axis=1) + 1
        
        return j_ranks_batch + f_ranks_batch, 'max'
    else: # Percent Rule
        j_sum = np.sum(judge_avgs) # Use original for pct calc
        j_pct = (judge_avgs/j_sum*100) if j_sum > 0 else np.zeros_like(judge_avgs)
        f_pct_batch = fan_shares_batch * 100
        return j_pct + f_pct_batch, 'min'

def danger_mask_exact(scores_batch, fan_shares_batch, m_constraint, criteria):
    n_sims, n_c = scores_batch.shape
    mask = np.zeros_like(scores_batch, dtype=bool)
    for i in range(n_sims):
        scores = scores_batch[i]
        fans = fan_shares_batch[i]
        jitter = RNG.normal(0, JITTER_SCALE, size=n_c)
        if criteria == 'max':  # higher score is worse
            order = np.lexsort((jitter, fans, -scores))
        else:  # lower score is worse
            order = np.lexsort((jitter, fans, scores))
        danger_idx = order[:m_constraint]
        mask[i, danger_idx] = True
    return mask

def run_simulation_task1(df_long):
    print(f"[2/6] Running Task1 Simulation (Constraint Set + Dynamic Prior)...")
    results = []
    
    for season, season_data in df_long.groupby('Season'):
        prev_posterior = None
        contestant_order = None 
        
        weeks = sorted(season_data['Week'].unique())
        for week in weeks:
            group = season_data[season_data['Week'] == week]
            contestants = group['Contestant'].values
            judge_avgs = group['Judge_Avg'].values
            statuses = group['Status'].values
            n_c = len(contestants)
            
            # Prior
            prior_alphas = np.ones(n_c)
            if prev_posterior is not None and contestant_order is not None:
                aligned = []
                for c in contestants:
                    if c in contestant_order:
                        idx = np.where(contestant_order == c)[0][0]
                        aligned.append(prev_posterior[idx])
                    else:
                        aligned.append(1.0/n_c)
                aligned = np.array(aligned)
                if np.sum(aligned) > 0:
                    prior_alphas += PRIOR_STRENGTH * (aligned / np.sum(aligned) * n_c)
            
            if np.sum(judge_avgs) > 0:
                judge_weights = judge_avgs / np.sum(judge_avgs)
                prior_alphas += JUDGE_WEIGHT * (judge_weights * n_c)
                
            prior_votes = RNG.dirichlet(prior_alphas, size=N_SIMULATIONS)
            uniform_votes = RNG.dirichlet(np.ones(n_c), size=N_SIMULATIONS)
            
            # Constraints
            elim_indices = np.where(statuses == 'Eliminated')[0]
            m_elim = len(elim_indices)
            
            if season >= 28 and m_elim > 0:
                m_constraint = max(m_elim, 2)
            else:
                m_constraint = m_elim
            
            uniform_baseline = np.nan
            prior_pred_prob = np.nan
            tie_rate_potential = 0.0
            tie_rate_resolved = 0.0
            has_constraint = (m_elim > 0)
            
            valid_count = 0
            feasible_count = 0
            if has_constraint:
                scores_prior, criteria = calculate_scores_vectorized(season, judge_avgs, prior_votes)
                
                if criteria == 'max':
                    thresholds = np.partition(scores_prior, -m_constraint, axis=1)[:, -m_constraint]
                    thresholds = thresholds.reshape(-1, 1)
                    in_danger_potential = (scores_prior >= thresholds)
                else:
                    thresholds = np.partition(scores_prior, m_constraint-1, axis=1)[:, m_constraint-1]
                    thresholds = thresholds.reshape(-1, 1)
                    in_danger_potential = (scores_prior <= thresholds)
                
                danger_sizes = np.sum(in_danger_potential, axis=1)
                tie_rate_potential = np.mean(danger_sizes > m_constraint)
                
                in_danger_mask = danger_mask_exact(scores_prior, prior_votes, m_constraint, criteria)
                loser_cols = in_danger_mask[:, elim_indices]
                valid_mask = np.all(loser_cols, axis=1)
                
                valid_count = int(np.sum(valid_mask))
                prior_pred_prob = valid_count / N_SIMULATIONS
                
                valid_votes = prior_votes[valid_mask]
                
                # Feasible set from uniform samples (A)
                scores_uniform, _ = calculate_scores_vectorized(season, judge_avgs, uniform_votes)
                in_danger_uniform = danger_mask_exact(scores_uniform, uniform_votes, m_constraint, criteria)
                loser_cols_u = in_danger_uniform[:, elim_indices]
                valid_mask_u = np.all(loser_cols_u, axis=1)
                feasible_count = int(np.sum(valid_mask_u))
                feasible_votes = uniform_votes[valid_mask_u]
                uniform_baseline = feasible_count / N_SIMULATIONS
            else:
                valid_votes = prior_votes
                feasible_votes = uniform_votes
                valid_count = len(valid_votes)
                feasible_count = len(feasible_votes)
                prior_pred_prob = 1.0
                
            # Stats (Constraint Set -> feasible samples)
            is_infeasible = False
            if len(valid_votes) == 0:
                is_infeasible = True
                valid_votes = prior_votes
            
            feasible_infeasible = False
            if len(feasible_votes) == 0:
                feasible_infeasible = True
                feasible_votes = uniform_votes
            
            post_mean = np.mean(valid_votes, axis=0)
            post_lower = np.percentile(valid_votes, 2.5, axis=0)
            post_upper = np.percentile(valid_votes, 97.5, axis=0)
            
            feasible_lower = np.quantile(feasible_votes, FEASIBLE_Q, axis=0)
            feasible_upper = np.quantile(feasible_votes, 1 - FEASIBLE_Q, axis=0)
            feasible_width = feasible_upper - feasible_lower
            
            for k, name in enumerate(contestants):
                lift = (prior_pred_prob / uniform_baseline) if (pd.notna(prior_pred_prob) and uniform_baseline > 0 and has_constraint) else np.nan
                
                results.append({
                    'Season': season, 'Week': week, 'Contestant': name,
                    'Real_Status': statuses[k],
                    'Raw_Mean': post_mean[k],
                    'Raw_Lower': post_lower[k], 'Raw_Upper': post_upper[k],
                    'Feasible_Lower': feasible_lower[k],
                    'Feasible_Upper': feasible_upper[k],
                    'Feasible_Width': feasible_width[k],
                    'Feasible_Samples': feasible_count,
                    'Feasible_Fraction': (feasible_count / N_SIMULATIONS) if has_constraint else np.nan,
                    'Prior_Predictive_Prob': prior_pred_prob if statuses[k] == 'Eliminated' else np.nan,
                    'Uniform_Baseline': uniform_baseline,
                    'Lift_Score': lift if statuses[k] == 'Eliminated' else np.nan,
                    'Tie_Rate_Potential': tie_rate_potential,
                    'Tie_Rate_Resolved': tie_rate_resolved,
                    'Has_Elimination_Constraint': has_constraint,
                    'Valid_Samples': valid_count,
                    'Valid_Sample_Fraction': prior_pred_prob if has_constraint else np.nan,
                    'Infeasible': is_infeasible,
                    'Feasible_Infeasible': feasible_infeasible,
                    'Era': 'Rank' if (season<=2 or season>=28) else 'Percent'
                })
            
            prev_posterior = post_mean
            contestant_order = contestants

    return pd.DataFrame(results)

# ---------------------------------------------------------
# 3. 统计量平滑 (Task 1: Statistical Smoothing)
# ---------------------------------------------------------
def apply_smoothing_task1(df):
    print(f"[3/6] Applying Statistical Smoothing (Robust)...")
    df_sorted = df.sort_values(by=['Season', 'Contestant', 'Week'])
    
    # 对统计量本身做 EWMA，而不是对粒子做
    def smooth(s): return s.ewm(alpha=EWMA_ALPHA, adjust=False).mean()
    
    df['Smooth_Mean'] = df_sorted.groupby(['Season', 'Contestant'])['Raw_Mean'].transform(smooth)
    df['Smooth_Lower'] = df_sorted.groupby(['Season', 'Contestant'])['Raw_Lower'].transform(smooth)
    df['Smooth_Upper'] = df_sorted.groupby(['Season', 'Contestant'])['Raw_Upper'].transform(smooth)
    
    # 归一化 Mean
    w_sum = df.groupby(['Season', 'Week'])['Smooth_Mean'].transform('sum')
    df['Final_Mean'] = df['Smooth_Mean'] / w_sum
    
    # CI 缩放 (Statistical Scaling)
    scale = df['Final_Mean'] / df['Smooth_Mean'].replace(0, 1)
    df['Final_Lower'] = (df['Smooth_Lower'] * scale).clip(0, 1)
    df['Final_Upper'] = (df['Smooth_Upper'] * scale).clip(0, 1)
    df['CI_Width'] = df['Final_Upper'] - df['Final_Lower']
    
    return df

# ---------------------------------------------------------
# 4. 可视化 (Task 1)
# ---------------------------------------------------------
def plot_task1_metrics(df):
    print(f"[4/6] Generating Task1 Analysis Plots...")
    
    elim_rows = df[df['Real_Status'] == 'Eliminated'].copy()
    
    # Plot 1: Lift (Log Scale)
    plt.figure(figsize=(10, 6))
    data = elim_rows['Lift_Score'].dropna()
    # Log transform for better visualization
    log_data = np.log10(data.replace(0, 0.1)) 
    
    plt.hist(log_data, bins=30, color='#ff7f0e', edgecolor='black', alpha=0.7)
    plt.axvline(x=0, color='red', linestyle='--', label='Random (Log Lift=0)')
    plt.title('Log-Lift Distribution (Correcting for Long Tails)', fontsize=14)
    plt.xlabel('Log10(Lift Score)')
    plt.legend()
    plt.savefig(os.path.join(FIGURES_DIR, 'eval_log_lift_task1.png'), dpi=300)
    plt.close()
    
    # Plot 2: Tie Rate Evolution (Potential vs Resolved)
    valid_weeks = df[df['Has_Elimination_Constraint'] == True]
    tie_trend_potential = valid_weeks.groupby('Week')['Tie_Rate_Potential'].mean()
    tie_trend_resolved = valid_weeks.groupby('Week')['Tie_Rate_Resolved'].mean()
    
    plt.figure(figsize=(10, 6))
    plt.plot(tie_trend_potential.index, tie_trend_potential.values, marker='s', color='#9467bd', linewidth=2, label='Potential Tie Rate')
    plt.plot(tie_trend_resolved.index, tie_trend_resolved.values, marker='o', color='#2ca02c', linewidth=2, label='Resolved Tie Rate')
    plt.title('Tie Rate Evolution (Potential vs Resolved)', fontsize=14)
    plt.xlabel('Week')
    plt.ylabel('Avg Tie Rate')
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.savefig(os.path.join(FIGURES_DIR, 'eval_tie_rate_task1.png'), dpi=300)
    plt.close()

    # Plot 3: Prior vs Uniform Baseline
    scatter_data = elim_rows[['Uniform_Baseline', 'Prior_Predictive_Prob']].dropna()
    if not scatter_data.empty:
        plt.figure(figsize=(7, 6))
        plt.scatter(scatter_data['Uniform_Baseline'], scatter_data['Prior_Predictive_Prob'], alpha=0.6, edgecolor='none')
        max_val = max(scatter_data['Uniform_Baseline'].max(), scatter_data['Prior_Predictive_Prob'].max())
        plt.plot([0, max_val], [0, max_val], linestyle='--', color='gray', label='y = x')
        plt.title('Prior Predictive vs Uniform Baseline', fontsize=14)
        plt.xlabel('Uniform Baseline Probability')
        plt.ylabel('Prior Predictive Probability')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.savefig(os.path.join(FIGURES_DIR, 'eval_prior_vs_uniform_task1.png'), dpi=300)
        plt.close()

    # Plot 4: Prior vs Uniform Distributions
    prior_vals = elim_rows['Prior_Predictive_Prob'].dropna()
    uniform_vals = elim_rows['Uniform_Baseline'].dropna()
    if len(prior_vals) and len(uniform_vals):
        plt.figure(figsize=(8, 6))
        plt.hist(uniform_vals, bins=30, alpha=0.6, label='Uniform Baseline', color='#1f77b4')
        plt.hist(prior_vals, bins=30, alpha=0.6, label='Prior Predictive', color='#ff7f0e')
        plt.title('Distribution of Predictive Probabilities', fontsize=14)
        plt.xlabel('Probability')
        plt.ylabel('Count')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.savefig(os.path.join(FIGURES_DIR, 'eval_prior_distribution_task1.png'), dpi=300)
        plt.close()

    # Plot 5: Uncertainty by Week
    week_uncertainty = df.groupby('Week')[['Feasible_Width', 'CI_Width']].mean()
    plt.figure(figsize=(10, 6))
    plt.plot(week_uncertainty.index, week_uncertainty['Feasible_Width'], marker='o', label='Feasible Width (Q05-Q95)', color='#2ca02c')
    plt.plot(week_uncertainty.index, week_uncertainty['CI_Width'], marker='s', label='Posterior Interval Width', color='#d62728')
    plt.title('Uncertainty by Week (Average Across Seasons)', fontsize=14)
    plt.xlabel('Week')
    plt.ylabel('Width')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.savefig(os.path.join(FIGURES_DIR, 'eval_uncertainty_by_week_task1.png'), dpi=300)
    plt.close()

    # Plot 6: Uncertainty by Era
    rank_rows = df[df['Era'] == 'Rank']
    percent_rows = df[df['Era'] == 'Percent']
    plt.figure(figsize=(9, 6))
    data = [
        rank_rows['Feasible_Width'].dropna(),
        percent_rows['Feasible_Width'].dropna(),
        rank_rows['CI_Width'].dropna(),
        percent_rows['CI_Width'].dropna()
    ]
    plt.boxplot(data, labels=['Feasible-Rank', 'Feasible-Percent', 'CI-Rank', 'CI-Percent'], showfliers=False)
    plt.title('Uncertainty by Era', fontsize=14)
    plt.ylabel('Width')
    plt.grid(True, axis='y', alpha=0.3)
    plt.savefig(os.path.join(FIGURES_DIR, 'eval_uncertainty_by_era_task1.png'), dpi=300)
    plt.close()

    # Plot 7: Feasible vs Posterior Interval Width
    plt.figure(figsize=(7, 6))
    plt.scatter(df['Feasible_Width'], df['CI_Width'], alpha=0.25, s=10, color='#7f7f7f')
    plt.title('Feasible Width vs Posterior Interval Width', fontsize=14)
    plt.xlabel('Feasible Width (Q05-Q95)')
    plt.ylabel('Posterior Interval Width')
    plt.grid(True, alpha=0.3)
    plt.savefig(os.path.join(FIGURES_DIR, 'eval_feasible_vs_ci_task1.png'), dpi=300)
    plt.close()
    
    # Report
    avg_lift = elim_rows['Lift_Score'].mean()
    median_lift = elim_rows['Lift_Score'].median()
    
    print(f"\n[RESULTS Task1]")
    print(f"Average Lift Score: {avg_lift:.2f}x")
    print(f"Median Lift Score:  {median_lift:.2f}x (Robust Metric)")
    print(f"Tie Rate Analysis:")
    print(valid_weeks.groupby('Era')['Tie_Rate_Potential'].mean())

# ---------------------------------------------------------
# 5. Report
# ---------------------------------------------------------
def write_task1_report(df):
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    n_rows = len(df)
    seasons = df['Season'].nunique()
    weeks = df[['Season', 'Week']].drop_duplicates().shape[0]
    contestants = df[['Season', 'Contestant']].drop_duplicates().shape[0]
    
    elim = df[df['Real_Status'] == 'Eliminated'].copy()
    elim_weeks = elim[['Season', 'Week']].drop_duplicates().shape[0]
    multi_elim_weeks = (elim.groupby(['Season', 'Week']).size() > 1).sum()
    
    prior = elim['Prior_Predictive_Prob'].dropna()
    lift = elim['Lift_Score'].dropna()
    uniform_base = elim['Uniform_Baseline'].replace(0, np.nan)
    
    prior_mean = prior.mean()
    prior_median = prior.median()
    prior_q25 = prior.quantile(0.25)
    prior_q75 = prior.quantile(0.75)
    
    uniform_mean = uniform_base.mean()
    uniform_median = uniform_base.median()
    
    lift_mean = lift.mean()
    lift_median = lift.median()
    lift_q25 = lift.quantile(0.25)
    lift_q75 = lift.quantile(0.75)
    
    lift_gt1 = (lift > 1).mean() if len(lift) else np.nan
    prior_vs_uniform = (prior > uniform_base).mean() if len(prior) else np.nan
    
    valid_weeks = df[df['Has_Elimination_Constraint'] == True]
    tie_overall_potential = valid_weeks.groupby(['Season', 'Week'])['Tie_Rate_Potential'].mean().mean()
    tie_overall_resolved = valid_weeks.groupby(['Season', 'Week'])['Tie_Rate_Resolved'].mean().mean()
    tie_by_era = valid_weeks.groupby('Era')['Tie_Rate_Potential'].mean()
    
    infeasible_weeks = df.groupby(['Season', 'Week'])['Infeasible'].any().sum()
    feasible_infeasible_weeks = df.groupby(['Season', 'Week'])['Feasible_Infeasible'].any().sum()
    
    ci = df['CI_Width']
    ci_stats = {
        'mean': ci.mean(),
        'median': ci.median(),
        'p10': ci.quantile(0.10),
        'p90': ci.quantile(0.90),
    }
    
    feasible = df['Feasible_Width']
    feasible_stats = {
        'mean': feasible.mean(),
        'median': feasible.median(),
        'p_low': feasible.quantile(FEASIBLE_Q),
        'p_high': feasible.quantile(1 - FEASIBLE_Q),
    }
    
    ci_elim = df[df['Real_Status'] == 'Eliminated']['CI_Width']
    ci_safe = df[df['Real_Status'] != 'Eliminated']['CI_Width']
    feasible_elim = df[df['Real_Status'] == 'Eliminated']['Feasible_Width']
    feasible_safe = df[df['Real_Status'] != 'Eliminated']['Feasible_Width']
    
    week_ci = df.groupby(['Season', 'Week'])['CI_Width'].mean()
    week_ci_min = week_ci.min()
    week_ci_max = week_ci.max()
    week_ci_cv = (week_ci.std() / week_ci.mean()) if week_ci.mean() else np.nan
    
    week_feasible = df.groupby(['Season', 'Week'])['Feasible_Width'].mean()
    week_feasible_min = week_feasible.min()
    week_feasible_max = week_feasible.max()
    week_feasible_cv = (week_feasible.std() / week_feasible.mean()) if week_feasible.mean() else np.nan
    
    feasible_samples = elim['Feasible_Samples']
    feasible_samples_median = feasible_samples.median()
    feasible_samples_p10 = feasible_samples.quantile(0.10)
    feasible_samples_p90 = feasible_samples.quantile(0.90)
    
    report = []
    report.append('# Task 1 Fan Vote Estimation (A+B+E)')
    report.append('')
    report.append(f'- Generated: {now}')
    report.append('- Data: cleaned_data.csv')
    report.append('- Output: `results/final_fan_votes_task1.csv`')
    report.append('')
    report.append('## Abstract')
    report.append(f'This report estimates weekly fan vote shares using constraint-consistent inference with a dynamic Bayesian prior. The prior predictive mean is {prior_mean:.3f} versus a uniform baseline of {uniform_mean:.3f}, yielding mean lift {lift_mean:.2f}x. Uncertainty is not constant: median feasible width is {feasible_stats["median"]:.3f} and median posterior interval width is {ci_stats["median"]:.3f}.')
    report.append('')
    
    report.append('## Model Summary (A+B+E)')
    report.append('We estimate weekly fan vote shares by combining three ideas:')
    report.append('- **A: Constraint Set / Interval Inference**: For each week, fan shares are constrained so the eliminated contestant is in the bottom set under the official combining rule (rank for seasons 1-2 and 28+, percent otherwise).')
    report.append('- **B: Latent Vote Share (Bayes)**: Fan shares are latent variables drawn from a Dirichlet prior; the prior is informed by judge scores and previous-week popularity.')
    report.append("- **E: Dynamic Popularity (State-Space)**: Popularity evolves smoothly week-to-week by reusing last week's posterior as the next week's prior (a random-walk style update).")
    report.append('')
    report.append('Key equations (conceptual):')
    report.append('- Rank rule: `score_i = rank(judge_i) + rank(fan_i)`; eliminated in top-m worst scores.')
    report.append('- Percent rule: `score_i = judge_pct_i + fan_pct_i`; eliminated in bottom-m scores.')
    report.append('- Prior: `p_t ~ Dirichlet(alpha_t)`, with `alpha_t = 1 + PRIOR_STRENGTH * p_{t-1} + JUDGE_WEIGHT * judge_share_t`.')
    report.append('- Inference: sample `p_t`, keep samples satisfying elimination constraints -> feasible set; posterior mean is point estimate.')
    report.append('')
    report.append('## Assumptions')
    report.append('- Seasons 1-2 and 28+ use the rank rule; seasons 3-27 use the percent rule.')
    report.append('- For season 28+, the eliminated contestant is assumed to be among the bottom-2 combined scores (judge save).')
    report.append('- Fan votes are modeled as weekly vote shares that sum to 1.')
    report.append('- For rank-rule ties, we break ties by lower fan share, then a tiny jitter, to keep exactly m in danger.')
    report.append('- Missing judge scores are ignored in the weekly average (available judges only).')
    report.append('')
    
    report.append('## Coverage')
    report.append(f'- Rows in final output: {n_rows}')
    report.append(f'- Seasons covered: {seasons}')
    report.append(f'- Season-weeks covered: {weeks}')
    report.append(f'- Distinct contestants: {contestants}')
    report.append(f'- Weeks with at least one elimination: {elim_weeks}')
    report.append(f'- Weeks with multiple eliminations: {multi_elim_weeks}')
    report.append('')
    
    report.append('## Consistency With Eliminations')
    report.append("We evaluate whether the model's **prior fan votes** already align with the observed eliminations (no conditioning on the outcome).")
    report.append(f'- Prior predictive probability (mean / median): {prior_mean:.3f} / {prior_median:.3f}')
    report.append(f'- Prior predictive IQR (Q25-Q75): {prior_q25:.3f} - {prior_q75:.3f}')
    report.append(f'- Uniform baseline probability (mean / median): {uniform_mean:.3f} / {uniform_median:.3f}')
    report.append(f'- Lift over uniform baseline (mean / median): {lift_mean:.2f}x / {lift_median:.2f}x')
    report.append(f'- Lift IQR (Q25-Q75): {lift_q25:.2f}x - {lift_q75:.2f}x')
    report.append(f'- Share of eliminations with lift > 1: {lift_gt1:.2%}')
    report.append(f'- Share of eliminations where prior > uniform baseline: {prior_vs_uniform:.2%}')
    report.append('')
    
    report.append('## Tie Behavior (Rank-Rule Eras)')
    report.append(f'- Potential tie rate (before tie-break): {tie_overall_potential:.3f}')
    report.append(f'- Resolved tie rate (after tie-break): {tie_overall_resolved:.3f}')
    if not tie_by_era.empty:
        for era, val in tie_by_era.items():
            report.append(f'- Potential tie rate by era ({era}): {val:.3f}')
    report.append('')
    
    report.append('## Uncertainty of Fan Vote Estimates')
    report.append('We report two uncertainty layers:')
    report.append('- **Feasible interval width** (A): Q5-Q95 of the constraint-consistent range (uniform sampling).')
    report.append('- **Posterior interval width** (B/E): 95% interval from constraint-filtered samples (time-smoothed for presentation).')
    report.append('')
    report.append(f'- Feasible width (mean / median): {feasible_stats["mean"]:.4f} / {feasible_stats["median"]:.4f}')
    report.append(f'- Feasible width Q{int(FEASIBLE_Q*100):02d} / Q{int((1-FEASIBLE_Q)*100):02d}: {feasible_stats["p_low"]:.4f} / {feasible_stats["p_high"]:.4f}')
    report.append(f'- Feasible width (eliminated / safe mean): {feasible_elim.mean():.4f} / {feasible_safe.mean():.4f}')
    report.append(f'- Feasible width week-level min / max: {week_feasible_min:.4f} / {week_feasible_max:.4f}')
    report.append(f'- Feasible width week-level CV: {week_feasible_cv:.3f}')
    report.append('')
    report.append(f'- CI width (mean / median): {ci_stats["mean"]:.4f} / {ci_stats["median"]:.4f}')
    report.append(f'- CI width P10 / P90: {ci_stats["p10"]:.4f} / {ci_stats["p90"]:.4f}')
    report.append(f'- CI width (eliminated / safe mean): {ci_elim.mean():.4f} / {ci_safe.mean():.4f}')
    report.append(f'- CI width week-level min / max: {week_ci_min:.4f} / {week_ci_max:.4f}')
    report.append(f'- CI width week-level CV: {week_ci_cv:.3f}')
    report.append('')
    report.append(f'- Feasible samples per elimination (median, P10-P90): {feasible_samples_median:.0f} ({feasible_samples_p10:.0f}-{feasible_samples_p90:.0f})')
    report.append('')
    report.append('**Conclusion:** Uncertainty is **not** constant across contestants/weeks; both feasible widths and CI widths vary substantially by week.')
    report.append('')
    
    report.append('## Feasibility')
    report.append(f'- Weeks where posterior sampling was infeasible (fallback used): {int(infeasible_weeks)}')
    report.append(f'- Weeks where uniform constraint sampling was infeasible: {int(feasible_infeasible_weeks)}')
    report.append('')
    
    report.append('## Figures')
    report.append('- Lift distribution (log scale): `figures/eval_log_lift_task1.png`')
    report.append('- Tie rate by week (potential vs resolved): `figures/eval_tie_rate_task1.png`')
    report.append('- Prior vs uniform baseline: `figures/eval_prior_vs_uniform_task1.png`')
    report.append('- Prior vs uniform distribution: `figures/eval_prior_distribution_task1.png`')
    report.append('- Uncertainty by week: `figures/eval_uncertainty_by_week_task1.png`')
    report.append('- Uncertainty by era: `figures/eval_uncertainty_by_era_task1.png`')
    report.append('- Feasible vs posterior width: `figures/eval_feasible_vs_ci_task1.png`')
    report.append('')
    
    report.append('## Limitations')
    report.append('- Constraint-only feasible intervals can be wide; elimination data alone is weakly informative.')
    report.append('- Non-standard episodes (double eliminations, withdrawals) are simplified to a bottom-m constraint.')
    report.append('- Sampling introduces Monte Carlo error; larger N_SIMULATIONS reduces variance.')
    report.append('')
    
    report.append('## Notes')
    report.append('- Uniform baseline is computed by replacing fan shares with Dirichlet(1) samples under the same judge scores and rule.')
    report.append('- Feasible intervals are approximated via uniform Monte Carlo sampling on the simplex; more simulations narrow Monte Carlo error.')
    report.append('- If out-of-sample accuracy is needed, add leave-one-week/season validation with Brier/log-loss and top-k hit rates.')
    report_text = '\n'.join(report)
    with open(REPORT_FILE, 'w', encoding='utf-8') as f:
        f.write(report_text)
    with open(PAPER_REPORT_FILE, 'w', encoding='utf-8') as f:
        f.write(report_text)

# ---------------------------------------------------------
# Main
# ---------------------------------------------------------
if __name__ == "__main__":
    start = time.time()
    df_long = prepare_data(INPUT_FILE)
    df_res = run_simulation_task1(df_long)
    df_final = apply_smoothing_task1(df_res)
    
    df_final.to_csv(OUTPUT_FILE, index=False)
    
    plot_task1_metrics(df_final)
    write_task1_report(df_final)
    print(f"\n[DONE] Finished in {time.time()-start:.1f}s")
