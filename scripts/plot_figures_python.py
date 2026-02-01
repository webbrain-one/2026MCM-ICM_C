import os
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


DATA_PATH = Path("data/cleaned/cleaned_long_weekly.csv")
OUT_DIR = Path("figures")


def kde_1d(x, gridsize=200):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size < 2:
        return None, None
    std = np.std(x, ddof=1)
    n = x.size
    bw = 1.06 * std * n ** (-1 / 5)
    if not np.isfinite(bw) or bw <= 0:
        span = np.ptp(x)
        bw = max(span / 20.0, 1e-3)
    grid = np.linspace(x.min(), x.max(), gridsize)
    diff = grid[:, None] - x[None, :]
    kernel = np.exp(-0.5 * (diff / bw) ** 2) / (bw * np.sqrt(2 * np.pi))
    density = kernel.mean(axis=1)
    return grid, density


def apply_style(version):
    if version == "paper":
        plt.rcParams.update(
            {
                "font.family": "DejaVu Serif",
                "font.size": 9,
                "axes.titlesize": 10,
                "axes.labelsize": 9,
                "xtick.labelsize": 8,
                "ytick.labelsize": 8,
                "legend.fontsize": 8,
                "axes.linewidth": 0.8,
                "grid.alpha": 0.35,
            }
        )
    else:
        plt.rcParams.update(
            {
                "font.family": "DejaVu Sans",
                "font.size": 12,
                "axes.titlesize": 14,
                "axes.labelsize": 12,
                "xtick.labelsize": 11,
                "ytick.labelsize": 11,
                "legend.fontsize": 11,
                "axes.linewidth": 1.0,
                "grid.alpha": 0.45,
            }
        )


def save_figure(fig, out_dir, name, dpi):
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / f"{name}.png"
    pdf_path = out_dir / f"{name}.pdf"
    fig.savefig(png_path, dpi=dpi, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)


def build_datasets(df):
    base = df.drop_duplicates(subset=["season", "celebrity_name"]).copy()
    df_sorted = df.sort_values(["season", "celebrity_name", "week"])
    last_idx = (
        df_sorted.groupby(["season", "celebrity_name"])["week"].idxmax().values
    )
    last = df_sorted.loc[last_idx].copy()
    return base, last


def build_aggregate(df, base):
    mean_judge = (
        df.groupby(["season", "celebrity_name"])["judge_total"]
        .mean()
        .reset_index()
        .rename(columns={"judge_total": "judge_total_mean"})
    )
    agg = base.merge(mean_judge, on=["season", "celebrity_name"], how="left")
    return agg


def fig1_age_distribution(base, version, out_dir):
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    ages = base["celebrity_age_during_season"].astype(float).values
    ax.hist(
        ages,
        bins=15,
        density=True,
        color="#6C8EBF",
        alpha=0.6,
        edgecolor="white",
        linewidth=0.5,
    )
    grid, density = kde_1d(ages)
    if grid is not None:
        ax.plot(grid, density, color="#1F4E79", linewidth=1.8, label="KDE")
    ax.set_title("Age Distribution of Celebrities")
    ax.set_xlabel("Age during season")
    ax.set_ylabel("Density")
    ax.grid(True, linestyle="--", linewidth=0.4)
    ax.legend(frameon=False, loc="upper right")
    save_figure(fig, out_dir, "Fig1_age_distribution", dpi=300 if version == "paper" else 220)


def fig2_judge_total_by_week(df, version, out_dir):
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    season_week = (
        df.groupby(["season", "week"])["judge_total"].mean().reset_index()
    )
    seasons = sorted(season_week["season"].unique())
    cmap = plt.get_cmap("tab20")
    for i, season in enumerate(seasons):
        sub = season_week[season_week["season"] == season]
        ax.plot(
            sub["week"],
            sub["judge_total"],
            color=cmap(i % 20),
            alpha=0.45 if version == "paper" else 0.6,
            linewidth=1.0 if version == "paper" else 1.4,
        )
    overall = df.groupby("week")["judge_total"].mean().reset_index()
    ax.plot(
        overall["week"],
        overall["judge_total"],
        color="black",
        linewidth=2.0,
        label="Overall mean",
    )
    ax.set_title("Judge Total by Week (Season Lines)")
    ax.set_xlabel("Week")
    ax.set_ylabel("Average judge total")
    ax.set_xticks(sorted(df["week"].unique()))
    ax.grid(True, linestyle="--", linewidth=0.4)
    ax.legend(frameon=False, loc="upper left")
    save_figure(fig, out_dir, "Fig2_judge_total_by_week", dpi=300 if version == "paper" else 220)


