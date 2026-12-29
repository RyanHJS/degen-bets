# degen bets build plan

[Progress tracker](tracker.md) · [Branch order](#branch-order) · [Evidence](#evidence) · [Branch review](#branch-review)

The `learnings` branch contains the lessons in `docs/`. The `frontend` branch adds the offline site. The NBA board and forecast methods are planned work. Start with a $0 subscription budget. The first forecast needs only pregame observations and arithmetic.

## First milestone

Build one NBA team forecast that a reader can reproduce before tip and grade after the game. Keep subscriptions at $0 throughout. The [Stat Desk method](https://www.thestatdeskhq.app/how) uses lineup availability, team ratings, home court, rest and pace. It moves the projection halfway toward the market and runs 5,000 possession-by-possession simulations starting from the betting line. Its [NBA board](https://www.thestatdeskhq.app/nba/) shows projections and grades saved picks.

The following steps are proposals for Degen Bets. The numbers in the example are illustrative.

1. Freeze the schedule, venue, rest days, rosters, injury reports and earlier box scores at a dated pregame cutoff. Save source and receipt times. Exclude later news even if a report lists an earlier effective date.
2. Estimate pace by averaging each team's possessions per 48 minutes across prior games. For each offense, average its points scored per 100 possessions with its opponent's points allowed per 100. Test home court, rest and expected lineup changes against this baseline using earlier games.
3. Multiply expected possessions by each team's efficiency and divide by 100. At 100 possessions, efficiencies of 116 and 110 give a 116 to 110 regulation forecast, a home margin of +6 and a total of 226.
4. Simulate 10,000 games around those scores. Sample pairs of regulation score errors from a chronological replay of earlier games using only inputs available before each tip to preserve how the teams' scores vary together. Round to whole points and simulate overtime until a winner emerges. Save the random seed and error sample. With too little history, show the score estimate alone.
5. Show the mean final scores across simulations alongside the simulated chances. If the home team wins 6,200 times, display 62% home and 38% away. With a matching line, count draws where home margin plus home spread exceeds zero or combined points exceed the total line. Divide each count by 10,000. Report pushes separately and follow the quote's overtime rules.
6. Before tip, save the game ID, cutoff, input snapshot, method version, simulation settings, outputs and any quote used. Keep every revision. Compare regulation estimates with regulation scores. For final scores, grade the last eligible forecast at the declared cutoff against the final score. Show the prediction, actual result and error together. Append corrections without rewriting history.

**Independent forecast.** Keep odds out of the score calculation and simulations. Comparing the resulting draws with a line leaves the forecast unchanged.

**Market-adjusted forecast.** Later, test a separate midpoint between the independent margin and the negated home spread. Do the same for the independent and posted totals. Recover home and away scores as half the total plus or minus half the margin. Run and grade this version separately under matching settlement rules. Skip it if the quote is missing, stale or late.

## Players and model comparisons

After the team record works, estimate minutes from expected roles and availability. Check that each team's regulation rotation totals 240 minutes. Multiply projected minutes by prior per-minute rates for points, rebounds and assists. Test pace and opponent adjustments separately.

For each target, compare the formula and a simple historical average with two supervised candidates. Check a free pretrained model's license, inputs, target and training end date. Skip it if any are unverified. Train a local model on earlier snapshots paired with settled results. Tune on the next block of games. Freeze all choices before scoring the same later games for every eligible method. Repeat with the cutoff moved forward. Exclude any game a candidate saw during training or tuning.

Test an ensemble only for forecasts of the same event, target, units, cutoff and settlement rules. Match thresholds for probabilities. Start with an equal average. Choose any alternative weights on past validation games only. Keep the blend only if it consistently beats the strongest single method chosen during validation. Check the [target measure](#evidence) across multiple later periods. Check calibration for probabilities. Otherwise keep the individual forecasts. Label any blend using odds as market-adjusted. Never count a blend and its components as separate votes.

## From lessons to the NBA board

The first site lets readers open the plan and four lessons as static HTML. The later board adds the following views as data becomes available.

Open the NBA schedule for today and the next two calendar dates in `America/Vancouver`. Convert each tip time before grouping games. Show the source, observation time and forecast cutoff. Distinguish an empty schedule from a failed refresh.

Open a game to see both predicted scores, the home margin (home minus away), the total and each team's win probability. Compare the margin to the home spread with the sign accounted for, the total to the posted total, and win probability to the comparable implied probability. Display the line, price, source and capture time together. Keep point differences and percentage-point differences separate.

List every rostered player on both teams, including unavailable players. Show status, its timestamp, and projected points, rebounds and assists. Label estimates conditional on playing. Use **Unknown** for missing status and **Unavailable** for missing estimates. Never fill gaps with invented scores, odds or zeroes. A decision with missing required inputs returns **PASS** with a reason.

## Branch order

Start from `learnings` for the site and the first snapshots. Build the team forecast and its record before adding players or trained models. Paths below describe planned deliverables.

| Branch | Requires | Path and acceptance check |
| --- | --- | --- |
| `frontend` | `learnings` | `frontend/index.html` · Open the static learning site offline. Follow every lesson link, read the tables and return to the index. |
| `snapshots` | `learnings` | `data/snapshots/` · Replay a dated schedule, rosters, status reports and earlier box scores. Reject observations received after the cutoff. |
| `board` | `frontend`, `snapshots` | `frontend/board/` · Navigate all three Vancouver dates and open a matchup. Check a tip near midnight, an empty date and a failed refresh. |
| `formula` | `snapshots` | `forecast/formula/` · Check both scores by hand and replay 10,000 seeded simulations without odds. Verify win probabilities sum to one. |
| `ledger` | `formula` | `records/` · Retry a forecast write without duplication. Append a result and correction. Recover the original forecast. |
| `methods-records` | `board`, `ledger` | `frontend/methods/` and `frontend/records/` · Trace a team forecast to its inputs and rebuild the graded board without odds. |
| `players` | `methods-records` | `forecast/players/` · Reconcile roster IDs and minutes. Check a starter, a reserve and a player ruled out. |
| `supervised` | `players` | `forecast/supervised/` · Compare pretrained and locally trained models with baselines on later games. Skip unverified models. |
| `ensemble` | `supervised` | `forecast/ensemble/` · Reject mismatched targets and retain single methods if the blend fails to improve. |
| `agreement` | `supervised` | `decisions/shortlist/` · Apply the agreement rules in `docs/agreement.md` to the same event and threshold at the same cutoff. Verify that a candidate can qualify without a price and a missing method forces PASS. |
| `markets` | `methods-records` | `markets/` · Start with a timestamped manual quote. Verify side, line, settlement rules and freshness. Reject mismatches. Replay independent and market-adjusted records separately. |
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
