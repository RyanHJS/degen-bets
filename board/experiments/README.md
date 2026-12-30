# Reproduce the teaching notebooks

Use an existing Python environment with Jupyter, NumPy, pandas, Matplotlib, nbformat, nbclient, and nbconvert. The Python 3 notebook kernel must have NumPy, pandas, and Matplotlib.

From the repository root, run:

```sh
python3 board/experiments/build_lessons.py
```

The command executes both notebooks and rebuilds their HTML previews. It replaces generated lesson outputs. Preserve your edited notebook under another name before you rebuild. The builder is the source for the published lesson cells.

Open `score_scenarios.ipynb` or `learn_forecast_fit.ipynb` in Jupyter to change a setting. Choose **Run > Run All Cells** after each change.

All inputs are fictional and created in the notebook. No source capture, private research file, account, API key, or network request is required. The lessons adapt the concepts of an earlier local score simulation and chronological fit study. They do not reproduce their third-party records or historical forecasts.

The static HTML previews contain saved code, tables, and charts. They cannot rerun Python. Download the notebook to calculate a new result.
