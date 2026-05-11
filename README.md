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
  <a href="2627351_submitted_paper.pdf"><code>Full Paper (PDF)</code></a> |
  <a href="README.zh.md">中文版 README</a>
</p>

---

## Abstract

In the digital entertainment era, televised dance competitions blend professional judging with audience participation, yet the audience vote totals are usually hidden from viewers and contestants. This lack of transparency makes it difficult to understand whether weekly eliminations reflect dance quality, popularity, or both. To address this issue, we analyzed season-level and week-level competition data and built a modeling framework that infers unseen fan support and evaluates how different voting rules shape outcomes.

- **Task 1**: We infer hidden fan support using a two-part strategy. The **Feasible-Set Model** quantifies uncertainty via elimination constraints, and the **Likelihood Model** yields stable point reconstructions. Model A is feasible in **96.6%** of weeks and its representative point matches the observed elimination in **98.8%** of feasible weeks, while Model B matches observed eliminations in **97.7%** of weeks. A one-week-ahead sanity check over **213** eligible single-elimination weeks yields hit rates of **98.59%** for Percentage and **78.87%** for Rank. Uncertainty is quantified and remains nontrivial, with average interval width **0.1267** and normalized entropy mean **0.9344**.

- **Task 2**: We conduct **weekly counterfactual simulations** to compare two common aggregation rules, **Rank** and **Percentage**. Percentage shows stronger fan alignment, with mean $`\rho_{\text{fan}}`$ near **0.78** versus about **0.70** under Rank. The rules disagree in **18.94%** of analysis weeks, and in those conflicts Percentage empirically retains the higher-fan-share contestant. We refer to this mechanism as **variance engulfing**.

- **Task 3**: We fit a **mixed-effects model** to separate stable pro and contestant differences from week-to-week noise. In-sample fit reaches **RMSE 0.6075** for judges and **0.5740** for fans. Conditional $`R^2`$ remains substantially larger than marginal $`R^2`$ for both outcomes, showing that persistent random effects explain meaningful variance beyond observed covariates.

- **Task 4**: We introduce **MARS-Soft+Disagreement**, a revised weekly elimination mechanism that adds limited protection when strong judging support conflicts with unusually low inferred fan support. Tuning on early seasons selects $`\alpha=0.20`$, $`\beta=0.20`$, $`p=2`$. On held-out seasons, the rule achieves **RescueRate 0.789** while keeping disruption moderate with **ChangeRate 0.385** and maintaining a small balance gap with $`\Delta\rho=0.210`$. With a nontrivial **FII 0.161**, the results suggest improved fairness and transparency without removing the meaningful role of audience participation.

**Keywords**: Fan vote inference, Elimination simulation, Voting rule comparison, Hierarchical effects, Fairness-oriented design

---

## Overall Workflow

<p align="center">
  <img src="paper/workflow_flowchart.png" width="520" alt="Overall Workflow"/>
</p>

> Data Cleaning → Model I (Fan Vote Inference) → Model II (Counterfactual Rule Comparison) + Model III (Mixed-Effects Analysis) → Model IV (New Rule Design)

---

## Core Models

### Model I: Fan Vote Inference via Feasible-Set and Likelihood Models (Task 1)

> **Goal**: Infer each contestant's weekly fan-vote share from the available weekly judges' scores and elimination outcomes.

<p align="center">
  <img src="paper/model_flowchart.png" width="580" alt="Task 1 Model Flowchart"/>
</p>

**Two-Model Framework**:
- **Model A (Feasible-Set)**: A constraint-based interval model that defines a feasible set of fan-share vectors and produces interval estimates using linear constraints.
- **Model B (Likelihood)**: A likelihood-based point-estimation model that applies a Plackett–Luce likelihood to obtain fan-share point estimates.

**Core Equation**:

$$C_{i,s,t} = w \, j_{i,s,t} + (1-w) \, p_{i,s,t}$$

where $`j_{i,s,t}`$ is the softmax judge signal, $`p_{i,s,t}`$ is the fan-vote share, and $`w`$ is the mixture weight.

| Metric | Value |
|--------|-------|
| Model A Feasibility Rate ($`FR_A`$) | 96.6% (255 / 264 weeks) |
| Model A Representative-Point Validity ($`VR_A`$) | 98.8% (252 / 255 weeks) |
| Model B Elimination Consistency ($`EC_B`$) | 97.7% (258 / 264 weeks) |
| Mean Interval Width ($`\bar w`$) | 0.1267 |
| Mean Normalized Entropy ($`\tilde H`$) | 0.9344 |

