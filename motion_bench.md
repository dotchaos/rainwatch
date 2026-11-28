# Motion: simple alternatives vs production (identical R1 samples)

Samples: 101 issue times x 9 points where every method had a forecast and the next 60 min was observed. Per storm: Nov 15 33, Nov 18 35, Nov 24 33.

## R1: 60-min rain error, wet cases (MAE, inches; lower is better)

| Method | Nov 15 | Nov 18 | Nov 24 | Pooled | Pooled bias |
|---|---|---|---|---|---|
| production | 0.0379 | 0.0731 | 0.1073 | 0.0764 | +0.0096 |
| persistence | 0.0438 | 0.1793 | 0.1461 | 0.1388 | +0.0134 |
| steering | 0.0375 | 0.0469 | 0.1217 | 0.0715 | -0.0100 |
| pair_median | 0.0371 | 0.0530 | 0.1320 | 0.0772 | -0.0433 |
| pair_median_mv | 0.0361 | 0.0545 | 0.1244 | 0.0753 | -0.0629 |

## By lead time (pooled MAE, wet cases)

| Method | 0-15 | 15-30 | 30-60 |
|---|---|---|---|
| production | 0.0259 | 0.0371 | 0.0567 |
| persistence | 0.0353 | 0.0502 | 0.0956 |
| steering | 0.0238 | 0.0313 | 0.0532 |
| pair_median | 0.0229 | 0.0313 | 0.0634 |
| pair_median_mv | 0.0224 | 0.0312 | 0.0627 |

## By observed 60-min rain (pooled MAE; all cases in the bin)

| Method | < 0.05 | 0.05-0.20 | >= 0.20 |
|---|---|---|---|
| production | 0.0160 (n=541) | 0.0687 (n=245) | 0.1869 (n=123) |
| persistence | 0.0324 (n=541) | 0.1368 (n=245) | 0.2797 (n=123) |
| steering | 0.0115 (n=541) | 0.0576 (n=245) | 0.1899 (n=123) |
| pair_median | 0.0097 (n=541) | 0.0640 (n=245) | 0.2074 (n=123) |
| pair_median_mv | 0.0074 (n=541) | 0.0640 (n=245) | 0.2053 (n=123) |

## Heavy (>= 0.20" in 60 min): hits / misses / false alarms, pooled

| Method | Hits | Misses | False alarms | CSI |
|---|---|---|---|---|
| production | 79 | 44 | 36 | 0.497 |
| persistence | 42 | 81 | 91 | 0.196 |
| steering | 74 | 49 | 17 | 0.529 |
| pair_median | 41 | 82 | 13 | 0.301 |
| pair_median_mv | 31 | 92 | 0 | 0.252 |

## Production confidence vs its own R1 error (pooled MAE, wet cases)

| Confidence | Issue times | Production MAE | Persistence MAE, same samples |
|---|---|---|---|
| high | 3 | 0.1558 | 0.2462 |
| medium | 9 | 0.0922 | 0.1490 |
| low | 89 | 0.0715 | 0.1335 |
| (steering fallback used) | 23 | 0.0496 | 0.1323 |

## R1 / R2 comparability (R2's samples: next clock hour, block only)

| Storm | n (wet) | Production deterministic extrapolation MAE | Production delivered (ensemble median) MAE | Delivered bias |
|---|---|---|---|---|
| Nov 15 | 132 | 0.0601 | 0.0545 | -0.0271 |
| Nov 18 | 160 | 0.1611 | 0.1469 | -0.0804 |
| Nov 24 | 78 | 0.1077 | 0.0906 | +0.0240 |
| pooled | 370 | 0.1138 | 0.1024 | -0.0397 |