def fig3_judge_total_vs_exit_week(last, version, out_dir):
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    x = last["exit_week_inferred"].astype(float).values
    y = last["judge_total"].astype(float).values
    ax.scatter(x, y, s=22 if version == "paper" else 40, color="#4C78A8", alpha=0.7)
    if len(x) >= 2:
        coeff = np.polyfit(x, y, deg=1)
        x_line = np.linspace(x.min(), x.max(), 100)
        y_line = coeff[0] * x_line + coeff[1]
        ax.plot(x_line, y_line, color="#E45756", linewidth=2.0, label="Linear fit")
    ax.set_title("Judge Total vs Exit Week")
    ax.set_xlabel("Exit week (inferred)")
    ax.set_ylabel("Judge total (last week)")
    ax.grid(True, linestyle="--", linewidth=0.4)
    ax.legend(frameon=False, loc="upper left")
    save_figure(fig, out_dir, "Fig3_judge_total_vs_exit_week", dpi=300 if version == "paper" else 220)


def fig4_industry_vs_placement(base, version, out_dir, top_n=8):
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    counts = base["celebrity_industry"].value_counts()
    top_industries = counts.index[:top_n].tolist()
    data = base.copy()
    data["industry_group"] = data["celebrity_industry"].where(
        data["celebrity_industry"].isin(top_industries), "Other"
    )
    order = (
        data.groupby("industry_group")["placement"]
        .median()
        .sort_values()
        .index.tolist()
    )
    groups = [data.loc[data["industry_group"] == g, "placement"].values for g in order]
    ax.boxplot(
        groups,
        tick_labels=order,
        patch_artist=True,
        boxprops=dict(facecolor="#A0CBE8", color="#4C78A8"),
        medianprops=dict(color="#E45756", linewidth=1.5),
        whiskerprops=dict(color="#4C78A8"),
        capprops=dict(color="#4C78A8"),
    )
    ax.set_title("Placement by Celebrity Industry")
    ax.set_xlabel("Industry (top groups)")
    ax.set_ylabel("Placement (lower is better)")
    ax.tick_params(axis="x", rotation=25)
    ax.grid(True, axis="y", linestyle="--", linewidth=0.4)
    save_figure(fig, out_dir, "Fig4_industry_vs_placement", dpi=300 if version == "paper" else 220)


def fig5_status_share(base, version, out_dir):
    fig, ax = plt.subplots(figsize=(5.8, 3.6))
    counts = base["status"].value_counts()
    total = counts.sum()
    labels = counts.index.tolist()
    values = (counts / total * 100).values
    bars = ax.bar(labels, values, color="#72B7B2")
    ax.set_title("Status Share of Celebrities")
    ax.set_xlabel("Status")
    ax.set_ylabel("Share (%)")
    ax.grid(True, axis="y", linestyle="--", linewidth=0.4)
    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 0.8,
            f"{val:.1f}%",
            ha="center",
            va="bottom",
            fontsize=8 if version == "paper" else 10,
        )
    save_figure(fig, out_dir, "Fig5_status_share", dpi=300 if version == "paper" else 220)


def fig6_exit_week_by_season(base, version, out_dir):
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    data = base.copy()
    data = data.sort_values("season")
    seasons = data["season"].unique().tolist()
    groups = [data.loc[data["season"] == s, "exit_week_inferred"].values for s in seasons]
    ax.boxplot(
        groups,
        tick_labels=[str(s) for s in seasons],
        showfliers=False,
        patch_artist=True,
        boxprops=dict(facecolor="#F3C1A1", color="#E45756"),
        medianprops=dict(color="#6F4E37", linewidth=1.2),
        whiskerprops=dict(color="#E45756"),
        capprops=dict(color="#E45756"),
    )
    ax.set_title("Exit Week Distribution by Season")
    ax.set_xlabel("Season")
    ax.set_ylabel("Exit week (inferred)")
    ax.tick_params(axis="x", rotation=90)
    ax.grid(True, axis="y", linestyle="--", linewidth=0.4)
    save_figure(fig, out_dir, "Fig6_exit_week_by_season", dpi=300 if version == "paper" else 220)


