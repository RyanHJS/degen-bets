# How a model learns from earlier games

[Reading guide](../README.md) · [Build plan](plan.md)

The [formula](formula.md) gives our fictional guard 24 points before pace and opponent adjustments. Suppose the guard scores 19. The forecast missed by five points. Across many games, do those misses cluster when a teammate returns?

**Supervised learning** uses examples with known answers to find patterns like that. A feature is an input available when you forecast. A label is the outcome you later observe. The target is the quantity you want to predict.

## What belongs in a row?

For a player forecast, identify the game, player, and forecast cutoff. Suppose you make this row at 5 p.m. for a 7 p.m. tip.

| What you know at 5 p.m. | What you learn later |
| --- | --- |
| You project 32 minutes. The guard averaged 0.75 points per minute in the same role. A teammate is questionable. | The teammate returns. The guard plays 27 minutes and scores 19 points. |

For a points model, 19 is the label. If you train a minutes model, 27 is its label. Feeding 27 into the points model during training gives it information you lack at 5 p.m. This is **leakage**.

Use earlier games whose results you had received by the cutoff. For a rolling average, exclude the game you want to predict. Keep the 5 p.m. status even if a later report settles the question. Save a new forecast for the update. If a historical source has only the final status, mark the earlier status unknown.

## Choose the target before the model

These are possible inputs for a model you train yourself. Use a game row for team outcomes and a player row for individual outcomes.

| Target | Possible pregame features | Label |
| --- | --- | --- |
| Home win | Difference in team strength, rest days, and expected absences | 1 for a home win, 0 for an away win |
| Team score | Expected possessions, team scoring per possession, opponent points allowed per possession, and venue | Team's final points |
| Home margin | Difference in scoring efficiency, rest advantage, and lineup changes | Home points minus away points |
| Game total | Both teams' recent pace, shooting efficiency, and defensive efficiency | Sum of final scores |
| Player minutes if playing | Recent minutes, starting role, and availability of teammates in the same role | Minutes played |
| Player points | Projected minutes, shot attempts per minute, and free throw rate | Points scored |
| Player rebounds | Projected minutes, expected missed shots, and share of available rebounds | Rebounds collected |
| Player assists | Projected minutes, prior assists per minute, and teammates' shooting percentages | Assists credited |

For a consistent scoreboard, derive margin and total from the two team scores. You can test direct forecasts of margin and total separately. To learn whether the home team covers −4.5, use the timestamped line and label a home win by five or more as 1. For a whole-number line, keep pushes separate.

## How the model makes a prediction

**Logistic regression** combines inputs with learned weights and converts the result to a probability. For a home win, a positive weight on rest advantage raises the estimated probability when the other inputs stay fixed. Start here for a yes-or-no outcome. For a numerical target such as points, start with the player's average over the previous ten games.

A **decision tree** asks questions. Does the guard expect at least 30 minutes? If so, is the other starting guard out? The answer determines which group of historical examples the player resembles. A tree can learn a different effect of an absence for starters and reserves. A basic logistic model needs an explicit input for that combination.

**Boosting** builds trees in sequence. Each new tree tries to reduce errors left by earlier trees. A fictional points model might start at 18, add 4 for the minutes range, then subtract 1 for the lineup. The result is 21 points. Training chooses the questions and adjustments by measuring how much they reduce a numerical penalty for errors.

