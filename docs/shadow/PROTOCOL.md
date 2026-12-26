# Shadow scoring protocol: near-term radar alternatives

Frozen Dec 26 2026, before the first scored forecast. Applies to forecasts issued from **Dec 26 2026, 11:00 AM PST**
(19:00 UTC). Production is unchanged; the scorer (`tools/shadow_score.py`) only reads the archive.

## What is compared
| Method | Hour in progress | Next hour: amount | Next hour: heavy chance | Later hours |
|---|---|---|---|---|
| `control` | production | production (radar when it leads) | production | production |
| `radar_h0` | production | ensemble | ensemble | production |
| `max_p` | production | production | higher of production and ensemble | production |

- "Ensemble" is what production publishes for any hour radar does not lead: the interval's average rate and the share of
  runs averaging 0.20"/h or more. On the archive to Dec 26 this rebuilds all 42,605 published model hours exactly.
- `max_p` changes a chance, not an amount, so its amount error and its timing by amount equal the control's by definition.
- All three are identical for the hour in progress, so any difference comes from the next hour.

## Identical samples
The first forecast of each clock hour (the one production archives). A forecast counts only if all three methods have
every value, and an hour only if the Mint gauge verified it. Nothing is dropped for one method alone.

## Measures
- Detection and false alarms: chance 20% or more against 0.20" or more, exact hour and within one hour, by hour and storm.
- Amount error and bias, all hours and hours of 0.05"+; peak amount over six hours.
- Peak timing over six hours, by amount and by heavy chance, for windows with a 0.10"+ hour.
- Calibration: chance bins, heavy hours expected and observed, Brier score (also with production's 2% floor on radar
  hours read as 0, since that floor alone costs it on dry hours). 95% intervals resample whole storms.

## Originals kept
Production's archive is never written to. Each run also saves every forecast it scored, with production's published values, the
alternatives, the gauge, and the SHA-256 of the archive line it came from (`prospective-samples.jsonl`).

## Review (provisional, accepted by John Dec 26)
Ten heavy hours across five separate storms is a **review milestone**, not an adoption threshold. Reaching it starts a
review; nothing is adopted automatically, and no result here changes production. At the review:
- both alternatives, for the next hour: more heavy hours caught than the control within one hour, no more than one false
  alarm added per extra hour caught, and a Brier score no worse with the 2% floor read as 0;
- `radar_h0` also: amount error on 0.05"+ hours no worse;
- `max_p` is a probability-only alternative: judged on detection, false alarms, Brier score, calibration and driveway
  shares. Its amounts and timing by amount are the control's and are reported as "not scored";
- results are read storm by storm, and driveway-relevant rainfall on its own, before any total.

## Amendment 1 (Dec 26, 11 AM hour, before any forecast issued since the start had been scored)
Measures added at John's request; the methods, start time, samples and heavy threshold are unchanged.
- **By storm:** hits, misses, false alarms, Brier score and amount error for each storm, with all other hours on one line.
- **Driveway-relevant rainfall:** next-hour share of runs at the card's driveway level (0.45"+ in the hour, 0.25"+ more
  than an hour already at 0.20"+, or 0.80"+ in three hours), called at the card's own 10%, against the same level in the
  gauge. `radar_h0` uses the ensemble's share, rebuilt from the archived members; `max_p` takes the higher share. The level
  is provisional: reaching it means enough rain to matter for the driveway, not that it flooded.

## How it runs
On demand, against forecasts production already saved. No production step, schedule or storage was added.

## Limits
One gauge about a mile away, read at :43. The alternatives came out of the Nov 13 to Dec 26 study, so only later storms
count as evidence. `development.md` replays Dec 1 to 26 to check the pipeline only. If the 15-minute updates stop, those
hours are missing, not dry.
