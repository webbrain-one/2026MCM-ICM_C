# 2026 MCM/ICM Problem C ¡ª DWTS Judges vs Fans

This repository contains the full workflow for our 2026 MCM/ICM Problem C solution:
- data cleaning and audit
- fan vote reconstruction
- mixed?effects modeling (pros + celebrity traits)
- figures/tables for the paper

## Quick start
1) Run the main pipeline (reproducible outputs):

   python main.py

2) Outputs are written to:
- results/ (tables, metrics)
- figures/ (TikZ figures)
- model_report.md (method + metrics summary)
- final_run/ (self?contained runnable copy)

## Repository layout
- paper/ : LaTeX sections and final report
- data/ : cleaned data + cleaning logs
- results/ : model outputs and summary tables
- figures/ : TikZ figures (A1¨CA3, etc.)
- scripts/ : helper scripts
- src/ : legacy or exploratory code
- final_run/ : final one?click package for submission

## Main modeling outputs
- Mixed?effects models for judges and fans
- Fixed effects table: results/modelA_coefficients_std.csv
- Pro random effects with counts: results/modelA_pro_effects.csv
- Robustness checks: results/summary_tables_robust.csv
- QA checks: results/qa_checks.csv

## Paper integration
- Task 4 section: paper/section_4_3_task4_impact.tex
- TikZ figures: figures/FigA1_coeff_compare_std.tikz, FigA2_pro_effects_J.tikz, FigA3_pro_effects_F.tikz

### Overleaf note
If you are using Overleaf without a figures/ folder, move the TikZ files to the project root and update inputs like:

  \input{FigA1_coeff_compare_std.tikz}

(Already supported in paper/section_4_3_task4_impact.tex.)

## Reproducibility
- Random seed set in main.py
- All transformations logged in data/cleaning_log.md
- Summary metrics in results/summary_tables.csv

## Contact / Team
Team 2627351
