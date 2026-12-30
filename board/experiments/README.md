# Reproduce the teaching notebooks

Use an existing Python environment with Jupyter, NumPy, pandas, Matplotlib, nbformat, nbclient, and nbconvert. The Python 3 notebook kernel must have NumPy, pandas, and Matplotlib.

From the repository root, run:

```sh
python3 board/experiments/build_lessons.py
```

The command executes all three notebooks and rebuilds their HTML previews. It replaces generated lesson outputs. Preserve your edited notebook under another name before you rebuild. The builder is the source for the published lesson cells.

Open `score_scenarios.ipynb`, `learn_forecast_fit.ipynb`, or `pricing_and_risk.ipynb` in Jupyter to change a setting. Choose **Run > Run All Cells** after each change.

The pricing lesson accepts your manually entered Bet365 American or decimal prices in one settings cell. Its defaults are fictional. It demonstrates straight expected value, spread pushes, and mixed parlays with one leg per game. It assumes independent games and stake refunds for pushed legs. Check the offered ticket price and actual market settlement terms before using a real quote.

To compare your price against locally generated model draws, open the notebook from `board/experiments/`. Set `use_local_games = True`, keep `local_games_path = '../data/games.json'`, and enter two distinct game IDs from the generated JSON in `local_game_ids`. The same settings cell holds your manual prices and spreads. The notebook preserves home/away score pairs, reduces each leg to weighted settlement states, and combines at most nine states for a two-leg ticket. The published notebook retains only fictional default inputs and outputs.

All inputs are fictional and created in the notebook. No source capture, private research file, account, API key, or network request is required. The lessons adapt the concepts of an earlier local score simulation and chronological fit study. They do not reproduce their third-party records or historical forecasts.

The static HTML previews contain saved code, tables, and charts. They cannot rerun Python. Download the notebook to calculate a new result.
