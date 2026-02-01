# results

本目录按任务整理主要输出（文件名以实际产出为准）。

## Task 1（`src/model_task1.py`）
- `fan_vote_estimates.csv`：周级粉丝票估计（Task2/Task4 输入）
- `summary_tables.csv`：核心指标汇总
- `consistency_by_week.csv`：一致性指标（周级）
- `entropy_by_week.csv`：B 模型熵指标
- `sensitivity_W.csv`、`sensitivity_TEMP_K.csv`：敏感性分析
- `loo_W.csv`、`loo_TEMP_K.csv`：LOO 周抽样结果
- `loo_W_stats.csv`、`loo_TEMP_K_stats.csv`：LOO 汇总
- `delta_grid.csv`：平滑权衡网格

## Task 2（`src/model_task2.py`）
- `task2_bias_analysis.csv`：周级对比与偏向分析
- `task2_season_summary.csv`：赛季汇总
- `task2_overall_summary.csv`：整体汇总
- `task2_counterfactual_results.csv`：逐周反事实淘汰
- `task2_controversial_summary.csv`：争议选手汇总

## Task 3（`src/model_task3.py`）
- `modelA_coefficients.csv`、`modelA_coefficients_std.csv`：主回归系数
- `modelA_pro_effects.csv`：职业舞伴随机效应
- `summary_tables_robust.csv`：稳健性汇总
- `robust_judge_seasonz_coeff.csv`、`robust_fanA_coeff.csv`：稳健性系数表
- `qa_checks.csv`：质量检查
- `season_cv.csv`、`season_cv_summary.csv`：季节层面交叉验证

## Task 4（`src/model_task4.py`）
- `task4_param_grid_train.csv`：训练集网格搜索
- `task4_best_params.json`：最优参数
- `task4_summary_train.csv`、`task4_summary_test.csv`：训练/测试汇总
- `task4_weekly_results.csv`：周级对比结果
- `task4_fii_by_week_test.csv`：测试集 FII 周级结果