def fig7_correlation_heatmap(agg, version, out_dir):
    cols = [
        "celebrity_age_during_season",
        "judge_total_mean",
        "placement",
        "exit_week_inferred",
        "num_judges",
    ]
    data = agg[cols].dropna().astype(float)
    corr = data.corr()
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    im = ax.imshow(corr.values, vmin=-1, vmax=1, cmap="coolwarm")
    ax.set_xticks(range(len(cols)))
    ax.set_yticks(range(len(cols)))
    ax.set_xticklabels(
        ["Age", "Judge total", "Placement", "Exit week", "Judges"],
        rotation=35,
        ha="right",
    )
    ax.set_yticklabels(["Age", "Judge total", "Placement", "Exit week", "Judges"])
    ax.set_title("Correlation Heatmap (Per Celebrity-Season)")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    for i in range(corr.shape[0]):
        for j in range(corr.shape[1]):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=7)
    save_figure(fig, out_dir, "Fig7_correlation_heatmap", dpi=300 if version == "paper" else 220)


def fig8_scatter_matrix(agg, version, out_dir):
    cols = [
        "celebrity_age_during_season",
        "judge_total_mean",
        "placement",
        "exit_week_inferred",
    ]
    data = agg[cols].dropna().astype(float)
    labels = ["Age", "Judge total", "Placement", "Exit week"]
    axes = pd.plotting.scatter_matrix(
        data,
        figsize=(6.8, 6.8),
        diagonal="hist",
        alpha=0.6,
        color="#4C78A8",
        hist_kwds={"bins": 12, "color": "#9ECAE9"},
        range_padding=0.1,
    )
    for i, ax_row in enumerate(axes):
        for j, ax in enumerate(ax_row):
            if i == len(labels) - 1:
                ax.set_xlabel(labels[j], fontsize=8)
            if j == 0:
                ax.set_ylabel(labels[i], fontsize=8)
            ax.grid(True, linestyle="--", linewidth=0.3, alpha=0.4)
    fig = plt.gcf()
    fig.suptitle("Pairwise Relationships (Per Celebrity-Season)", y=0.92)
    save_figure(fig, out_dir, "Fig8_scatter_matrix", dpi=300 if version == "paper" else 220)


def fig9_season_correlation_bar(agg, version, out_dir):
    grouped = agg.dropna(subset=["judge_total_mean", "exit_week_inferred"]).groupby("season")
    seasons = []
    corrs = []
    for season, sub in grouped:
        if sub.shape[0] >= 3:
            x = sub["exit_week_inferred"].astype(float)
            y = sub["judge_total_mean"].astype(float)
            corr = np.corrcoef(x, y)[0, 1]
            if np.isfinite(corr):
                seasons.append(season)
                corrs.append(corr)
    if not seasons:
        return
    order = np.argsort(seasons)
    seasons = np.array(seasons)[order]
    corrs = np.array(corrs)[order]
    fig, ax = plt.subplots(figsize=(7.0, 3.8))
    ax.bar([str(s) for s in seasons], corrs, color="#59A14F")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Season-level Correlation: Mean Judge Total vs Exit Week")
    ax.set_xlabel("Season")
    ax.set_ylabel("Pearson correlation")
    ax.tick_params(axis="x", rotation=90)
    ax.set_ylim(-1, 1)
    ax.grid(True, axis="y", linestyle="--", linewidth=0.4)
    save_figure(fig, out_dir, "Fig9_season_correlation_bar", dpi=300 if version == "paper" else 220)


def run(version):
    apply_style(version)
    df = pd.read_csv(DATA_PATH)
    base, last = build_datasets(df)
    agg = build_aggregate(df, base)
    out_dir = OUT_DIR / version
    fig1_age_distribution(base, version, out_dir)
    fig2_judge_total_by_week(df, version, out_dir)
    fig3_judge_total_vs_exit_week(last, version, out_dir)
    fig4_industry_vs_placement(base, version, out_dir)
    fig5_status_share(base, version, out_dir)
    fig6_exit_week_by_season(base, version, out_dir)
    fig7_correlation_heatmap(agg, version, out_dir)
    fig8_scatter_matrix(agg, version, out_dir)
    fig9_season_correlation_bar(agg, version, out_dir)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    run("paper")
    run("presentation")
