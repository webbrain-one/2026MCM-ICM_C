# 2026 MCM/ICM C题 — DWTS Judges vs Fans（Team 2627351）

本仓库复现 2026 MCM/ICM C题论文《Behind the Ballroom Scores: Reconstructing Fan Voting and Designing Fairer Rules for DWTS》的完整流程，包含数据清洗、粉丝投票（fan vote）推断、官方规则对比、混合效应（mixed-effects）分析，以及新规则设计与评估。

## 问题与任务概览
基于 DWTS（Dancing with the Stars）逐周比赛数据，核心目标是：
- 估计每周的隐含 fan vote share（相对粉丝支持）
- 比较两种官方 aggregation 规则（Rank vs Percentage）
- 分离职业舞者与名人特征对结果的影响（mixed-effects）
- 设计更公平的周淘汰机制并量化其影响

## 方法框架（与论文一致）
- **Model A（Feasible-Set）**：基于淘汰约束构建可行解集，输出 fan share 的区间估计（interval）与可行性诊断。
- **Model B（Plackett–Luce Likelihood）**：以似然模型推断稳定的 fan share 点估计，用于模拟与对比。
- **Counterfactual Simulator**：在同一信息集下对 Rank 与 Percentage 规则逐周重放淘汰结果。
- **Mixed-Effects Model**：将 judge score 与 fan share 分别建模，分离固定效应与随机效应（pro 与参赛者差异）。
- **MARS-Soft+Disagreement**：提出的新规则，用轻度保护机制缓解“judge 高支持但 fan 低支持”的极端冲突。

## 关键结果（摘要）
- **推断一致性**：Model A 可行率 96.6%，可行周的代表解与实际淘汰一致率 98.8%；Model B 与实际淘汰一致率 97.7%。
- **一周前瞻检验（213 周）**：Percentage 命中率 98.59%，Rank 命中率 78.87%。
- **不确定性量化**：平均 interval width 0.1267，normalized entropy 均值 0.9344。
- **规则对比**：Percentage 的 fan alignment（ρ_fan）约 0.78，Rank 约 0.70；两规则在 18.94% 的分析周出现不同淘汰结果，且冲突周中 Percentage 更倾向保留高 fan share 选手。
- **Mixed-Effects 拟合**：RMSE（judges）0.6075，RMSE（fans）0.5740；conditional R² 明显高于 marginal R²。
- **新规则效果**（MARS-Soft+Disagreement）：参数 α=0.20、γ=0.20、τ=2；在留出季节上 RescueRate 0.789，ChangeRate 0.385，平衡差距 Δρ=0.210，FII 0.161。

## 复现方式
1) 运行主流程（可复现实验与图表）：

```bash
python main.py
```

2) 主要输出：
- `results/task1`、`results/task4`：估计结果、验证指标、汇总表
- `figures/task1`、`figures/task4`：论文与分析图表
- `model_report.md`：关键方法与指标摘要
- `final_run/`：一键运行版本

## 目录结构
- `paper/`：论文与 LaTeX 章节
- `data/`：raw/、cleaned/、derived/ 与清洗日志
- `results/`：任务结果与评估表
- `figures/`：任务图表与论文图
- `scripts/`：辅助脚本
- `src/`：历史或实验代码
- `final_run/`：提交用的一键运行包

## 论文与图表对接
- 任务 4 章节：`paper/section_4_3_task4_impact.tex`
- TikZ 图：`figures/task4/` 下相关文件（例如 `FigA1_coeff_compare_std.tikz`）

## 可复现性说明
- 随机种子在 `main.py` 中固定
- 清洗与异常处理记录在 `data/cleaning_log.md`
- 指标汇总见 `results/task4/summary_tables.csv`
