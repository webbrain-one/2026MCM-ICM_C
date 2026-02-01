import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[2]
RESULTS = BASE / 'results' / 'task4'
RESULTS_TASK1 = BASE / 'results' / 'task1'
OUT = BASE / 'figures' / 'task4'
OUT.mkdir(parents=True, exist_ok=True)

season_cv = pd.read_csv(RESULTS / 'season_cv.csv').sort_values('season')
coeff = pd.read_csv(RESULTS / 'modelA_coefficients.csv')
coeff_std = pd.read_csv(RESULTS / 'modelA_coefficients_std.csv')
pro_eff = pd.read_csv(RESULTS / 'modelA_pro_effects.csv')
robust_fanA = pd.read_csv(RESULTS / 'robust_fanA_coeff.csv')
robust_judge_season = pd.read_csv(RESULTS / 'robust_judge_seasonz_coeff.csv')
consistency = pd.read_csv(RESULTS_TASK1 / 'consistency_by_week.csv')
entropy = pd.read_csv(RESULTS_TASK1 / 'entropy_by_week.csv')
fan_vote = pd.read_csv(RESULTS_TASK1 / 'fan_vote_estimates.csv')
clean_weekly = pd.read_csv(BASE / 'data' / 'cleaned' / 'cleaned_long_weekly.csv')

PALETTES = {
    'v1': ['#1B9E77', '#D95F02', '#7570B3', '#E7298A'],
    'v2': ['#4D4D4D', '#7F7F7F', '#B2B2B2', '#D9D9D9'],
    'v3': ['#2C7FB8', '#7FCDBB', '#EDF8B1', '#F03B20']
}

plt.rcParams.update({
    'figure.dpi': 150,
    'savefig.dpi': 300,
    'font.family': 'DejaVu Serif',
    'axes.titlesize': 11,
    'axes.labelsize': 10,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
})

SHOW_TITLES = True

HEATMAP_CMAPS = {
    'v1': 'YlGnBu',
    'v2': 'viridis',
    'v3': 'magma'
}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", bbox_inches='tight')
    fig.savefig(OUT / f"{name}.pdf", bbox_inches='tight')
    plt.close(fig)

def write_tikz_two_series(path, title, ylabel, seasons, y_j, y_f, legend_anchor="(0.02,0.98)"):
    col_j = '2C7FB8'
    col_f = '7FCDBB'
    coords_j = ' '.join([f"({s},{v:.6f})" for s, v in zip(seasons, y_j)])
    coords_f = ' '.join([f"({s},{v:.6f})" for s, v in zip(seasons, y_f)])
    tikz = f"""\\begin{{tikzpicture}}
\\begin{{axis}}[
  width=\\figurewidth,
  height=\\figureheight,
  title={{ {title} }},
  xlabel={{Season}},
  ylabel={{ {ylabel} }},
  grid=major,
  ymajorgrids=true,
  xmajorgrids=false,
  legend style={{at={{{legend_anchor}}},anchor=north west,draw=none}},
  legend cell align=left
]
\\addplot+[mark=o, thick, color=\\#{{{col_j}}}] coordinates {{ {coords_j} }};
\\addplot+[mark=square*, thick, color=\\#{{{col_f}}}] coordinates {{ {coords_f} }};
\\legend{{Judges, Fans}}
\\end{{axis}}
\\end{{tikzpicture}}
"""
    Path(path).write_text(tikz, encoding='utf-8')


def direct_label(ax, x, y, label, color):
    ax.text(x, y, f" {label}", color=color, fontsize=9, va='center')


def fig_rmse(version):
    colors = PALETTES[version]
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    ax.plot(season_cv['season'], season_cv['rmse_judge'], '-o', color=colors[0], lw=1.6, ms=4)
    ax.plot(season_cv['season'], season_cv['rmse_fan'], '-s', color=colors[1], lw=1.6, ms=4)
    ax.set_xlabel('Season')
    ax.set_ylabel('RMSE')
    if SHOW_TITLES:
        ax.set_title('Season-blocked RMSE')
    ax.grid(True, axis='y', alpha=0.3)
    if version == 'v1':
        direct_label(ax, season_cv['season'].iloc[-1], season_cv['rmse_judge'].iloc[-1], 'Judges', colors[0])
        direct_label(ax, season_cv['season'].iloc[-1], season_cv['rmse_fan'].iloc[-1], 'Fans', colors[1])
    else:
        ax.legend(['Judges', 'Fans'], frameon=False, loc='upper left', bbox_to_anchor=(0.02, 0.99))
    return fig


def fig_elim(version):
    # Use the same palette as Fig1_v3
    colors = PALETTES['v3']
    fig, ax = plt.subplots(figsize=(6.0, 3.6))
    # Match Fig1_v3 colors (judge=colors[0], fan=colors[1])
    ax.plot(season_cv['season'], season_cv['elim_consistency_judge'], '-o', color=colors[0], lw=1.6, ms=4)
    ax.plot(season_cv['season'], season_cv['elim_consistency_fan'], '-s', color=colors[1], lw=1.6, ms=4)
    ax.set_xlabel('Season')
    ax.set_ylabel('Elimination consistency')
    if SHOW_TITLES:
        ax.set_title('Elimination consistency by season')
    ax.grid(True, axis='y', alpha=0.3)
    if version == 'v1':
        direct_label(ax, season_cv['season'].iloc[-1], season_cv['elim_consistency_judge'].iloc[-1], 'Judges', colors[0])
        direct_label(ax, season_cv['season'].iloc[-1], season_cv['elim_consistency_fan'].iloc[-1], 'Fans', colors[1])
    else:
        ax.legend(['Judges', 'Fans'], frameon=False, loc='upper left', bbox_to_anchor=(0.02, 1.02))
    return fig


def pretty_term(t):
    if t.startswith('C(industry_grp)'):
        return t.split('[T.')[-1].rstrip(']')
    if t == 'age_z':
        return 'Age z'
    if t == 'week':
        return 'Week'
    if t == 'num_judges':
        return 'Num judges'
    if t == 'pro_name Var':
        return 'Pro variance'
    if t == 'celebrity Var':
        return 'Celebrity variance'
    return t


def is_industry(t):
    return t.startswith('C(industry_grp)')


def is_season(t):
    return t.startswith('C(season)')


def select_core_terms(df):
    keep = []
    for t in df['term']:
        if t in ['age_z', 'week', 'num_judges'] or is_industry(t):
            keep.append(True)
        else:
            keep.append(False)
    return df[keep]


