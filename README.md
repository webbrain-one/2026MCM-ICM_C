# 2026 MCM/ICM Problem C - DWTS Judges vs Fans

<p align="center">
  <img src="F_Award_2627351.png" width="680" alt="2026 MCM Finalist Certificate"/>
</p>

> **Finalist (F) Award** | Team 2627351 | Hunan University
>
> 论文全文: [`2627351_submitted_paper.pdf`](2627351_submitted_paper.pdf)

---

## 四个 Task 概览

| Task | 论文章节 | 核心问题 | 代码 |
|------|---------|----------|------|
| **Task 1** | Section 4 (Model I) | 估计每周隐含 fan vote share，量化不确定性 | `src/model_task1.py` |
| **Task 2** | Section 5 (Counterfactual) | 反事实模拟 Rank vs Percentage 规则，比较淘汰差异 | `src/model_task2.py` |
| **Task 3** | Section 6 (Mixed-Effects) | 分离职业舞者与名人特征对评分/投票的影响 | `src/model_task3.py` |
| **Task 4** | Section 7 (MARS Rule) | 设计 MARS-Soft+Disagreement 新规则 | `src/model_task4.py` |

## 方法框架

- **Model A (Feasible-Set)** + **Model B (Plackett-Luce)**: Task 1 的 fan vote 推断
- **Counterfactual Simulator**: Task 2 的 Rank/Percentage/Bottom2 逐周重放
- **Mixed-Effects Model**: Task 3 的 judge/fan 双结局建模
- **MARS-Soft+Disagreement**: Task 4 提出的新淘汰规则

## 关键结果

- **Task 1**: Model A 可行率 96.6%，可行周代表解与实际淘汰一致率 98.8%
- **Task 2**: Percentage vs Rank 在 18.94% 的周产生不同淘汰；Percentage 的 fan alignment (rho=0.778) 高于 Rank (0.699)
- **Task 3**: Mixed-Effects RMSE(judges) 0.6075, RMSE(fans) 0.5740; conditional R^2 >> marginal R^2
- **Task 4**: MARS 最佳参数 alpha=0.20, beta=0.20, p=2; 测试集 RescueRate 1.000, ChangeRate 0.304

## 复现方式

```bash
# Task 1: Fan vote 推断 (Model A + B)
python src/model_task1.py

# Task 2: 反事实规则比较 (依赖 Task 1 输出的 fan_vote_estimates.csv)
python src/model_task2.py

# Task 3: 混合效应分析
python src/model_task3.py

# Task 4: MARS 新规则设计 (依赖 Task 1 输出)
python src/model_task4.py
```

## 目录结构

```
.
├── F_Award_2627351.pdf/png             # F 奖证书
├── 2627351_submitted_paper.pdf         # 提交的完整论文 (34 页)
│
├── paper/                              # 论文 LaTeX 源码
│   ├── mcmthesis.tex                   #   主文件 (含所有 section include)
│   ├── mcmthesis.cls                   #   模板类
│   ├── section5_all.tex                #   Section 5: Task 2 反事实分析
│   ├── section7_all.tex                #   Section 7: Task 4 MARS 规则
│   ├── section_4_3_task4_impact_violin_v4_1.tex  # Section 6: Task 3 混合效应
│   ├── AI_report.tex                   #   AI 使用报告
│   ├── figs_sec5_candidates/           #   Task 2 候选 TikZ 图
│   ├── figs_sec7_candidates/           #   Task 4 候选 PDF 图
│   ├── model_flowchart.pdf             #   模型流程图
│   └── ...                             #   其他章节 tex、tikz、图
│
├── problems/                           # 赛题文件
│   ├── 2026_MCM_Problem_C.pdf          #   C 题题目
│   ├── 2026_MCM_Problem_C_Data.csv     #   C 题原始数据
│   └── ...                             #   其他题目与提交指南
│
├── data/                               # 数据
│   ├── raw/                            #   原始数据
│   │   └── 2026_MCM_Problem_C_Data.csv
│   ├── cleaned/                        #   清洗后数据
│   │   ├── cleaned_data.csv
│   │   └── cleaned_long_weekly.csv
│   ├── figures/                        #   数据探索图 (EDA)
│   ├── clean_data.py                   #   数据清洗脚本
│   ├── audit_cleaned_data.py           #   数据审计脚本
│   ├── cleaning_log.md                 #   清洗过程日志
│   └── data_audit_report.md            #   数据审计报告
│
├── src/                                # 全部代码
│   ├── model_task1.py                  #   Task 1: Fan vote 推断 (Model A + B)
│   ├── model_task2.py                  #   Task 2: 反事实规则比较
│   ├── model_task3.py                  #   Task 3: 混合效应分析
│   ├── model_task4.py                  #   Task 4: MARS 新规则设计
│   ├── make_task2_figs.m               #   Task 2 MATLAB 绘图
│   ├── make_task4_figs.m               #   Task 4 MATLAB 绘图
│   ├── make_paper_figs.m               #   论文图生成
│   └── ...                             #   其他辅助脚本
│
├── results/                            # 运行结果 (CSV/JSON)
│   ├── task1/                          #   Task 1: fan vote 估计、敏感性分析
│   ├── task2/                          #   Task 2: 反事实结果、bias 分析
│   ├── task3/                          #   Task 3: 混合效应系数、交叉验证
│   └── task4/                          #   Task 4: MARS 参数搜索、周级结果
│
└── figures/                            # 图表
    ├── task1/                          #   Task 1 图表
    ├── task2/                          #   Task 2 图表 (PDF + PNG + TikZ)
    ├── task3/                          #   Task 3 图表
    ├── task4/                          #   Task 4 图表
    ├── paper/                          #   论文版数据探索图
    ├── presentation/                   #   展示版数据探索图
    └── *.pdf, *.tikz                   #   论文最终版用图 & TikZ 源码
```

## 论文章节与代码/数据对照

| 论文章节 | 代码 | 结果 | 图表 |
|---|---|---|---|
| Sec 4: Model I (Task 1) | `src/model_task1.py` | `results/task1/` | `figures/task1/` |
| Sec 5: Counterfactual (Task 2) | `src/model_task2.py` | `results/task2/` | `figures/task2/` |
| Sec 6: Mixed-Effects (Task 3) | `src/model_task3.py` | `results/task3/` | `figures/task3/` |
| Sec 7: MARS Rule (Task 4) | `src/model_task4.py` | `results/task4/` | `figures/task4/` |

## 依赖关系

```
Task 1 (fan vote estimates)
  ├── Task 2 (uses fan_vote_estimates.csv)
  ├── Task 3 (uses fan_vote_estimates.csv + cleaned data)
  └── Task 4 (uses fan_vote_estimates.csv)
```

## 可复现性说明

- 随机种子: `SEED = 42`
- 数据清洗记录: `data/cleaning_log.md`
- Task 4 参数网格: `results/task4/task4_param_grid_train.csv`
