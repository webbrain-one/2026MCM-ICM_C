# Figures README

Data sources:
- FigA1_coeff_compare_std.tikz uses `results/modelA_coefficients_std.csv` (terms: age_z, week, num_judges, major industry dummies).
- FigA2_pro_effects_J.tikz uses `results/modelA_pro_effects.csv` with n_pro >= 20 (top/bottom 10 by judge effect).
- FigA3_pro_effects_F.tikz uses the same pro set/order as FigA2 for direct comparison.

How to compile (LaTeX):
- \input{figures/FigA1_coeff_compare_std.tikz}
- \input{figures/FigA2_pro_effects_J.tikz}
- \input{figures/FigA3_pro_effects_F.tikz}

Suggested captions:
- Fig. A1: Coefficient Comparison (Judges vs Fans, standardized outcomes).
- Fig. A2: Pro Random Effects (Judges), n_pro >= 20.
- Fig. A3: Pro Random Effects (Fans), same pro set/order as Fig. A2.

Notes:
- FigA_coeff_compare (non-standardized) should be used only for sign/direction.
- Standardized fan outcome is used in Fig. A1 to allow magnitude comparison.

Task4 figures are saved in `figures/task4/` (see README inside that folder).