def fixed_effects_df():
    df = coeff.copy()
    df = df[~df['term'].str.startswith('C(season)')]
    df = df[df['term'] != 'Intercept']
    df = df[~df['term'].isin(['pro_name Var', 'celebrity Var'])]
    df['label'] = df['term'].apply(pretty_term)
    df['abs_mean'] = (df['coef_J'].abs() + df['coef_F'].abs()) / 2
    return df.sort_values('abs_mean', ascending=True)


def fig_fixed_effects_heatmap():
    df = fixed_effects_df()
    data = df[['coef_J', 'coef_F']].to_numpy()
    fig, ax = plt.subplots(figsize=(6.2, 4.6))
    # Use a muted green-white-red palette (calendar-map style) with tighter range
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
    cmap = LinearSegmentedColormap.from_list(
        'gwr_stronger',
        ['#2E9B57', '#F7FBF7', '#E05353'],
        N=256
    )
    # Use actual min/max and shift center to the data mean for a more balanced hue split
    vmin = float(np.min(data))
    vmax = float(np.max(data))
    vcenter = float(np.mean(data))
    norm = TwoSlopeNorm(vmin=vmin, vcenter=vcenter, vmax=vmax)
    im = ax.imshow(data, aspect='auto', cmap=cmap, norm=norm)
    ax.set_yticks(np.arange(len(df)))
    ax.set_yticklabels(df['label'])
    ax.set_xticks([0, 1])
    ax.set_xticklabels(['Judges', 'Fans'])
    ax.set_title('Fixed effects by outcome')
    ax.set_xlabel('Outcome')
    ax.set_ylabel('Predictor')
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('Standardized effect')
    # annotate values lightly
    for i in range(len(df)):
        for j in range(2):
            ax.text(j, i, f"{data[i, j]:.2f}", ha='center', va='center', fontsize=7, color='black')
    return fig


def fig_fixed_effects_slope():
    df = fixed_effects_df()
    # keep top 12 effects for readability
    df = df.sort_values('abs_mean', ascending=False).head(12).sort_values('coef_J')
    fig, ax = plt.subplots(figsize=(6.0, 4.6))
    for _, r in df.iterrows():
        ax.plot([0, 1], [r['coef_J'], r['coef_F']], color='#4D4D4D', lw=1.0, alpha=0.8)
        ax.scatter([0], [r['coef_J']], color=PALETTES['v3'][0], s=25)
        ax.scatter([1], [r['coef_F']], color=PALETTES['v3'][1], s=25)
        ax.text(-0.05, r['coef_J'], r['label'], ha='right', va='center', fontsize=8)
    ax.axhline(0, color='#999999', lw=0.8)
    ax.set_xlim(-0.3, 1.3)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(['Judges', 'Fans'])
    ax.set_ylabel('Standardized effect')
    ax.set_title('Top fixed effects: direction across outcomes')
    ax.grid(True, axis='y', alpha=0.2)
    return fig


def fig_fixed_effects_bar():
    df = fixed_effects_df()
    df = df.sort_values('abs_mean', ascending=True)
    y = np.arange(len(df))
    fig, ax = plt.subplots(figsize=(6.6, 4.8))
    ax.axvline(0, color='#999999', lw=0.8)
    ax.barh(y + 0.18, df['coef_J'], height=0.32, color=PALETTES['v3'][0], alpha=0.85, label='Judges')
    ax.barh(y - 0.18, df['coef_F'], height=0.32, color=PALETTES['v3'][1], alpha=0.85, label='Fans')
    ax.set_yticks(y)
    ax.set_yticklabels(df['label'])
    ax.set_xlabel('Standardized effect with 95% CI')
    ax.set_title('Fixed effects: Judges vs Fans')
    ax.grid(True, axis='x', alpha=0.25)
    ax.legend(frameon=False, loc='upper right')
    return fig


def fig_pro_scatter(version):
    colors = PALETTES[version]
    df = pro_eff.copy()
    size = 20 + 2.5 * np.sqrt(df['n_pro'].clip(lower=1))
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    diff = df['re_J'] - df['re_F']
    sc = ax.scatter(df['re_J'], df['re_F'], s=size, c=diff, cmap='RdBu_r',
                    alpha=0.75, edgecolor='white', linewidth=0.4)
    lim = max(df['re_J'].abs().max(), df['re_F'].abs().max())
    ax.plot([-lim, lim], [-lim, lim], color='#999999', lw=0.8, ls='--')
    ax.set_xlabel('Pro effect on Judges, re_J')
    ax.set_ylabel('Pro effect on Fans, re_F')
    ax.set_title('Pro effects: judges vs fans')
    ax.grid(True, alpha=0.25)
    cbar = fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('Judges minus Fans effect')

    # annotate a small set of extremes to avoid overlap
    idx = set(df['re_J'].abs().sort_values(ascending=False).head(4).index)
    idx |= set(df['re_F'].abs().sort_values(ascending=False).head(4).index)
    idx |= set(diff.abs().sort_values(ascending=False).head(6).index)
    for i in idx:
        r = df.loc[i]
        dx = 0.01 if r['re_J'] >= 0 else -0.01
        dy = 0.01 if r['re_F'] >= 0 else -0.01
        ax.text(r['re_J'] + dx, r['re_F'] + dy, r['pro_name'], fontsize=7, alpha=0.9)
    return fig


def fig_pro_effects_bars():
    df = pro_eff.copy()
    top_j = df.sort_values('re_J', ascending=False).head(8)
    bot_j = df.sort_values('re_J', ascending=True).head(8)
    top_f = df.sort_values('re_F', ascending=False).head(8)
    bot_f = df.sort_values('re_F', ascending=True).head(8)

    fig, axes = plt.subplots(1, 2, figsize=(8.6, 4.6), sharey=False)
    ax = axes[0]
    data_j = pd.concat([top_j, bot_j]).sort_values('re_J')
    ax.barh(data_j['pro_name'], data_j['re_J'], color=PALETTES['v3'][0], alpha=0.85)
    ax.axvline(0, color='#999999', lw=0.8)
    ax.set_title('Top and bottom pro effects: Judges')
    ax.set_xlabel('Pro effect on Judges, re_J')
    ax.grid(True, axis='x', alpha=0.2)

    ax = axes[1]
    data_f = pd.concat([top_f, bot_f]).sort_values('re_F')
    ax.barh(data_f['pro_name'], data_f['re_F'], color=PALETTES['v3'][1], alpha=0.85)
    ax.axvline(0, color='#999999', lw=0.8)
    ax.set_title('Top and bottom pro effects: Fans')
    ax.set_xlabel('Pro effect on Fans, re_F')
    ax.grid(True, axis='x', alpha=0.2)
    return fig


