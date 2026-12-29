# How many points will the guard score?

[Reading guide](../README.md) · [Build plan](plan.md)

A fictional guard scores 0.75 points per minute. At 32 minutes, you expect 24 points. If a teammate returns and the guard plays 28 minutes, the same scoring rate gives you 21. That one rotation decision moves the projection across a line of 22.5.

## Build a projection you can check

Use the information available at your forecast time. Each factor answers a different question.

| Factor | Question | Example |
| --- | --- | --- |
| Minutes | How long will the guard play if active? | The expected rotation gives the guard 32 minutes. |
| Rate | How often does the guard score in this role? | In earlier games in this role, 180 points in 240 minutes gives 0.75 points per minute. |
| Pace | How many possessions will the teams have compared with those earlier games? | Expecting 102 possessions per team instead of 100 gives a multiplier of 1.02. |
| Opponent | How does this defense change scoring per possession? | Suppose comparable guards score 4% less against this defense. Use 0.96. |

Multiply **minutes × rate × pace × opponent**. The adjusted projection is `32 × 0.75 × 1.02 × 0.96 = 23.5008`, or about 23.5 points. The factors here are invented for practice.

A slow opponent can allow fewer points just because both teams get fewer shots. Measuring defense per possession keeps you from counting that slowdown twice. If you lack evidence for a matchup adjustment, start at 1.00 and test whether an adjustment improves later forecasts.

For rebounds, use rebounds per minute and an adjustment for available misses. For assists, consider how often teammates convert passes into baskets. A defense that limits scoring can create more rebound chances.

## Turn two team scores into three forecasts

Suppose each team gets 102 possessions. Estimate each team's points per possession from its past scoring, the opposing defense, and the expected lineup. Use the same possession estimate for both teams because they share the game's pace.

| Team | Expected points per possession | Expected score |
| --- | ---: | ---: |
| Home | 1.15 | 117.30 |
| Away | 1.10 | 112.20 |

The **margin** is home minus away, or +5.10. The **total** is their sum, or 229.50. A home win needs a positive final margin. At home −4.5, the home team covers if it wins by at least five. Over 228.5 needs at least 229 combined points.

The guard's points already count toward the home score. Check that player projections add up to the team projection for the same lineup. If a player is questionable, weight each lineup by its probability before averaging. In regulation, five players on court for 48 minutes give each team 240 player minutes to allocate.

## How often do two outcomes happen together?

An average of 23.5 leaves open how often the guard scores 23 or more. Imagine two equally likely scores of 23 and 24. Both beat 22.5. Scores of 17 and 30 have the same average, yet only one beats the line.

In a simulation, each row represents one possible game. Use past forecast errors to estimate how much the inputs and outcomes vary. For each game, draw a lineup, allocate minutes, and draw a shared pace. Simulate scoring on those possessions and assign each basket or free throw to a player on the court. Include overtime when the market counts it. Then grade every outcome on that same row.

Here are four invented, equally weighted games for practice.

| Home | Away | Guard points | Guard over 22.5 | Home covers −4.5 | Over 228.5 |
| ---: | ---: | ---: | --- | --- | --- |
| 121 | 112 | 28 | Yes | Yes | Yes |
| 119 | 117 | 25 | Yes | No | Yes |
| 110 | 103 | 19 | No | Yes | No |
| 108 | 114 | 21 | No | No | No |

Home wins three games and away wins one. The estimated win probabilities are 75% and 25%. Home covers only twice because the second game's two-point win falls short of the spread.

The guard goes over in two games. The total goes over in two. Both happen in the same two games, so the joint frequency is 2 out of 4. Multiplying the two separate frequencies gives 1 out of 4. That shortcut assumes independence, even though every point the guard scores also raises the total.

Four rows illustrate the counting rule. More independent draws reduce random variation in the estimated percentage. To check whether the probabilities describe real games, compare them with later outcomes in the [forecast ledger](ledger.md).

## Try changing just the minutes

Keep the adjusted rate, pace, and defense fixed. How many whole minutes does the guard need for the projection to exceed 22.5?

At 30 minutes, you get 22.032 points. At 31, you get 22.7664. The first whole minute above the line is **31**. If the coach could reasonably play the guard anywhere from 28 to 32 minutes, include that uncertainty in your simulation.

The [supervised learning lesson](supervised.md) shows how to learn these relationships from earlier games.
