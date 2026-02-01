# O-Award Paper Style Guide (Observed from 2021–2023 C papers)

Goal: provide a practical, copy-ready structure and writing playbook.

## 1) High-frequency structure
Almost all O-award papers follow this backbone:
1. Summary Sheet (1 page)
2. Table of Contents
3. Introduction / Problem Restatement
4. Assumptions (often with Nomenclature/Notation)
5. Data Processing / Preprocessing
6. Model(s) + Algorithm
7. Results + Comparison
8. Model Evaluation (Sensitivity / Robustness)
9. Strengths & Weaknesses / Limitations
10. Conclusion / Recommendations
11. Memo (1–2 pages)
12. References + AI Use Report

Common section headings observed:
- Summary / Summary Sheet
- Introduction
- Assumptions
- Notations / Nomenclature
- Model / Method / Framework
- Results and Comparison
- Model Evaluation
- Sensitivity Analysis
- Strengths and Weaknesses
- Conclusion
- Memorandum

## 2) How to write each section (multiple styles)

### Summary Sheet (1 page)
Style A (results-first):
- 2–3 sentences: problem + approach
- 3–5 bullets with numeric results and recommendations
Style B (structure-first):
- short model pipeline + key metrics table

Tips:
- No heavy formulas; emphasize outcomes and decisions.
- Numbers matter (accuracy, correlation, rescue rate, stability).

### Introduction / Problem Restatement
Style A (task-by-task):
- List the four tasks and map each to a model component.
Style B (story-driven):
- Start from DWTS controversies and motivate fairness vs excitement.

### Assumptions
Style A (minimal):
- 3–6 short, precise assumptions.
Style B (justified):
- Each assumption + one sentence on why it is needed.

### Notation / Nomenclature
Style A (table):
- Symbol, meaning, range/unit.
Style B (inline):
- Define symbols right before formulas.

### Data Processing
Style A (pipeline):
- Missing values, standardization, aggregation.
Style B (problem-driven):
- Explain why season/week normalization is needed.

### Model Section
Style A (task-separated):
- One subsection per Task (1–4).
Style B (framework + submodels):
- Overall pipeline first, then submodels.

Must include:
- Variable definitions
- Key equations / objective
- Parameter meanings + defaults
- Algorithm steps (1–2–3 bullets)
- Interpretation of outputs

### Results + Comparison
Style A (tables):
- One table per task + short interpretation.
Style B (figure-driven):
- Use 1–2 key plots to tell the story.

### Model Evaluation / Sensitivity
Style A (robustness):
- Parameter perturbation → change in metrics.
Style B (generalization):
- LOSO / temporal split / CV.

### Strengths & Weaknesses
Style A (2+2):
- 2 strengths + 2 limitations.
Style B (mitigation):
- Each limitation followed by a fix.

### Conclusion / Recommendation
Style A (task recap):
- Answer each task directly.
Style B (producer memo):
- 2–3 actionable recommendations.

### Memo
Style A (action-first):
- Final rule suggestions + risks.
Style B (comparison):
- Old vs new rules in a short table.

## 3) Figure style (O-award common patterns)
Must-have figure types:
- Model pipeline / flow chart
- Key comparison plot (rank vs percent)
- Sensitivity / robustness plot
- Interpretability plot (coefficients, effect sizes)

Tips:
- One figure = one conclusion
- Titles should be conclusions, not just labels
- Keep axes and legends clean

## 4) Why these papers win
1. Full coverage: every task answered quantitatively.
2. Clear logic: simple story from data → model → evidence → recommendation.
3. Verification: consistency + uncertainty + sensitivity are shown.
4. Visual narrative: figures act as proof, not decoration.
5. Actionable memo: clear advice to producers.
