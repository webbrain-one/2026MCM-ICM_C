# figures

这里放图表与可视化输出。

建议包含：
- 关键图表与版本记录
- 生成脚本或流程链接

## 清洗后数据分析图（paper + presentation）

数据源：`data/cleaned_long_weekly.csv`  
Python 脚本：`scripts/plot_figures_python.py`  
MATLAB 脚本：`scripts/plot_figures_matlab.m`

输出路径：
- `figures/paper/`（论文版：小字号、细线）
- `figures/presentation/`（展示版：大字号、粗线）

新增相关性图：
- Fig7_correlation_heatmap
- Fig8_scatter_matrix
- Fig9_season_correlation_bar
