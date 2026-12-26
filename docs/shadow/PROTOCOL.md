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

## Proposed pass mark (needs John's approval; not used to change anything)
Review after at least **10 heavy hours in 5 separate storms**. An alternative is worth proposing if, for the next hour, it
catches more heavy hours than the control within one hour, adds no more than one false alarm per extra hour caught, and
its Brier score is no worse with the floor read as 0. For `radar_h0`, amount error on 0.05"+ hours must also be no worse.

## Limits
One gauge about a mile away, read at :43. The alternatives came out of the Nov 13 to Dec 26 study, so only later storms
count as evidence. `development.md` replays Dec 1 to 26 to check the pipeline only. If the 15-minute updates stop, those
hours are missing, not dry.
