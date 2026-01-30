# Model Report (Plan A: Mixed Effects)

## Data
- cleaned_long_weekly.csv merged with fan_vote_estimates.csv on season-week-celebrity
- n_obs = 2249

## Model Formulas
- Judge model: judge_z ~ age_z + C(industry_grp) + week + C(season) + num_judges
- Fan model: fan_log ~ age_z + C(industry_grp) + week + C(season) + num_judges
- Robust Judge (season-z): judge_z_season ~ age_z + C(industry_grp) + week + C(season) + num_judges
- Robust Fan (p_A_point): fan_log_A ~ age_z + C(industry_grp) + week + C(season) + num_judges
- Random effects: pro (group) + celebrity (variance component)

## Key Metrics
- Judge RMSE: 0.6075; R2_marginal: 0.2376; R2_conditional: 0.6035
- Fan (log rel share) RMSE: 0.5740; R2_marginal: 0.1324; R2_conditional: 0.3202
- Elimination consistency (judge-based): 0.3636
- Elimination consistency (fan-based): 0.5795

## Outputs
- results/summary_tables.csv
- results/summary_tables_robust.csv
- results/modelA_coefficients.csv
- results/modelA_coefficients_std.csv
- results/modelA_pro_effects.csv
- results/robust_judge_seasonz_coeff.csv
- results/robust_fanA_coeff.csv
- results/qa_checks.csv
- results/season_cv.csv, results/season_cv_summary.csv
- figures/FigA_* (png+pdf)

## Notes
- Judge scores are z-scored within season-week on the final modeling sample (verified mean ~ 0 per season-week).
- Fan vote uses log(p_B * n_active) to remove mechanical week effects from shrinking field size.
- Robustness: judge z-score by season; fan uses p_A_point * n_active.
- Industry categories with <30 samples are grouped into Other.
- Pro names are cleaned by removing parenthetical notes and splitting on "/" (flagged with pro_switch_flag).
- Coefficient magnitude comparison uses standardized fan outcome (FigA_coeff_compare_std); FigA_coeff_compare is for direction/sign only.
- Pro effect plots show only pros with n_pro >= 30 to avoid small-sample rankings.
- If full model fails to converge, season fixed effects are dropped automatically.
- Season-blocked CV used (train on other seasons; test on held-out season).
- CV mean RMSE (judge) = 0.9226; RMSE (fan) = 0.7163
- CV mean elim consistency (judge) = 0.2274; (fan) = 0.2581
