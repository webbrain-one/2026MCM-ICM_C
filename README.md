# 2026 MCM/ICM C题 — DWTS Judges vs Fans

本仓库包含 2026 MCM/ICM C题的完整工作流：
- 数据清洗与审计
- 粉丝投票估计重构
- 混合效应建模（职业舞者 + 名人特征）
- 论文所需图表与表格

## 快速开始
1) 运行主流程（可复现产出）：

   python main.py

2) 输出位置：
- results/（结果表与评估指标）
- figures/（TikZ 图）
- model_report.md（方法与指标摘要）
- final_run/（一键运行版本）

## 目录结构
- paper/：论文与 LaTeX 章节
- data/：清洗后的数据与清洗日志
- results/：模型结果与汇总表
- figures/：TikZ 图（A1–A3 等）
- scripts/：辅助脚本
- src/：历史或实验代码
- final_run/：提交用的一键运行包

## 主要建模输出
- Judges/Fans 混合效应模型
- 固定效应表：results/modelA_coefficients_std.csv
- Pro 随机效应与样本量：results/modelA_pro_effects.csv
- 稳健性结果：results/summary_tables_robust.csv
- QA 检查：results/qa_checks.csv

## 论文对接
- Task 4 章节：paper/section_4_3_task4_impact.tex
- TikZ 图：figures/FigA1_coeff_compare_std.tikz, figures/FigA2_pro_effects_J.tikz, figures/FigA3_pro_effects_F.tikz

### Overleaf 使用提示
如果 Overleaf 中没有 figures/ 目录，可将 tikz 文件放在项目根目录，并用如下方式引用：

  \input{FigA1_coeff_compare_std.tikz}

（paper/section_4_3_task4_impact.tex 已兼容这种写法。）

## 可复现性说明
- 随机种子在 main.py 中固定
- 关键清洗规则记录在 data/cleaning_log.md
- 评估指标汇总在 results/summary_tables.csv


