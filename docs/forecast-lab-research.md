# V1 research findings

This summary describes the saved December 29, 2026 local study. It reports aggregate findings only. The public repository does not include the source provider captures, raw result records, or private research run directories. The synthetic learning notebooks reproduce evaluation concepts, not the study's data or scores.

## Imitation and actual outcomes measure different things

The numerical surrogate matched the final saved Desk winner on 104 of 107 holdout games, or 97.2%. It selected 71 actual winners, or 66.4%. Its mean absolute margin error was 0.946 points against Desk projections and 11.402 points against actual final margins. Close imitation did not produce equally close final-score prediction.

The separately selected winner blend selected 73 of 107 actual winners, or 68.2%. The paired market favorite selected 72 of 107, or 67.3%. The blend corrected three favorite mistakes and harmed two correct favorites. One additional correct winner in this sample does not establish a repeatable advantage.

## Evaluation procedure and limits

Training ended November 29, 2026. Validation covered November 30 through December 15. The later evaluation period covered December 16 through December 29. Selection used the validation period, with the original candidates and ranking criteria. The final canonical input contained 1,721 current and prior season finals. History features excluded the forecast date and every later date.

The final historical forecast sample had 481 saved predictions, 480 with finals, and 478 with the saved spread and total needed by line-based models. The holdout comparison above uses 107 completed games with paired inputs. A pending game was excluded from grading. Comparisons outside the holdout are descriptive because earlier rows contributed to selection.

An exploratory run used an expanded history file before that input change was detected. Its holdout results were seen. The final run restored the original frozen history and original validation selection procedure. The reported evaluation is therefore a transparent retrospective holdout, not a pristine prospective experiment.

Saved record timestamps preceded the saved tip times, but mutable historical pages do not prove original publication time or that a line was available at a chosen cutoff. Exact provider equations were unavailable. The independent model omitted player and injury inputs, explicit rest effects, and probable lineups. Probabilities were not calibrated. Prices, vig, costs, and staking were not evaluated. The results support a learning baseline and a future prospective ledger, not a profit claim.

## Next evidence to preserve

Before a game, save the input cutoff, forecast, model version, and quoted market price without replacing earlier entries. After the game, attach the independently checked final score. Evaluate the prespecified model on a new prospective period. Report both eligible games and exclusions, paired baseline comparisons, margin error, probability calibration when probabilities exist, and results after quoted prices and costs if making a wagering claim.
