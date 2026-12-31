# NBA betting research and DraftKings paper trial

The historical screen checked 25 rules and comparisons across 1,995 games. The first 765 games were from the 2024–25 season. The later 1,230 games were from the 2025–26 season. No rule returned a profit across each of the three later blocks while covering at least 200 later games and meeting the other qualification criteria in the replay.

| Rule | Game or bet count | Return |
|---|---:|---:|
| Original three-point spread rule, preferred book | 938 bets | −6.49%, or −$609.07 |
| Original three-point spread rule, DraftKings | 470 bets | −3.47% |
| Follow a spread move of at least 1.5 points, DraftKings | 348 bets | +7.49%, or +$260.78 |
| Follow a spread move, two-leg parlay, preferred book | 222 games across 111 tickets | +13.26% in the later season, −11.84% in the earlier period |
| Stat Desk top two per slate, moneyline | 130 bets | +2.88% |
| Stat Desk top two per slate, spread | 130 bets | −10.51% |

The preferred book was DraftKings where covered and ESPN BET otherwise. The 348 DraftKings spread-move bets returned −22.91%, +23.09%, and −0.22% in the three later blocks. The 95% date-resampled interval was −4.97% to +19.15%. The archive contains closing lines and prices. The prospective trial measures the first quote observed at the trigger. The Stat Desk rows come from a separate October–December 2026 replay. Its top-two rule has no confidence cutoff. The standalone replay reproduces the 25-rule historical screen. Parlay payouts there are estimates from individual leg prices.

## Reproduce the historical screen

Install Python 3.11 and NumPy 1.25.1. Run the following from this directory. Compare the generated summary against [results.json](results.json). The replay also writes the per-ticket ledger.

```sh
python3 replay.py --output /tmp/nba-replay
cmp results.json /tmp/nba-replay/results.json
```

[Replay inputs](replay-input.json.gz) contain normalized ESPN schedule, final scores, and the archived sportsbook spreads and moneylines. The model margins came from the Degen team model in commit `dd91ca317f06906ed24d4256ae09facac5309288`, using completed games strictly before each event's Eastern date. The frozen margins let the replay run without fitting the model again.

## Capture a quote

```sh
python3 monitor.py --log /tmp/nba-paper-observations.jsonl
```

The monitor checks scheduled NBA games on the current Eastern date and reads DraftKings quotes from ESPN. It writes a JSONL row for each observation. A team qualifies when its signed spread drops by at least 1.5 points from its own book opener. For example, if the Pelicans move from +12.5 to +10.5, the signal is Pelicans +10.5 at the captured price. Either team can qualify. Each event and book can produce one paper signal in the log. Record at least 200 distinct qualifying games. Grade the line and price in each row with `first_trigger: true` against the final score. Use `--date YYYYMMDD` for a particular Eastern slate. [Sample observations](sample-observations.jsonl) show openers and quotes for December 31, 2026.

The optional `--source odds-api` requests DraftKings and theScore Bet and needs `NBA_ODDS_API_KEY`. This mode starts from the first price it observes. Trial results for book openers and first observations require separate logs.

## Run on a Hermes VPS

Run these commands from this directory in the target Hermes profile. Substitute that profile's home if it differs from the default. The host needs Python 3.11, `flock`, and a running Hermes gateway.

```sh
install -d -m 700 "$HOME/.hermes/scripts"
install -m 700 monitor.py "$HOME/.hermes/scripts/nba-paper-monitor.py"
install -m 700 nba-paper-trial.sh "$HOME/.hermes/scripts/nba-paper-trial.sh"
bash "$HOME/.hermes/scripts/nba-paper-trial.sh"
hermes cron create '*/15 * * * *' --name nba-paper-trial \
  --script nba-paper-trial.sh --no-agent --deliver local --catch-up off
hermes cron list
```

Hermes runs the quote collector every 15 minutes, with no model call. It stores observations under the profile's `nba-paper-trial` directory. Use `hermes cron runs` to check execution. Use `hermes cron pause <job-id>` to pause it. A move that crosses the threshold and reverses between polls can go unobserved. Hermes can read the log for on-demand summaries. The script has no sportsbook account integration.

## Capture Stat Desk forecasts and compare books

Run a single capture with Python 3.11. Omit the date to check today's and tomorrow's Eastern slates.

```sh
python3 slate.py --state /tmp/nba-slate-review --date 20261231
```

The state directory contains `forecasts.jsonl`, `quotes.jsonl`, and `latest.json`. Quotes retain the first observed line and price per game, book, source, and market. ESPN also supplies the book opener where available. The review uses an ESPN opener for DraftKings and the first observed line when an opener is unavailable. Quote timestamps are observation times. The Odds API also supplies its market update time.

The default moneyline screen requires a Stat Desk win probability at least three percentage points above the price's break-even probability. Change the threshold with `--min-edge`. Projected spread margins are in points. Two-leg moneyline examples use different games at the same book and multiply the individual prices and probabilities. Check any ticket against the actual combined quote. These screens are research inputs for the paper trial.

Without a key, the review uses ESPN's DraftKings feed. Set `NBA_ODDS_API_KEY` in the job's private environment to add DraftKings, FanDuel, BetMGM, Caesars, and theScore Bet through The Odds API. Use `--books` to change that list. Check your provider quota before setting the cadence. Quotes older than 30 minutes according to the provider's update timestamp are skipped.

For Hermes, install the slate script, its monitor dependency, and the wrapper in the profile scripts directory. The original spread-only job and the slate review have separate state directories.

```sh
install -m 700 monitor.py "$HOME/.hermes/scripts/monitor.py"
install -m 700 slate.py "$HOME/.hermes/scripts/nba-slate.py"
install -m 700 nba-slate-review.sh "$HOME/.hermes/scripts/nba-slate-review.sh"
bash "$HOME/.hermes/scripts/nba-slate-review.sh"
hermes cron create '*/15 * * * *' --name nba-slate-review \
  --script nba-slate-review.sh --no-agent --deliver local --catch-up off
```

For system cron, use the same wrapper with an absolute path. The wrapper serializes polls with `flock`. Hermes can read `nba-paper-trial/slate/latest.json` in the profile directory for on-demand reports. A live multi-book check requires a provider key.

## Settle the spread paper trial

Point the grader at the spread-only monitor's observation log. It fetches ESPN final scores and reports wins, losses, pushes, pending games, and ROI. It uses the first trigger for each game and calculates returns at $10 per pick. Book openers and first-observed reference lines each have their own result group.

```sh
python3 settle.py "$HOME/.hermes/nba-paper-trial/observations.jsonl"
```

Use the DraftKings book-opener group to track the 200-game trial. The slate review's current moneyline and parlay screens are separate from this spread settlement report.
