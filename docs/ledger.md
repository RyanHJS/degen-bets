# Keep a prediction ledger

[Reading guide](../README.md) · [Agreement](agreement.md)

A ledger lets you answer two questions after the game. What could you have known before tipoff? How well did each forecast hold up? Try recording one fictional NBA guard's chance of scoring 20 or more points.

## Freeze the inputs

Suppose a game starts at 03:00 UTC on January 16. Choose a cutoff of 02:30 UTC before looking at results. **Polling** means checking a source repeatedly for updates. An injury report published at 02:25 and first received at 02:32 arrives too late for this forecast.

Record the source, publication time when known, receipt time, and an ID for each saved snapshot. Use complete dates and time zones for every entry. Preserve the exact observations where the source permits storage. If a poll fails, log the failure and show the last successful check.

Turn those observations into **features**, the inputs a method uses. In this example the guard averaged 0.75 points per minute in earlier games and projects for 32 minutes. Save the earlier games, the calculation, and the roster and status reports behind those 32 minutes. His actual minutes belong with the result.

## Append each event

Use one game ID and player ID across the records. Tie the forecast to the exact question, including the threshold, overtime rule, and treatment of a player who sits out. Here overtime counts and no appearance voids the pick.

| Entry | What to save | Fictional example |
| --- | --- | --- |
| Forecast | Cutoff, creation time, snapshot IDs, feature values, method and version, settings, and random seed if used | Formula v1 gives 64%. Supervised v1 gives 56%. |
| Shortlist decision | Forecast IDs, rule version, decision time, side, threshold and reason | Both must reach 60%. PASS because one estimate is 56%. |
| Paper pick decision | Shortlist decision ID, decision time, quote source and time, decimal odds, costs and reason | PASS because the event missed the shortlist. No price needed to explain this pass. |
| Result | Official source, time received, final status, actual points, and scoring rule | The guard plays and scores 19. The answer to 20+ is no. |
| Correction | Original result ID, time received, source, and revised value | An official correction raises the total to 20. The answer changes to yes. |

Give each entry a stable ID. A retry with the same ID and contents adds nothing. Flag conflicting contents for review. Append a new entry for a changed forecast, corrected result, or later live update. Keep the original. That lets you rebuild the record both before and after the correction.

## Count every opportunity

Start with the scheduled games and eligible players. Choose one cutoff per comparison in advance. Count missing forecasts and skipped games with reasons. If a result is pending, wait to grade it. Keep voids separate. A player who takes the court and scores zero misses 20+.

Grade every available probability against the settled answer, including passes. In the example the correction changes both forecast scores. The decision stays PASS. Count only settled picks as hits or misses in the pick record. Report how often the rule made a pick alongside its hit rate.

## Train later without giving away the answer

Join frozen features to settled answers by game, player, and question. Use every eligible labeled example, including misses and passes. At each training date, use only results and corrections already received. Replacing projected minutes with actual minutes would leak the answer into training. Keep later games for [validation and testing](supervised.md).

## Add prices and other forecasts later

Start with a manually recorded quote. Later, if a free source permits hourly polling and storage, keep each quote with its timestamp. Check the request allowance across all games and markets first. If a quote is stale or missing, pass. Never backfill an earlier decision with a closing price.

Treat other sites as comparisons until you verify permission for each use.

- [Clutch](https://clutchledger.com/data/) offers its NBA game win probabilities under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit and link to Clutch, cite the license, and identify changes. The files refresh four times daily and exclude market prices. Compare only snapshots available by your cutoff.
- [The Stat Desk](https://thestatdeskhq.app/how) moves its NBA projection halfway toward the betting line. Counting it and the line as independent votes gives the market extra weight. Its [terms](https://thestatdeskhq.app/legal) prohibit scripted access and bulk copying or redistribution. Use the method as a reading example.
- Keep [The Prediction Tracker](https://www.thepredictiontracker.com/prednba.php) as a reference link. Its NBA coverage and reuse permissions remain unverified. A game spread cannot supply a player's scoring probability.

Verify rights to store, train on, and republish forecasts separately.

**Try it.** The 02:32 report rules the guard out. He never plays. What changes in the ledger?

Append the late report and the void result. Preserve the 02:30 forecast and its PASS. Exclude the void from the hit rate and the training labels for players who appeared.
