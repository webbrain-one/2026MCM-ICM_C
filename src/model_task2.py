from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / 'results'
RESULTS_DIR.mkdir(exist_ok=True)


def load_fan_vote_estimates():
    candidates = [
        RESULTS_DIR / 'fan_vote_estimates.csv',
        ROOT / 'fan_vote_estimates.csv',
    ]
    for path in candidates:
        if path.exists():
            df = pd.read_csv(path)
            print(f"Loaded fan vote estimates from: {path}")
            return df
    raise FileNotFoundError(
        "fan_vote_estimates.csv not found. "
        "Expected it in results/ or project root."
    )


def get_rank_score(series):
    # Rank 1 = lowest value, Rank N = highest value.
    return series.rank(method='min', ascending=True)


def safe_spearman(x, y):
    x = pd.Series(x)
    y = pd.Series(y)
    if len(x) < 2 or x.nunique() < 2 or y.nunique() < 2:
        return np.nan
    corr, _ = spearmanr(x, y)
    return corr


def calculate_bias_metrics(group):
    g = group.copy()
    g = g[g['judge_total'].notna() & g['p_B'].notna()]
    if len(g) < 2:
        return pd.Series({
            'n_active': len(g),
            'corr_rank': np.nan,
            'corr_pct': np.nan,
            'corr_diff': np.nan,
            'conflict': False,
            'bias_direction': 'None',
            'fan_vote_rank_victim': np.nan,
            'fan_vote_pct_victim': np.nan,
            'fan_vote_gap': np.nan,
            'elim_rank_name': None,
            'elim_pct_name': None,
        })

    J = g['judge_total']
    F = g['p_B']

    # Method A: rank-based combination (rank judge + rank fans).
    score_rank = get_rank_score(J) + get_rank_score(F)
    elim_rank_idx = score_rank.idxmin()
    elim_rank_name = g.loc[elim_rank_idx, 'celebrity_name']

    # Method B: percentage-based combination (percent judge + percent fans).
    pct_J = J / J.sum() * 100.0
    pct_F = F / F.sum() * 100.0
    score_pct = pct_J + pct_F
    elim_pct_idx = score_pct.idxmin()
    elim_pct_name = g.loc[elim_pct_idx, 'celebrity_name']

    corr_rank = safe_spearman(score_rank, F)
    corr_pct = safe_spearman(score_pct, F)
    corr_diff = corr_pct - corr_rank if pd.notna(corr_rank) and pd.notna(corr_pct) else np.nan

    conflict = (elim_rank_name != elim_pct_name)
    bias_direction = "None"

    fan_vote_rank_victim = F.loc[elim_rank_idx]
    fan_vote_pct_victim = F.loc[elim_pct_idx]
    fan_vote_gap = fan_vote_rank_victim - fan_vote_pct_victim

    if conflict:
        if fan_vote_rank_victim > fan_vote_pct_victim:
            bias_direction = "Percent_Favors_Fans"
        elif fan_vote_rank_victim < fan_vote_pct_victim:
            bias_direction = "Rank_Favors_Fans"
        else:
            bias_direction = "Tie"

    return pd.Series({
        'n_active': len(g),
        'corr_rank': corr_rank,
        'corr_pct': corr_pct,
        'corr_diff': corr_diff,
        'conflict': conflict,
        'bias_direction': bias_direction,
        'fan_vote_rank_victim': fan_vote_rank_victim,
        'fan_vote_pct_victim': fan_vote_pct_victim,
        'fan_vote_gap': fan_vote_gap,
        'elim_rank_name': elim_rank_name,
        'elim_pct_name': elim_pct_name,
    })


