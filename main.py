import warnings
import re
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import statsmodels.formula.api as smf
from scipy.special import expit
from scipy.stats import norm

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / 'data'
RESULTS_DIR = ROOT / 'results' / 'task4'
FIG_DIR = ROOT / 'figures' / 'task4'
FINAL_RUN_DIR = ROOT / 'final_run'

RESULTS_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)
FINAL_RUN_DIR.mkdir(exist_ok=True)

SEED = 42
np.random.seed(SEED)


def _zscore_grouped(x):
    mu = x.mean()
    sd = x.std(ddof=0)
    if sd == 0 or np.isnan(sd):
        return x * 0.0
    return (x - mu) / sd


def _clean_pro_name(raw):
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return "Unknown", 0
    text = str(raw).strip()
    flag = 1 if ("/" in text or "(" in text or ")" in text) else 0
    # drop parenthetical notes, then split on '/'
    text = re.sub(r"\s*\(.*?\)", "", text).strip()
    if "/" in text:
        flag = 1
        text = text.split("/")[0].strip()
    text = re.sub(r"\s+", " ", text).strip()
    if text == "":
        return "Unknown", flag
    return text, flag


def load_and_merge():
    clw_path = DATA_DIR / 'cleaned' / 'cleaned_long_weekly.csv'
    fan_path = ROOT / 'results' / 'task1' / 'fan_vote_estimates.csv'
    if not clw_path.exists():
        raise FileNotFoundError(f'Missing {clw_path}')
    if not fan_path.exists():
        raise FileNotFoundError(f'Missing {fan_path}')

    clw = pd.read_csv(clw_path)
    fan = pd.read_csv(fan_path)

    # Normalize key columns
    clw['celebrity_name'] = clw['celebrity_name'].astype(str).str.strip()
    clw['ballroom_partner'] = clw['ballroom_partner'].astype(str).str.strip()
    fan['celebrity_name'] = fan['celebrity_name'].astype(str).str.strip()

    # Merge on season-week-celebrity
    merged = pd.merge(
        clw,
        fan,
        on=['season', 'week', 'celebrity_name'],
        how='inner',
        suffixes=('', '_fan')
    )

    return clw, fan, merged


def preprocess(merged):
    df = merged.copy()

    # Only active contestants
    if 'active' in df.columns:
        df = df[df['active'] == 1].copy()

    # Outcome 1: judge score (standardized within season-week)
    df['judge_total'] = pd.to_numeric(df['judge_total'], errors='coerce')
    df['judge_z'] = df.groupby(['season', 'week'])['judge_total'].transform(_zscore_grouped)
    # Robustness: judge score standardized within season
    df['judge_z_season'] = df.groupby(['season'])['judge_total'].transform(_zscore_grouped)

    # Outcome 2: fan vote relative share (log(p_B * n_active))
    n_active = pd.to_numeric(df.get('n_active'), errors='coerce')
    p_b = pd.to_numeric(df.get('p_B'), errors='coerce')
    p_b_rel = pd.to_numeric(df.get('p_B_rel'), errors='coerce')
    # prefer p_B_rel if available, else p_B * n_active
    fan_rel = p_b_rel.copy()
    fan_rel = fan_rel.where(~fan_rel.isna(), p_b * n_active)
    eps = 1e-6
    df['fan_rel'] = fan_rel.clip(eps)
    df['fan_log'] = np.log(df['fan_rel'])

    # Alternative (robustness): p_A_point * n_active
    p_a = pd.to_numeric(df.get('p_A_point'), errors='coerce')
    fan_rel_a = p_a * n_active
    df['fan_rel_A'] = fan_rel_a.clip(eps)
    df['fan_log_A'] = np.log(df['fan_rel_A'])

    # Basic predictors
    df['age'] = pd.to_numeric(df.get('celebrity_age_during_season'), errors='coerce')
    df['age_z'] = (df['age'] - df['age'].mean()) / (df['age'].std(ddof=0) if df['age'].std(ddof=0) not in [0, np.nan] else 1)

    df['industry_raw'] = df.get('celebrity_industry').astype(str).str.strip()
    df.loc[df['industry_raw'].isna(), 'industry_raw'] = 'Unknown'
    # Group rare industries
    counts = df['industry_raw'].value_counts(dropna=False)
    rare = counts[counts < 30].index
    df['industry_grp'] = df['industry_raw'].where(~df['industry_raw'].isin(rare), 'Other')

    # Controls
    df['week'] = pd.to_numeric(df['week'], errors='coerce')
    df['num_judges'] = pd.to_numeric(df.get('num_judges'), errors='coerce')
    df['num_judges'] = df['num_judges'].fillna(df['num_judges'].median())

    # Grouping variables (clean pro name)
    df['pro_raw'] = df['ballroom_partner']
    cleaned = df['pro_raw'].apply(_clean_pro_name)
    df['pro_name'] = cleaned.apply(lambda x: x[0])
    df['pro_switch_flag'] = cleaned.apply(lambda x: x[1])
    df['celebrity_name'] = df['celebrity_name'].fillna('Unknown')

    # Elimination indicator for evaluation (from fan data if present)
    if 'elim' in df.columns:
        df['elim'] = pd.to_numeric(df['elim'], errors='coerce').fillna(0).astype(int)
    else:
        df['elim'] = 0

    # Drop rows with missing outcomes or key predictors
    keep = df[['judge_z', 'fan_log', 'age_z', 'industry_grp', 'week', 'season', 'num_judges', 'pro_name', 'celebrity_name']].notna().all(axis=1)
    df = df[keep].copy()
    df = df.reset_index(drop=True)
    # Recompute outcomes on final sample to enforce intended scaling
    df['judge_z'] = df.groupby(['season', 'week'])['judge_total'].transform(_zscore_grouped)
    df['judge_z_season'] = df.groupby(['season'])['judge_total'].transform(_zscore_grouped)
    fan_mu = df['fan_log'].mean()
    fan_sd = df['fan_log'].std(ddof=0)
    df['fan_log_z'] = (df['fan_log'] - fan_mu) / (fan_sd if fan_sd not in [0, np.nan] else 1)
    return df