def fig_fixed_effects_dumbbell_std():
    df = coeff_std.copy()
    df = df[(~df['term'].apply(is_season)) & (df['term'] != 'Intercept')]
    df = df[df['term'].apply(lambda t: t in ['age_z', 'week', 'num_judges'] or is_industry(t))]
    df['abs_j'] = df['coef_J'].abs()
    df = df.sort_values('abs_j', ascending=False).head(12)
    df = df.sort_values('abs_j', ascending=True)
    df['label'] = df['term'].apply(pretty_term)

    y = np.arange(len(df))
    fig, ax = plt.subplots(figsize=(6.8, 4.8))
    for i, r in df.reset_index(drop=True).iterrows():
        ax.plot([r['coef_J'], r['coef_F_std']], [i, i], color='#999999', lw=0.8, zorder=1)
        ax.errorbar(r['coef_J'], i, xerr=[[r['coef_J'] - r['ci_low_J']], [r['ci_high_J'] - r['coef_J']]],
                    fmt='o', color=PALETTES['v3'][0], ecolor=PALETTES['v3'][0],
                    capsize=2, lw=1.0, zorder=2)
        ax.errorbar(r['coef_F_std'], i, xerr=[[r['coef_F_std'] - r['ci_low_F_std']], [r['ci_high_F_std'] - r['coef_F_std']]],
                    fmt='s', color=PALETTES['v3'][1], ecolor=PALETTES['v3'][1],
                    capsize=2, lw=1.0, zorder=3)
    ax.axvline(0, color='#999999', lw=0.8, ls='--')
    ax.set_yticks(y)
    ax.set_yticklabels(df['label'])
    ax.set_xlabel('Effect size (standardized)')
    ax.set_title('Fixed Effects: Judges vs Fans (standardized)')
    ax.grid(True, axis='x', alpha=0.2)
    ax.legend(['Judge vs Fan', 'Judges', 'Fans'], frameon=False, loc='lower right')
    return fig


def fig_diff_forest():
    df = coeff.copy()
    df = df[(~df['term'].apply(is_season)) & (df['term'] != 'Intercept')]
    keep = df['term'].apply(lambda t: t in ['age_z', 'week', 'num_judges', 'pro_name Var', 'celebrity Var'] or is_industry(t))
    df = df[keep].copy()
    df['ci_low_diff'] = df['diff'] - 1.96 * df['se_diff']
    df['ci_high_diff'] = df['diff'] + 1.96 * df['se_diff']
    df['label'] = df['term'].apply(pretty_term)
    df['abs_diff'] = df['diff'].abs()
    df = df.sort_values('abs_diff', ascending=True)

    y = np.arange(len(df))
    fig, ax = plt.subplots(figsize=(6.6, 4.8))
    ax.axvline(0, color='#999999', lw=0.8, ls='--')
    for i, r in df.reset_index(drop=True).iterrows():
        sig = r['p_value'] < 0.05
        ax.errorbar(r['diff'], i,
                    xerr=[[r['diff'] - r['ci_low_diff']], [r['ci_high_diff'] - r['diff']]],
                    fmt='o', color=PALETTES['v3'][0], ecolor=PALETTES['v3'][0],
                    mfc=PALETTES['v3'][0] if sig else 'white',
                    mec=PALETTES['v3'][0], capsize=2, lw=1.0)
    ax.set_yticks(y)
    ax.set_yticklabels(df['label'])
    ax.set_xlabel('Diff (Judges − Fans)')
    ax.set_title('Where Judges and Fans Disagree: Diff (J − F)')
    ax.grid(True, axis='x', alpha=0.2)
    return fig


def fig_variance_components():
    df = coeff.copy()
    df = df[df['term'].isin(['pro_name Var', 'celebrity Var'])]
    df = df.set_index('term')
    labels = ['Pro variance', 'Celebrity variance']
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    x = np.arange(2)
    width = 0.35
    # Judges
    j = df.loc['pro_name Var', 'coef_J'], df.loc['celebrity Var', 'coef_J']
    j_low = df.loc['pro_name Var', 'coef_J'] - df.loc['pro_name Var', 'ci_low_J'], df.loc['celebrity Var', 'coef_J'] - df.loc['celebrity Var', 'ci_low_J']
    j_high = df.loc['pro_name Var', 'ci_high_J'] - df.loc['pro_name Var', 'coef_J'], df.loc['celebrity Var', 'ci_high_J'] - df.loc['celebrity Var', 'coef_J']
    # Fans
    f = df.loc['pro_name Var', 'coef_F'], df.loc['celebrity Var', 'coef_F']
    f_low = df.loc['pro_name Var', 'coef_F'] - df.loc['pro_name Var', 'ci_low_F'], df.loc['celebrity Var', 'coef_F'] - df.loc['celebrity Var', 'ci_low_F']
    f_high = df.loc['pro_name Var', 'ci_high_F'] - df.loc['pro_name Var', 'coef_F'], df.loc['celebrity Var', 'ci_high_F'] - df.loc['celebrity Var', 'coef_F']

    ax.bar(x - width/2, j, width, yerr=[j_low, j_high], capsize=3, color=PALETTES['v3'][0], label='Judges')
    ax.bar(x + width/2, f, width, yerr=[f_low, f_high], capsize=3, color=PALETTES['v3'][1], label='Fans')
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel('Variance component')
    ax.set_title('Random-Effect Variance Components')
    ax.grid(True, axis='y', alpha=0.2)
    ax.legend(frameon=False, loc='upper right')
    return fig


def fig_pro_random_effects_bars(version, emphasize_threshold=True):
    df = pro_eff.copy().sort_values('re_J', ascending=True)
    n = len(df)
    height = max(6, 0.22 * n)
    fig, ax = plt.subplots(figsize=(7.2, height))
    alpha = np.where(df['n_pro'] >= 20, 0.9, 0.35) if emphasize_threshold else np.full(n, 0.7)
    base_color = np.array([int(PALETTES['v3'][0][1:3], 16),
                           int(PALETTES['v3'][0][3:5], 16),
                           int(PALETTES['v3'][0][5:7], 16)]) / 255.0
    colors = [(*base_color, float(a)) for a in alpha]
    ax.barh(df['pro_name'], df['re_J'], color=colors, height=0.7, label='Judges')
    sizes = 20 + 2.5 * np.sqrt(df['n_pro'].clip(lower=1))
    ax.scatter(df['re_F'], np.arange(n), s=sizes, color=PALETTES['v3'][1], alpha=0.75, label='Fans', zorder=3)
    ax.axvline(0, color='#999999', lw=0.8)
    ax.set_xlabel('Pro random effect')
    ax.set_ylabel('Pro')
    ax.set_title('Pro Random Effects: Judges vs Fans (n_pro encoded)')
    ax.grid(True, axis='x', alpha=0.2)
    ax.legend(frameon=False, loc='upper right')
    return fig


