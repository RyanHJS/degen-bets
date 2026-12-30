# Reproduce the NBA board

Run these commands from the repository root. Python 3.11 is the tested runtime; NumPy and pandas versions are pinned to the versions used for this replay. The static server serves `board/`, including notebooks and generated reports under `board/data/`. Keep acquisition directories outside the served repository; raw responses are private local evidence.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
.venv/bin/python scripts/fetch.py --out ../snapshot-NEW --cutoff 2026-12-30 --dates 20261229 20261230 20261231
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/forecast.py build --snapshot ../snapshot-NEW --cutoff 2026-12-30 --dates 2026-12-30 2026-12-31 --output board/data/games.json
python3 serve-board.py
```

Every acquisition requires a **new directory**. Existing snapshots are never replaced. No credentials, accounts or API keys are required. The first command downloads previous and current regular-season NBA scoreboards, filters completed games strictly before the cutoff, normalizes team abbreviations, freezes the requested slates and injury summaries, and records URL, acquisition time and SHA256 for each response. Preseason and non-NBA exhibition teams are excluded. The cutoff refers to the NBA calendar date in America/New_York, rather than UTC date.

For later dates, change both the cutoff and requested dates. A forecast includes only games still scheduled after the source acquisition time. It excludes started, final, postponed and cancelled events, and never treats their after-tip quotes as pregame prices. Fetching an old date later cannot reproduce its original prices. Retain the original snapshot for that purpose.

Historical monthly scoreboards do not reliably include bookmaker prices. Optionally fetch past event summaries for the latest N current-season games. This is sequential with a 0.2-second pause between calls. Existing raw snapshots are retained, and source failures are recorded.

```sh
.venv/bin/python scripts/fetch.py --out ../snapshot-WITH-ODDS --cutoff 2026-12-30 --dates 20261229 20261230 20261231 --historical-odds 500
```

A small live probe with `--historical-odds 2` succeeded for two completed December 29 events. Event summaries expose Draft Kings closing fields but do not establish independently verified pretip quote timestamps. A full season historical-odds refresh has not been run. When historical market lines are absent, the board labels the independent error distribution as a **proxy** for blended centers and leaves market-blend calibration unavailable until enough matching prior errors exist.

For the local reviewed data, the approved prior frozen history can be supplied explicitly. This avoids a full historical quote acquisition while refreshing the current slates and injury reports.

```sh
.venv/bin/python scripts/fetch.py --out ../snapshot-LOCAL-NEW --history ../raw/history.csv --cutoff 2026-12-30 --dates 20261229 20261230 20261231
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/forecast.py build --snapshot ../snapshot-LOCAL-NEW --cutoff 2026-12-30 --output board/data/games.json
```

`--history` is optional. A fresh clone can build its own public score history. ESPN finals refresh completed dates present in the snapshot and fill omitted games, preserving existing historical lines.

## Outputs and model

- `board/data/games.json` contains 15 games in the reviewed December 30–31 snapshot, source provenance, model metadata, injury reports, schedule-derived rest, score centers and 5,000 seeded paired integer final-score draws per game.
- `board/data/forecasts.html` is a responsive, readable replay report with source quotes, model probability versus moneyline break-even target, covers/totals, per-game injury/rest details and missing-data cautions.
- `board/data/calibration.json` contains chronological Brier diagnostics and reliability bins.
- `board/data/replay.json` contains the dated probability/outcome pairs and each residual-pool cutoff.

V1 reproduces the previous study's independent model: opponent offense/defense effects, estimated home advantage, unpenalized intercept, ridge alpha 200, 75-day recency half-life, and half weight on previous-season games. V1 blends **75% independent + 25% market** when both spread and total exist. Otherwise it is explicitly history-only. Exact numeric parity with the prior model was checked on identical DET/NOP inputs.

Residuals are actual home/away scores minus forecasts fitted using strictly earlier completed calendar dates. Draws sample those **paired** errors with replacement. Each game gets an independent deterministic seed derived from its event id. Scores are rounded to integers. If rounding creates a tie, one point is added to the team leading in the unrounded draw; an exact latent tie uses the same seeded RNG. This approximates overtime without a possession-level model. Moneyline, spread, total, pushes, 15-point blowouts and percentile summaries use the same settled draws. These are marginal probabilities; same-game combinations must evaluate the same paired rows. Cross-game independence is an assumption.

Calibration uses December 16 onward, each forecast's earlier residuals only, and the same integer settlement. Market-only baseline uses the market-implied scores with its own earlier paired errors, and is evaluated on the same available quote rows as the blend. This date range overlaps the earlier model-selection study holdout. It is a **retrospective diagnostic**, not fresh untouched validation. Historical line timing is uncertain, and no proven betting edge is claimed. In the local replay, market-only Brier 0.20765 beats V1 blend 0.23125 on the same 107 games, so all displayed prices remain research / PASS pending independent validation.

V2 remains unavailable without verified expected minutes, baseline minutes, player offense/defense impact, availability probability, source and cutoff. Reported injuries and scheduled rest alone do not establish those inputs. No missing injuries, minutes or impacts are silently treated as zero; no V2 promotion is claimed.

## Public replay check

```sh
python3 -m unittest discover -s tests -p 'engine*test.py'
python3 scripts/forecast.py replay --history earlier-scores.csv --games requested-games.json --cutoff 2026-12-30 --output replay-output.json
```

The approved replay check supplies same-day and future poison scores and independently known 100–100 earlier scores. It confirms the public command excludes the poison rows and returns the expected score pair. It does not test external source availability, browser payout math or UI rendering. Additional test interfaces remain deferred until approval.
