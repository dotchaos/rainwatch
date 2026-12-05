# Lead-time scorecards vs the Mint gauge

Generated 2026-12-05T12:49 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 520 | 0.011 | -0.000 | 5 | 1 | 10 | 0.83 | 0.67 | 0.31 |
| ens | 520 | 0.010 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| radar | 510 | 0.011 | +0.000 | 5 | 1 | 10 | 0.83 | 0.67 | 0.31 |
| hrrr | 508 | 0.016 | -0.005 | 1 | 5 | 4 | 0.17 | 0.8 | 0.1 |
| nbm | 515 | 0.011 | -0.003 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 518 | 0.012 | -0.002 | 1 | 5 | 3 | 0.17 | 0.75 | 0.11 |
| nws | 520 | 0.014 | -0.001 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 465 | 0.006 | -0.001 | 0 | 1 | 4 |
| radar-corroborated | 32 | 0.087 | +0.014 | 5 | 0 | 6 |
| models | 23 | 0.000 | +0.000 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 7, Flood Advisory 17, HRRR 12, Mint gauge 0.23" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 5, ensemble 12

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 498 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 7 | 0.11 | too few |
| heavy | 0.20–0.50 | 1 | 0.46 | too few |
| heavy | 0.50–0.80 | 9 | 0.67 | too few |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 429 | 0.02 | 0.05 |
| any | 0.05–0.20 | 14 | 0.11 | 0.50 |
| any | 0.20–0.50 | 16 | 0.34 | 0.56 |
| any | 0.50–0.80 | 16 | 0.65 | 0.62 |
| any | 0.80–1.00 | 45 | 0.87 | 0.93 |

Card gear vs the gauge (0–1 h): 445 hours · exact 404 · over 12 · under 29 · heavy hours the card under-geared: 1 · Sandbags the gauge didn't support: 5

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 518 | 0.010 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| ens | 518 | 0.010 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| hrrr | 506 | 0.020 | +0.003 | 1 | 5 | 12 | 0.17 | 0.92 | 0.06 |
| nbm | 513 | 0.011 | -0.002 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 516 | 0.012 | -0.002 | 1 | 5 | 2 | 0.17 | 0.67 | 0.12 |
| nws | 518 | 0.014 | -0.001 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 507 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 350 | 0.00 | 0.02 |
| any | 0.05–0.20 | 48 | 0.10 | 0.15 |
| any | 0.20–0.50 | 51 | 0.37 | 0.41 |
| any | 0.50–0.80 | 31 | 0.63 | 0.61 |
| any | 0.80–1.00 | 38 | 0.92 | 0.84 |

Card gear vs the gauge (1–3 h): 443 hours · exact 399 · over 20 · under 24 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 4

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 516 | 0.010 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| ens | 516 | 0.010 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| hrrr | 513 | 0.015 | -0.002 | 2 | 4 | 4 | 0.33 | 0.67 | 0.2 |
| nbm | 516 | 0.011 | -0.002 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 516 | 0.012 | -0.001 | 1 | 5 | 2 | 0.17 | 0.67 | 0.12 |
| nws | 516 | 0.014 | -0.002 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 507 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 2 | 0.12 | too few |
| heavy | 0.20–0.50 | 3 | 0.38 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 351 | 0.00 | 0.03 |
| any | 0.05–0.20 | 48 | 0.10 | 0.10 |
| any | 0.20–0.50 | 50 | 0.38 | 0.42 |
| any | 0.50–0.80 | 31 | 0.62 | 0.55 |
| any | 0.80–1.00 | 36 | 0.91 | 0.86 |

Card gear vs the gauge (3–6 h): 441 hours · exact 394 · over 23 · under 24 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 4