def fit_mixedlm(df, outcome, group_col='pro_name', vc_col='celebrity_name', include_season=True):
    # Base formula
    if include_season:
        formula = f"{outcome} ~ age_z + C(industry_grp) + week + C(season) + num_judges"
    else:
        formula = f"{outcome} ~ age_z + C(industry_grp) + week + num_judges"
    vc = {"celebrity": f"0 + C({vc_col})"}

    # Try full model, fallback if needed
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        try:
            model = smf.mixedlm(formula, df, groups=group_col, vc_formula=vc, re_formula="1")
            res = model.fit(reml=False, method='lbfgs')
            used_formula = formula
            return res, used_formula
        except Exception as e:
            if include_season:
                # Fallback: drop season fixed effects if convergence fails
                formula2 = f"{outcome} ~ age_z + C(industry_grp) + week + num_judges"
                model = smf.mixedlm(formula2, df, groups=group_col, vc_formula=vc, re_formula="1")
                res = model.fit(reml=False, method='lbfgs')
                used_formula = formula2
                return res, used_formula
            raise e


def mixedlm_r2(res):
    exog = res.model.exog
    fe_params = res.fe_params.values
    fitted_fixed = exog @ fe_params
    var_fixed = np.var(fitted_fixed, ddof=1)

    var_random = 0.0
    if hasattr(res, 'cov_re') and res.cov_re is not None:
        var_random += float(res.cov_re.values.diagonal().sum())
    if hasattr(res, 'vcomp') and res.vcomp is not None:
        var_random += float(np.sum(res.vcomp))

    var_resid = float(res.scale) if hasattr(res, 'scale') else 0.0
    denom = var_fixed + var_random + var_resid
    if denom <= 0:
        return np.nan, np.nan
    r2_marg = var_fixed / denom
    r2_cond = (var_fixed + var_random) / denom
    return r2_marg, r2_cond


def coef_table(res, label):
    coefs = res.params
    se = res.bse
    df = pd.DataFrame({
        'term': coefs.index,
        f'coef_{label}': coefs.values,
        f'se_{label}': se.values,
    })
    df[f'ci_low_{label}'] = df[f'coef_{label}'] - 1.96 * df[f'se_{label}']
    df[f'ci_high_{label}'] = df[f'coef_{label}'] + 1.96 * df[f'se_{label}']
    return df


def pro_random_effects(res, label):
    re = res.random_effects
    rows = []
    for k, v in re.items():
        # v can be array-like
        val = float(np.asarray(v).ravel()[0])
        rows.append({'pro_name': k, f're_{label}': val})
    return pd.DataFrame(rows)


