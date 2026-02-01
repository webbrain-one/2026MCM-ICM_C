from __future__ import annotations

from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
RESULTS_DIR.mkdir(exist_ok=True)
FIG_DIR = ROOT / "figures"
TASK4_FIG_DIR = FIG_DIR / "task4"
FIG_DIR.mkdir(exist_ok=True)
TASK4_FIG_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_SEASON_MAX = 27
TEST_SEASON_MIN = 28

DEFAULT_ALPHA = 0.25
DEFAULT_BETA = 0.33
DEFAULT_P = 1

BASELINE_METHOD = "percent"  # "percent" or "rank"

FII_SAMPLER = "dirichlet"  # "dirichlet" or "uniform_interval"
FII_B_TEST = 200
FII_B_TRAIN = 0  # set >0 if you want FII in grid search
FII_SAMPLE_WEEKS = 0  # sample weeks for train FII, 0 means skip
DIRICHLET_KAPPA = 200

RNG_SEED = 42


def style_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, axis="y", alpha=0.25, linewidth=0.6)


def save_figure(fig, name):
    fig.tight_layout()
    fig.savefig(TASK4_FIG_DIR / f"{name}.png", dpi=300)
    fig.savefig(TASK4_FIG_DIR / f"{name}.pdf")
    plt.close(fig)


def load_fan_vote_estimates() -> pd.DataFrame:
    candidates = [
        RESULTS_DIR / "fan_vote_estimates.csv",
        ROOT / "fan_vote_estimates.csv",
    ]
    for path in candidates:
        if path.exists():
            df = pd.read_csv(path)
            print(f"Loaded fan vote estimates from: {path}")
            return df
    raise FileNotFoundError(
        "fan_vote_estimates.csv not found. Expected it in results/ or project root."
    )


def safe_spearman(x, y):
    x = pd.Series(x)
    y = pd.Series(y)
    if len(x) < 2 or x.nunique() < 2 or y.nunique() < 2:
        return np.nan
    corr, _ = spearmanr(x, y)
    return corr


def compute_ranks(df_week, tie_method="average"):
    g = df_week.copy()
    g["R_J"] = g["judge_total"].rank(method=tie_method, ascending=False)
    g["R_F"] = g["p"].rank(method=tie_method, ascending=False)
    return g


def g_soft(q, alpha, p):
    q = np.asarray(q)
    out = np.zeros_like(q, dtype=float)
    mask = q <= alpha
    out[mask] = (1.0 - q[mask] / alpha) ** p
    return out


def compute_mars_scores(df_week, alpha, beta, p, tie_method="average"):
    g = compute_ranks(df_week, tie_method=tie_method)
    n = len(g)
    denom = max(n - 1, 1)
    qj = (g["R_J"] - 1.0) / denom
    g["qJ"] = qj
    g["g_soft"] = g_soft(qj, alpha, p)
    g["d_gate"] = np.maximum(0.0, g["R_F"] - g["R_J"]) / denom
    g["lambda_t"] = beta * n
    g["S"] = g["R_J"] + g["R_F"] - g["lambda_t"] * g["g_soft"] * g["d_gate"]
    return g


def compute_rank_sum_scores(df_week):
    g = df_week.copy()
    g["S_rank"] = g["R_J"] + g["R_F"]
    return g


def compute_percent_scores(df_week):
    g = df_week.copy()
    sum_j = g["judge_total"].sum()
    sum_f = g["p"].sum()
    pct_j = g["judge_total"] / sum_j * 100.0 if sum_j > 0 else 0.0
    pct_f = g["p"] / sum_f * 100.0 if sum_f > 0 else 0.0
    g["S_pct"] = pct_j + pct_f
    return g


