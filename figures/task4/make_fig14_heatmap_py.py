import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
RESULTS = BASE / "results" / "task4"
OUT = BASE / "figures" / "task4"
OUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(RESULTS / "season_cv.csv").sort_values("season")
metrics = ["rmse_judge", "rmse_fan", "elim_consistency_judge", "elim_consistency_fan"]
Z = df[metrics]
Z = (Z - Z.mean()) / Z.std(ddof=0)

fig, ax = plt.subplots(figsize=(6.4, 4.6), dpi=150)
im = ax.imshow(Z.values, aspect="auto", cmap="RdBu_r", vmin=-2.5, vmax=2.5)

ax.set_yticks(np.arange(len(df)))
ax.set_yticklabels(df["season"].astype(int))
ax.set_xticks(np.arange(len(metrics)))
ax.set_xticklabels(["RMSE-J (↓)", "RMSE-F (↓)", "EC-J (↑)", "EC-F (↑)"], rotation=25, ha="right")
ax.set_ylabel("Season")
ax.set_title("Season-blocked Validation: RMSE and Elimination Consistency")

# separator between RMSE and EC columns
ax.axvline(1.5, color="black", lw=0.8)

# thin white gridlines between cells
ax.set_xticks(np.arange(-0.5, len(metrics), 1), minor=True)
ax.set_yticks(np.arange(-0.5, len(df), 1), minor=True)
ax.grid(which="minor", color="white", linestyle="-", linewidth=0.6)
ax.tick_params(which="minor", bottom=False, left=False)

cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
cbar.set_label("standardized metric (z)")

fig.tight_layout()
fig.savefig(OUT / "Fig14_season_cv_heatmap.png", dpi=300)
fig.savefig(OUT / "Fig14_season_cv_heatmap.pdf")
plt.close(fig)