def fig_robustness_scatter():
    df = coeff[['term', 'coef_J', 'coef_F']].copy()
    df = df[(~df['term'].apply(is_season)) & (df['term'] != 'Intercept')]
    df = df.merge(robust_fanA, on='term', how='inner')
    df = df.merge(robust_judge_season, on='term', how='inner')
    df['label'] = df['term'].apply(pretty_term)

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2))
    # Fans panel
    ax = axes[0]
    ax.scatter(df['coef_F'], df['coef_F_A'], color=PALETTES['v3'][1], alpha=0.7)
    lim = max(abs(df['coef_F']).max(), abs(df['coef_F_A']).max())
    ax.plot([-lim, lim], [-lim, lim], color='#999999', lw=0.8, ls='--')
    ax.set_xlabel('coef_F (main)')
    ax.set_ylabel('coef_F_A (alt)')
    ax.set_title('Fans')
    # annotate extremes
    df['delta_F'] = df['coef_F_A'] - df['coef_F']
    idx = set(df['delta_F'].abs().sort_values(ascending=False).head(5).index)
    idx |= set(df[(df['coef_F'] * df['coef_F_A']) < 0].index)
    for i in idx:
        r = df.loc[i]
        ax.text(r['coef_F'], r['coef_F_A'], r['label'], fontsize=7)

    # Judges panel
    ax = axes[1]
    ax.scatter(df['coef_J'], df['coef_J_season'], color=PALETTES['v3'][0], alpha=0.7)
    lim = max(abs(df['coef_J']).max(), abs(df['coef_J_season']).max())
    ax.plot([-lim, lim], [-lim, lim], color='#999999', lw=0.8, ls='--')
    ax.set_xlabel('coef_J (main)')
    ax.set_ylabel('coef_J_season (alt)')
    ax.set_title('Judges')
    df['delta_J'] = df['coef_J_season'] - df['coef_J']
    idx = set(df['delta_J'].abs().sort_values(ascending=False).head(5).index)
    idx |= set(df[(df['coef_J'] * df['coef_J_season']) < 0].index)
    for i in idx:
        r = df.loc[i]
        ax.text(r['coef_J'], r['coef_J_season'], r['label'], fontsize=7)

    fig.suptitle('Robustness: Main vs Alternative Specifications')
    return fig


def fig_key_fixed_effects_dumbbell_std():
    df = coeff_std.copy()
    df = df[(~df['term'].apply(is_season)) & (df['term'] != 'Intercept')]
    df = df[~df['term'].str.endswith(' Var')]
    keep_terms = [
        'age_z', 'week', 'num_judges',
        'C(industry_grp)[T.Model]',
        'C(industry_grp)[T.TV Personality]',
        'C(industry_grp)[T.Comedian]',
        'C(industry_grp)[T.Athlete]',
        'C(industry_grp)[T.Other]',
        'C(industry_grp)[T.Social Media Personality]',
        'C(industry_grp)[T.Singer/Rapper]',
    ]
    df = df[df['term'].isin(keep_terms)].copy()
    df['label'] = df['term'].apply(pretty_term)
    df['rank'] = np.maximum(df['coef_J'].abs(), df['coef_F_std'].abs())
    df = df.sort_values('rank', ascending=False).reset_index(drop=True)

    y = np.arange(len(df))
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    for i, r in df.iterrows():
        ax.plot([r['coef_J'], r['coef_F_std']], [i, i], color='#999999', lw=0.8, zorder=1)
        ax.errorbar(r['coef_J'], i,
                    xerr=[[r['coef_J'] - r['ci_low_J']], [r['ci_high_J'] - r['coef_J']]],
                    fmt='o', color=PALETTES['v3'][0], ecolor=PALETTES['v3'][0],
                    capsize=2, lw=1.0, zorder=2)
        ax.errorbar(r['coef_F_std'], i,
                    xerr=[[r['coef_F_std'] - r['ci_low_F_std']], [r['ci_high_F_std'] - r['coef_F_std']]],
                    fmt='s', color=PALETTES['v3'][1], ecolor=PALETTES['v3'][1],
                    capsize=2, lw=1.0, zorder=3)

    ax.axvline(0, color='#999999', lw=0.8, ls='--')
    ax.set_yticks(y)
    ax.set_yticklabels(df['label'])
    ax.set_xlabel('Effect size (standardized)')
    ax.set_title('Key Fixed Effects: Judges vs Fans (standardized)')
    ax.grid(True, axis='x', alpha=0.2)
    ax.legend(['Judge vs Fan', 'Judges', 'Fans'], frameon=False, loc='upper left', bbox_to_anchor=(1.02, 1.0))
    return fig


def fig_variance_components_grouped():
    df = coeff.copy()
    df = df[df['term'].isin(['pro_name Var', 'celebrity Var'])].set_index('term')

    def clamp_low(x):
        return max(x, 0.0)

    labels = ['Pro variance', 'Celebrity variance']
    j_vals = [df.loc['pro_name Var', 'coef_J'], df.loc['celebrity Var', 'coef_J']]
    f_vals = [df.loc['pro_name Var', 'coef_F'], df.loc['celebrity Var', 'coef_F']]

    j_low = [
        j_vals[0] - clamp_low(df.loc['pro_name Var', 'ci_low_J']),
        j_vals[1] - clamp_low(df.loc['celebrity Var', 'ci_low_J'])
    ]
    j_high = [
        df.loc['pro_name Var', 'ci_high_J'] - j_vals[0],
        df.loc['celebrity Var', 'ci_high_J'] - j_vals[1]
    ]
    f_low = [
        f_vals[0] - clamp_low(df.loc['pro_name Var', 'ci_low_F']),
        f_vals[1] - clamp_low(df.loc['celebrity Var', 'ci_low_F'])
    ]
    f_high = [
        df.loc['pro_name Var', 'ci_high_F'] - f_vals[0],
        df.loc['celebrity Var', 'ci_high_F'] - f_vals[1]
    ]

    x = np.arange(2)
    width = 0.34
    fig, ax = plt.subplots(figsize=(6.0, 3.8))
    ax.bar(x - width/2, j_vals, width, yerr=[j_low, j_high], capsize=3,
           color=PALETTES['v3'][0], label='Judges')
    ax.bar(x + width/2, f_vals, width, yerr=[f_low, f_high], capsize=3,
           color=PALETTES['v3'][1], label='Fans')
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel('Variance component')
    ax.set_title('Random-effect Variance Components (Pro vs Celebrity)')
    ax.grid(True, axis='y', alpha=0.2)
    ax.legend(frameon=False, loc='upper left', bbox_to_anchor=(1.02, 1.0))
    return fig