def predict_elims(df_week, score_col, k=1, tiebreak_cols=("R_J", "R_F", "judge_total", "p"), largest=True):
    g = df_week.copy()
    k = min(int(k), len(g))
    sort_cols = [score_col] + list(tiebreak_cols)
    ascending_map = {
        score_col: not largest,
        "R_J": False,
        "R_F": False,
        "judge_total": True,
        "p": True,
    }
    ascending = [ascending_map.get(col, True) for col in sort_cols]
    ordered = g.sort_values(sort_cols, ascending=ascending)
    return ordered.head(k)["contestant_id"].tolist()


def prepare_data(df):
    g = df.copy()
    g = g[g["judge_total"].notna() & g["p_B"].notna()]
    g["season"] = g["season"].astype(int)
    g["week"] = g["week"].astype(int)
    return g


def run_weekly_counterfactual(df, params, baseline="percent", tie_method="average"):
    records = []
    grouped = df.groupby(["season", "week"], sort=True)
    for (season, week), group in grouped:
        g = group.copy()
        g = g[g["judge_total"].notna() & g["p_B"].notna()]
        if len(g) < 2:
            continue
        k = int(round(g["elim"].sum()))
        if k < 1:
            continue
        g["p"] = g["p_B"]

        g = compute_mars_scores(g, params["alpha"], params["beta"], params["p"], tie_method=tie_method)
        mars_elims = predict_elims(g, "S", k=k, largest=True)

        if baseline == "rank":
            g = compute_rank_sum_scores(g)
            base_elims = predict_elims(g, "S_rank", k=k, largest=True)
        elif baseline == "percent":
            g = compute_percent_scores(g)
            base_elims = predict_elims(g, "S_pct", k=k, largest=False)
        else:
            raise ValueError(f"Unknown baseline method: {baseline}")

        base_set = set(base_elims)
        mars_set = set(mars_elims)
        changed = base_set != mars_set

        injustice_mask = g["contestant_id"].isin(base_set) & (g["R_J"] <= 3)
        injustice_count = int(injustice_mask.sum())
        rescued_count = int((injustice_mask & ~g["contestant_id"].isin(mars_set)).sum())

        rho_j = safe_spearman(g["S"], g["R_J"])
        rho_f = safe_spearman(g["S"], g["R_F"])
        delta_rho = abs(rho_j - rho_f) if pd.notna(rho_j) and pd.notna(rho_f) else np.nan

        id_to_name = g.set_index("contestant_id")["celebrity_name"].to_dict()
        base_names = [id_to_name.get(cid, "") for cid in base_elims]
        mars_names = [id_to_name.get(cid, "") for cid in mars_elims]

        records.append({
            "season": season,
            "week": week,
            "n_active": len(g),
            "k_elim": k,
            "baseline": baseline,
            "mars_elim_ids": "|".join(map(str, mars_elims)),
            "mars_elim_names": "|".join(mars_names),
            "base_elim_ids": "|".join(map(str, base_elims)),
            "base_elim_names": "|".join(base_names),
            "changed": bool(changed),
            "injustice_count": injustice_count,
            "rescued_count": rescued_count,
            "delta_rho": delta_rho,
            "rho_j": rho_j,
            "rho_f": rho_f,
        })
    return pd.DataFrame(records)


def summarize_metrics(weekly_df):
    total_injustice = weekly_df["injustice_count"].sum()
    rescued = weekly_df["rescued_count"].sum()
    rescue_rate = rescued / total_injustice if total_injustice > 0 else np.nan
    delta_rho_mean = weekly_df["delta_rho"].mean()
    change_rate = weekly_df["changed"].mean()
    fii_mean = weekly_df["FII"].mean() if "FII" in weekly_df.columns else np.nan
    return {
        "weeks": len(weekly_df),
        "rescue_rate": rescue_rate,
        "delta_rho_mean": delta_rho_mean,
        "change_rate": change_rate,
        "fii_mean": fii_mean,
    }


def sample_dirichlet(p, kappa, rng):
    p = np.clip(np.asarray(p, dtype=float), 1e-12, None)
    alpha = p * kappa + 1e-6
    return rng.dirichlet(alpha)


