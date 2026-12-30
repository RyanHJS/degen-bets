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
    descriptions = {
        "score_scenarios": "Histograms of invented home margin and combined score across paired scenarios.",
        "learn_forecast_fit": "Scatterplot of predicted versus actual margins on later fictional holdout games.",
        "pricing_and_risk": "Mean net return per unit stake for the fictional straight bets and mixed parlay.",
    }
    body = body.replace('alt="No description has been provided for this image"',
                        f'alt="{descriptions[name]}"')
    page = f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{name.replace('_', ' ')} | Forecast lab</title>
<style>body{{max-width:1000px;margin:32px auto;padding:0 20px;font:17px/1.6 system-ui;background:#f6f4ed;color:#18231e}}pre{{overflow:auto;padding:16px;background:#fff}}img{{max-width:100%}}table{{border-collapse:collapse;display:block;max-width:100%;overflow-x:auto}}.output_html,.output_subarea,.output_area,.text_cell_render{{min-width:0;max-width:100%;overflow-x:auto}}pre{{max-width:100%;box-sizing:border-box}}td,th{{padding:8px;border:1px solid #bcc8bf}}a{{color:#145c42}}</style>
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

lesson("pricing_and_risk", [
    ("md", """# Price a straight bet and a mixed parlay

Use integer paired scores to count wins, losses, and spread pushes. Compare a model estimate with the price you can actually obtain. Then combine different games into a mixed moneyline and spread parlay.

By default, every score and quote below is fictional. **The default prices are not Bet365 quotes.** The editable cell is a place to type a dated Bet365 quote yourself. This notebook does not contact a bookmaker or place a wager. Run all cells after each edit. The modeled returns depend on invented outcomes and assumed settlement rules."""),
    ("code", """import itertools
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display

# EDIT ONLY THIS CELL. Replace fictional prices with your own dated quote.
odds_format = 'american'    # Choose 'american' or 'decimal' for every price.
quote_note = 'Fictional practice prices; no live Bet365 quote entered'
stake = 10.0                # Maximum loss for this one ticket, in currency units.
bankroll = 1000.0           # Used only to display the fraction at risk.
quotes = {
    'Game A': {'home_moneyline': -150, 'home_spread': -3.0, 'home_spread_odds': -110},
    'Game B': {'home_moneyline': -125, 'home_spread': -3.0, 'home_spread_odds': -110},
}
# One selection per game. A spread selection uses that game's home_spread.
parlay_legs = [('Game A', 'moneyline'), ('Game B', 'spread')]
use_local_games = False    # Keep False for the reproducible fictional lesson.
local_games_path = '../data/games.json'  # Relative to this notebook's directory.
local_game_ids = {'Game A': '', 'Game B': ''}  # Enter two DIFFERENT IDs from local JSON.
# Decimal equivalents for practice: -150 = 1.6666667; -125 = 1.8; -110 = 1.9090909.
"""),
    ("md", """## Keep the game scores paired

Each row below is one fictional final score. The home and away scores on that row belong together. These final scores have no ties. A home spread of -3 means the home side must win by more than three points. A three-point home win pushes that spread.

This exercise assumes a straight push refunds the stake. A pushed parlay leg contributes a return factor of 1, reducing the ticket to the other legs. An all-push ticket refunds the stake. Check the actual market and ticket's current settlement terms before using a quote. Void legs, overtime inclusion, and promotions can change settlement."""),
    ("code", """# Each list has ten equally weighted fictional outcomes for ONE game.
scores = {
    'Game A': pd.DataFrame({'home': [108,105,104,103,101,98,96,106,102,109],
                            'away': [100]*10}),
    'Game B': pd.DataFrame({'home': [107,104,103,102,101,99,97,106,105,98],
                            'away': [100]*10}),
}
if use_local_games:
    import json
    from pathlib import Path
    local = json.loads(Path(local_games_path).read_text())
    available = {str(game['id']): game for game in local['games']}
    display(pd.DataFrame([{'id': key, 'date': value['date'],
        'home': value['home']['code'], 'away': value['away']['code']}
        for key, value in available.items()]))
    selected_ids = list(local_game_ids.values())
    if len(selected_ids) != len(set(selected_ids)) or any(key not in available for key in selected_ids):
        raise ValueError('Enter two distinct available game IDs in the settings cell')
    scores = {}
    for alias, game_id in local_game_ids.items():
        game = available[game_id]
        if game['v1']['status'] != 'available':
            raise ValueError('The selected game has no available V1 model')
        paired = np.asarray(game['v1']['samples'], dtype=float)
        if paired.ndim != 2 or paired.shape[1] != 2 or len(paired) == 0:
            raise ValueError('Expected nonempty paired home/away score rows')
        if not np.isfinite(paired).all() or not np.equal(paired, np.round(paired)).all():
            raise ValueError('Expected finite integer settled score pairs')
        scores[alias] = pd.DataFrame(paired, columns=['home', 'away'])
        print(alias, game['home']['code'], 'vs', game['away']['code'],
              '| input cutoff', local.get('asOf'), '| model', game['v1'].get('kind'))
    print('Loaded local model draws. Manually entered prices are separate from stored source quotes.')
for game, outcomes in scores.items():
    print(game)
    display(outcomes.assign(home_margin=outcomes.home-outcomes.away).head(10))
print(quote_note)"""),
    ("md", """## Convert the price and count straight returns

Decimal odds include your returned stake. For American odds +a, decimal odds are 1 + a/100. For negative American odds -a, decimal odds are 1 + 100/a.

For win fraction w, loss fraction l, push fraction u, and decimal odds d, mean net return per unit stake is **w × (d - 1) - l**. A push earns zero net return. The break-even win rate among decided bets is **1/d**. Compare that rate with **w/(w+l)**. When pushes exist, comparing the unconditional win fraction w directly with 1/d would use different denominators."""),
    ("code", """if odds_format not in {'american', 'decimal'}:
    raise ValueError('Choose american or decimal odds')
if not np.isfinite(stake) or not np.isfinite(bankroll) or stake <= 0 or bankroll <= 0:
    raise ValueError('Stake and bankroll must be finite positive numbers')

def decimal_price(price):
    if not np.isfinite(price):
        raise ValueError('Every price must be finite')
    if odds_format == 'decimal':
        if price <= 1:
            raise ValueError('Decimal prices must exceed 1')
        return float(price)
    if abs(price) < 100:
        raise ValueError('Use American odds with absolute value at least 100')
    return 1 + (price / 100 if price > 0 else 100 / abs(price))

factors = {}
straight_rows = []
for game, outcomes in scores.items():
    margin = (outcomes.home - outcomes.away).to_numpy()
    for market in ['moneyline', 'spread']:
        line = 0.0 if market == 'moneyline' else quotes[game]['home_spread']
        price_key = 'home_moneyline' if market == 'moneyline' else 'home_spread_odds'
        d = decimal_price(quotes[game][price_key])
        adjusted = margin + line
        # Return factors include the stake: win=d, push=1, loss=0.
        factor = np.where(adjusted > 0, d, np.where(adjusted == 0, 1.0, 0.0))
        factors[(game, market)] = factor
        w, l, u = [(adjusted > 0).mean(), (adjusted < 0).mean(), (adjusted == 0).mean()]
        ev = w * (d - 1) - l
        straight_rows.append({'selection': game+' home '+market, 'decimal_odds': d,
            'win_fraction': w, 'loss_fraction': l, 'push_fraction': u,
            'decided_win_fraction': w/(w+l) if w+l else np.nan,
            'break_even_decided': 1/d, 'net_per_unit': ev,
            'practice_decision': 'Pass at this price' if ev <= 0 else 'Positive toy EV; validate inputs'})
straight_table = pd.DataFrame(straight_rows)
display(straight_table.round(4))"""),
    ("md", """## A favorite can be too expensive

The 57.66% estimate below is a **frozen draft estimate, not a calibrated probability**. The -371 price is an illustrative comparison supplied for this exercise, **not a Bet365 quote**. The higher chance of winning does not by itself justify the price. This example should say pass because its estimated net return is negative. A positive draft result would still require calibrated probabilities, current inputs, and a verified price."""),
    ("code", """draft_probability = 0.5766
illustrative_decimal = 1 + 100 / 371  # Fixed example, independent of the editable quote format.
break_even = 1 / illustrative_decimal
draft_ev = draft_probability * (illustrative_decimal - 1) - (1 - draft_probability)
display(pd.DataFrame([{'frozen_draft_probability': draft_probability,
                       'illustrative_american_odds': -371,
                       'break_even_probability': break_even,
                       'estimated_net_per_unit': draft_ev,
                       'decision': 'Pass at this illustrative price'}]).round(4))"""),
    ("md", """## Combine different games and retain pushes

The default ticket combines a Game A home moneyline with a Game B home spread. A game may appear only once. The notebook rejects duplicate-game selections because multiplying marginals from one game would discard dependence.

We collapse each leg into weighted win, push, and loss states, then enumerate the combinations of those states. Two legs need at most 3 × 3 states, even with 5,000 draws per game. This gives an **independence assumption between different games**, not evidence that those games are independent. Shared injuries, news, and model errors can create dependence. Within each game, both scores stay on their original row.

For each combined scenario, multiply the legs' return factors. If Game B pushes while Game A wins, the ticket returns only the Game A decimal factor. A losing leg makes the return zero. Multiplying the listed decimal odds assumes ordinary independent-game pricing with no boost, fee, limit, tax, or bookmaker adjustment. Use the offered ticket price and actual settlement terms for a real comparison."""),
    ("code", """games_selected = [game for game, market in parlay_legs]
if len(games_selected) != len(set(games_selected)):
    raise ValueError('Choose at most one leg per game')
if not parlay_legs:
    raise ValueError('Choose at least one leg')
if any(leg not in factors for leg in parlay_legs):
    raise ValueError('Choose a known game and moneyline or spread market')

# Collapse outcomes first. Never materialize 5,000 by 5,000 score combinations.
state_sets = []
for leg in parlay_legs:
    values, counts = np.unique(factors[leg], return_counts=True)
    state_sets.append(list(zip(values, counts / len(factors[leg]))))
combinations = list(itertools.product(*state_sets))
returns = np.array([np.prod([state[0] for state in row]) for row in combinations])
weights = np.array([np.prod([state[1] for state in row]) for row in combinations])
net = returns - 1.0
parlay_ev = float(weights @ net)
display(pd.DataFrame([{'ticket': ' + '.join(g+' '+m for g,m in parlay_legs),
    'settlement_state_combinations': len(net), 'net_per_unit': parlay_ev,
    'mean_net_at_stake': stake*parlay_ev, 'maximum_loss': stake,
    'bankroll_fraction_at_risk': stake/bankroll,
    'fraction_losing_full_stake': weights[returns == 0].sum()}]).round(4))
display(pd.Series(weights, index=returns).groupby(level=0).sum().sort_index()
        .rename_axis('Return factor including stake').rename('Fraction of combinations').to_frame())
chart = straight_table.set_index('selection').net_per_unit.copy()
chart.loc['Selected mixed parlay'] = parlay_ev
chart.plot.barh(color=['#267355' if value > 0 else '#a13c32' for value in chart], figsize=(9,4))
plt.axvline(0, color='black', linewidth=0.8)
plt.xlabel('Mean net return per unit stake under fictional outcomes')
plt.tight_layout()
plt.show()"""),
    ("md", """## Use locally generated model draws

After you generate the report, open this notebook from `board/experiments/` in Jupyter. Keep `local_games_path` at `../data/games.json`, or point it to your own local generated file. Set `use_local_games` to `True` and enter two different IDs in `local_game_ids`. The JSON report lists the IDs. If an ID is missing, the notebook prints the available IDs and stops. Type your own dated Bet365 prices and home spreads in the same settings cell. The loaded model draws do not replace those manual prices.

Local model probabilities remain draft research estimates. Review their cutoff, residual method, injuries, missing minutes, and calibration limits in the report. A saved quote from another provider is not a current Bet365 quote. Run locally with your chosen data and retain that run privately. The published notebook deliberately keeps synthetic defaults and outputs.

## Practice the pass decision

1. Change only a price. Outcomes stay fixed, but estimated EV and the pass decision can change.
2. Change the Game B spread to -3.5. The former pushes become losses. Recheck both the straight and the ticket.
3. Choose decimal odds and convert every price in the settings cell. The return calculation should agree apart from rounding.
4. Repeat a game in `parlay_legs`. The calculation should refuse the ticket.

A negative estimated EV is a price-sensitive reason to pass within this model. An uncertain, stale, or uncalibrated probability is also a reason to withhold a real recommendation even when the displayed toy EV is positive. Increasing a stake cannot repair a negative EV. The maximum loss shown is for one ticket. Concurrent tickets can share exposure and lose together."""),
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
