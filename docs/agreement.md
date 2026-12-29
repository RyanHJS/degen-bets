# When two models agree

[Reading guide](../README.md) · [Prediction ledger](ledger.md)

Suppose a guard projects to score 24 points in 32 minutes at 0.75 points per minute. How often will he score **20 or more**? Two players can average 24 while one scores 24 every night and the other alternates between 16 and 32. Only the first clears 20 every night.

## Ask both models the same question

Use the same player, game, cutoff, and scoring rules. In this fictional example, overtime counts and a player who never enters the game voids the event. Both forecasts assume the guard plays. Exactly 20 counts as a hit. Over 20.5 requires 21, so it belongs in a separate comparison.

Build the forecasts separately. Give neither model the other's answer or the market price. For each method, collect its own errors on comparable earlier games forecast after training. Each error, or **residual**, is the actual score minus that method's forecast. Add each residual to today's projection and count how often the result reaches 20.

| Method | How it estimates the chance of 20+ | Example |
| --- | --- | --- |
| [Formula](formula.md) | Add past forecast errors to 24. If 64 of 100 comparable errors were at least −4, 64 of those scores reach 20. | 64% |
| [Pretrained points model](supervised.md) | Suppose it projects 22 points. Of its own 100 comparable residuals, 56 are at least −2. Those 56 scores reach 20. | 56% |

The pretrained model supplies a points estimate. The residuals supply the probability estimate. If comparable errors are unavailable, leave the probability unavailable. A future classifier could learn the chance of 20+ directly from earlier yes-or-no outcomes.

The models can still make the same mistake. If both assume 32 minutes and the coach limits the guard to 18, both can overshoot. Check how often they miss together. Five versions of the same formula still share that assumption.

## Average the forecasts or require agreement?

An **ensemble** combines forecasts. An equal average gives each method half the weight. A **consensus** rule decides when both methods support shortlisting an event. You can record the average even when you pass.

Try two rules on invented forecasts. One shortlists 20+ when the average reaches 60%. The other requires both estimates to reach 60%.

| Formula | Supervised | Average | Average rule | Consensus rule |
| --- | --- | --- | --- | --- |
| 64% | 56% | 60% | Shortlist | PASS |
| 61% | 61% | 61% | Shortlist | Shortlist |
| 58% | 54% | 56% | PASS | PASS |

PASS leaves the event off the shortlist. Save the forecasts so you can check later whether the rule screened out good predictions too.

You can show a headline consensus forecast without a price. Only a paper bet requires a fresh price for the same event. If either forecast or the price is missing, record PASS for the bet. For this example, require both models to favor the same side at that price after costs.

## Choose a rule before the final test

Use games in date order. Keep every forecast for the same game in one period.

1. Freeze both methods. Collect residuals on a later set of games before using them to estimate probabilities.
2. Use the next period for validation. Check **calibration**. Among games assigned about 60%, does the guard reach 20 about six times in ten? Show the sample size. If you adjust probabilities using earlier results, check the adjustment on later validation games.
3. Compare each model and the average on the same settled events. For a Brier score, square the difference between the forecast and the result, then average those squares. A 0.60 forecast scores 0.16 on a hit and 0.36 on a miss. Lower is better.
4. Compare shortlist rules by both hit rate and coverage. If a rule shortlists 10 of 100 eligible settled events and hits 7, it has a 70% hit rate and 10% coverage. A stricter rule can leave you with very little evidence.
5. Choose the weights, calibration, and cutoff on validation. Freeze them. Grade once on the newest, untouched games. If you change the rule after seeing those scores, reserve fresh games for the next test.

## What does 60% buy?

Suppose the decimal odds are 1.60. A $1 paper bet returns $1.60 on a hit, including the original dollar, and $0 on a miss. To break even you need to win 1 ÷ 1.60 = 62.5% of settled bets at that price. At a 60% chance, the expected net result per dollar is 0.60 × $1.60 − $1 = −$0.04. Even the 61% consensus in the table leads to PASS at this price.

A parlay requires every leg to hit. Two independent 60% legs hit together 36% of the time. A guard's points and his team's total share possessions. If the team clears its total in 70% of games where he reaches 20, both hit with probability 0.60 × 0.70 = 42%. Estimate that overlap from paired outcomes or joint simulations. Without evidence for the overlap, pass.

**Try it.** The estimates are 72% and 48%. Which rule shortlists 20+? Would you record a paper bet at decimal odds of 1.60?

Only the average rule shortlists 20+. Its 60% falls short of 62.5%, so the paper bet is a PASS. Record the forecast and the price decision separately in the [ledger](ledger.md).