def sample_uniform_interval(p_low, p_high, p_b, rng, eps=0.02):
    low = np.asarray(p_low, dtype=float)
    high = np.asarray(p_high, dtype=float)
    pb = np.asarray(p_b, dtype=float)
    low = np.where(np.isfinite(low), low, np.clip(pb - eps, 0.0, 1.0))
    high = np.where(np.isfinite(high), high, np.clip(pb + eps, 0.0, 1.0))
    swap = high < low
    if np.any(swap):
        low, high = np.where(swap, high, low), np.where(swap, low, high)
    u = rng.uniform(low, high)
    total = u.sum()
    if total <= 0:
        return np.full_like(u, 1.0 / len(u))
    return u / total


def compute_fii_by_week(df_week, params, B=200, sampler="dirichlet", rng=None):
    if rng is None:
        rng = np.random.default_rng(RNG_SEED)
    g0 = df_week.copy()
    g0["p"] = g0["p_B"]
    g0 = compute_mars_scores(g0, params["alpha"], params["beta"], params["p"])
    base_elims = predict_elims(g0, "S", k=int(round(g0["elim"].sum())), largest=True)
    base_set = set(base_elims)

    same = 0
    for _ in range(B):
        if sampler == "dirichlet":
            p_sample = sample_dirichlet(g0["p_B"].values, DIRICHLET_KAPPA, rng)
        elif sampler == "uniform_interval":
            p_sample = sample_uniform_interval(
                g0["p_A_low"].values,
                g0["p_A_high"].values,
                g0["p_B"].values,
                rng,
            )
        else:
            raise ValueError(f"Unknown sampler: {sampler}")

        gb = df_week.copy()
        gb["p"] = p_sample
        gb = compute_mars_scores(gb, params["alpha"], params["beta"], params["p"])
        elims = predict_elims(gb, "S", k=int(round(gb["elim"].sum())), largest=True)
        if set(elims) == base_set:
            same += 1
    return 1.0 - same / B


def compute_fii_for_weeks(df, params, B=200, sampler="dirichlet", rng=None):
    if rng is None:
        rng = np.random.default_rng(RNG_SEED)
    rows = []
    grouped = df.groupby(["season", "week"], sort=True)
    for (season, week), group in grouped:
        g = group.copy()
        g = g[g["judge_total"].notna() & g["p_B"].notna()]
        if len(g) < 2:
            continue
        k = int(round(g["elim"].sum()))
        if k < 1:
            continue
        fii = compute_fii_by_week(g, params, B=B, sampler=sampler, rng=rng)
        rows.append({"season": season, "week": week, "FII": fii})
    return pd.DataFrame(rows)


def compute_objective(metrics, fii_target=0.20):
    rescue = np.nan_to_num(metrics["rescue_rate"], nan=0.0)
    delta_rho = np.nan_to_num(metrics["delta_rho_mean"], nan=0.0)
    fii_mean = metrics.get("fii_mean", np.nan)
    if pd.isna(fii_mean):
        fii_penalty = 0.0
    else:
        fii_penalty = abs(fii_mean - fii_target)
    change_rate = np.nan_to_num(metrics["change_rate"], nan=0.0)
    score = 2.0 * rescue - 1.0 * delta_rho - 0.5 * fii_penalty - 0.2 * change_rate
    return score


def plot_param_tradeoff(grid_df, best_params):
    df = grid_df.copy()
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    sc = ax.scatter(
        df["delta_rho_mean"],
        df["rescue_rate"],
        c=df["change_rate"],
        cmap="viridis",
        s=60,
        edgecolors="k",
        linewidths=0.3,
    )
    best_mask = (
        (df["alpha"] == best_params["alpha"]) &
        (df["beta"] == best_params["beta"]) &
        (df["p"].astype(int) == int(best_params["p"]))
    )
    if best_mask.any():
        best = df[best_mask].iloc[0]
        ax.scatter(
            best["delta_rho_mean"],
            best["rescue_rate"],
            marker="*",
            s=200,
            color="#d62728",
            label="chosen params",
            zorder=5,
        )
    style_axes(ax)
    ax.set_xlabel("Balance Gap Δρ (lower is better)")
    ax.set_ylabel("Rescue Rate (higher is better)")
    ax.set_title("Task4 Parameter Trade-off (train)")
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("Change Rate")
    if best_mask.any():
        ax.legend(frameon=False, loc="lower right")
    save_figure(fig, "FigT4_tradeoff")