def fig_pro_effects_alignment():
    df = pro_eff.copy()
    main = df[df['n_pro'] >= 20]
    faint = df[df['n_pro'] < 20]

    fig, ax = plt.subplots(figsize=(6.2, 5.0))
    if not faint.empty:
        ax.scatter(faint['re_J'], faint['re_F'], s=15, color='#BFBFBF', alpha=0.25, edgecolor='none')
    sizes = 20 + 2.5 * np.sqrt(main['n_pro'].clip(lower=1))
    ax.scatter(main['re_J'], main['re_F'], s=sizes, color=PALETTES['v3'][0], alpha=0.75,
               edgecolor='white', linewidth=0.4)
    ax.axvline(0, color='#999999', lw=0.8, ls='--')
    ax.axhline(0, color='#999999', lw=0.8, ls='--')
    ax.set_xlabel('Pro effect (Judges)')
    ax.set_ylabel('Pro effect (Fans)')
    if SHOW_TITLES:
        ax.set_title('Alignment of Pro Effects: Judges vs Fans (bubble size = n_pro)')
    ax.grid(True, alpha=0.2)
    return fig


def fig_season_cv_heatmap():
    df = season_cv.copy().sort_values('season')
    metrics = ['rmse_judge', 'rmse_fan', 'elim_consistency_judge', 'elim_consistency_fan']
    Z = df[metrics].copy()
    Z = (Z - Z.mean()) / Z.std(ddof=0)
    data = Z.to_numpy()

    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    im = ax.imshow(data, aspect='auto', cmap='RdBu_r')
    ax.set_yticks(np.arange(len(df)))
    ax.set_yticklabels(df['season'].astype(int))
    ax.set_xticks(np.arange(len(metrics)))
    ax.set_xticklabels(metrics, rotation=30, ha='right')
    ax.set_ylabel('Season')
    if SHOW_TITLES:
        ax.set_title('Season-blocked Validation: RMSE and Elimination Consistency')
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('standardized metric (z)')
    return fig


def _heatmap(ax, data, title, cmap, vmin=None, vmax=None):
    im = ax.imshow(data.values, aspect='auto', origin='lower', cmap=cmap, vmin=vmin, vmax=vmax)
    if SHOW_TITLES:
        ax.set_title(title)
    ax.set_xlabel('Week')
    ax.set_ylabel('Season')
    ax.set_xticks(np.arange(len(data.columns)))
    ax.set_xticklabels(data.columns.astype(int), rotation=90)
    ax.set_yticks(np.arange(len(data.index)))
    ax.set_yticklabels(data.index.astype(int))
    ax.grid(False)
    return im


def fig_heatmap_consistency(version):
    cmap = HEATMAP_CMAPS[version]
    cons_pivot = consistency.pivot_table(
        index='season', columns='week', values='consistency_B', aggfunc='mean'
    ).astype(float).sort_index()
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    im = _heatmap(ax, cons_pivot, 'Consistency (Model B) by Season/Week', cmap, vmin=0, vmax=1)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    return fig


def fig_heatmap_entropy(version):
    cmap = HEATMAP_CMAPS[version]
    ent_pivot = entropy.pivot_table(index='season', columns='week', values='entropy_B', aggfunc='mean').sort_index()
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    im = _heatmap(ax, ent_pivot, 'Fan Share Entropy (Model B) by Season/Week', cmap)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    return fig


def fig_heatmap_awidth(version):
    if 'A_width' not in fan_vote.columns:
        return None
    cmap = HEATMAP_CMAPS[version]
    aw_pivot = fan_vote.pivot_table(index='season', columns='week', values='A_width', aggfunc='mean').sort_index()
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    im = _heatmap(ax, aw_pivot, 'A Interval Width by Season/Week', cmap)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    return fig


def fig_corr_heatmap(version):
    cmap = HEATMAP_CMAPS[version]
    cols = ['judge_signal', 'p_B_rel', 'combined_B', 'p_A_point', 'A_width', 'n_active']
    df = fan_vote[cols].copy()
    corr = df.corr()
    fig, ax = plt.subplots(figsize=(5.8, 4.6))
    im = ax.imshow(corr.values, vmin=-1, vmax=1, cmap=cmap)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=30, ha='right')
    ax.set_yticks(range(len(cols)))
    ax.set_yticklabels(cols)
    if SHOW_TITLES:
        ax.set_title('Correlation Heatmap (key fan-vote metrics)')
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('Pearson r')
    return fig


def fig_week_trends(version):
    colors = PALETTES[version]
    cons = consistency.copy()
    cons['consistency_B'] = cons['consistency_B'].astype(float)
    cons_g = cons.groupby('week')['consistency_B'].agg(['mean', 'std']).reset_index()
    ent_g = entropy.groupby('week')['entropy_B'].agg(['mean', 'std']).reset_index()

    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.4))

    ax = axes[0]
    ax.plot(ent_g['week'], ent_g['mean'], color=colors[0], lw=1.8)
    ax.fill_between(ent_g['week'],
                    ent_g['mean'] - ent_g['std'],
                    ent_g['mean'] + ent_g['std'],
                    color=colors[0], alpha=0.18)
    if SHOW_TITLES:
        ax.set_title('Entropy by Week (mean±sd)')
    ax.set_xlabel('Week')
    ax.set_ylabel('Entropy')
    ax.grid(True, alpha=0.2)

    ax = axes[1]
    ax.plot(cons_g['week'], cons_g['mean'], color=colors[1], lw=1.8)
    ax.fill_between(cons_g['week'],
                    cons_g['mean'] - cons_g['std'],
                    cons_g['mean'] + cons_g['std'],
                    color=colors[1], alpha=0.18)
    if SHOW_TITLES:
        ax.set_title('Consistency by Week (mean±sd)')
    ax.set_xlabel('Week')
    ax.set_ylabel('Consistency')
    ax.grid(True, alpha=0.2)
    return fig


