# Task 1 Fan Vote Estimation (A+B+E)

- Generated: 2026-01-30 14:41:36
- Data: cleaned_data.csv
- Output: `results/final_fan_votes_task1.csv`

## Abstract
This report estimates weekly fan vote shares using constraint-consistent inference with a dynamic Bayesian prior. The prior predictive mean is 0.247 versus a uniform baseline of 0.217, yielding mean lift 1.13x. Uncertainty is not constant: median feasible width is 0.274 and median posterior interval width is 0.145.

## Model Summary (A+B+E)
We estimate weekly fan vote shares by combining three ideas:
- **A: Constraint Set / Interval Inference**: For each week, fan shares are constrained so the eliminated contestant is in the bottom set under the official combining rule (rank for seasons 1-2 and 28+, percent otherwise).
- **B: Latent Vote Share (Bayes)**: Fan shares are latent variables drawn from a Dirichlet prior; the prior is informed by judge scores and previous-week popularity.
- **E: Dynamic Popularity (State-Space)**: Popularity evolves smoothly week-to-week by reusing last week's posterior as the next week's prior (a random-walk style update).

Key equations (conceptual):
- Rank rule: `score_i = rank(judge_i) + rank(fan_i)`; eliminated in top-m worst scores.
- Percent rule: `score_i = judge_pct_i + fan_pct_i`; eliminated in bottom-m scores.
- Prior: `p_t ~ Dirichlet(alpha_t)`, with `alpha_t = 1 + PRIOR_STRENGTH * p_{t-1} + JUDGE_WEIGHT * judge_share_t`.
- Inference: sample `p_t`, keep samples satisfying elimination constraints -> feasible set; posterior mean is point estimate.

## Assumptions
- Seasons 1-2 and 28+ use the rank rule; seasons 3-27 use the percent rule.
- For season 28+, the eliminated contestant is assumed to be among the bottom-2 combined scores (judge save).
- Fan votes are modeled as weekly vote shares that sum to 1.
- For rank-rule ties, we break ties by lower fan share, then a tiny jitter, to keep exactly m in danger.
- Missing judge scores are ignored in the weekly average (available judges only).

## Coverage
- Rows in final output: 2777
- Seasons covered: 34
- Season-weeks covered: 335
- Distinct contestants: 421
- Weeks with at least one elimination: 264
- Weeks with multiple eliminations: 32

## Consistency With Eliminations
We evaluate whether the model's **prior fan votes** already align with the observed eliminations (no conditioning on the outcome).
- Prior predictive probability (mean / median): 0.247 / 0.203
- Prior predictive IQR (Q25-Q75): 0.120 - 0.346
- Uniform baseline probability (mean / median): 0.217 / 0.192
- Lift over uniform baseline (mean / median): 1.13x / 1.09x
- Lift IQR (Q25-Q75): 0.97x - 1.25x
- Share of eliminations with lift > 1: 67.68%
- Share of eliminations where prior > uniform baseline: 67.68%

## Tie Behavior (Rank-Rule Eras)
- Potential tie rate (before tie-break): 0.056
- Resolved tie rate (after tie-break): 0.000
- Potential tie rate by era (Percent): 0.000
- Potential tie rate by era (Rank): 0.214

## Uncertainty of Fan Vote Estimates
We report two uncertainty layers:
- **Feasible interval width** (A): Q5-Q95 of the constraint-consistent range (uniform sampling).
- **Posterior interval width** (B/E): 95% interval from constraint-filtered samples (time-smoothed for presentation).

- Feasible width (mean / median): 0.2965 / 0.2739
- Feasible width Q05 / Q95: 0.0568 / 0.5865
- Feasible width (eliminated / safe mean): 0.0771 / 0.3228
- Feasible width week-level min / max: 0.1650 / 0.8986
- Feasible width week-level CV: 0.422

- CI width (mean / median): 0.1562 / 0.1454
- CI width P10 / P90: 0.1111 / 0.2103
- CI width (eliminated / safe mean): 0.1162 / 0.1610
- CI width week-level min / max: 0.1006 / 0.4936
- CI width week-level CV: 0.364

- Feasible samples per elimination (median, P10-P90): 3842 (1134-7821)

**Conclusion:** Uncertainty is **not** constant across contestants/weeks; both feasible widths and CI widths vary substantially by week.

## Feasibility
- Weeks where posterior sampling was infeasible (fallback used): 0
- Weeks where uniform constraint sampling was infeasible: 0

## Figures
- Lift distribution (log scale): `figures/eval_log_lift_task1.png`
- Tie rate by week (potential vs resolved): `figures/eval_tie_rate_task1.png`
- Prior vs uniform baseline: `figures/eval_prior_vs_uniform_task1.png`
- Prior vs uniform distribution: `figures/eval_prior_distribution_task1.png`
- Uncertainty by week: `figures/eval_uncertainty_by_week_task1.png`
- Uncertainty by era: `figures/eval_uncertainty_by_era_task1.png`
- Feasible vs posterior width: `figures/eval_feasible_vs_ci_task1.png`

## Limitations
- Constraint-only feasible intervals can be wide; elimination data alone is weakly informative.
- Non-standard episodes (double eliminations, withdrawals) are simplified to a bottom-m constraint.
- Sampling introduces Monte Carlo error; larger N_SIMULATIONS reduces variance.

## Notes
- Uniform baseline is computed by replacing fan shares with Dirichlet(1) samples under the same judge scores and rule.
- Feasible intervals are approximated via uniform Monte Carlo sampling on the simplex; more simulations narrow Monte Carlo error.
- If out-of-sample accuracy is needed, add leave-one-week/season validation with Brier/log-loss and top-k hit rates.