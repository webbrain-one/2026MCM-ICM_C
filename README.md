# 2026 MCM/ICM C

本仓库按题目四个任务整理代码与结果，入口脚本都放在 `src/`。

## 任务与入口脚本
- Task 1（估计周粉丝票，Model A/B）：`src/model_task1.py`
- Task 2（比较 rank vs percent 机制）：`src/model_task2.py`
- Task 3（职业舞伴/选手特征影响）：`src/model_task3.py`
- Task 4（MARS-Soft+Disagreement 新规则）：`src/model_task4.py`

## 快速运行
```
python src/model_task1.py
python src/model_task2.py
python src/model_task3.py
python src/model_task4.py
```

## 数据流
- `data/cleaned_long_weekly.csv` → Task1 / Task3
- `results/fan_vote_estimates.csv`（Task1 输出）→ Task2 / Task4

## 目录说明
- `src/`：各任务入口脚本与绘图脚本
- `results/`：模型输出与中间产物（见 `results/README.md`）
- `figures/`：图表输出
- `paper/`：论文 LaTeX 与素材