def fig_hexbin_judge_fan(version):
    colors = PALETTES[version]
    fig, ax = plt.subplots(figsize=(5.8, 4.2))
    hb = ax.hexbin(
        fan_vote['judge_signal'],
        fan_vote['p_B_rel'],
        gridsize=30,
        cmap=HEATMAP_CMAPS[version],
        mincnt=1,
        alpha=0.95
    )
    ax.set_xlabel('Judge signal')
    ax.set_ylabel('Relative fan share (p_B_rel)')
    if SHOW_TITLES:
        ax.set_title('Judge Signal vs Fan Share')

    # Quantile trend lines (25/50/75%)
    df = fan_vote[['judge_signal', 'p_B_rel']].dropna().copy()
    df = df.sort_values('judge_signal')
    df['bin'] = pd.qcut(df['judge_signal'], q=12, duplicates='drop')
    q = df.groupby('bin')['p_B_rel'].quantile([0.25, 0.5, 0.75]).unstack()
    x = df.groupby('bin')['judge_signal'].mean()
    ax.plot(x, q[0.25], color=colors[2], lw=1.6, ls='--', label='25%')
    ax.plot(x, q[0.50], color='#F4A6B8', lw=2.0, alpha=0.8, label='Median')
    ax.plot(x, q[0.75], color=colors[2], lw=1.6, ls='--', label='75%')
    ax.legend(frameon=False, loc='upper right')

    fig.colorbar(hb, ax=ax, fraction=0.046, pad=0.04, label='count')
    return fig


def fig_violin_industry(version, sort_by='judges'):
    colors = PALETTES[version]
    # merge industry and judge_total onto fan_vote
    df = fan_vote.merge(
        clean_weekly[['season','week','celebrity_name','celebrity_industry','judge_total']],
        on=['season','week','celebrity_name'],
        how='left'
    )
    top = df['celebrity_industry'].value_counts().head(6).index
    df['industry_grp'] = df['celebrity_industry'].where(df['celebrity_industry'].isin(top), 'Other')

    # fixed order + short labels (as requested)
    order_labels = ['TV', 'Actor', 'Singer', 'Athlete', 'Social', 'Other']
    label_to_source = {
        'TV': 'TV Personality',
        'Actor': 'Actor/Actress',
        'Singer': 'Singer/Rapper',
        'Athlete': 'Athlete',
        'Social': 'Social Media Personality',
        'Other': 'Other'
    }
    order_sources = [label_to_source[l] for l in order_labels]

    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.8), sharey=False)

    def _draw_violin(ax, values_by_group, positions, color, ylabel, title, widths=0.6):
        parts = ax.violinplot(
            values_by_group,
            positions=positions,
            widths=widths,
            showmeans=False,
            showextrema=False
        )
        for pc in parts['bodies']:
            pc.set_facecolor(color)
            pc.set_alpha(0.4)
            pc.set_edgecolor('none')

        # median + IQR
        for i, vals in zip(positions, values_by_group):
            q1 = np.quantile(vals, 0.25)
            q2 = np.quantile(vals, 0.50)
            q3 = np.quantile(vals, 0.75)
            ax.vlines(i, q1, q3, color=color, lw=2.2)
            ax.scatter([i], [q2], color=color, s=20, zorder=3)

        ax.set_ylabel(ylabel)
        if SHOW_TITLES:
            ax.set_title(title)

    # judge_z: within (season, week) standardization to center at 0
    # handle judge_total naming after merge
    if 'judge_total' in df.columns:
        judge_col = 'judge_total'
    elif 'judge_total_x' in df.columns:
        judge_col = 'judge_total_x'
    elif 'judge_total_y' in df.columns:
        judge_col = 'judge_total_y'
    else:
        judge_col = None

    if judge_col is None:
        raise KeyError('judge_total not found after merge')

    df['judge_z'] = df.groupby(['season','week'])[judge_col].transform(
        lambda x: (x - x.mean()) / (x.std(ddof=0) if x.std(ddof=0) not in [0, np.nan] else 1)
    )

    data_j = []
    pos_j = []
    for idx, g in enumerate(order_sources, start=1):
        if g is None:
            continue
        vals = df.loc[df['industry_grp'] == g, 'judge_z'].dropna().values
        if len(vals) == 0:
            continue
        if len(vals) == 1:
            vals = np.repeat(vals, 2)
        data_j.append(vals)
        pos_j.append(idx)
    _draw_violin(axes[0], data_j, pos_j, colors[0], 'Judge z-score', 'Judge z-score by industry', widths=0.55)

    data_f = []
    pos_f = []
    for idx, g in enumerate(order_sources, start=1):
        if g is None:
            continue
        vals = df.loc[df['industry_grp'] == g, 'p_B_rel'].dropna().values
        if len(vals) == 0:
            continue
        if len(vals) == 1:
            vals = np.repeat(vals, 2)
        data_f.append(vals)
        pos_f.append(idx)
    _draw_violin(axes[1], data_f, pos_f, colors[1], 'p_B_rel', 'Fan relative share by industry', widths=0.55)
    # reference line at 1 for relative share
    axes[1].axhline(1.0, color='0.6', linestyle='--', linewidth=1.0)

    # labels only (no n)
    labels = order_labels
    for ax in axes:
        ax.set_xticks(range(1, len(order_labels) + 1))
        ax.set_xticklabels(labels, rotation=10, ha='right')
        ax.yaxis.grid(True, color='0.85', linestyle='-', linewidth=0.8)

    # center zero in judges panel for symmetric view
    if data_j:
        all_j = np.concatenate(data_j)
        max_abs = np.nanmax(np.abs(all_j))
        axes[0].set_ylim(-max_abs * 1.05, max_abs * 1.05)
        axes[0].axhline(0, color='0.6', linestyle='-', linewidth=1.0)

    return fig