LightGBM and XGBoost both support boosted trees for numerical targets and probabilities. LightGBM grows the branch offering the largest reduction in loss first. On a small sample, a deep branch can fit a handful of unusual games. Compare either library with the same baseline on later games. [LightGBM tree growth](https://lightgbm.readthedocs.io/en/latest/Features.html) · [XGBoost introduction to boosted trees](https://xgboost.readthedocs.io/en/stable/tutorials/model.html)

## When does learning happen?

1. **Training** fits weights or trees to earlier examples. For a practice split, fit on October through December.
2. **Tuning** compares settings such as tree depth on January games. Choose the settings before opening February results.
3. **Inference** runs the fitted model on a new row. Replaying each February forecast uses only the information available at its cutoff. Yesterday's final score can update an average without changing a single tree.
4. **Evaluation** compares the frozen forecasts with February outcomes. If you use those results to change the model, reserve a later period for the next test.

For points, average the absolute misses. Errors of five and one point give a mean absolute error of three points. For a win probability, compare the probability with the 0 or 1 result and square the difference. A 0.70 forecast followed by a home win contributes 0.09 to the average, called the Brier score. Lower is better for both measures.

## What can you reuse without training?

The pretrained [cbratkovics/nba-stat-predictor model card](https://huggingface.co/cbratkovics/nba-stat-predictor) describes three LightGBM models. They estimate points, rebounds, and assists for a player who plays. The [published files](https://huggingface.co/cbratkovics/nba-stat-predictor/tree/main) let you test inference locally with a fixed model.

Each model expects the same 23 inputs.

| Count | Inputs |
| ---: | --- |
| 12 | Averages of points, rebounds, assists, and minutes over the previous 5, 10, and 20 games |
| 4 | Season averages to date for those four quantities |
| 4 | Season games played, rest days, a back-to-back indicator, and a home indicator |
| 3 | Prior averages of points, rebounds, and assists against this opponent |

There is no input for tonight's projected minutes, injury news, lineup, opponent strength, or market line. A teammate's return can change your formula immediately while all 23 values stay fixed. The files supply no team score, win probability, probability of playing, or chance of beating a line.

The author used regular-season games with at least ten actual minutes for training. The [cbratkovics/nba-ai-ml project results](https://github.com/cbratkovics/nba-ai-ml#results) show how the comparison changes across two samples from the 2025-26 season.

| Author's sample | Player games | Model mean absolute error in points | Ten-game baseline mean absolute error in points |
| --- | ---: | ---: | ---: |
| At least ten minutes played with ten-game and season averages available | 22,244 | 4.764 | 4.908 |
| Broader replay with a box score and ten-game baseline, including shorter appearances | 26,031 | 4.864 | 4.679 |

The ten-game average had lower error on all three targets in the broader replay. You cannot know actual minutes at tipoff. Define eligibility using pregame information, compare methods on the same rows, and report missed forecasts. Track absences separately for projections conditional on playing. These are the author's results. degen bets still needs its own [forecast ledger](ledger.md).

## What would make a local replay credible?

Treat the author's 2025-26 results as a retrospective comparison. Verify the last game used to train or tune the pinned model. Evaluate only on later games and reserve a separate period after residual estimation and calibration for the final test. If the training cutoff is unknown, exclude the model from the independent comparison.

For a prospective record, the model revision, feature code and all inputs must already be available by each forecast cutoff. Save each prediction before the game. Keep historical replays separate from those forecasts.

The [hoopR project](https://github.com/sportsdataverse/hoopR) offers a candidate route to historical NBA schedules and box scores without a paid subscription. Check the release dates, missing games, player identifiers, and time coverage before relying on a season. A corrected box score downloaded today cannot establish when each correction became available.

Before retrieval, check the terms for each dataset, the code, and the model files separately. The model card lists MIT and describes personal, noncommercial study. Verify permission for the intended storage, use, and redistribution. Keep unverified sources out of the pipeline.

For a reproducible trial, pin the model revision and matching feature code. The author identifies model revision `fb427de` and training code `50a3b2e`. Verify the three text files against the checksums in `reports/provenance_b20b5601.json`. Match the feature names, order, units, history windows, and missing values to the author's implementation in `nba/features/asof.py`.

Rebuild one historical row and compare all 23 values and its predictions with the author's reference output. If the reference is missing or the values disagree, mark the pretrained method unavailable. Keep the formula and rolling average visible. The [agreement rules](agreement.md) explain when a missing method requires a pass.
