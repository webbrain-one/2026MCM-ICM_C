from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / 'figures' / 'task4'
OUT.mkdir(parents=True, exist_ok=True)

fan = pd.read_csv(BASE / 'results' / 'task1' / 'fan_vote_estimates.csv')
clean = pd.read_csv(BASE / 'data' / 'cleaned' / 'cleaned_long_weekly.csv')

# Attach industry labels
industry = clean[['season', 'week', 'celebrity_name', 'celebrity_industry']].drop_duplicates()

df = fan.merge(industry, on=['season', 'week', 'celebrity_name'], how='left')

# Group rare industries into Other (same rule as main.py)
counts = df['celebrity_industry'].value_counts(dropna=False)
rare = counts[counts < 30].index

df['industry_grp'] = df['celebrity_industry'].where(~df['celebrity_industry'].isin(rare), 'Other')

# Outcomes
# Judges: within (season, week) z
judge_std = df.groupby(['season', 'week'])['judge_total'].transform(
    lambda x: (x - x.mean()) / (x.std(ddof=0) if x.std(ddof=0) not in [0, np.nan] else 1)
)
df['judge_z'] = judge_std

# Fans: log relative share (p_B_rel == p_B * n_active)
df['fan_log'] = np.log(df['p_B_rel'])

# Short labels for compact axes
label_map = {
    'Actor/Actress': 'Actor',
    'TV Personality': 'TV',
    'Singer/Rapper': 'Singer',
    'Social Media Personality': 'Social',
    'Comedian': 'Comedian',
    'Model': 'Model',
    'Athlete': 'Athlete',
    'Other': 'Other'
}


def short_label(x):
    return label_map.get(x, x)


# Common style
plt.rcParams.update({
    'figure.dpi': 150,
    'savefig.dpi': 300,
    'font.family': 'DejaVu Serif',
    'axes.titlesize': 11,
    'axes.labelsize': 10,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
})

J_COLOR = '#1F6F8B'  # deep teal
F_COLOR = '#E4572E'  # warm orange
GRID_COLOR = '#DDDDDD'


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", bbox_inches='tight')
    fig.savefig(OUT / f"{name}.pdf", bbox_inches='tight')
    plt.close(fig)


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
        pc.set_alpha(0.5)
        pc.set_edgecolor('none')

    # Median + IQR
    for i, vals in zip(positions, values_by_group):
        q1 = np.quantile(vals, 0.25)
        q2 = np.quantile(vals, 0.50)
        q3 = np.quantile(vals, 0.75)
        ax.vlines(i, q1, q3, color=color, lw=2.6)
        ax.scatter([i], [q2], color=color, s=20, zorder=3)

    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(True, axis='y', color=GRID_COLOR, linestyle='-', linewidth=0.8, alpha=0.6)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)


def make_order(default='count'):
    if default == 'count':
        order = df['industry_grp'].value_counts().index.tolist()
    elif default == 'judge_median':
        order = df.groupby('industry_grp')['judge_z'].median().sort_values(ascending=False).index.tolist()
    else:
        order = df['industry_grp'].value_counts().index.tolist()
    # keep only groups in label_map to avoid long tail
    order = [g for g in order if g in label_map]
    return order


def prep_groups(order, col):
    data = []
    positions = []
    for idx, g in enumerate(order, start=1):
        vals = df.loc[df['industry_grp'] == g, col].dropna().values
        if len(vals) == 0:
            continue
        if len(vals) == 1:
            vals = np.repeat(vals, 2)
        data.append(vals)
        positions.append(idx)
    return data, positions


# Option A: dual-panel, judge_z vs fan_log (model scale)
order_a = make_order('count')
labels_a = [short_label(g) for g in order_a]
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.8), sharey=False)

j_data, j_pos = prep_groups(order_a, 'judge_z')
_draw_violin(axes[0], j_data, j_pos, J_COLOR, 'Judge z-score', 'Judges by industry')
axes[0].axhline(0, color='#999999', lw=1.0)

f_data, f_pos = prep_groups(order_a, 'fan_log')
_draw_violin(axes[1], f_data, f_pos, F_COLOR, 'log fan share', 'Fans by industry')

for ax in axes:
    ax.set_xticks(range(1, len(labels_a) + 1))
    ax.set_xticklabels(labels_a, rotation=12, ha='right')

save(fig, 'Fig21_violin_industry_optA')


# Option B: dual-panel, judge_z vs p_B_rel (raw), ordered by judge median
order_b = make_order('judge_median')
labels_b = [short_label(g) for g in order_b]
fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.8), sharey=False)

j_data, j_pos = prep_groups(order_b, 'judge_z')
_draw_violin(axes[0], j_data, j_pos, J_COLOR, 'Judge z-score', 'Judges by industry (sorted)')
axes[0].axhline(0, color='#999999', lw=1.0)

f_data, f_pos = prep_groups(order_b, 'p_B_rel')
_draw_violin(axes[1], f_data, f_pos, F_COLOR, 'relative fan share', 'Fans by industry (raw)')
axes[1].axhline(1.0, color='#999999', lw=1.0, ls='--')

for ax in axes:
    ax.set_xticks(range(1, len(labels_b) + 1))
    ax.set_xticklabels(labels_b, rotation=12, ha='right')

save(fig, 'Fig21_violin_industry_optB')


# Option C: split-violin, standardized judge_z and fan_log in one panel
order_c = make_order('count')
labels_c = [short_label(g) for g in order_c]

# Standardize across the full sample for a common axis
fan_log_z = (df['fan_log'] - df['fan_log'].mean()) / df['fan_log'].std(ddof=0)
judge_z = df['judge_z']

fig, ax = plt.subplots(figsize=(6.6, 4.2))
positions = np.arange(1, len(order_c) + 1)


def half_violin(ax, vals, pos, side, color, width=0.8):
    parts = ax.violinplot([vals], positions=[pos], widths=width, showmeans=False, showextrema=False)
    body = parts['bodies'][0]
    verts = body.get_paths()[0].vertices
    if side == 'left':
        verts[:, 0] = np.minimum(verts[:, 0], pos)
    else:
        verts[:, 0] = np.maximum(verts[:, 0], pos)
    body.set_facecolor(color)
    body.set_alpha(0.55)
    body.set_edgecolor('none')


for i, g in enumerate(order_c, start=1):
    j_vals = judge_z[df['industry_grp'] == g].dropna().values
    f_vals = fan_log_z[df['industry_grp'] == g].dropna().values
    if len(j_vals) < 2 or len(f_vals) < 2:
        continue
    half_violin(ax, j_vals, i, 'left', J_COLOR)
    half_violin(ax, f_vals, i, 'right', F_COLOR)
    # Median markers
    ax.scatter(i - 0.08, np.median(j_vals), color=J_COLOR, s=18, zorder=3)
    ax.scatter(i + 0.08, np.median(f_vals), color=F_COLOR, s=18, zorder=3)

ax.set_yticks(positions)
ax.set_yticklabels(labels_c)
ax.set_xlabel('Standardized outcome (z)')
ax.set_title('Industry distributions: Judges (left) vs Fans (right)')
ax.axvline(0, color='#999999', lw=1.0, ls='--')
ax.grid(True, axis='x', color=GRID_COLOR, linestyle='-', linewidth=0.8, alpha=0.6)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

save(fig, 'Fig21_violin_industry_optC')

print('done')