def fig_season_tradeoff_bubble(version):
    # bubble scatter: rmse_judge vs rmse_fan, size=n_test, color=elim_consistency_fan
    colors = PALETTES[version]
    fig, ax = plt.subplots(figsize=(5.8, 4.6))
    size = 30 + 4.5 * np.sqrt(season_cv['n_test'].clip(lower=1))
    sc = ax.scatter(
        season_cv['rmse_judge'],
        season_cv['rmse_fan'],
        s=size,
        c=season_cv['elim_consistency_fan'],
        cmap=HEATMAP_CMAPS[version],
        alpha=0.85,
        edgecolor='white',
        linewidth=0.4
    )
    ax.set_xlabel('RMSE (Judges)')
    ax.set_ylabel('RMSE (Fans)')
    if SHOW_TITLES:
        ax.set_title('Season CV Tradeoff: RMSE (bubble size = n_test)')
    ax.grid(True, alpha=0.2)
    # annotate a few outliers for context
    idx = set(season_cv['rmse_judge'].nlargest(2).index)
    idx |= set(season_cv['rmse_fan'].nlargest(2).index)
    for i in idx:
        r = season_cv.loc[i]
        ax.text(r['rmse_judge'], r['rmse_fan'], f"s{int(r['season'])}", fontsize=8)
    fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.04, label='Elim consistency (Fans)')
    return fig


def fig_delta_grid_heatmap(version):
    # heatmap of standardized metrics across (delta_smooth, delta_start) settings
    df = pd.read_csv(RESULTS / 'delta_grid.csv').copy()
    metrics = ['avg_width', 'median_width', 'feasible_rate', 'constraint_satisfaction', 'smooth_conflict_rate']
    Z = df[metrics].apply(lambda c: (c - c.mean()) / (c.std(ddof=0) if c.std(ddof=0) != 0 else 1))
    labels = [f"ds={r['delta_smooth']:.3f}, d0={r['delta_start']:.3f}" for _, r in df.iterrows()]
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    im = ax.imshow(Z.values, aspect='auto', cmap=HEATMAP_CMAPS[version])
    ax.set_yticks(np.arange(len(labels)))
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xticks(np.arange(len(metrics)))
    ax.set_xticklabels(metrics, rotation=25, ha='right')
    if SHOW_TITLES:
        ax.set_title('Delta-grid tradeoffs (z-scored metrics)')
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label('z-score')
    return fig


def fig_loo_boxplots(version):
    # boxplots of LOO consistency across parameter values
    colors = PALETTES[version]
    loo_k = pd.read_csv(RESULTS / 'loo_TEMP_K.csv')
    loo_w = pd.read_csv(RESULTS / 'loo_W.csv')
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.8))

    ax = axes[0]
    groups = [loo_k.loc[loo_k['TEMP_K'] == k, 'loo_consistency_B'].values for k in sorted(loo_k['TEMP_K'].unique())]
    b = ax.boxplot(groups, patch_artist=True, widths=0.55)
    for patch in b['boxes']:
        patch.set_facecolor(colors[0])
        patch.set_alpha(0.5)
        patch.set_edgecolor(colors[0])
    ax.set_xticks(range(1, len(groups) + 1))
    ax.set_xticklabels(sorted(loo_k['TEMP_K'].unique()))
    ax.set_xlabel('TEMP_K')
    ax.set_ylabel('LOO consistency')
    if SHOW_TITLES:
        ax.set_title('LOO consistency by TEMP_K')
    ax.grid(True, axis='y', alpha=0.2)

    ax = axes[1]
    groups = [loo_w.loc[loo_w['W_JUDGE'] == w, 'loo_consistency_B'].values for w in sorted(loo_w['W_JUDGE'].unique())]
    b = ax.boxplot(groups, patch_artist=True, widths=0.55)
    for patch in b['boxes']:
        patch.set_facecolor(colors[1])
        patch.set_alpha(0.5)
        patch.set_edgecolor(colors[1])
    ax.set_xticks(range(1, len(groups) + 1))
    ax.set_xticklabels(sorted(loo_w['W_JUDGE'].unique()))
    ax.set_xlabel('W_JUDGE')
    ax.set_ylabel('LOO consistency')
    if SHOW_TITLES:
        ax.set_title('LOO consistency by W_JUDGE')
    ax.grid(True, axis='y', alpha=0.2)
    return fig


def fig_summary_metrics_bar(version):
    # grouped bar: rmse, r2_marginal, r2_conditional for judge vs fan
    colors = PALETTES[version]
    df = pd.read_csv(RESULTS / 'summary_tables.csv')
    df = df[(df['model'].isin(['judge', 'fan_rel'])) & (df['metric'].isin(['rmse', 'r2_marginal', 'r2_conditional']))]
    pivot = df.pivot(index='metric', columns='model', values='value')
    metrics = ['rmse', 'r2_marginal', 'r2_conditional']
    x = np.arange(len(metrics))
    width = 0.35
    fig, ax = plt.subplots(figsize=(5.8, 3.8))
    ax.bar(x - width/2, pivot.loc[metrics, 'judge'], width, color=colors[0], alpha=0.85, label='Judges')
    ax.bar(x + width/2, pivot.loc[metrics, 'fan_rel'], width, color=colors[1], alpha=0.85, label='Fans')
    ax.set_xticks(x)
    ax.set_xticklabels(['RMSE', 'R2_marginal', 'R2_conditional'])
    ax.set_ylabel('Metric value')
    if SHOW_TITLES:
        ax.set_title('Model summary metrics')
    ax.grid(True, axis='y', alpha=0.2)
    ax.legend(frameon=False, loc='upper right')
    return fig


def fig_pro_shrinkage(version):
    # scatter of n_pro vs random effects to show shrinkage
    colors = PALETTES[version]
    df = pro_eff.copy()
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.8), sharey=False)

    ax = axes[0]
    ax.scatter(df['n_pro'], df['re_J'], color=colors[0], alpha=0.65, s=25)
    ax.axhline(0, color='0.6', lw=0.8)
    ax.set_xlabel('n_pro')
    ax.set_ylabel('Pro effect (Judges)')
    if SHOW_TITLES:
        ax.set_title('Shrinkage vs sample size (Judges)')
    ax.grid(True, alpha=0.2)

    ax = axes[1]
    ax.scatter(df['n_pro'], df['re_F'], color=colors[1], alpha=0.65, s=25)
    ax.axhline(0, color='0.6', lw=0.8)
    ax.set_xlabel('n_pro')
    ax.set_ylabel('Pro effect (Fans)')
    if SHOW_TITLES:
        ax.set_title('Shrinkage vs sample size (Fans)')
    ax.grid(True, alpha=0.2)
    return fig

