# degen bets build plan

[Branch order](#branch-order) · [Evidence](#evidence) · [Branch review](#branch-review)

The `learnings` branch contains the lessons in `docs/`. The `frontend` branch adds the offline site. The NBA board and forecast methods are planned work. Start with a $0 subscription budget. The first forecast needs only pregame observations and arithmetic.

## From lessons to the NBA board

The first site lets readers open the plan and four lessons as static HTML. The later board adds the following views as data becomes available.

Open the NBA schedule for today and the next two calendar dates in `America/Vancouver`. Convert each tip time before grouping games. Show the source, observation time and forecast cutoff. Distinguish an empty schedule from a failed refresh.

Open a game to see both predicted scores, the home margin (home minus away), the total and each team's win probability. Compare the margin to the home spread with the sign accounted for, the total to the posted total, and win probability to the comparable implied probability. Display the line, price, source and capture time together. Keep point differences and percentage-point differences separate.

List every rostered player on both teams, including unavailable players. Show status, its timestamp, and projected points, rebounds and assists. Label estimates conditional on playing. Use **Unknown** for missing status and **Unavailable** for missing estimates. Never fill gaps with invented scores, odds or zeroes. A decision with missing required inputs returns **PASS** with a reason.

## Branch order

Start from `learnings` for the site and the first snapshots. Both forecast methods share frozen inputs and run independently. Start with the formula so the first working forecast requires no model file.

| Branch | Requires | Path and acceptance check |
| --- | --- | --- |
| `frontend` | `learnings` | `frontend/index.html` · Open the static learning site offline. Follow every lesson link, read the tables and return to the index. |
| `snapshots` | `learnings` | `data/snapshots/` · Replay a dated schedule, rosters, status reports and earlier box scores. Reject observations received after the cutoff. |
| `board` | `frontend`, `snapshots` | `frontend/board/` · Navigate all three Vancouver dates and open a matchup. Check a tip near midnight, an empty date and a failed refresh. |
| `formula` | `snapshots` | `forecast/formula/` · Recompute one game by hand. Replay the simulation in `docs/formula.md` with the same seed and verify both win probabilities sum to one. |
| `players` | `formula` | `forecast/players/` · Reconcile both rosters by player ID. Check the projections for a starter, a bench player and a player ruled out. |
| `supervised` | `snapshots` | `forecast/supervised/` · Run baselines and a compatible pretrained model described in `docs/supervised.md` on the same held-out games. With a missing or unverified model, publish only the available methods. |
| `ledger` | `snapshots` | `records/` · Append a forecast as described in `docs/ledger.md`, retry the write, then append a result and a correction. Reproduce the original forecast and the revised record. |
| `methods-records` | `board`, `players`, `supervised`, `ledger` | `frontend/methods/` and `frontend/records/` · Trace one displayed projection to its method, inputs and cutoff. Rebuild the records from ledger entries with no market feed. |
| `agreement` | `methods-records` | `decisions/shortlist/` · Apply the agreement rules in `docs/agreement.md` to the same event and threshold at the same cutoff. Verify that a candidate can qualify without a price and a missing method forces PASS. |
| `markets` | `snapshots` | `markets/` · Start with a timestamped manual quote. Verify side, line, settlement rules and freshness. Suppress the comparison for a mismatch. |
| `paper-picks` | `agreement`, `markets` | `decisions/picks/` · Record each paper pick or PASS and its reason. A missing or stale price must yield PASS even for a shortlisted event. |
| `joint` | `agreement` | `decisions/joint/` · Optional. Count two or three legs winning together in the same simulation draws. Withhold the estimate if dependence lacks support. |
| `hourly` | `markets`, `ledger` | `markets/refresh/` · Later, automate hourly snapshots only for a verified free source that permits this use. Replay a failed refresh and show the last successful timestamp. |
| `movement` | `hourly`, `methods-records` | `markets/movement/` · Test whether earlier price changes improve on the market probability available at the same decision time. |
| `live` | `methods-records` | `live/` · Later, replay a period, clock and score from a timestamped event sequence. Verify that live updates preserve the pregame record. |

## Evidence

Keep one reproducible example per branch with the inputs, expected result and observed result. Use a dated capture for real coverage claims. Label constructed test cases and exclude them from the public record.

For each method, report evaluation dates, eligible games, forecasts issued and missing forecasts. Compare methods on the same games in time order. Grade each supported target separately.

| Target | Measure |
| --- | --- |
| Team scores, home margin and game total | Mean absolute error in points for each target |
| Player minutes, points, rebounds and assists | Mean absolute error in each stat's own units for players who appeared. Count absences separately. |
| Win, spread cover, over or under, player threshold and joint probabilities | Brier score and observed hit rate by probability range on settled events. Separate pushes and voids. |
| Shortlist and paper picks | Coverage and settled hit rate for each rule. For paper picks, also report net return after costs at the recorded decimal odds. |

Report pending results, passes and settled picks separately. Keep paper picks disabled until later games support the agreement rule.

For the movement test, compare the current quote alone with the same quote plus its earlier changes. Match events and cutoffs, then compare Brier scores on later games. Exclude price changes after the cutoff. A model that uses market data cannot count as an independent vote alongside that market.

## Branch review

1. Measure the relevant behavior on `main` first. If the feature is absent, record that gap. List each dependency and identify the base commit that includes it.
2. Repeat the check on the branch with the same inputs. Review the diff against its base, attach the evidence and confirm zero paid calls.
3. Get Ryan's explicit approval before merging each branch.