def summarize_seasons(results):
    def _summarize(season_df):
        conflict_df = season_df[season_df['conflict']]
        conflict_count = len(conflict_df)
        total = len(season_df)
        percent_favor = (conflict_df['bias_direction'] == 'Percent_Favors_Fans').sum()
        rank_favor = (conflict_df['bias_direction'] == 'Rank_Favors_Fans').sum()
        tie = (conflict_df['bias_direction'] == 'Tie').sum()

        return pd.Series({
            'weeks': total,
            'corr_rank_mean': season_df['corr_rank'].mean(),
            'corr_pct_mean': season_df['corr_pct'].mean(),
            'corr_diff_mean': season_df['corr_diff'].mean(),
            'conflict_rate': season_df['conflict'].mean(),
            'conflict_weeks': conflict_count,
            'percent_favors_conflict_rate': (percent_favor / conflict_count) if conflict_count else np.nan,
            'rank_favors_conflict_rate': (rank_favor / conflict_count) if conflict_count else np.nan,
            'tie_conflict_rate': (tie / conflict_count) if conflict_count else np.nan,
            'mean_fan_gap_conflict': conflict_df['fan_vote_gap'].mean() if conflict_count else np.nan,
        })

    grouped = results.groupby('season', sort=True)
    try:
        summary = grouped.apply(_summarize, include_groups=False).reset_index()
    except TypeError:
        summary = grouped.apply(_summarize).reset_index()
    return summary


def overall_summary(results):
    conflict_df = results[results['conflict']]
    conflict_count = len(conflict_df)
    percent_favor = (conflict_df['bias_direction'] == 'Percent_Favors_Fans').sum()
    rank_favor = (conflict_df['bias_direction'] == 'Rank_Favors_Fans').sum()
    tie = (conflict_df['bias_direction'] == 'Tie').sum()

    return pd.DataFrame([{
        'weeks': len(results),
        'corr_rank_mean': results['corr_rank'].mean(),
        'corr_pct_mean': results['corr_pct'].mean(),
        'corr_diff_mean': results['corr_diff'].mean(),
        'conflict_rate': results['conflict'].mean(),
        'conflict_weeks': conflict_count,
        'percent_favors_conflict_rate': (percent_favor / conflict_count) if conflict_count else np.nan,
        'rank_favors_conflict_rate': (rank_favor / conflict_count) if conflict_count else np.nan,
        'tie_conflict_rate': (tie / conflict_count) if conflict_count else np.nan,
        'mean_fan_gap_conflict': conflict_df['fan_vote_gap'].mean() if conflict_count else np.nan,
    }])


def choose_lowest(df, score_col, tiebreak_cols):
    cols = [score_col] + tiebreak_cols
    ordered = df.sort_values(cols, ascending=True)
    return ordered.index[0]


def simulate_week_counterfactual(group):
    cols = [
        'season', 'week', 'celebrity_name', 'contestant_id',
        'judge_total', 'p_B', 'score_rank', 'score_pct',
        'rank_elim', 'pct_elim', 'save_elim', 'pct_bottom2',
    ]
    g = group.copy()
    if 'season' not in g.columns or 'week' not in g.columns:
        if isinstance(group.name, tuple) and len(group.name) == 2:
            g = g.assign(season=group.name[0], week=group.name[1])
    g = g[g['judge_total'].notna() & g['p_B'].notna()]
    if len(g) < 2:
        return pd.DataFrame(columns=cols)

    J = g['judge_total']
    F = g['p_B']
    g['score_rank'] = get_rank_score(J) + get_rank_score(F)
    g['score_pct'] = (J / J.sum()) * 100.0 + (F / F.sum()) * 100.0

    rank_elim_idx = choose_lowest(g, 'score_rank', ['judge_total', 'p_B'])
    pct_elim_idx = choose_lowest(g, 'score_pct', ['judge_total', 'p_B'])

    bottom2_idx = g.sort_values(['score_pct', 'judge_total', 'p_B']).index[:2].tolist()
    if len(bottom2_idx) == 1:
        save_elim_idx = bottom2_idx[0]
    else:
        b2 = g.loc[bottom2_idx]
        save_elim_idx = b2.sort_values(['judge_total', 'p_B', 'score_pct']).index[0]

    g['rank_elim'] = g.index == rank_elim_idx
    g['pct_elim'] = g.index == pct_elim_idx
    g['save_elim'] = g.index == save_elim_idx
    g['pct_bottom2'] = g.index.isin(bottom2_idx)

    return g[cols]