def elimination_consistency(df, pred_col):
    # For each week, check if eliminated contestant is in bottom-1 (or bottom-2 for later seasons)
    records = []
    for (season, week), g in df.groupby(['season', 'week']):
        if g['elim'].sum() == 0:
            continue
        k = 2 if season >= 28 else 1
        order = g.sort_values(pred_col, ascending=True)
        bottom = set(order.head(k).index)
        elim_idx = set(g.index[g['elim'] == 1])
        hit = len(elim_idx.intersection(bottom)) == len(elim_idx)
        records.append({'season': season, 'week': week, 'k': k, 'hit': int(hit)})
    if not records:
        return np.nan
    return pd.DataFrame(records)['hit'].mean()


def season_block_cv(df):
    rows = []
    seasons = sorted(df['season'].unique())
    for s in seasons:
        train = df[df['season'] != s]
        test = df[df['season'] == s].copy()
        if len(test) < 10:
            continue
        try:
            resJ, _ = fit_mixedlm(train, 'judge_z', include_season=False)
            resF, _ = fit_mixedlm(train, 'fan_log', include_season=False)
        except Exception:
            continue
        test['pred_judge_z'] = resJ.predict(test)
        test['pred_fan_log'] = resF.predict(test)
        rmse_j = float(np.sqrt(np.mean((test['judge_z'] - test['pred_judge_z']) ** 2)))
        rmse_f = float(np.sqrt(np.mean((test['fan_log'] - test['pred_fan_log']) ** 2)))
        elim_acc_j = elimination_consistency(test, 'pred_judge_z')
        elim_acc_f = elimination_consistency(test, 'pred_fan_log')
        rows.append({
            'season': s,
            'n_test': len(test),
            'rmse_judge': rmse_j,
            'rmse_fan': rmse_f,
            'elim_consistency_judge': elim_acc_j,
            'elim_consistency_fan': elim_acc_f,
        })
    if not rows:
        return pd.DataFrame(), pd.DataFrame()
    cv_df = pd.DataFrame(rows)
    summary = cv_df[['rmse_judge', 'rmse_fan', 'elim_consistency_judge', 'elim_consistency_fan']].mean().to_frame().T
    return cv_df, summary


def plot_coeff_compare(coef_j, coef_f, path_png, path_pdf):
    merged = pd.merge(coef_j, coef_f, on='term', how='inner')
    # Keep main effects only (exclude intercept and variance terms)
    mask = ~merged['term'].str.contains('Intercept|Var|Group', regex=True)
    merged = merged[mask].copy()
    if len(merged) == 0:
        return

    plt.figure(figsize=(7, 6))
    plt.axhline(0, color='gray', linewidth=0.8)
    plt.axvline(0, color='gray', linewidth=0.8)
    plt.scatter(merged['coef_J'], merged['coef_F'], color='#2ca02c')
    for _, r in merged.iterrows():
        plt.text(r['coef_J'], r['coef_F'], r['term'], fontsize=7, alpha=0.7)
    plt.xlabel('Judge model coefficient')
    plt.ylabel('Fan model coefficient')
    plt.title('Coefficient Comparison (Judge vs Fan)')
    plt.tight_layout()
    plt.savefig(path_png, dpi=300)
    plt.savefig(path_pdf)
    plt.close()


def plot_coeff_compare_labeled(coef_j, coef_f, path_png, path_pdf, xlab, ylab, title, x_col='coef_J', y_col='coef_F'):
    merged = pd.merge(coef_j, coef_f, on='term', how='inner')
    mask = ~merged['term'].str.contains('Intercept|Var|Group', regex=True)
    merged = merged[mask].copy()
    if len(merged) == 0:
        return
    plt.figure(figsize=(7, 6))
    plt.axhline(0, color='gray', linewidth=0.8)
    plt.axvline(0, color='gray', linewidth=0.8)
    plt.scatter(merged[x_col], merged[y_col], color='#2ca02c')
    for _, r in merged.iterrows():
        plt.text(r[x_col], r[y_col], r['term'], fontsize=7, alpha=0.7)
    plt.xlabel(xlab)
    plt.ylabel(ylab)
    plt.title(title)
    plt.tight_layout()
    plt.savefig(path_png, dpi=300)
    plt.savefig(path_pdf)
    plt.close()