**One-Week-Ahead Predictive Check** (213 eligible single-elimination weeks):

| Rule | Hit Rate | Avg. Eliminated Predicted Rank |
|------|----------|--------------------------------|
| Percentage | 98.59% | 1.0141 |
| Rank | 78.87% | 1.1737 |

**Code**: [`src/model_task1.py`](src/model_task1.py) | **Results**: [`results/task1/`](results/task1/) | **Figures**: [`figures/task1/`](figures/task1/)

---

### Model II: Voting Mechanism Audit via Counterfactual Analysis (Task 2)

> **Goal**: Compare three elimination rules under the same information set and quantify systematic differences and fan amplification.

<p align="center">
  <img src="paper/three_rules_pie.png" width="700" alt="Three Elimination Rules"/>
</p>

**Three Rules**:

| Rule | Combined Score | Elimination Decision |
|------|----------------|----------------------|
| **Rank** | $`S^A_i = r_J(i) + r_F(i)`$ | Minimum $`S^A_i`$ |
| **Percentage (50-50)** | $`S^B_i = \frac{1}{2}\frac{J_i}{\sum J_k} + \frac{1}{2}F_i`$ | Minimum $`S^B_i`$ |
| **Judges' Save (Bottom2)** | First identify bottom two under $`S^B_i`$ | Judges choose who stays |

**Key Findings**:
- Percentage mean fan-bias coefficient $`\rho_{\text{fan}} = 0.7770`$ ($`F^P`$ input) / **0.7827** ($`F^R`$ input), versus **0.6998** / **0.6976** under Rank.
- The Rank and Percentage rules produce different eliminations in **50 out of 264** analysis weeks, corresponding to an **18.94%** conflict rate.
- In every conflict week, the Percentage rule retains the contestant with the higher fan share (**50 of 50** under both inputs).
- **Variance Engulfing**: Judges' totals are often tightly clustered while fan shares are much more uneven. Because the Percentage method adds the two shares directly, even a moderate gap in fan votes can outweigh a substantial deficit in judges' scores and reverse who gets eliminated.

**Policy Recommendations**: (1) Return to **Rank aggregation** to reduce structural fan amplification; (2) **Strengthen judge intervention beyond Bottom2** when needed.

**Code**: [`src/model_task2.py`](src/model_task2.py) | **Results**: [`results/task2/`](results/task2/) | **Figures**: [`figures/task2/`](figures/task2/)

---

### Model III: Impact of Pros and Celebrity Characteristics — Mixed-Effects Model (Task 3)

> **Goal**: Separate stable pro and contestant differences from week-to-week noise, comparing effects on judges' scores and on inferred fan shares.

**Model Specification**:

$$y^J = \beta_0^J + \mathbf{x}^\top \boldsymbol{\beta}^J + \alpha_s + u_p + u_c + \varepsilon$$

$$y^F = \beta_0^F + \mathbf{x}^\top \boldsymbol{\beta}^F + \alpha_s + u_p + u_c + \varepsilon$$

where $`u_p`$ is the pro random intercept, $`u_c`$ is the celebrity random intercept, and $`\alpha_s`$ is the season fixed effect.

| Metric | Judges | Fans |
|--------|--------|------|
| RMSE | 0.6075 | 0.5740 |
| $`R^2_{\text{marg}}`$ | 0.2376 | 0.1324 |
| $`R^2_{\text{cond}}`$ | 0.6035 | 0.3202 |

**Key Findings**:
- $`R^2_{\text{cond}} \gg R^2_{\text{marg}}`$: Persistent differences across pros and celebrities explain a lot beyond observed covariates.
- Pro effects are more pronounced for judges than for fans, suggesting pros influence judges' scores more strongly than they influence fan voting.
- Age is negative for both outcomes. Some industry categories (e.g., Model) are negative for both, while others (e.g., Athlete) differ in direction.