def summarize_controversial(counterfactual, targets):
    rows = []
    for target, season in targets:
        sub = counterfactual[
            (counterfactual['celebrity_name'] == target) &
            (counterfactual['season'] == season)
        ].copy()
        if sub.empty:
            continue
        weeks = len(sub)
        rank_elim = int(sub['rank_elim'].sum())
        pct_elim = int(sub['pct_elim'].sum())
        save_elim = int(sub['save_elim'].sum())
        bottom2 = int(sub['pct_bottom2'].sum())
        rank_week = sub.loc[sub['rank_elim'], 'week'].min()
        pct_week = sub.loc[sub['pct_elim'], 'week'].min()
        save_week = sub.loc[sub['save_elim'], 'week'].min()

        rank_any = rank_elim > 0
        pct_any = pct_elim > 0
        if pd.isna(rank_week) and pd.isna(pct_week):
            same_effect = True
        elif (not pd.isna(rank_week)) and (not pd.isna(pct_week)) and rank_week == pct_week:
            same_effect = True
        else:
            same_effect = False

        rows.append({
            'season': season,
            'celebrity_name': target,
            'weeks_active': weeks,
            'rank_elim_weeks': rank_elim,
            'pct_elim_weeks': pct_elim,
            'save_elim_weeks': save_elim,
            'pct_bottom2_weeks': bottom2,
            'rank_elim_first_week': rank_week,
            'pct_elim_first_week': pct_week,
            'save_elim_first_week': save_week,
            'rank_vs_pct_same_effect': bool(same_effect),
        })
    return pd.DataFrame(rows)


def main():
    df = load_fan_vote_estimates()

    # Apply both methods to every season/week, regardless of the historical rule.
    grouped = df.groupby(['season', 'week'], sort=True)
    try:
        results = grouped.apply(calculate_bias_metrics, include_groups=False).reset_index()
    except TypeError:
        results = grouped.apply(calculate_bias_metrics).reset_index()

    season_summary = summarize_seasons(results)
    overall = overall_summary(results)

    print("--- Season Summary (Head) ---")
    print(season_summary.head().to_string(index=False))

    print("\n--- Overall Bias Summary ---")
    row = overall.iloc[0]
    print(f"Avg Spearman (Rank vs Fans): {row['corr_rank_mean']:.3f}")
    print(f"Avg Spearman (Percent vs Fans): {row['corr_pct_mean']:.3f}")
    print(f"Avg Corr Difference (Percent - Rank): {row['corr_diff_mean']:.3f}")
    print(f"Conflict Rate: {row['conflict_rate']:.2%}")
    if row['conflict_weeks'] > 0:
        print(f"Percent favors fans in conflicts: {row['percent_favors_conflict_rate']:.2%}")
        print(f"Rank favors fans in conflicts: {row['rank_favors_conflict_rate']:.2%}")

    print("\n--- Conflict Bias Direction (All Seasons) ---")
    print(results['bias_direction'].value_counts(dropna=False).to_string())

    # Save outputs
    results.to_csv(RESULTS_DIR / 'task2_bias_analysis.csv', index=False)
    season_summary.to_csv(RESULTS_DIR / 'task2_season_summary.csv', index=False)
    overall.to_csv(RESULTS_DIR / 'task2_overall_summary.csv', index=False)

    # Counterfactuals with judge-save mechanism (bottom 2 by percent).
    grouped_cf = df.groupby(['season', 'week'], sort=True)
    try:
        counterfactual = grouped_cf.apply(simulate_week_counterfactual, include_groups=False).reset_index(drop=True)
    except TypeError:
        counterfactual = grouped_cf.apply(simulate_week_counterfactual).reset_index(drop=True)

    counterfactual.to_csv(RESULTS_DIR / 'task2_counterfactual_results.csv', index=False)

    targets = [
        ('Jerry Rice', 2),
        ('Billy Ray Cyrus', 4),
        ('Bristol Palin', 11),
        ('Bobby Bones', 27),
    ]
    controversial_summary = summarize_controversial(counterfactual, targets)
    controversial_summary.to_csv(RESULTS_DIR / 'task2_controversial_summary.csv', index=False)

    print("\n--- Controversial Contestants (Summary) ---")
    if len(controversial_summary) == 0:
        print("No controversial contestants found in data.")
    else:
        print(controversial_summary.to_string(index=False))


if __name__ == '__main__':
    main()
