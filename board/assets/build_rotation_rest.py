#!/usr/bin/env python3
"""Rebuild the self-contained fictional rotation and rest teaching notebook."""
from pathlib import Path
import nbformat
from nbclient import NotebookClient
from nbconvert import HTMLExporter

ROOT = Path(__file__).resolve().parent
cells = [
('md', '''# What changes when a starter cannot play?

This lesson uses **fictional players, ratings, minutes and rest effects**. It does not describe an NBA roster, injury report or betting opportunity. It makes the assumptions editable instead of hiding them inside a score.

Open this notebook in Jupyter and choose **Run → Run All Cells**. Edit the settings cell, then run all cells again. You need Python, NumPy, pandas and Matplotlib. No files, accounts or network calls are used.

We will keep **V1 fixed at 114–110**, remove a fictional starter's 32 minutes, give those minutes to replacements, and compare a hypothetical V2. Both rotations must still add up to **240 player minutes**: five players × 48 regulation minutes. Overtime is outside this lesson.'''),
('code', '''import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

# EDIT THIS CELL. These are teaching assumptions, not measured player values.
# Keep V1 unchanged. Only V2 uses the scenario settings below.
scenario_starter_minutes = 0
replacement_minutes = {
    "Bench A": 32,  # Was 24. Receives eight minutes.
    "Bench B": 28,  # Was 20. Receives eight minutes.
    "Bench C": 24,  # Was 16. Receives eight minutes.
    "Bench D": 16,  # Was 12. Receives four minutes.
    "Bench E": 12,  # Was 8. Receives four minutes.
}
scenario_pace = 100.0       # Possessions per team. Try 102 after the first run.
home_back_to_back = True   # Try False to isolate the minutes effect.
home_rest_offense = -1.0   # Hypothetical points scored per 100 possessions.
home_rest_defense = 0.5    # Hypothetical extra points allowed per 100 possessions.
seed = 42                 # Repeatable teaching draws, not a prediction.
draws = 5000

# A normal regulation rotation. Every row below is fictional.
rotation = pd.DataFrame({
    "player": ["Starter A", "Starter B", "Starter C", "Starter D", "Starter E",
               "Bench A", "Bench B", "Bench C", "Bench D", "Bench E"],
    "baseline_minutes": [32, 34, 33, 31, 30, 24, 20, 16, 12, 8],
    # Impact if this player replaced a neutral player for all 48 minutes.
    # Positive offense adds points per 100; positive defense PREVENTS points per 100.
    "offense_impact_per100": [6, 2, 1, 0, 0, 0.5, -1, -2, -3, -3],
    "defense_prevented_per100": [2, 1, 1, 0, 0, 0, 0, -0.5, -1, -1],
}).set_index("player")'''),
('md', '''## Allocate the absent starter's minutes

Zero minutes means unavailable **in this scenario only**. We do not set a missing or unknown real player's minutes to zero.

The starter loses 32 minutes. The replacements gain 8 + 8 + 8 + 4 + 4 = 32. Everyone else keeps the baseline allocation. Allocating zero minutes to the starter without filling the rotation would incorrectly shrink the game.

The guard below checks a real modeling constraint, not whether a forecast is accurate. To simulate a shorter starter appearance, adjust the replacement allocations so the total still equals 240.'''),
('code', '''rotation["scenario_minutes"] = rotation["baseline_minutes"].copy()
rotation.loc["Starter A", "scenario_minutes"] = scenario_starter_minutes
for player, minutes in replacement_minutes.items():
    if player not in rotation.index:
        raise ValueError(f"Unknown replacement player: {player}")
    rotation.loc[player, "scenario_minutes"] = minutes

# These constraints help you catch an impossible rotation before forecasting.
for column in ["baseline_minutes", "scenario_minutes"]:
    if not rotation[column].between(0, 48).all():
        raise ValueError("Each player must have between zero and 48 minutes.")
    if not np.isclose(rotation[column].sum(), 240):
        raise ValueError(f"{column} totals {rotation[column].sum()}; allocate exactly 240 minutes.")
if scenario_pace <= 0 or draws < 1:
    raise ValueError("Pace and draw count must be positive.")

rotation["minutes_change"] = rotation["scenario_minutes"] - rotation["baseline_minutes"]
display(rotation)
print("Baseline player minutes:", rotation.baseline_minutes.sum())
print("Scenario player minutes:", rotation.scenario_minutes.sum())'''),
('md', '''## Convert minutes into efficiency changes

Do not add a player's scoring average to the team score. The player's points already belong to that team. Here, the **change in minutes × assumed impact / 48** changes the team's baseline efficiency. These are net team impacts relative to a neutral replacement, not personal scoring rates.

For Starter A, losing 32 minutes at an assumed +6 offensive impact contributes **−32 × 6 / 48 = −4 points per 100 possessions**. The replacements' changes also count. Add all rows to get about **−4.917 offensive points per 100** and **−1.583 defensive points prevented per 100**. Negative prevention means the opponent scores more.

This linear example omits lineup interactions, fatigue, role changes and uncertainty in the impact estimates. It teaches the accounting; it does not validate the assumptions.'''),
('code', '''offense_change = (rotation.minutes_change * rotation.offense_impact_per100 / 48).sum()
defense_prevented_change = (rotation.minutes_change * rotation.defense_prevented_per100 / 48).sum()

# Frozen V1 is a saved baseline. It does not change when scenario settings change.
v1_home = 114.0
v1_away = 110.0
v1_pace = 100.0

# Rest effects apply only when this scenario says the home team is on a back-to-back.
# Days of rest are an input; the size and direction of the effect need evidence.
rest_offense = home_rest_offense if home_back_to_back else 0.0
rest_allowed = home_rest_defense if home_back_to_back else 0.0
v2_home_rating = 114.0 + offense_change + rest_offense
v2_away_rating = 110.0 - defense_prevented_change + rest_allowed
v2_home = scenario_pace * v2_home_rating / 100
v2_away = scenario_pace * v2_away_rating / 100

comparison = pd.DataFrame([
    {"version": "V1 frozen baseline", "pace": v1_pace, "home_score": v1_home,
     "away_score": v1_away, "home_margin": v1_home-v1_away, "total": v1_home+v1_away},
    {"version": "V2 hypothetical scenario", "pace": scenario_pace, "home_score": v2_home,
     "away_score": v2_away, "home_margin": v2_home-v2_away, "total": v2_home+v2_away},
]).set_index("version")
display(comparison.round(3))
print(f"Rotation offense change: {offense_change:+.3f} points per 100 possessions")
print(f"Rotation defensive prevention change: {defense_prevented_change:+.3f} per 100")
print(f"Rest-only offense adjustment: {rest_offense:+.1f} per 100")
print(f"Rest-only extra opponent scoring: {rest_allowed:+.1f} per 100")'''),
('md', '''## Expected scores are not final scores

The default scenario gives V1 **114–110** and V2 about **108.083–112.083**. V1's home margin is +4; V2's is −4. V1 is preserved, not retroactively rewritten.

An expected score is the center of possible outcomes. We now add **invented** shared and separate normal errors to both versions. Reusing the same errors isolates the changed assumptions. This does not calibrate either version. Fractional scores and the absence of overtime mean the event below is called “home outscores away,” not an NBA moneyline settlement probability.'''),
('code', '''rng = np.random.default_rng(seed)
shared_error = rng.normal(0, 7, draws)
home_error = shared_error + rng.normal(0, 10, draws)
away_error = shared_error + rng.normal(0, 10, draws)
v1_margin = (v1_home + home_error) - (v1_away + away_error)
v2_margin = (v2_home + home_error) - (v2_away + away_error)

frequencies = pd.DataFrame({
    "V1 frozen": [np.mean(v1_margin > 0)],
    "V2 hypothetical": [np.mean(v2_margin > 0)],
}, index=["Fraction of invented draws where home outscores away"])
display(frequencies.round(3))

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
comparison[["home_score", "away_score"]].plot.bar(
    ax=axes[0], color=["#4c7851", "#a18bc2"], rot=15)
axes[0].set(ylabel="Expected points", title="V1 stays fixed; V2 changes")
axes[0].legend(["Home", "Away"])
axes[1].hist(v1_margin, bins=35, alpha=0.6, color="#4c7851", label="V1 frozen")
axes[1].hist(v2_margin, bins=35, alpha=0.6, color="#a18bc2", label="V2 hypothetical")
axes[1].axvline(0, color="#333333", linestyle="--", linewidth=1)
axes[1].set(xlabel="Home score minus away score", ylabel="Invented draws",
            title="Same errors, different score centers")
axes[1].legend()
fig.tight_layout()
plt.show()'''),
('md', '''## Try one change at a time

1. Turn `home_back_to_back` off. The default V2 becomes about **109.083–111.583**. V1 stays 114–110.
2. Restore the back-to-back setting. Change only `scenario_pace` to 102. Both V2 scores rise 2%; the pace change does not affect V1.
3. Restore pace to 100. Give Starter A 16 minutes, and set replacement minutes to 28, 24, 20, 14 and 10. Both rotations still total 240. Compare the smaller rotation effect.
4. Set the scenario starter to 32, replacements to their baseline values 24, 20, 16, 12 and 8, and turn the back-to-back flag off. With pace 100, V2 should match V1.

A real injury-aware model would need timestamped availability, expected minutes, replacement roles, credible offense and defense impacts, schedule context and validation on later games. A forecast issued before an absence is known and one issued afterward are different records. Save both with their own cutoff. **Do not promote a hypothetical V2 because the example moves in an appealing direction.**'''),
]
notebook = nbformat.v4.new_notebook(
    cells=[nbformat.v4.new_markdown_cell(text) if kind == 'md' else nbformat.v4.new_code_cell(text)
           for kind, text in cells],
    metadata={'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}})
NotebookClient(notebook, timeout=120, kernel_name='python3').execute(cwd=str(ROOT))
nbformat.write(notebook, ROOT / 'rotation_rest.ipynb')
body, _ = HTMLExporter(template_name='basic').from_notebook_node(notebook)
body = body.replace('alt="No description has been provided for this image"',
                    'alt="Expected home and away scores for a frozen baseline and fictional absence scenario, with overlapping simulated margin histograms."')
page = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Rotation and rest sensitivity | Forecast lab</title>
<style>body{max-width:1000px;margin:32px auto;padding:0 20px;font:17px/1.6 system-ui;background:#f6f4ed;color:#18231e}pre{overflow:auto;padding:16px;background:#fff;max-width:100%;box-sizing:border-box}img{max-width:100%}table{border-collapse:collapse;display:block;max-width:100%;overflow-x:auto}.output_html,.output_subarea,.output_area,.text_cell_render{min-width:0;max-width:100%;overflow-x:auto}td,th{padding:8px;border:1px solid #bcc8bf}a{color:#145c42}</style>
<nav><a href="../index.html">Forecast lab</a> · <a href="../experiments/index.html">All lessons</a> · <a href="rotation_rest.ipynb" download>Download runnable notebook</a></nav><p>This is a saved preview. Download the notebook and run its cells in Jupyter to edit the assumptions. Every player and effect is fictional.</p>''' + body + '</html>'
(ROOT / 'rotation_rest.html').write_text(page)
print('Executed and rendered rotation_rest; all cells completed.')
for cell in notebook.cells:
    for output in cell.get('outputs', []):
        if output.output_type == 'stream':
            print(output.text)