for v in ['v3']:
    fig = fig_rmse(v)
    save(fig, f'Fig1_season_cv_rmse_{v}')

    fig = fig_elim(v)
    save(fig, f'Fig2_season_cv_elim_{v}')

    save(fig_pro_scatter(v), f'Fig4A_pro_effects_scatter_{v}')
    save(fig_heatmap_consistency(v), f'Fig15_consistencyB_heatmap_{v}')
    save(fig_heatmap_entropy(v), f'Fig16_entropyB_heatmap_{v}')
    fig = fig_heatmap_awidth(v)
    if fig is not None:
        save(fig, f'Fig17_Awidth_heatmap_{v}')
    save(fig_corr_heatmap(v), f'Fig18_corr_heatmap_{v}')
    save(fig_week_trends(v), f'Fig19_week_trends_{v}')
    save(fig_hexbin_judge_fan(v), f'Fig20_hexbin_judge_fan_{v}')
    save(fig_violin_industry(v), f'Fig21_violin_industry_{v}')

# Additional high-density figures (new)
for v in ['v1', 'v2', 'v3']:
    save(fig_season_tradeoff_bubble(v), f'Fig22_season_tradeoff_bubble_{v}')
    save(fig_delta_grid_heatmap(v), f'Fig23_delta_grid_heatmap_{v}')
    save(fig_loo_boxplots(v), f'Fig24_loo_boxplots_{v}')
    save(fig_summary_metrics_bar(v), f'Fig25_summary_metrics_bar_{v}')
    save(fig_pro_shrinkage(v), f'Fig26_pro_shrinkage_{v}')

# TikZ export for Fig1/Fig2 v3 (manual PGFPlots)
seasons = season_cv['season'].tolist()
write_tikz_two_series(
    OUT / 'Fig1_season_cv_rmse_v3.tikz',
    'Season-blocked RMSE',
    'RMSE',
    seasons,
    season_cv['rmse_judge'].tolist(),
    season_cv['rmse_fan'].tolist()
)
write_tikz_two_series(
    OUT / 'Fig2_season_cv_elim_v3.tikz',
    'Elimination consistency by season',
    'Elimination consistency',
    seasons,
    season_cv['elim_consistency_judge'].tolist(),
    season_cv['elim_consistency_fan'].tolist(),
    legend_anchor="(0.02,1.12)"
)

# Alternative Fig3 types (v3 palette)
save(fig_fixed_effects_heatmap(), 'Fig3A_fixed_effects_heatmap_v3')
save(fig_fixed_effects_slope(), 'Fig3B_fixed_effects_slope_v3')
save(fig_fixed_effects_bar(), 'Fig3C_fixed_effects_bar_v3')

# Alternative Fig4 type (bars)
save(fig_pro_effects_bars(), 'Fig4B_pro_effects_bars_v3')

# New requested figures
save(fig_fixed_effects_dumbbell_std(), 'Fig5_fixed_effects_dumbbell_std')
save(fig_diff_forest(), 'Fig6_diff_forest')
save(fig_variance_components(), 'Fig7_variance_components')
save(fig_pro_random_effects_bars('v1', emphasize_threshold=True), 'Fig8_pro_random_effects_bars')
save(fig_pro_random_effects_bars('v2', emphasize_threshold=False), 'Fig9_pro_random_effects_bars_all')
save(fig_robustness_scatter(), 'Fig10_robustness_scatter')
save(fig_key_fixed_effects_dumbbell_std(), 'Fig11_key_fixed_effects_dumbbell_std')
save(fig_variance_components_grouped(), 'Fig12_variance_components_grouped')
save(fig_pro_effects_alignment(), 'Fig13_pro_effects_alignment')
save(fig_season_cv_heatmap(), 'Fig14_season_cv_heatmap')
save(fig_heatmap_consistency('v3'), 'Fig15_consistencyB_heatmap_v3')
save(fig_heatmap_entropy('v3'), 'Fig16_entropyB_heatmap_v3')
fig = fig_heatmap_awidth('v3')
if fig is not None:
    save(fig, 'Fig17_Awidth_heatmap_v3')
save(fig_corr_heatmap('v3'), 'Fig18_corr_heatmap_v3')
save(fig_week_trends('v3'), 'Fig19_week_trends_v3')
save(fig_hexbin_judge_fan('v3'), 'Fig20_hexbin_judge_fan_v3')
save(fig_violin_industry('v3'), 'Fig21_violin_industry_v3')

readme = OUT / 'README.md'
readme.write_text(
    "# Task 4 Figures\n\n"
    "Data sources (results/task4/):\n"
    "- season_cv.csv\n"
    "- season_cv_summary.csv\n"
    "- modelA_coefficients.csv\n"
    "- modelA_pro_effects.csv\n\n"
    "Generated by figures/task4/make_task4_figures.py.\n\n"
    "Figure list:\n"
    "- Fig1_season_cv_rmse_v3 (RMSE by season)\n"
    "- Fig2_season_cv_elim_v3 (elimination consistency by season)\n"
    "- Fig3A_fixed_effects_heatmap_v3 (effects heatmap)\n"
    "- Fig3B_fixed_effects_slope_v3 (slopegraph top effects)\n"
    "- Fig3C_fixed_effects_bar_v3 (grouped bars)\n"
    "- Fig4A_pro_effects_scatter_v3 (scatter with reduced labels)\n"
    "- Fig4B_pro_effects_bars_v3 (top/bottom pro effects)\n"
    "- Fig5_fixed_effects_dumbbell_std (dumbbell, standardized)\n"
    "- Fig6_diff_forest (diff forest plot)\n"
    "- Fig7_variance_components (random-effect variance)\n"
    "- Fig8_pro_random_effects_bars (re_J bars with re_F points, n_pro encoded)\n"
    "- Fig9_pro_random_effects_bars_all (same without threshold emphasis)\n"
    "- Fig10_robustness_scatter (main vs alternative)\n"
    "- Fig11_key_fixed_effects_dumbbell_std (key dumbbell, standardized)\n"
    "- Fig12_variance_components_grouped (variance components grouped)\n"
    "- Fig13_pro_effects_alignment (scatter, n_pro encoded, n_pro>=20)\n"
    "- Fig14_season_cv_heatmap (z-scored heatmap)\n"
    "- Fig15_consistencyB_heatmap_v3 (consistency by season/week)\n"
    "- Fig16_entropyB_heatmap_v3 (entropy by season/week)\n"
    "- Fig17_Awidth_heatmap_v3 (A interval width by season/week)\n"
    "- Fig18_corr_heatmap_v3 (correlation heatmap)\n"
    "- Fig19_week_trends_v3 (entropy/consistency by week)\n"
    "- Fig20_hexbin_judge_fan_v3 (judge vs fan share hexbin)\n"
    "- Fig21_violin_industry_v3 (violin by industry)\n",
    encoding='utf-8'
)

print('done')