def plot_pro_effects(pro_df, path_png, path_pdf, label, min_n=30):
    if pro_df.empty:
        return
    dfp = pro_df.copy()
    if 'n_pro' in dfp.columns:
        dfp = dfp[dfp['n_pro'] >= min_n].copy()
    if dfp.empty:
        return
    dfp = dfp.sort_values(f're_{label}')
    top = pd.concat([dfp.head(10), dfp.tail(10)])
    plt.figure(figsize=(7, 6))
    plt.barh(top['pro_name'], top[f're_{label}'], color='#1f77b4')
    plt.xlabel('Random intercept (pro net contribution)')
    plt.title(f'Pro Random Effects ({label}, n>= {min_n})')
    plt.tight_layout()
    plt.savefig(path_png, dpi=300)
    plt.savefig(path_pdf)
    plt.close()


def plot_pred_vs_actual(df, y, yhat, path_png, path_pdf, title):
    plt.figure(figsize=(5, 5))
    plt.scatter(df[y], df[yhat], s=12, alpha=0.4, color='#ff7f0e')
    lims = [min(df[y].min(), df[yhat].min()), max(df[y].max(), df[yhat].max())]
    plt.plot(lims, lims, 'k--', linewidth=1)
    plt.xlabel('Actual')
    plt.ylabel('Predicted')
    plt.title(title)
    plt.tight_layout()
    plt.savefig(path_png, dpi=300)
    plt.savefig(path_pdf)
    plt.close()