| Variable | Judges: $`\hat\beta`$ [95% CI] | Fans: $`\hat\beta`$ [95% CI] |
|----------|-------------------------------|------------------------------|
| Age (z) | −0.475 [−0.547, −0.402] | −0.254 [−0.318, −0.190] |
| Week | −0.081 [−0.093, −0.068] | −0.122 [−0.139, −0.105] |
| Industry: Model | −0.543 [−0.927, −0.159] | −0.703 [−1.059, −0.346] |
| Industry: Athlete | −0.264 [−0.466, −0.061] | 0.008 [−0.170, 0.186] |

**Code**: [`src/model_task3.py`](src/model_task3.py) | **Results**: [`results/task3/`](results/task3/) | **Figures**: [`figures/task3/`](figures/task3/)

---

### Model IV: Proposed Weekly Voting Rule — MARS-Soft+Disagreement (Task 4)

> **Goal**: Design a weekly voting rule that preserves the transparency and stability of rank aggregation while addressing judge–fan mismatches.

<p align="center">
  <img src="paper/Proposed_Weekly_Voting_Adjustment_Mechanism.png" width="700" alt="MARS-Soft+Disagreement Mechanism Overview"/>
</p>

**Rule Definition**:

Base score $`S^0_i = R_J(i) + R_F(i)`$, with a gated, soft protection term:

$$q_i = \frac{R_J(i)-1}{n-1}, \quad g_i = \left(1 - \frac{q_i}{\alpha}\right)_+^{p}, \quad d_i = \frac{\max(0,\, R_F(i)-R_J(i))}{n-1}$$

$$S_i = S^{0}_i - \lambda_t \, g_i \, d_i, \quad \lambda_t = \beta n$$

When a contestant is not in the top $`\alpha`$ fraction by judges or when judges and fans agree ($`R_F(i) \le R_J(i)`$), the bonus vanishes and the rule reduces to the rank-sum baseline.

**Evaluation Metrics**:
- **RescueRate**: Fraction of baseline-eliminated contestants who are in judges' top-3 but are not eliminated by MARS.
- **Balance gap** $`\Delta\rho`$: Average $`|\rho_J - \rho_F|`$, where $`\rho_J`$ and $`\rho_F`$ are Spearman correlations between $`S_i`$ and the judge/fan ranks.
- **FII**: Fan Impact Index, the rate at which small fan-share perturbations change the elimination.
- **ChangeRate**: Fraction of weeks where MARS changes the baseline elimination set.

| Split | Weeks | RescueRate | $`\Delta\rho`$ | ChangeRate |
|-------|-------|------------|----------------|------------|
| Train (S1–S17) | 134 | 0.588 | 0.186 | 0.299 |
| Test (S18–S34) | 130 | 0.789 | 0.210 | 0.385 |

Optimal parameters: $`\alpha = 0.20`$, $`\beta = 0.20`$, $`p = 2`$ | Test FII = **0.161**

**Code**: [`src/model_task4.py`](src/model_task4.py) | **Results**: [`results/task4/`](results/task4/) | **Figures**: [`figures/task4/`](figures/task4/)

---

## Task Dependencies

```
Task 1 (Fan vote estimation → fan_vote_estimates.csv)
  ├── Task 2 (Counterfactual rule comparison, using estimated fan shares)
  ├── Task 3 (Mixed-effects analysis, using fan shares + cleaned data)
  └── Task 4 (MARS new rule, using estimated fan shares)
```

---

## Reproduction

### Environment

```bash
pip install numpy scipy pandas statsmodels matplotlib seaborn
```

### Run

```bash
# Task 1: Fan vote inference (Model A + B)
python src/model_task1.py

# Task 2: Counterfactual rule comparison (depends on Task 1 output)
python src/model_task2.py

# Task 3: Mixed-effects analysis
python src/model_task3.py

# Task 4: MARS new rule design (depends on Task 1 output)
python src/model_task4.py
```

> Random seed: `SEED = 42` for full reproducibility.

---

## Repository Structure

