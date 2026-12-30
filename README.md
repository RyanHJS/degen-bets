# degen bets

degen bets is a project for learning how to forecast NBA games and test those forecasts against later results. Start by asking how many possessions each team will get, what each possession is worth, and how much the final score could vary.

## Open the forecast lab

From the repository root, run:

```sh
python3 serve-board.py --port 8765
```

Open `http://127.0.0.1:8765/` in your browser. The server listens on this computer only and serves the dedicated `board/` directory. Stop it with **Ctrl+C**. Use another port if 8765 is already in use. This command needs only Python's standard library.

The lab presents the saved V1 research and interactive forecast exercises. Read each result's input timing, sample size, and limitations. Saved study findings do not establish a repeatable betting edge.

The [learning notebooks](board/experiments/index.html) contain fictional, self-contained examples with inline comments, saved charts, static previews, and runnable downloads. The [notebook reproduction guide](board/experiments/README.md) lists the optional Python dependencies. The [V1 research findings](docs/forecast-lab-research.md) distinguish imitation, real winners, and evaluation limitations.

## Generate a fresh local forecast report

A fresh clone can open the notebook previews immediately. The report link opens a generation guide until you build local outputs. Provider captures and generated forecasts are excluded from Git.

Use Python 3.11, then follow the [acquisition and forecast commands](scripts/README.md). The fetch command can acquire public score history without private input files, credentials, or API keys. Store each new acquisition outside `board/` in its own new directory. Generation writes the report, paired score draws, and calibration diagnostics under `board/data/`. The server serves that dedicated public directory and the notebooks, without exposing snapshot folders.

The example commands use a frozen December 30, 2026 cutoff. For a later slate, change both the cutoff and requested dates. Fetching after a game's tip cannot recover an original pregame quote. Preserve an acquired snapshot to reproduce its inputs later.

## Read the original lessons

Double-click [frontend/index.html](frontend/index.html) in your local checkout to open the lessons offline. Keep `style.css` beside it. Use Contents to jump to a lesson and expand each exercise to see the answer.

You can work through the original lessons with a calculator, with $0 in subscriptions and no model training.

## Reading order

1. [Build plan](docs/plan.md) · What should the dashboard show, and which pieces depend on each other?
2. [Formula and simulation](docs/formula.md) · How do two expected scores become a win probability?
3. [Supervised forecasts](docs/supervised.md) · How would you test a pretrained model against a simple baseline?
4. [Prediction ledger](docs/ledger.md) · What do you need to save before tipoff to score a forecast fairly?
5. [Agreement](docs/agreement.md) · When do two forecasts support the same side, and when should the system pass?
