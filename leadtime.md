# Lead-time scorecards vs the Mint gauge

Generated 2026-11-29T18:59 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 385 | 0.012 | +0.002 | 5 | 1 | 10 | 0.83 | 0.67 | 0.31 |
| ens | 385 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| radar | 379 | 0.013 | +0.002 | 5 | 1 | 10 | 0.83 | 0.67 | 0.31 |
| hrrr | 377 | 0.018 | -0.005 | 1 | 5 | 4 | 0.17 | 0.8 | 0.1 |
| nbm | 382 | 0.013 | -0.002 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 384 | 0.013 | -0.001 | 1 | 5 | 3 | 0.17 | 0.75 | 0.11 |
| nws | 385 | 0.016 | -0.000 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 338 | 0.006 | +0.001 | 0 | 1 | 4 |
| radar-corroborated | 32 | 0.087 | +0.014 | 5 | 0 | 6 |
| models | 15 | 0.000 | +0.000 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 7, Flood Advisory 17, HRRR 12, Mint gauge 0.23" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 5, ensemble 12

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 364 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 6 | 0.11 | too few |
| heavy | 0.20–0.50 | 1 | 0.46 | too few |
| heavy | 0.50–0.80 | 9 | 0.67 | too few |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 315 | 0.02 | 0.04 |
| any | 0.05–0.20 | 9 | 0.10 | too few |
| any | 0.20–0.50 | 9 | 0.33 | too few |
| any | 0.50–0.80 | 13 | 0.64 | 0.54 |
| any | 0.80–1.00 | 39 | 0.88 | 0.92 |

Card gear vs the gauge (0–1 h): 310 hours · exact 285 · over 12 · under 13 · heavy hours the card under-geared: 1 · Sandbags the gauge didn't support: 5

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 383 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| ens | 383 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| hrrr | 375 | 0.019 | +0.001 | 1 | 5 | 8 | 0.17 | 0.89 | 0.07 |
| nbm | 380 | 0.012 | -0.002 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 382 | 0.013 | -0.002 | 1 | 5 | 2 | 0.17 | 0.67 | 0.12 |
| nws | 383 | 0.015 | -0.000 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 372 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 259 | 0.00 | 0.02 |
| any | 0.05–0.20 | 37 | 0.10 | 0.16 |
| any | 0.20–0.50 | 33 | 0.39 | 0.33 |
| any | 0.50–0.80 | 27 | 0.62 | 0.59 |
| any | 0.80–1.00 | 27 | 0.92 | 0.85 |

Card gear vs the gauge (1–3 h): 308 hours · exact 280 · over 17 · under 11 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 4

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 381 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| ens | 381 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| hrrr | 379 | 0.016 | -0.003 | 2 | 4 | 3 | 0.33 | 0.6 | 0.22 |
| nbm | 381 | 0.013 | -0.002 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 381 | 0.013 | -0.001 | 1 | 5 | 2 | 0.17 | 0.67 | 0.12 |
| nws | 381 | 0.016 | -0.001 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 372 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 2 | 0.12 | too few |
| heavy | 0.20–0.50 | 3 | 0.38 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 261 | 0.00 | 0.03 |
| any | 0.05–0.20 | 36 | 0.11 | 0.14 |
| any | 0.20–0.50 | 33 | 0.39 | 0.33 |
| any | 0.50–0.80 | 26 | 0.62 | 0.54 |
| any | 0.80–1.00 | 25 | 0.91 | 0.88 |

Card gear vs the gauge (3–6 h): 306 hours · exact 276 · over 19 · under 11 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 4