def plot_season_metrics(weekly_all):
    df = weekly_all.copy()
    season_stats = df.groupby(["split", "season"], sort=True).agg(
        change_rate=("changed", "mean"),
        injustice=("injustice_count", "sum"),
        rescued=("rescued_count", "sum"),
    ).reset_index()
    season_stats["rescue_rate"] = np.where(
        season_stats["injustice"] > 0,
        season_stats["rescued"] / season_stats["injustice"],
        np.nan,
    )

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0), sharex=False)
    colors = {"train": "#1f77b4", "test": "#ff7f0e"}

    ax = axes[0]
    for split in ["train", "test"]:
        sub = season_stats[season_stats["split"] == split]
        if sub.empty:
            continue
        ax.plot(
            sub["season"],
            sub["change_rate"],
            marker="o",
            linewidth=1.5,
            color=colors[split],
            label=split,
        )
    style_axes(ax)
    ax.set_title("Change Rate by Season")
    ax.set_xlabel("Season")
    ax.set_ylabel("Change Rate")
    ax.legend(frameon=False)

    ax = axes[1]
    for split in ["train", "test"]:
        sub = season_stats[season_stats["split"] == split]
        sub = sub[sub["rescue_rate"].notna()]
        if sub.empty:
            continue
        ax.plot(
            sub["season"],
            sub["rescue_rate"],
            marker="o",
            linewidth=1.5,
            color=colors[split],
            label=split,
        )
    style_axes(ax)
    ax.set_title("Rescue Rate by Season")
    ax.set_xlabel("Season")
    ax.set_ylabel("Rescue Rate")
    ax.legend(frameon=False)

    save_figure(fig, "FigT4_season_metrics")


def plot_balance_and_fii(weekly_all):
    df = weekly_all.copy()
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0))

    ax = axes[0]
    data = []
    labels = []
    for split in ["train", "test"]:
        sub = df[df["split"] == split]
        vals = sub["delta_rho"].dropna().values
        if len(vals) == 0:
            continue
        data.append(vals)
        labels.append(split)
    if data:
        ax.boxplot(data, labels=labels, showfliers=False)
    style_axes(ax)
    ax.set_title("Balance Gap Δρ (week-level)")
    ax.set_ylabel("Δρ")

    ax = axes[1]
    if "FII" in df.columns and df["FII"].notna().any():
        fii_week = (
            df[df["split"] == "test"]
            .groupby("week", sort=True)["FII"]
            .mean()
            .reset_index()
        )
        ax.plot(fii_week["week"], fii_week["FII"], marker="o", color="#2ca02c", linewidth=1.5)
        ax.set_xlabel("Week")
        ax.set_ylabel("Fan Impact Index")
        ax.set_title("Fan Impact by Week (test)")
        style_axes(ax)
    else:
        ax.text(0.5, 0.5, "FII not available", ha="center", va="center")
        ax.set_axis_off()

    save_figure(fig, "FigT4_balance_fii")


