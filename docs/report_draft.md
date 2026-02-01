# Report Draft (MCM C, Task 1–4)

This is a structured draft you can move into `paper/` LaTeX. All bracketed items need numbers or figure references.

## Summary Sheet (1 page)
We build a data-driven framework to reconstruct weekly fan votes, compare official voting mechanisms, analyze the impact of professional dancers and celebrity traits, and propose a fairer weekly elimination rule. Our fan-vote estimates achieve consistency with observed eliminations while quantifying uncertainty. We find systematic differences between rank and percent aggregation, with percent showing stronger fan dominance in conflicts. Mixed-effects models show which celebrity attributes and pro dancers shift judge and fan outcomes. Finally, we propose MARS-Soft+Disagreement, which improves fairness while preserving fan impact.

Key results (fill in):
- Task1 consistency: [avg consistency] with uncertainty width [avg width].
- Task2 conflict rate: [conflict rate], percent favors fans in conflicts: [rate].
- Task3 effects: age and industry effects differ across judges vs fans (Table A1, Fig A1).
- Task4: RescueRate [x], DeltaRho [y], Fan Impact Index [z] on test seasons.
- Recommendation: [rank/percent] + [judge-save] + adopt MARS-Soft for weekly elimination.

## 1. Introduction
Briefly restate DWTS mechanics and the four tasks. Emphasize the need to balance technical merit vs fan agency and to avoid scale bias between judges’ scores and fan votes.

## 2. Data and Preprocessing
Describe `2026_MCM_Problem_C_Data.csv` and the derived long weekly data. Note weekly standardization, missing handling, and how eliminated weeks are treated. Define the key variables used in all tasks.

## 3. Task 1: Fan Vote Estimation
### 3.1 Model A (Interval-based inference)
- Constraints from elimination outcomes.
- Temporal smoothness bounds.
- Outputs: `p_A_low`, `p_A_high`, `p_A_point`.

### 3.2 Model B (Dynamic popularity)
- Latent popularity with smoothness penalty.
- Softmax mapping to fan shares.

### 3.3 Consistency and Uncertainty Metrics
- Consistency by week (`consistency_by_week.csv`).
- Uncertainty width (`A_width`) and entropy (`entropy_by_week.csv`).

## 4. Task 2: Rank vs Percent Voting
### 4.1 Cross-season comparison
- Apply both methods to every season/week.
- Report correlations with fan share and conflict rates.

### 4.2 Controversial contestants
- Case studies: Jerry Rice, Billy Ray Cyrus, Bristol Palin, Bobby Bones.
- Compare outcomes under rank, percent, and judge-save.

### 4.3 Recommendation
State which official method is preferable and whether the judge-save should be retained.

## 5. Task 3: Pro Dancer and Celebrity Impacts
### 5.1 Mixed-effects model
- Outcomes: judge z-score and log fan share.
- Fixed effects: age, industry, week, num judges, season FE.
- Random effects: pro + celebrity.

### 5.2 Findings
- Highlight key coefficients and their directions.
- Compare judge vs fan alignment.
- Provide pro dancer effect ranking.

## 6. Task 4: MARS-Soft+Disagreement Rule
### 6.1 Rule definition
- Rank-based base score.
- Soft merit bonus + disagreement gating.
- Dynamic intensity by week.

### 6.2 Evaluation
- RescueRate, DeltaRho, Fan Impact Index.
- Compare with baseline rank/percent.
- Parameter selection via temporal split (S1–S27 train, S28–S34 test).

## 7. Sensitivity and Robustness
Include:
- Parameter sensitivity (Task1/Task4).
- Alternative fan estimation (p_A vs p_B).
- Season-level normalization robustness.

## 8. Strengths and Limitations
Strengths:
- Full task coverage with consistent data pipeline.
- Clear fairness vs excitement tradeoffs.
Limitations:
- Unobserved future-week scores limit full season counterfactuals.
- Fan vote estimates remain uncertain.

## 9. Conclusion
Summarize task answers and provide final recommendation to producers.

## Memo (1–2 pages)
Audience: DWTS producers.  
Include:
- Summary of findings.
- Recommended voting rule and rationale.
- Expected impact on fairness and fan engagement.
