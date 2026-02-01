# Task1 (Fan Vote Estimation)

This folder is an index. The actual files stay in their canonical locations to avoid breaking code paths.

## Code
- `src/model_task1.py` (main entry)
- `src/model_ab.py` (legacy/backup)
- `src/plot_figures_python.py`, `src/plot_figures_matlab.m`, `src/make_paper_figs.m` (plot helpers)

## Inputs
- `data/cleaned_long_weekly.csv`

## Outputs (results/)
- `results/fan_vote_estimates.csv`
- `results/summary_tables.csv`
- `results/consistency_by_week.csv`
- `results/entropy_by_week.csv`
- `results/sensitivity_W.csv`, `results/sensitivity_TEMP_K.csv`
- `results/loo_W.csv`, `results/loo_TEMP_K.csv`
- `results/loo_W_stats.csv`, `results/loo_TEMP_K_stats.csv`
- `results/delta_grid.csv`
- `model_report.md` (root)

## Figures (figures/)
- `Fig1_interval_width.*`
- `Fig2_consistency_by_season.*`
- `Fig3_fan_vs_judge.*`
- `Fig4_width_by_group.*`
- `Fig5_width_by_week.*`
- `Fig6_sensitivity_W.*`
- `Fig7_sensitivity_TEMP_K.*`
- `Fig8_loo_W.*`
- `Fig9_loo_TEMP_K.*`
- `Fig10_delta_tradeoff.*`
- `Fig_FanVsJudge.*`
- `Fig_DeltaTradeoff.*`
