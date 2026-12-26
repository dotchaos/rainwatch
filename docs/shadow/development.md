# Shadow scoring: DEVELOPMENT replay, not evidence

Protocol start 2026-12-26 19:00 UTC. Forecasts before it: 600; usable for all three methods: 600 (2026-12-01T16:05 to 2026-12-26T18:04 UTC).

## Hour in progress (identical for all three by definition)

Same 596 verified hours for every method; 1 heavy (0.20"+) in 1 storms, 12 at 0.05"+; radar led 563.

| | control | radar_h0 | max_p |
|---|---|---|---|
| Hours differing by 0.05 or more (amount or chance) | 0 | 0 | 0 |
| Heavy hours caught, exact hour | 0 of 1 | 0 of 1 | 0 of 1 |
| False alarms, exact hour | 3 | 3 | 3 |
| Heavy hours caught, within 1 h | 0 of 1 | 0 of 1 | 0 of 1 |
| False alarms, none within 1 h | 3 | 3 | 3 |
| Heavy storms caught | 1 of 1 | 1 of 1 | 1 of 1 |
| Storms or days with only false alarms | 2 | 2 | 2 |
| Heavy by amount: caught / false | 0 / 1 | 0 / 1 | not scored |
| Amount error, all hours (in) | 0.0031 | 0.0031 | not scored |
| Amount error, 0.05"+ hours (in) | 0.068 | 0.068 | not scored |
| Amount bias, 0.05"+ hours (in) | -0.061 | -0.061 | not scored |
| Heavy-chance Brier score | 0.0033 | 0.0033 | 0.0033 |
| Brier, production's 2% radar floor read as 0 | 0.0029 | 0.0029 | 0.0029 |
| Heavy hours expected / observed | 12.7 / 1 | 12.7 / 1 | 12.7 / 1 |

## Next full hour

Same 594 verified hours for every method; 1 heavy (0.20"+) in 1 storms, 12 at 0.05"+; radar led 552.

| | control | radar_h0 | max_p |
|---|---|---|---|
| Hours differing by 0.05 or more (amount or chance) | 0 | 6 | 0 |
| Heavy hours caught, exact hour | 0 of 1 | 0 of 1 | 0 of 1 |
| False alarms, exact hour | 0 | 0 | 0 |
| Heavy hours caught, within 1 h | 0 of 1 | 0 of 1 | 0 of 1 |
| False alarms, none within 1 h | 0 | 0 | 0 |
| Heavy storms caught | 0 of 1 | 0 of 1 | 0 of 1 |
| Storms or days with only false alarms | 0 | 0 | 0 |
| Heavy by amount: caught / false | 0 / 0 | 0 / 0 | not scored |
| Amount error, all hours (in) | 0.0025 | 0.0031 | not scored |
| Amount error, 0.05"+ hours (in) | 0.073 | 0.070 | not scored |
| Amount bias, 0.05"+ hours (in) | -0.073 | -0.070 | not scored |
| Heavy-chance Brier score | 0.0020 | 0.0017 | 0.0021 |
| Brier, production's 2% radar floor read as 0 | 0.0017 | 0.0017 | 0.0018 |
| Heavy hours expected / observed | 11.2 / 1 | 0.3 / 1 | 11.3 / 1 |

Calibration: hours, mean forecast chance, heavy hours observed

| Chance | control | radar_h0 | max_p |
|---|---|---|---|
| 0%–5% | 593, 0.02, 1 | 594, 0.00, 1 | 593, 0.02, 1 |
| 5%–20% | 1, 0.19, 0 | 0, –, 0 | 1, 0.19, 0 |
| 20%–40% | 0, –, 0 | 0, –, 0 | 0, –, 0 |
| 40%–60% | 0, –, 0 | 0, –, 0 | 0, –, 0 |
| 60%–100% | 0, –, 0 | 0, –, 0 | 0, –, 0 |

- radar_h0 minus control: Brier -0.0003 (95% -0.0005 to -0.0002); amount error on 0.05"+ hours -0.003" (95% -0.009 to +0.004)
- max_p minus control: Brier +0.0000 (95% +0.0000 to +0.0000)

### By storm

Each cell: heavy hours caught/missed/false; Brier; amount error on 0.05"+ hours (not for max_p, whose amount is the control's).

| Storm (PST) | Verified hours | Rain | Wettest hour | Heavy hours | control | radar_h0 | max_p |
|---|---|---|---|---|---|---|---|
| Dec 3 6 AM to Dec 3 3 PM | 21 | 0.51" | 0.14" | 0 | 0/0/0; 0.0004; 0.066" | 0/0/0; 0.0000; 0.070" | 0/0/0; 0.0004 |
| Dec 20 12 PM to Dec 21 12 PM | 36 | 0.86" | 0.20" | 1 | 0/1/0; 0.0270; 0.079" | 0/1/0; 0.0278; 0.070" | 0/1/0; 0.0270 |
| All other hours | 537 | 0.22" | 0.03" | 0 | 0/0/0; 0.0004; – | 0/0/0; 0.0000; – | 0/0/0; 0.0005 |

### Driveway-relevant rainfall (separate from heavy hours)

The card's driveway level: 0.45"+ in the hour, or 0.25"+ more than an hour already at 0.20"+, or 0.80"+ in three hours. It is provisional: rainfall reaching it is not a flood at this address. Called when the share of runs is 10% or more, as on the card.

Same 587 hours for every method (7 left out for all: a run or a neighbouring gauge hour missing); 0 reached the level.

| | control | radar_h0 | max_p |
|---|---|---|---|
| Hours caught | 0 of 0 | 0 of 0 | 0 of 0 |
| False alarms | 0 | 0 | 0 |
| Brier score | 0.00000 | 0.00000 | 0.00000 |
| Hours expected / observed | 0.0 / 0 | 0.0 / 0 | 0.0 / 0 |

## Peak in the next 6 hours

Same 13 issue hours with a 0.10"+ hour ahead, in 2 storms.

| Mean error | control | radar_h0 | max_p |
|---|---|---|---|
| Peak timing, by amount (h) | 1.58 | 1.54 | not scored |
| Peak timing, by heavy chance (h) | 2.35 | 2.69 | 2.35 |
| Peak amount (in) | 0.137 | 0.140 | not scored |
