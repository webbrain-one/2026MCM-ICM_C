<h1 align="center">Behind the Ballroom Scores:<br/>Reconstructing Fan Voting and Designing Fairer Rules for DWTS</h1>

<p align="center">
  <img src="https://img.shields.io/badge/MCM/ICM-2026-blue?style=flat-square" alt="MCM/ICM 2026"/>
  <img src="https://img.shields.io/badge/Problem-C-orange?style=flat-square" alt="Problem C"/>
  <img src="https://img.shields.io/badge/Award-Finalist_(F)-brightgreen?style=flat-square" alt="Finalist"/>
  <img src="https://img.shields.io/badge/Team-2627351-purple?style=flat-square" alt="Team 2627351"/>
  <img src="https://img.shields.io/badge/School-Hunan_University-red?style=flat-square" alt="Hunan University"/>
</p>

<p align="center"><b>2026 MCM/ICM Problem C | Finalist (F) Award | Team 2627351 | Hunan University</b></p>

<p align="center">
  <img src="F_Award_2627351.png" width="480" alt="2026 MCM Finalist Certificate"/>
</p>

<p align="center">
  论文: <a href="2627351_submitted_paper.pdf"><code>2627351_submitted_paper.pdf</code></a>
</p>

---

## 目录

- [摘要](#摘要)
- [整体工作流程](#整体工作流程)
- [核心模型](#核心模型)
  - [Model I: 观众投票推断 (Task 1)](#model-i-观众投票推断-task-1)
  - [Model II: 反事实规则比较 (Task 2)](#model-ii-反事实规则比较-task-2)
  - [Model III: 混合效应模型 (Task 3)](#model-iii-混合效应模型-task-3)
  - [Model IV: MARS-Soft+Disagreement 新规则 (Task 4)](#model-iv-mars-soft-disagreement-新规则-task-4)
- [任务依赖关系](#任务依赖关系)
- [复现方式](#复现方式)
- [目录结构](#目录结构)
- [论文章节与代码/数据对照](#论文章节与代码数据对照)
- [可复现性说明](#可复现性说明)
- [后日谈](#后日谈)
- [License](#license)

---

## 摘要

*Dancing with the Stars* (DWTS) 是美国经典综艺节目，由评委评分与观众投票共同决定每周淘汰和赛季冠军。然而，观众投票总数从未公开，这使得公众难以理解或验证淘汰结果的合理性。

本文围绕四个核心任务展开研究:

- **Task 1**: 提出 Feasible-Set (Model A) + Plackett-Luce 似然 (Model B) 双模型框架，从淘汰结果逆推每周隐含的观众投票份额，并量化估计不确定性。Model A 可行率 96.6%，可行周代表解与实际淘汰一致率 98.8%。Model B 匹配淘汰 97.7%。一周前瞻 sanity check 在 213 周上 Percentage 命中率 98.59%，Rank 命中率 78.87%。
- **Task 2**: 构建逐周反事实模拟器，在相同输入下比较 Rank、Percentage、Bottom2 三种规则的淘汰差异。发现 Percentage 规则的 fan alignment ($`\rho \approx 0.78`$) 显著高于 Rank ($`\rho \approx 0.70`$)，18.94% 的周产生不同淘汰，并通过「方差吞噬」机制解释了 Percentage 规则的 fan amplification 现象。
- **Task 3**: 建立混合效应模型分离职业舞者与名人特征对评委评分和观众投票的影响。发现职业舞者效应对评委评分的影响显著强于对观众投票的影响（$`R^2_{\mathrm{cond}}`$ 分别为 0.6035 和 0.3202），年龄和行业类别在两个结果上呈现不同模式。
- **Task 4**: 设计 MARS-Soft+Disagreement 新淘汰规则，在保留观众影响力的同时对评委高分但观众低排名的选手进行定向保护。最优参数 $`\alpha=0.20`$, $`\beta=0.20`$, $`p=2`$，测试集 RescueRate 0.789，ChangeRate 0.385，$`\Delta\rho=0.210`$，FII = 0.161。

**关键词**: 观众投票推断、反事实分析、混合效应模型、评分规则设计、DWTS

---

## 整体工作流程

<p align="center">
  <img src="paper/workflow_flowchart.png" width="520" alt="Overall Workflow"/>
</p>

> 数据清洗 → Model I (观众投票推断) → Model II (反事实规则比较) + Model III (混合效应分析) → Model IV (新规则设计)

---

## 核心模型

### Model I: 观众投票推断 (Task 1)

> **目标**: 从淘汰约束和评委评分逆推每周隐含的观众投票份额

<p align="center">
  <img src="paper/model_flowchart.png" width="580" alt="Task 1 Model Flowchart"/>
</p>

**双模型框架**:
- **Model A (Feasible-Set)**: 将淘汰事实转化为观众投票份额的线性不等式约束，在单纯形上求解可行区间
- **Model B (Plackett-Luce)**: 使用排序似然函数 + 时间平滑惩罚，最大似然估计每周投票份额点估计

**核心公式**:

$$C_{i,s,t} = W \cdot J_{i,s,t} + (1-W) \cdot p_{i,s,t}$$

其中 $`J_{i,s,t}`$ 为评委信号（softmax 标准化），$`p_{i,s,t}`$ 为观众投票份额，$`W`$ 为权重参数。

| 指标 | 数值 |
|------|------|
| Model A 可行率 ($FR_A$) | 96.6% (255/264 周) |
| Model A 代表解一致率 ($VR_A$) | 98.8% (252/255 周) |
| Model B 一致率 ($EC_B$) | 97.7% (258/264 周) |
| 平均区间宽度 ($`\bar w`$) | 0.1267 |
| 归一化熵均值 ($`\tilde H`$) | 0.9344 |

**一周前瞻预测检查** (213 个符合条件的单淘汰周):

| 规则 | 命中率 | 平均被淘汰预测排名 |
|------|--------|-------------------|
| Percentage | 98.59% | 1.0141 |
| Rank | 78.87% | 1.1737 |

**代码**: [`src/model_task1.py`](src/model_task1.py) | **结果**: [`results/task1/`](results/task1/) | **图表**: [`figures/task1/`](figures/task1/)

---

### Model II: 反事实规则比较 (Task 2)

> **目标**: 逐周模拟三种淘汰规则，量化规则间的系统性差异和 fan amplification

<p align="center">
  <img src="paper/three_rules_pie.png" width="700" alt="Three Elimination Rules"/>
</p>

**三种规则**:

| 规则 | 组合分数 | 淘汰决策 |
|------|---------|----------|
| **Rank** | $`S^A_i = r_J(i) + r_F(i)`$ | 最小 $`S^A_i`$ |
| **Percentage (50-50)** | $`S^B_i = \frac{1}{2}\frac{J_i}{\sum J_k} + \frac{1}{2}F_i`$ | 最小 $`S^B_i`$ |
| **Judges' Save (Bottom2)** | 先按 $`S^B_i`$ 选底部2人 | 评委选择保留 |

**关键发现**:
- Percentage 平均 fan alignment $`\rho_{\mathrm{fan}} = 0.7770`$（$F^P$ 输入）/ $`0.7827`$（$F^R$ 输入），Rank 为 $`0.6998`$ / $`0.6976`$
- 264 周中 50 周 (18.94%) 两种规则产生不同淘汰
- 所有冲突周中，Percentage 均保留了 fan share 更高的选手（50/50，100% 方向性）
- **方差吞噬 (Variance Engulfing)**: 评委分数相对集中时，fan share 差异主导 Percentage 规则的淘汰决策

**政策建议**: (1) 回归 Rank 聚合以减少结构性 fan amplification；(2) 扩大评委干预范围（如 Bottom3）

**代码**: [`src/model_task2.py`](src/model_task2.py) | **结果**: [`results/task2/`](results/task2/) | **图表**: [`figures/task2/`](figures/task2/)

---

### Model III: 混合效应模型 (Task 3)

> **目标**: 分离职业舞者与名人特征对评委评分和观众投票的差异化影响

**模型结构**:

$$y^J = \beta_0^J + \mathbf{x}^\top \boldsymbol{\beta}^J + \alpha_s + u_p + u_c + \varepsilon$$

$$y^F = \beta_0^F + \mathbf{x}^\top \boldsymbol{\beta}^F + \alpha_s + u_p + u_c + \varepsilon$$

其中 $`u_p`$ 为职业舞者随机截距，$`u_c`$ 为名人随机截距，$`\alpha_s`$ 为赛季固定效应。

| 指标 | Judges | Fans |
|------|--------|------|
| RMSE | 0.6075 | 0.5740 |
| $`R^2_{\mathrm{marg}}`$ | 0.2376 | 0.1324 |
| $`R^2_{\mathrm{cond}}`$ | 0.6035 | 0.3202 |

**关键发现**:
- $`R^2_{\mathrm{cond}} \gg R^2_{\mathrm{marg}}`$: 职业舞者和名人的持续差异远超可观测协变量的解释力
- 职业舞者效应对评委评分的影响强于对观众投票的影响
- 年龄对两个结果均为负效应；部分行业类别（如 Model）在两个结果上一致为负，而另一些（如 Athlete）仅对评委为负

| 变量 | Judges: $`\hat\beta`$ [95% CI] | Fans: $`\hat\beta`$ [95% CI] |
|------|------|------|
| Age (z) | -0.475 [-0.547, -0.402] | -0.254 [-0.318, -0.190] |
| Week | -0.081 [-0.093, -0.068] | -0.122 [-0.139, -0.105] |
| Industry: Model | -0.543 [-0.927, -0.159] | -0.703 [-1.059, -0.346] |
| Industry: Athlete | -0.264 [-0.466, -0.061] | 0.008 [-0.170, 0.186] |

**代码**: [`src/model_task3.py`](src/model_task3.py) | **结果**: [`results/task3/`](results/task3/) | **图表**: [`figures/task3/`](figures/task3/)

---

### Model IV: MARS-Soft+Disagreement 新规则 (Task 4)

> **目标**: 设计兼顾公平性与观众影响力的新淘汰规则

<p align="center">
  <img src="paper/Proposed_Weekly_Voting_Adjustment_Mechanism.png" width="700" alt="MARS-Soft+Disagreement Mechanism Overview"/>
</p>

**规则定义**:

基础分 $`S^0_i = R_J(i) + R_F(i)`$，加入定向保护项:

$$q_i = \frac{R_J(i)-1}{n-1}, \quad g_i = \left(1 - \frac{q_i}{\alpha}\right)_+^p, \quad d_i = \frac{\max(0, R_F(i)-R_J(i))}{n-1}$$

$$S_i = S^0_i - \lambda_t \cdot g_i \cdot d_i, \quad \lambda_t = \beta n$$

当选手不在评委前 $`\alpha`$ 分位或评委与观众排名一致时，保护项为零，规则退化为 Rank 基线。

**评估指标**:
- **RescueRate**: 基线淘汰中评委前3但被 MARS 保留的比例
- **Balance gap $`\Delta\rho`$**: 评委/观众 Spearman 相关差的绝对值
- **FII**: Fan Impact Index，fan share 扰动导致淘汰变化的概率
- **ChangeRate**: MARS 改变基线淘汰的周比例

| 数据集 | 周数 | RescueRate | $`\Delta\rho`$ | ChangeRate |
|--------|------|------------|---------------|------------|
| 训练 (S1–S17) | 134 | 0.588 | 0.186 | 0.299 |
| 测试 (S18–S34) | 130 | 0.789 | 0.210 | 0.385 |

最优参数: $`\alpha=0.20`$, $`\beta=0.20`$, $`p=2`$ | 测试集 FII = 0.161

**代码**: [`src/model_task4.py`](src/model_task4.py) | **结果**: [`results/task4/`](results/task4/) | **图表**: [`figures/task4/`](figures/task4/)

---

## 任务依赖关系

```
Task 1 (观众投票估计 → fan_vote_estimates.csv)
  ├── Task 2 (反事实规则比较，使用估计的 fan share)
  ├── Task 3 (混合效应分析，使用 fan share + 清洗数据)
  └── Task 4 (MARS 新规则，使用估计的 fan share)
```

---

## 复现方式

### 环境配置

```bash
pip install numpy scipy pandas statsmodels matplotlib seaborn
```

### 运行代码

```bash
# Task 1: 观众投票推断 (Model A + B)
python src/model_task1.py

# Task 2: 反事实规则比较 (依赖 Task 1 输出)
python src/model_task2.py

# Task 3: 混合效应分析
python src/model_task3.py

# Task 4: MARS 新规则设计 (依赖 Task 1 输出)
python src/model_task4.py
```

> 随机种子: `SEED = 42`，确保结果完全可复现

---

## 目录结构

```
.
├── README.md                              # 本文件
├── .gitignore
├── F_Award_2627351.pdf/png                # F 奖获奖证书
├── 2627351_submitted_paper.pdf            # 提交的完整论文 (34 页)
│
├── paper/                                 # 论文 LaTeX 源码
│   ├── mcmthesis.tex                      #   主文件
│   ├── mcmthesis.cls                      #   模板类
│   ├── model1_task1_section_revised_en_concise_no_parentheses_fig2_in_model_overview.tex
│   ├── model1_keyeqs_notation_compact_v3_no_parentheses.tex
│   ├── section5_all.tex                   #   Section 5: Task 2 反事实分析
│   ├── task4.tex                          #   Section 6: Task 3 混合效应
│   ├── section7_all.tex                   #   Section 7: Task 4 MARS 规则
│   ├── section_sensitivity.tex            #   敏感性分析
│   ├── section_9_model_evaluation.tex     #   模型评估
│   ├── references.tex                     #   参考文献
│   ├── appendix_task4_fixed_effects_full_v2.tex  # 附录
│   ├── AI_report.tex                      #   AI 使用报告
│   ├── workflow_flowchart*.pdf/png        #   整体工作流程图
│   ├── model_flowchart*.pdf/png           #   Task 1 模型流程图
│   ├── figs_sec5_candidates/              #   Task 2 候选 TikZ 图
│   ├── figs_sec7_candidates/              #   Task 4 候选 PDF 图
│   └── ...                                #   其他章节 tex、附录
│
├── problems/                              # 赛题文件
│   ├── 2026_MCM_Problem_C.pdf             #   C 题题目
│   ├── 2026_MCM_Problem_C_Data.csv        #   C 题原始数据
│   └── ...                                #   其他题目与提交指南
│
├── data/                                  # 数据
│   ├── raw/                               #   原始数据
│   │   └── 2026_MCM_Problem_C_Data.csv
│   ├── cleaned/                           #   清洗后数据
│   │   ├── cleaned_data.csv
│   │   └── cleaned_long_weekly.csv
│   ├── figures/                           #   数据探索图 (EDA)
│   ├── clean_data.py                      #   数据清洗脚本
│   ├── audit_cleaned_data.py              #   数据审计脚本
│   ├── cleaning_log.md                    #   清洗过程日志
│   └── data_audit_report.md               #   数据审计报告
│
├── src/                                   # 全部代码
│   ├── model_task1.py                     #   Task 1: Fan vote 推断 (Model A + B)
│   ├── model_task2.py                     #   Task 2: 反事实规则比较
│   ├── model_task3.py                     #   Task 3: 混合效应分析
│   ├── model_task4.py                     #   Task 4: MARS 新规则设计
│   ├── make_task2_figs.m                  #   Task 2 MATLAB 绘图
│   ├── make_task4_figs.m                  #   Task 4 MATLAB 绘图
│   ├── make_paper_figs.m                  #   论文图生成
│   └── ...                                #   其他辅助绘图脚本
│
├── results/                               # 运行结果 (CSV/JSON)
│   ├── task1/                             #   Task 1: fan vote 估计、敏感性分析
│   ├── task2/                             #   Task 2: 反事实结果、bias 分析
│   ├── task3/                             #   Task 3: 混合效应系数、交叉验证
│   └── task4/                             #   Task 4: MARS 参数搜索、周级结果
│
└── figures/                               # 图表
    ├── task1/                             #   Task 1 图表
    ├── task2/                             #   Task 2 图表 (PDF + PNG + TikZ)
    ├── task3/                             #   Task 3 图表
    ├── task4/                             #   Task 4 图表
    ├── paper/                             #   论文版数据探索图
    ├── presentation/                      #   展示版数据探索图
    └── *.pdf, *.tikz                      #   论文最终版用图 & TikZ 源码
```

---

## 论文章节与代码/数据对照

| 论文章节 | 对应任务 | 代码 | 结果 | 图表 |
|---|---|---|---|---|
| Section 4: Model I | Task 1 - 观众投票推断 | [`src/model_task1.py`](src/model_task1.py) | [`results/task1/`](results/task1/) | [`figures/task1/`](figures/task1/) |
| Section 5: Counterfactual | Task 2 - 反事实规则比较 | [`src/model_task2.py`](src/model_task2.py) | [`results/task2/`](results/task2/) | [`figures/task2/`](figures/task2/) |
| Section 6: Mixed-Effects | Task 3 - 混合效应分析 | [`src/model_task3.py`](src/model_task3.py) | [`results/task3/`](results/task3/) | [`figures/task3/`](figures/task3/) |
| Section 7: MARS Rule | Task 4 - 新规则设计 | [`src/model_task4.py`](src/model_task4.py) | [`results/task4/`](results/task4/) | [`figures/task4/`](figures/task4/) |

---

## 可复现性说明

- 随机种子: `SEED = 42`
- 数据清洗记录: [`data/cleaning_log.md`](data/cleaning_log.md)
- Task 4 参数网格: [`results/task4/task4_param_grid_train.csv`](results/task4/task4_param_grid_train.csv)
- 所有代码无额外系统依赖，Python 3.8+ 即可运行

## 后日谈
>以下记录一下第一次带队打美赛（也是第一次数模竞赛）的心得与经验，在备赛期间我在飞书写了个[美赛教程](https://my.feishu.cn/wiki/Uf8bwIfQ6iEO6gkELgOcLl4onzc?from=from_copylink)，用于建立队友对美赛的初步认知和角色认知（当然也适用于自己），你可以把他当作了解美赛的一份资料，也可以当作一篇O奖论文复现指导（可能对你复现我们的论文有帮助）

### 重生之我花三天备战美赛拿F？
>是的你没听错我们从第一次看到数模题到开始打比赛只有三天，接下来我会说明最高效的数模速成方法

#### 复现O奖论文
>附上我们复现论文时的[仓库](https://github.com/alectimison-maker/mcm2025-olympics.git)（虽然用处不大）

怀着对O奖大佬的崇敬，我先去网上检索了官方公开的[O奖论文](https://github.com/dick20/MCM-ICM)，先进行翻译阅读（不用了解详细原理），了解一篇O奖论文具备什么部分即可。然后我使用codex对论文进行深度分析，codex按照论文思路直接给出代码运行并进行绘图我再对比论文进行修正与指导。值得一提的是，C题的数据清洗部分需要额外看重，毕竟脏数据对于后续建模的结果影响巨大，数据清理完全交给AI即可并总结清洗日志用于论文描述。可喜的是我拿到了跟论文数据相近的结果和图表，说明复现比较成功。（复现论文只花了我们一下午时间）

#### 论文的语言风格和绘图风格
在对往年O奖论文进行阅读的过程中，我发现两个非常影响论文观感的细节，即论文的语言风格和绘图风格一致性。如果你已经看过我们的F奖论文，应该会发现我们的绘图色调采用的是蓝绿色调（全文一致性），语言风格更多采用短句，注重字句间的逻辑，这些也是受到O奖论文的启发：**我们需要的可能不是炫技式的图表，全文色彩的一致性更加令人舒适；叙述语言不需要过度深奥，能用最易懂的方式讲好故事更为重要。**

#### 怎么用好AI打好这个“AI大赛”？
- **在Vibe Coding的时代美赛比的其实是提示词工程。** 能够写好提示词可以让AI帮你完成任何事。赛前为了加速比赛时的方案敲定和对比、数据清洗、建模、绘图这一系列流程，**我打造了一套专用于MCM/ICM的[skills](https://github.com/alectimison-maker/MCM-ICM_Agent_Skills.git)**（虽然有待完善，但确实在开赛的前2个小时非常有效），期间我们使用多种AI（主要是Chatgpt和Gemini）进行左右脑互搏，在减小AI幻觉的同时拟定方案，而这些几乎**都不需要你对具体建模有深刻的了解**，当然你也可能发现AI提供的有些建模方案过于复杂（对于论文撰写不友好）或者过于新颖而不确定可行度，根据它提出的方案进行提示词优化是必要的，最终可以达到预期的效果。
- AI绘图：我们的论文流程图全部是Chatgpt的画笔功能生成的，我选择先喂给gpt期望达到的流程图色彩效果示例图（往期O奖论文中截取即可，注意色彩一致性），然后描述流程图的步骤即可（当然如果使用skills可以直接一把梭），而论文中的展示建模结果的图表都是用python绘制（尝试过matlab但感觉导出视觉效果不佳），不同类型图的选择和搭配也是需要抉择的点（你会发现我们绘制了很多废图hhh），信息密度低或者常见类型的图我们会尽量避免。

#### 论文的逻辑性从何而来？
根据模型跑出来的结果AI给我绘制了一大堆图并给我了相应的论文表述后，我们检查了论文的逻辑（不止是该段的逻辑也应该是段落之间的逻辑），然后发现了很多逻辑谬误、图不能解释问题、段落之间断联等问题，但我们并没有放弃一些觉得画的好的图像，而是采用**换角度解释**使得跟问题产生联系的方式融入到我们的论文。因为建模的复杂性我们不能理解全部的原理，只能采用多agent分析推理的方式查找逻辑问题并同时进行简化（因为AI多半会越改越复杂）和修正，最后一天我全天修正逻辑错误和重写论文达到了可行的效果。

#### 符号简化的艺术
在比赛期间让人头疼的一点是不同的task对应的不同模型的符号难以统一（由于模型复杂度较高），所以notations的撰写反而是最后才确定的，有些具备多个复杂公式的模型直接采用小节内置一个小notations表很好地解决了这个问题（让评委不需要翻很久找到前面的符号对应表进行艰难阅读），从而大notations只需要具备一些重要且通用的符号。

#### 队友协作
在三天备赛期间我们就已经确定了latex模版、每个人的分工情况、github推送、合并、拉取分支的规范性、相关工具使用等，复现论文的模拟增加每个人的默契度，我们选择线下共同参赛的方式也可以促进我们的即时交流和反馈。所幸的是我的队友都十分给力，为我后期节省不少工作量。

#### 角色的灵活性
在备赛期我们队伍三个人每个人分配了两种角色，比如我同时担任编程手和论文手（虽然好像一半的建模也是我做的hhh），不完全把某一方面全部交给同一个人避免了不必要的等待，也节省了不少交流成本。


