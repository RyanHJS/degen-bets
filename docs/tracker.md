# degen bets progress tracker

The [build plan](plan.md) gives the full acceptance checks and evaluation measures. This tracker records local work against `main` at `55d17b0`. Each branch needs Ryan's approval before merge.

## Branch status

| Branch | Status and evidence | Requires | Exit check |
| --- | --- | --- | --- |
| `master-plan` | Written here | `main` | Check every planned branch against the dependency table in the plan. |
| `learnings` | Written · `1b6923f` | `main` | Follow the reading guide through the plan and four lessons. |
| `frontend` | Built · `1c955b7` | `learnings` | Open the site offline, follow lesson links and expand each answer. |
| `snapshots` | Next | `learnings` | Replay a dated capture and reject observations received after cutoff. |
| `board` | Planned | `frontend`, `snapshots` | Open a matchup across three Vancouver dates. Distinguish an empty date from a refresh failure. |
| `formula` | Planned | `snapshots` | Check both scores by hand and replay 10,000 seeded simulations without odds. Verify win probabilities sum to one. |
| `ledger` | Planned | `formula` | Retry a forecast write without duplication. Append a result and correction. Recover the original forecast. |
| `methods-records` | Planned | `board`, `ledger` | Trace a team forecast to its inputs and rebuild the graded board without odds. |
| `players` | Planned | `methods-records` | Reconcile roster IDs and minutes. Check a starter, a reserve and a player ruled out. |
| `supervised` | Planned | `players` | Compare pretrained and locally trained models with baselines on later games. Skip unverified models. |
| `ensemble` | Conditional | `supervised` | Reject mismatched targets and retain single methods if the blend fails to improve. |
| `agreement` | Planned | `supervised` | Shortlist a qualifying event without a price. Pass if a method is missing. |
| `markets` | Planned | `methods-records` | Match a manual quote to its event and reject stale or mismatched quotes. Grade adjusted forecasts separately. |
| `paper-picks` | Planned | `agreement`, `markets` | Record each decision and reason. Pass if the price is missing or stale. |
| `joint` | Optional | `agreement` | Count joint wins in shared draws. Withhold unsupported estimates. |
| `hourly` | Later | `markets`, `ledger` | Verify free source permissions and show the last success after a failed refresh. |
| `movement` | Planned | `hourly`, `methods-records` | Compare Brier scores with and without earlier price changes on later games. |
| `live` | Later | `methods-records` | Replay a period, clock and score. Verify the original pregame record. |

## Next actions

1. Review the lessons at `1b6923f` and open `frontend/index.html` at `1c955b7`. Both branches include the lessons first written at `ef4a35c`.
2. For `snapshots`, choose one game and a pregame cutoff. Save the schedule, rosters, status reports and prior box scores with observation times. Keep subscription costs at $0.
3. Replay the game with a late status update. Record the inputs, expected exclusions and observed exclusions. Use the frozen inputs for the first formula forecast.
4. Reproduce the independent scores and 10,000 simulations without odds. Save the forecast before tip and grade it against the final score on the board.
5. Add player estimates, then compare eligible pretrained and locally trained models on later games. Keep an ensemble only if it improves on the strongest single method. Track market-adjusted results separately.
