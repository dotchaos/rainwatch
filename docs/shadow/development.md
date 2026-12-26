# Shadow scoring: DEVELOPMENT replay, not evidence

Protocol start 2026-12-26 19:00 UTC. Forecasts before it: 599; usable for all three methods: 599 (2026-12-01T16:05 to 2026-12-26T17:02 UTC).

## Hour in progress (identical for all three by definition)

Same 595 verified hours for every method; 1 heavy (0.20"+) in 1 storms, 12 at 0.05"+; radar led 562.

| | control | radar_h0 | max_p |
|---|---|---|---|
| Hours differing by 0.05 or more (amount or chance) | 0 | 0 | 0 |
| Heavy hours caught, exact hour | 0 of 1 | 0 of 1 | 0 of 1 |
| False alarms, exact hour | 2 | 2 | 2 |
| Heavy hours caught, within 1 h | 0 of 1 | 0 of 1 | 0 of 1 |
| False alarms, none within 1 h | 2 | 2 | 2 |
| Heavy storms caught | 1 of 1 | 1 of 1 | 1 of 1 |
| Storms or days with only false alarms | 1 | 1 | 1 |
| Heavy by amount: caught / false | 0 / 0 | 0 / 0 | 0 / 0 |
| Amount error, all hours (in) | 0.0026 | 0.0026 | 0.0026 |
| Amount error, 0.05"+ hours (in) | 0.068 | 0.068 | 0.068 |
| Amount bias, 0.05"+ hours (in) | -0.061 | -0.061 | -0.061 |
| Heavy-chance Brier score | 0.0023 | 0.0023 | 0.0023 |
| Brier, production's 2% radar floor read as 0 | 0.0020 | 0.0020 | 0.0020 |
| Heavy hours expected / observed | 11.9 / 1 | 11.9 / 1 | 11.9 / 1 |

## Next full hour

Same 593 verified hours for every method; 1 heavy (0.20"+) in 1 storms, 12 at 0.05"+; radar led 551.

| | control | radar_h0 | max_p |
|---|---|---|---|
| Hours differing by 0.05 or more (amount or chance) | 0 | 5 | 0 |
| Heavy hours caught, exact hour | 0 of 1 | 0 of 1 | 0 of 1 |
| False alarms, exact hour | 0 | 0 | 0 |
| Heavy hours caught, within 1 h | 0 of 1 | 0 of 1 | 0 of 1 |
| False alarms, none within 1 h | 0 | 0 | 0 |
| Heavy storms caught | 0 of 1 | 0 of 1 | 0 of 1 |
| Storms or days with only false alarms | 0 | 0 | 0 |
| Heavy by amount: caught / false | 0 / 0 | 0 / 0 | 0 / 0 |
| Amount error, all hours (in) | 0.0025 | 0.0031 | 0.0025 |
| Amount error, 0.05"+ hours (in) | 0.073 | 0.070 | 0.073 |
| Amount bias, 0.05"+ hours (in) | -0.073 | -0.070 | -0.073 |
| Heavy-chance Brier score | 0.0021 | 0.0017 | 0.0021 |
| Brier, production's 2% radar floor read as 0 | 0.0017 | 0.0017 | 0.0018 |
| Heavy hours expected / observed | 11.2 / 1 | 0.3 / 1 | 11.3 / 1 |

Calibration: hours, mean forecast chance, heavy hours observed

| Chance | control | radar_h0 | max_p |
|---|---|---|---|
| 0%–5% | 592, 0.02, 1 | 593, 0.00, 1 | 592, 0.02, 1 |
| 5%–20% | 1, 0.19, 0 | 0, –, 0 | 1, 0.19, 0 |
| 20%–40% | 0, –, 0 | 0, –, 0 | 0, –, 0 |
| 40%–60% | 0, –, 0 | 0, –, 0 | 0, –, 0 |
| 60%–100% | 0, –, 0 | 0, –, 0 | 0, –, 0 |

- radar_h0 minus control: Brier -0.0003 (95% -0.0005 to -0.0002); amount error on 0.05"+ hours -0.003" (95% -0.009 to +0.004)
- max_p minus control: Brier +0.0000 (95% +0.0000 to +0.0000); amount error on 0.05"+ hours +0.000" (95% +0.000 to +0.000)

## Peak in the next 6 hours

Same 13 issue hours with a 0.10"+ hour ahead, in 2 storms.

| Mean error | control | radar_h0 | max_p |
|---|---|---|---|
| Peak timing, by amount (h) | 1.58 | 1.54 | 1.58 |
| Peak timing, by heavy chance (h) | 2.35 | 2.69 | 2.35 |
| Peak amount (in) | 0.137 | 0.140 | 0.137 |