def grid_search(train_df, grid, baseline="percent", tie_method="average", rng=None):
    if rng is None:
        rng = np.random.default_rng(RNG_SEED)
    rows = []
    for params in grid:
        weekly = run_weekly_counterfactual(train_df, params, baseline=baseline, tie_method=tie_method)
        metrics = summarize_metrics(weekly)

        fii_mean = np.nan
        if FII_B_TRAIN > 0 and FII_SAMPLE_WEEKS > 0:
            week_keys = weekly[["season", "week"]].drop_duplicates()
            if len(week_keys) > FII_SAMPLE_WEEKS:
                sample_keys = week_keys.sample(FII_SAMPLE_WEEKS, random_state=RNG_SEED)
            else:
                sample_keys = week_keys
            sampled = train_df.merge(sample_keys, on=["season", "week"], how="inner")
            fii_df = compute_fii_for_weeks(sampled, params, B=FII_B_TRAIN, sampler=FII_SAMPLER, rng=rng)
            fii_mean = fii_df["FII"].mean() if not fii_df.empty else np.nan

        metrics["fii_mean"] = fii_mean
        score = compute_objective(metrics)

        rows.append({
            "alpha": params["alpha"],
            "beta": params["beta"],
            "p": params["p"],
            "rescue_rate": metrics["rescue_rate"],
            "delta_rho_mean": metrics["delta_rho_mean"],
            "change_rate": metrics["change_rate"],
            "fii_mean": metrics["fii_mean"],
            "score": score,
        })

    grid_df = pd.DataFrame(rows)
    best_row = grid_df.sort_values("score", ascending=False).iloc[0]
    best_params = {"alpha": best_row["alpha"], "beta": best_row["beta"], "p": int(best_row["p"])}
    return grid_df, best_params


def main():
    df = load_fan_vote_estimates()
    df = prepare_data(df)

    train_df = df[df["season"] <= TRAIN_SEASON_MAX]
    test_df = df[df["season"] >= TEST_SEASON_MIN]

    grid = [
        {"alpha": a, "beta": b, "p": p}
        for a in [0.20, 0.25, 0.30]
        for b in [0.20, 0.30, 0.40]
        for p in [1, 2]
    ]

    rng = np.random.default_rng(RNG_SEED)
    grid_df, best_params = grid_search(train_df, grid, baseline=BASELINE_METHOD, rng=rng)
    grid_df.to_csv(RESULTS_DIR / "task4_param_grid_train.csv", index=False)
    with open(RESULTS_DIR / "task4_best_params.json", "w", encoding="utf-8") as f:
        json.dump(best_params, f, ensure_ascii=False, indent=2)

    weekly_train = run_weekly_counterfactual(train_df, best_params, baseline=BASELINE_METHOD)
    summary_train = summarize_metrics(weekly_train)
    pd.DataFrame([summary_train]).to_csv(RESULTS_DIR / "task4_summary_train.csv", index=False)

    weekly_test = run_weekly_counterfactual(test_df, best_params, baseline=BASELINE_METHOD)
    fii_test = pd.DataFrame()
    if FII_B_TEST > 0:
        fii_test = compute_fii_for_weeks(test_df, best_params, B=FII_B_TEST, sampler=FII_SAMPLER, rng=rng)
        weekly_test = weekly_test.merge(fii_test, on=["season", "week"], how="left")
        fii_test.to_csv(RESULTS_DIR / "task4_fii_by_week_test.csv", index=False)

    summary_test = summarize_metrics(weekly_test)
    pd.DataFrame([summary_test]).to_csv(RESULTS_DIR / "task4_summary_test.csv", index=False)

    weekly_train = weekly_train.assign(split="train")
    weekly_test = weekly_test.assign(split="test")
    weekly_all = pd.concat([weekly_train, weekly_test], ignore_index=True)
    weekly_all.to_csv(RESULTS_DIR / "task4_weekly_results.csv", index=False)

    plot_param_tradeoff(grid_df, best_params)
    plot_season_metrics(weekly_all)
    plot_balance_and_fii(weekly_all)

    print("--- Task4 Params ---")
    print(best_params)
    print("--- Train Summary ---")
    print(pd.DataFrame([summary_train]).to_string(index=False))
    print("--- Test Summary ---")
    print(pd.DataFrame([summary_test]).to_string(index=False))


if __name__ == "__main__":
    main()