```
.
├── README.md                              # This file
├── README.zh.md                           # Chinese version
├── .gitignore
├── F_Award_2627351.pdf/png                # Finalist certificate
├── 2627351_submitted_paper.pdf            # Full paper (34 pages)
│
├── paper/                                 # LaTeX source
│   ├── mcmthesis.tex                      # Main file
│   ├── mcmthesis.cls                      # Document class
│   ├── model1_task1_section_revised_en_concise_no_parentheses_fig2_in_model_overview.tex
│   ├── model1_keyeqs_notation_compact_v3_no_parentheses.tex
│   ├── section5_all.tex                   # Section 5: Task 2 Counterfactual
│   ├── task4.tex                          # Section 6: Task 3 Mixed-Effects
│   ├── section7_all.tex                   # Section 7: Task 4 MARS Rule
│   ├── section_sensitivity.tex            # Sensitivity analysis
│   ├── section_9_model_evaluation.tex     # Model evaluation
│   ├── references.tex                     # References
│   ├── appendix_task4_fixed_effects_full_v2.tex  # Appendix
│   ├── AI_report.tex                      # AI usage report
│   ├── workflow_flowchart*.pdf/png        # Workflow diagram
│   ├── model_flowchart*.pdf/png           # Task 1 model flowchart
│   ├── three_rules_pie.pdf/png            # Three rules summary
│   ├── Proposed_Weekly_Voting_Adjustment_Mechanism.pdf/png
│   ├── figs_sec5_candidates/              # Task 2 candidate TikZ figures
│   ├── figs_sec7_candidates/              # Task 4 candidate PDF figures
│   └── ...
│
├── problems/                              # Problem statement files
│   ├── 2026_MCM_Problem_C.pdf
│   ├── 2026_MCM_Problem_C_Data.csv
│   └── ...
│
├── data/                                  # Data
│   ├── raw/                               # Raw data
│   ├── cleaned/                           # Cleaned data
│   ├── figures/                           # EDA figures
│   ├── clean_data.py                      # Cleaning script
│   ├── audit_cleaned_data.py              # Data audit script
│   ├── cleaning_log.md                    # Cleaning log
│   └── data_audit_report.md               # Audit report
│
├── src/                                   # Source code
│   ├── model_task1.py                     # Task 1: Fan vote inference
│   ├── model_task2.py                     # Task 2: Counterfactual comparison
│   ├── model_task3.py                     # Task 3: Mixed-effects analysis
│   ├── model_task4.py                     # Task 4: MARS rule design
│   ├── make_task2_figs.m                  # Task 2 MATLAB plotting
│   ├── make_task4_figs.m                  # Task 4 MATLAB plotting
│   ├── make_paper_figs.m                  # Paper figure generation
│   └── ...
│
├── results/                               # Results (CSV/JSON)
│   ├── task1/                             # Task 1: fan vote estimates, sensitivity
│   ├── task2/                             # Task 2: counterfactual results, bias
│   ├── task3/                             # Task 3: mixed-effects coefficients, CV
│   └── task4/                             # Task 4: MARS parameter search, weekly results
│
└── figures/                               # Figures
    ├── task1/                             # Task 1 figures
    ├── task2/                             # Task 2 figures (PDF + PNG + TikZ)
    ├── task3/                             # Task 3 figures
    ├── task4/                             # Task 4 figures
    ├── paper/                             # Paper-style EDA figures
    ├── presentation/                      # Presentation-style figures
    └── *.pdf, *.tikz                      # Final paper figures & TikZ source
```

---

## Paper-to-Code Mapping

| Paper Section | Task | Code | Results | Figures |
|---|---|---|---|---|
| Section 4: Model I | Task 1 — Fan Vote Inference | [`src/model_task1.py`](src/model_task1.py) | [`results/task1/`](results/task1/) | [`figures/task1/`](figures/task1/) |
| Section 5: Counterfactual | Task 2 — Rule Comparison | [`src/model_task2.py`](src/model_task2.py) | [`results/task2/`](results/task2/) | [`figures/task2/`](figures/task2/) |
| Section 6: Mixed-Effects | Task 3 — Pro & Celebrity Effects | [`src/model_task3.py`](src/model_task3.py) | [`results/task3/`](results/task3/) | [`figures/task3/`](figures/task3/) |
| Section 7: MARS Rule | Task 4 — New Rule Design | [`src/model_task4.py`](src/model_task4.py) | [`results/task4/`](results/task4/) | [`figures/task4/`](figures/task4/) |

---

## Reproducibility Notes

- Random seed: `SEED = 42`
- Data cleaning log: [`data/cleaning_log.md`](data/cleaning_log.md)
- Task 4 parameter grid: [`results/task4/task4_param_grid_train.csv`](results/task4/task4_param_grid_train.csv)
- No additional system dependencies; Python 3.8+ is sufficient.