def main():
    clw, fan, merged = load_and_merge()
    df = preprocess(merged)

    # Fit mixed models
    resJ, formulaJ = fit_mixedlm(df, 'judge_z')
    resF, formulaF = fit_mixedlm(df, 'fan_log')

    # Robustness: judge season-z
    resJ_season, formulaJ_season = fit_mixedlm(df, 'judge_z_season')
    # Robustness: fan using p_A_point * n_active (subset with available p_A_point)
    df_fanA = df[df['fan_log_A'].notna()].copy().reset_index(drop=True)
    resF_A, formulaF_A = fit_mixedlm(df_fanA, 'fan_log_A')
    # Standardized fan outcome for coefficient magnitude comparison
    resF_std, formulaF_std = fit_mixedlm(df, 'fan_log_z')

    # Predictions
    df['pred_judge_z'] = resJ.fittedvalues
    df['pred_fan_log'] = resF.fittedvalues

    # Metrics
    def _rmse(a, b):
        return float(np.sqrt(np.mean((a - b) ** 2)))

    rmse_j = _rmse(df['judge_z'], df['pred_judge_z'])
    rmse_f = _rmse(df['fan_log'], df['pred_fan_log'])
    r2_j_marg, r2_j_cond = mixedlm_r2(resJ)
    r2_f_marg, r2_f_cond = mixedlm_r2(resF)

    elim_acc_j = elimination_consistency(df, 'pred_judge_z')
    elim_acc_f = elimination_consistency(df, 'pred_fan_log')

    # Coefficient tables
    coefJ = coef_table(resJ, 'J')
    coefF = coef_table(resF, 'F')
    coef = pd.merge(coefJ, coefF, on='term', how='inner')

    # Coefficient difference test (approx)
    coef['diff'] = coef['coef_J'] - coef['coef_F']
    coef['se_diff'] = np.sqrt(coef['se_J'] ** 2 + coef['se_F'] ** 2)
    coef['z'] = coef['diff'] / coef['se_diff']
    coef['p_value'] = 2 * (1 - norm.cdf(np.abs(coef['z'])))

    # Pro random effects
    proJ = pro_random_effects(resJ, 'J')
    proF = pro_random_effects(resF, 'F')
    pro_effects = pd.merge(proJ, proF, on='pro_name', how='outer')
    n_pro = df.groupby('pro_name').size().rename('n_pro')
    pro_effects = pro_effects.merge(n_pro, left_on='pro_name', right_index=True, how='left')

    # Save tables
    coef.to_csv(RESULTS_DIR / 'modelA_coefficients.csv', index=False)
    pro_effects.to_csv(RESULTS_DIR / 'modelA_pro_effects.csv', index=False)

    # Robustness coefficient tables
    coefJ_season = coef_table(resJ_season, 'J_season')
    coefF_A = coef_table(resF_A, 'F_A')
    coefJ_season.to_csv(RESULTS_DIR / 'robust_judge_seasonz_coeff.csv', index=False)
    coefF_A.to_csv(RESULTS_DIR / 'robust_fanA_coeff.csv', index=False)
    coefF_std = coef_table(resF_std, 'F_std')
    coef_std = pd.merge(coefJ, coefF_std, on='term', how='inner')
    coef_std.to_csv(RESULTS_DIR / 'modelA_coefficients_std.csv', index=False)

    summary_rows = [
        {'model': 'judge', 'metric': 'rmse', 'value': rmse_j},
        {'model': 'judge', 'metric': 'r2_marginal', 'value': r2_j_marg},
        {'model': 'judge', 'metric': 'r2_conditional', 'value': r2_j_cond},
        {'model': 'fan_rel', 'metric': 'rmse', 'value': rmse_f},
        {'model': 'fan_rel', 'metric': 'r2_marginal', 'value': r2_f_marg},
        {'model': 'fan_rel', 'metric': 'r2_conditional', 'value': r2_f_cond},
        {'model': 'judge', 'metric': 'elim_consistency', 'value': elim_acc_j},
        {'model': 'fan_rel', 'metric': 'elim_consistency', 'value': elim_acc_f},
        {'model': 'data', 'metric': 'n_obs', 'value': len(df)},
    ]
    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(RESULTS_DIR / 'summary_tables.csv', index=False)

    # Robustness summaries
    r2_j_season_marg, r2_j_season_cond = mixedlm_r2(resJ_season)
    r2_fA_marg, r2_fA_cond = mixedlm_r2(resF_A)
    summary_robust = pd.DataFrame([
        {'model': 'judge_seasonz', 'metric': 'r2_marginal', 'value': r2_j_season_marg},
        {'model': 'judge_seasonz', 'metric': 'r2_conditional', 'value': r2_j_season_cond},
        {'model': 'fan_rel_A', 'metric': 'r2_marginal', 'value': r2_fA_marg},
        {'model': 'fan_rel_A', 'metric': 'r2_conditional', 'value': r2_fA_cond},
    ])
    summary_robust.to_csv(RESULTS_DIR / 'summary_tables_robust.csv', index=False)

    # Quality checks
    group_means = df.groupby(['season', 'week'])['judge_z'].mean().abs()
    qa = {
        'missing_judge_z': int(df['judge_z'].isna().sum()),
        'missing_fan_log': int(df['fan_log'].isna().sum()),
        'fan_rel_min': float(df['fan_rel'].min()),
        'fan_rel_max': float(df['fan_rel'].max()),
        'judge_z_min': float(df['judge_z'].min()),
        'judge_z_max': float(df['judge_z'].max()),
        'judge_z_group_mean_abs_max': float(group_means.max()),
        'pro_switch_flag_rate': float(df['pro_switch_flag'].mean()),
    }
    pd.DataFrame([qa]).to_csv(RESULTS_DIR / 'qa_checks.csv', index=False)

    # Season-blocked CV to avoid leakage
    cv_df, cv_summary = season_block_cv(df)
    if not cv_df.empty:
        cv_df.to_csv(RESULTS_DIR / 'season_cv.csv', index=False)
        cv_summary.to_csv(RESULTS_DIR / 'season_cv_summary.csv', index=False)

    # Figures
    plot_coeff_compare_labeled(
        coefJ, coefF,
        FIG_DIR / 'FigA_coeff_compare.png',
        FIG_DIR / 'FigA_coeff_compare.pdf',
        'Judge coefficient (judge_z)',
        'Fan coefficient (log rel share)',
        'Coefficient Comparison (Direction Only)',
        x_col='coef_J',
        y_col='coef_F'
    )
    plot_coeff_compare_labeled(
        coefJ, coefF_std,
        FIG_DIR / 'FigA_coeff_compare_std.png',
        FIG_DIR / 'FigA_coeff_compare_std.pdf',
        'Judge coefficient (judge_z)',
        'Fan coefficient (std log rel share)',
        'Coefficient Comparison (Standardized Magnitudes)',
        x_col='coef_J',
        y_col='coef_F_std'
    )
    plot_pro_effects(pro_effects[['pro_name','re_J','n_pro']], FIG_DIR / 'FigA_pro_effects_J.png', FIG_DIR / 'FigA_pro_effects_J.pdf', 'J')
    plot_pro_effects(pro_effects[['pro_name','re_F','n_pro']].rename(columns={'re_F':'re_F'}), FIG_DIR / 'FigA_pro_effects_F.png', FIG_DIR / 'FigA_pro_effects_F.pdf', 'F')
    plot_pred_vs_actual(df, 'judge_z', 'pred_judge_z', FIG_DIR / 'FigA_pred_vs_actual_judge.png', FIG_DIR / 'FigA_pred_vs_actual_judge.pdf', 'Judge: Predicted vs Actual')
    plot_pred_vs_actual(df, 'fan_log', 'pred_fan_log', FIG_DIR / 'FigA_pred_vs_actual_fan.png', FIG_DIR / 'FigA_pred_vs_actual_fan.pdf', 'Fan (log relative share): Predicted vs Actual')

    # Model report
    report_path = ROOT / 'model_report.md'
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write('# Model Report (Plan A: Mixed Effects)\n\n')
        f.write('## Data\n')
        f.write(f'- data/cleaned/cleaned_long_weekly.csv merged with results/task1/fan_vote_estimates.csv on season-week-celebrity\n')
        f.write(f'- n_obs = {len(df)}\n')
        f.write('\n## Model Formulas\n')
        f.write(f'- Judge model: {formulaJ}\n')
        f.write(f'- Fan model: {formulaF}\n')
        f.write(f'- Robust Judge (season-z): {formulaJ_season}\n')
        f.write(f'- Robust Fan (p_A_point): {formulaF_A}\n')
        f.write('- Random effects: pro (group) + celebrity (variance component)\n')
        f.write('\n## Key Metrics\n')
        f.write(f'- Judge RMSE: {rmse_j:.4f}; R2_marginal: {r2_j_marg:.4f}; R2_conditional: {r2_j_cond:.4f}\n')
        f.write(f'- Fan (log rel share) RMSE: {rmse_f:.4f}; R2_marginal: {r2_f_marg:.4f}; R2_conditional: {r2_f_cond:.4f}\n')
        f.write(f'- Elimination consistency (judge-based): {elim_acc_j:.4f}\n')
        f.write(f'- Elimination consistency (fan-based): {elim_acc_f:.4f}\n')
        f.write('\n## Outputs\n')
        f.write('- results/task4/summary_tables.csv\n')
        f.write('- results/task4/summary_tables_robust.csv\n')
        f.write('- results/task4/modelA_coefficients.csv\n')
        f.write('- results/task4/modelA_coefficients_std.csv\n')
        f.write('- results/task4/modelA_pro_effects.csv\n')
        f.write('- results/task4/robust_judge_seasonz_coeff.csv\n')
        f.write('- results/task4/robust_fanA_coeff.csv\n')
        f.write('- results/task4/qa_checks.csv\n')
        f.write('- results/task4/season_cv.csv, results/task4/season_cv_summary.csv\n')
        f.write('- figures/task4/FigA_* (png+pdf)\n')
        f.write('\n## Notes\n')
        f.write('- Judge scores are z-scored within season-week on the final modeling sample (verified mean ~ 0 per season-week).\n')
        f.write('- Fan vote uses log(p_B * n_active) to remove mechanical week effects from shrinking field size.\n')
        f.write('- Robustness: judge z-score by season; fan uses p_A_point * n_active.\n')
        f.write('- Industry categories with <30 samples are grouped into Other.\n')
        f.write('- Pro names are cleaned by removing parenthetical notes and splitting on \"/\" (flagged with pro_switch_flag).\n')
        f.write('- Coefficient magnitude comparison uses standardized fan outcome (FigA_coeff_compare_std); FigA_coeff_compare is for direction/sign only.\n')
        f.write('- Pro effect plots show only pros with n_pro >= 30 to avoid small-sample rankings.\n')
        f.write('- If full model fails to converge, season fixed effects are dropped automatically.\n')
        if not cv_df.empty:
            f.write('- Season-blocked CV used (train on other seasons; test on held-out season).\n')
            f.write(f"- CV mean RMSE (judge) = {cv_summary['rmse_judge'].iloc[0]:.4f}; RMSE (fan) = {cv_summary['rmse_fan'].iloc[0]:.4f}\n")
            f.write(f"- CV mean elim consistency (judge) = {cv_summary['elim_consistency_judge'].iloc[0]:.4f}; (fan) = {cv_summary['elim_consistency_fan'].iloc[0]:.4f}\n")

    # Copy runnable to final_run
    (FINAL_RUN_DIR / 'main.py').write_text(Path(__file__).read_text(encoding='utf-8'), encoding='utf-8')
    (FINAL_RUN_DIR / 'README.txt').write_text('Run: python main.py\nOutputs: results/task4/, figures/task4/, model_report.md\n', encoding='utf-8')

    print('Model A complete. Outputs in results/task4/, figures/task4/, model_report.md, final_run/.')


if __name__ == '__main__':
    main()
