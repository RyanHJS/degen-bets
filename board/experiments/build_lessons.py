#!/usr/bin/env python3
"""Rebuild executed teaching notebooks and standalone HTML previews."""

from pathlib import Path
import nbformat
from nbclient import NotebookClient
from nbconvert import HTMLExporter

ROOT = Path(__file__).resolve().parent


def lesson(name, cells):
    notebook = nbformat.v4.new_notebook(
        cells=[nbformat.v4.new_markdown_cell(text) if kind == "md"
               else nbformat.v4.new_code_cell(text) for kind, text in cells],
        metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
    )
    NotebookClient(notebook, timeout=120, kernel_name="python3").execute(cwd=str(ROOT))
    nbformat.write(notebook, ROOT / f"{name}.ipynb")
    body, _ = HTMLExporter(template_name="basic").from_notebook_node(notebook)
    page = f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{name.replace('_', ' ')} | Forecast lab</title>
<style>body{{max-width:1000px;margin:32px auto;padding:0 20px;font:17px/1.6 system-ui;background:#f6f4ed;color:#18231e}}pre{{overflow:auto;padding:16px;background:#fff}}img{{max-width:100%}}table{{border-collapse:collapse}}td,th{{padding:8px;border:1px solid #bcc8bf}}a{{color:#145c42}}</style>
<nav><a href="index.html">All lessons</a> · <a href="../index.html">Forecast lab</a> · <a download href="{name}.ipynb">Download runnable notebook</a></nav>
<p>This is a saved preview. Download the notebook and run its cells in Jupyter to change the calculations.</p>{body}</html>'''
    (ROOT / f"{name}.html").write_text(page)
    print(f"Executed and rendered {name}")


lesson("score_scenarios", [
    ("md", """# Simulate paired scores

Build expected scores, draw invented game scenarios, and inspect the margin and total. Every input is fictional. No real teams, vendor records, network calls, or files are needed.

Open this notebook in Jupyter. Choose **Run > Run All Cells**. After you edit a setting, run all cells again. The saved output is an example of a complete run. These scenario frequencies are not calibrated NBA probabilities."""),
    ("code", """import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

# Change one setting, then run all cells again.
seed = 42
draws = 5000
pace = 100.0              # Invented possessions per team.
home_offense = 116.0      # Points scored per 100 possessions.
away_defense = 112.0      # Points allowed per 100 possessions.
away_offense = 110.0
home_defense = 108.0
shared_sd = 8.0           # A common game effect, in points.
team_sd = 10.0            # Separate team variation, in points.
if draws < 1 or pace <= 0 or min(shared_sd, team_sd) < 0:
    raise ValueError('Use positive draws and pace, and nonnegative error sizes')"""),
    ("md", """## Calculate the baseline

Average each team's offense with the other team's defense. Multiply by possessions and divide by 100. The default worked example is home 114, away 109, a five-point home margin, and 223 total points. This exercise omits home advantage, injuries, rest, and overtime."""),
    ("code", """# Keep the units visible: possessions times points per 100 possessions.
home_mean = pace * (home_offense + away_defense) / 200
away_mean = pace * (away_offense + home_defense) / 200
display(pd.DataFrame([{'home': home_mean, 'away': away_mean,
                       'home_margin': home_mean - away_mean,
                       'total': home_mean + away_mean}]))"""),
    ("md", """## Keep each hypothetical game on one row

A shared error moves both scores together. Separate errors let the teams move apart. Scores stay decimal values. Normal errors can produce unrealistic extremes, so this is a lesson about assumptions rather than a production scoring model."""),
    ("code", """rng = np.random.default_rng(seed)  # Resetting the seed repeats the draws.
shared = rng.normal(0, shared_sd, draws)
home_error = rng.normal(0, team_sd, draws)
away_error = rng.normal(0, team_sd, draws)
scenarios = pd.DataFrame({'home': home_mean + shared + home_error,
                          'away': away_mean + shared + away_error})
# Both calculations use the same row, preserving the score pairing.
scenarios['margin'] = scenarios.home - scenarios.away
scenarios['total'] = scenarios.home + scenarios.away
display(scenarios.head().round(2))
display(pd.Series({'home scores more': (scenarios.margin > 0).mean(),
                   'away scores more': (scenarios.margin < 0).mean(),
                   'equal scores': (scenarios.margin == 0).mean()},
                  name='Fraction of invented scenarios').to_frame())"""),
    ("code", """fig, axes = plt.subplots(1, 2, figsize=(11, 4))
for ax, column in zip(axes, ['margin', 'total']):
    ax.hist(scenarios[column], bins=35, color='#267355')
    ax.set(xlabel=column + ' in points', ylabel='Scenario count')
fig.suptitle('Invented paired score scenarios')
plt.tight_layout()
plt.show()"""),
    ("md", """## Change an assumption

1. Set both error sizes to zero. Every row should equal the baseline.
2. Restore the defaults. Double only `shared_sd`. With the same seed, margins should stay the same while totals spread out.
3. Increase pace to 105. Both expected scores should rise by 5%.

The shared term cancels in subtraction and doubles in addition. More draws reduce sampling noise. More draws cannot validate the invented input rates or error sizes.

This lesson retains the paired-score teaching structure of the earlier local score notebook. All numeric inputs and team labels here are new fictional examples."""),
])

lesson("learn_forecast_fit", [
    ("md", """# Fit a forecast and preserve a holdout

Learn how validation chooses a setting and how a later holdout measures the chosen model. This self-contained lesson generates fictional games. It contains no saved provider records or research CSVs. It illustrates the earlier local fit study's chronological evaluation ideas without reproducing its private inputs or results.

Run all cells in order. You need Python, NumPy, pandas, Matplotlib, and Jupyter. A historical model score is not evidence of a profitable future strategy."""),
    ("code", """import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

# This fixed seed creates fictional rows in chronological order.
rng = np.random.default_rng(17)
n = 120
independent_margin = rng.normal(0, 8, n)
market_margin = independent_margin + rng.normal(0, 5, n)
actual_margin = 0.7 * independent_margin + 0.3 * market_margin + rng.normal(0, 11, n)
games = pd.DataFrame({'day': np.arange(1, n + 1),
                      'independent_margin': independent_margin,
                      'market_margin': market_margin,
                      'actual_margin': actual_margin})
# Fix the split before selection. No random shuffle crosses the time boundary.
train = games.iloc[:60].copy()
validation = games.iloc[60:90].copy()
holdout = games.iloc[90:].copy()
display(pd.DataFrame({'period': ['train', 'validation', 'holdout'],
                       'first_day': [1, 61, 91], 'last_day': [60, 90, 120],
                       'games': [60, 30, 30]}))"""),
    ("md", """## Fit only on the training period

Each row has two inputs, independent home margin and market home margin. The target is actual home margin. Positive margins mean the home side scores more.

Ridge regression fits an intercept and coefficients. Its penalty shrinks the input coefficients, while the intercept stays unpenalized. Training means and scales are reused later. Validation and holdout rows never set those values."""),
    ("code", """features = ['independent_margin', 'market_margin']
means = train[features].mean().to_numpy()
scales = train[features].std(ddof=0).to_numpy()

def design(rows):
    # Reuse training statistics instead of learning from future rows.
    standardized = (rows[features].to_numpy() - means) / scales
    return np.column_stack([np.ones(len(rows)), standardized])

x_train = design(train)
y_train = train.actual_margin.to_numpy()
penalty = np.diag([0.0, 1.0, 1.0])
candidates = []
coefficients = {}
for alpha in [0.1, 1.0, 10.0, 100.0]:
    beta = np.linalg.solve(x_train.T @ x_train + alpha * penalty,
                           x_train.T @ y_train)
    coefficients[alpha] = beta
    predicted = design(validation) @ beta
    candidates.append({'alpha': alpha,
                       'validation_mae': np.mean(np.abs(predicted - validation.actual_margin))})
comparison = pd.DataFrame(candidates).sort_values(['validation_mae', 'alpha'])
chosen_alpha = float(comparison.iloc[0].alpha)
chosen_beta = coefficients[chosen_alpha]
display(comparison)
print('Selected penalty using validation only:', chosen_alpha)"""),
    ("md", """## Evaluate the frozen choice on later games

Mean absolute error measures how far the predicted margin is from the final margin in points. Winner accuracy counts matching margin signs. Compare models on the same games, and show the denominator. Selecting again after reading this holdout would turn it into another validation period."""),
    ("code", """model_margin = design(holdout) @ chosen_beta
rows = []
for name, prediction in [('Selected ridge', model_margin),
                          ('Market input', holdout.market_margin.to_numpy()),
                          ('Independent input', holdout.independent_margin.to_numpy())]:
    actual = holdout.actual_margin.to_numpy()
    correct = int(((prediction > 0) == (actual > 0)).sum())
    rows.append({'model': name, 'games': len(actual), 'correct_winners': correct,
                 'winner_accuracy': correct / len(actual),
                 'margin_mae_points': np.mean(np.abs(prediction - actual))})
display(pd.DataFrame(rows).round(3))
plt.figure(figsize=(8, 4))
plt.scatter(holdout.actual_margin, model_margin, color='#267355')
plt.axhline(0, color='gray', linewidth=0.6)
plt.axvline(0, color='gray', linewidth=0.6)
plt.xlabel('Fictional actual home margin')
plt.ylabel('Predicted home margin')
plt.title('Later fictional games, after the choice is frozen')
plt.tight_layout()
plt.show()"""),
    ("md", """## Inspect the coefficients and limits

The coefficients below use original point units. Correlated inputs make them unsuitable for causal claims. Try a new seed only as a new experiment with its own recorded selection. Do not keep only the seed that looks strongest.

This toy dataset gives every feature in advance. A real workflow must also prove that each injury, line, player statistic, and result was available before its forecast. It must preserve the original forecast and score it after the game. A fit to a provider's forecast measures imitation. A fit to actual results measures a different target. Neither directly measures profit without prices, costs, and a prespecified staking rule."""),
    ("code", """# Convert standardized coefficients into points per input point.
raw = chosen_beta[1:] / scales
intercept = chosen_beta[0] - means @ raw
display(pd.Series([intercept, *raw], index=['intercept', *features],
                  name='Coefficient in original units').to_frame())
print('No network requests or external data files were used.')"""),
])
