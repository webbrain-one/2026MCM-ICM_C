# Model Report (A+B)

## Methods
- Model A: interval inference using linear constraints + temporal smoothing bounds based on previous-week B estimates.
- Model B: dynamic popularity z_{i,t} with smoothness penalty and per-week temperature tau_t (softmax).
- Rank seasons: [1, 2, 28, 29, 30, 31, 32, 33, 34]; percent seasons: others.
- Combined score uses equal weight W=0.30.

## Key Outputs
- results/fan_vote_estimates.csv
- results/summary_tables.csv
- results/consistency_by_week.csv
- results/sensitivity_W.csv, results/sensitivity_TEMP_K.csv
- results/loo_W.csv, results/loo_TEMP_K.csv
- results/loo_W_stats.csv, results/loo_TEMP_K_stats.csv
- results/delta_grid.csv
- figures/Fig1_interval_width.*, Fig2_consistency_by_season.*, Fig3_fan_vs_judge.*
- figures/Fig4_width_by_group.*, Fig5_width_by_week.*
- figures/Fig6_sensitivity_W.*, Fig7_sensitivity_TEMP_K.*
- figures/Fig8_loo_W.*, Fig9_loo_TEMP_K.*
- figures/Fig10_delta_tradeoff.*

## Notes & Assumptions
- For seasons 28+, elimination is modeled as being in the bottom two (judge-save).
- Judge signal is standardized within week and then softmaxed (temperature TEMP_JUDGE) for both rank and percent methods.
- Model A intervals handle multi-elimination by bottom-k constraints; season 28+ single-elim uses credible intervals (weighted samples).
- Model A adds cross-week smoothness bounds: |p_{i,t}-p_{i,t-1}^{(B)}| <= delta.
- Model B uses dynamic popularity z_{i,t} with smoothness penalty; judge signal only enters combined score.
- Week effect is modeled as temperature tau_t on the softmax (concentration), not additive shift.
- LOO-week uses a random subset of 15 weeks and 2 repeats for speed.
- If SciPy is unavailable, interval bounds are approximated via sampling.
- Rank-combination seasons use rank-based scores then softmax for judge signal.
- Multi-elimination weeks use Plackett-Luce (without replacement) likelihood.
- delta_smooth is set to the 90th percentile of |p_B(t)-p_B(t-1)| (data-driven).
- delta_start is set to the 95th percentile of |p_B(t)-p_B(t-1)| (data-driven).
- Current delta_smooth = 0.0619; delta_start = 0.0780.
- TEMP_JUDGE = 1.20.
- smooth_conflict_rate = 0.0005 (prev=0.0005, init=0.0000).
