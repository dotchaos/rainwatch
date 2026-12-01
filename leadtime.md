# Lead-time scorecards vs the Mint gauge

Generated 2026-12-01T10:46 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 424 | 0.012 | +0.001 | 5 | 1 | 10 | 0.83 | 0.67 | 0.31 |
| ens | 424 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| radar | 418 | 0.013 | +0.001 | 5 | 1 | 10 | 0.83 | 0.67 | 0.31 |
| hrrr | 414 | 0.018 | -0.005 | 1 | 5 | 4 | 0.17 | 0.8 | 0.1 |
| nbm | 421 | 0.013 | -0.003 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 423 | 0.013 | -0.002 | 1 | 5 | 3 | 0.17 | 0.75 | 0.11 |
| nws | 424 | 0.016 | -0.001 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 377 | 0.007 | -0.000 | 0 | 1 | 4 |
| radar-corroborated | 32 | 0.087 | +0.014 | 5 | 0 | 6 |
| models | 15 | 0.000 | +0.000 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 7, Flood Advisory 17, HRRR 12, Mint gauge 0.23" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 5, ensemble 12

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 403 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 6 | 0.11 | too few |
| heavy | 0.20–0.50 | 1 | 0.46 | too few |
| heavy | 0.50–0.80 | 9 | 0.67 | too few |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 345 | 0.02 | 0.06 |
| any | 0.05–0.20 | 12 | 0.11 | 0.50 |
| any | 0.20–0.50 | 13 | 0.35 | 0.61 |
| any | 0.50–0.80 | 14 | 0.65 | 0.57 |
| any | 0.80–1.00 | 40 | 0.88 | 0.93 |

Card gear vs the gauge (0–1 h): 349 hours · exact 311 · over 12 · under 26 · heavy hours the card under-geared: 1 · Sandbags the gauge didn't support: 5

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 422 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| ens | 422 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| hrrr | 413 | 0.021 | +0.001 | 1 | 5 | 9 | 0.17 | 0.9 | 0.07 |
| nbm | 419 | 0.012 | -0.002 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 421 | 0.014 | -0.002 | 1 | 5 | 2 | 0.17 | 0.67 | 0.12 |
| nws | 422 | 0.015 | -0.001 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 411 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 271 | 0.00 | 0.02 |
| any | 0.05–0.20 | 42 | 0.10 | 0.17 |
| any | 0.20–0.50 | 49 | 0.37 | 0.39 |
| any | 0.50–0.80 | 28 | 0.62 | 0.57 |
| any | 0.80–1.00 | 32 | 0.92 | 0.88 |

Card gear vs the gauge (1–3 h): 347 hours · exact 308 · over 18 · under 21 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 4

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 420 | 0.011 | -0.005 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| ens | 420 | 0.012 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| hrrr | 418 | 0.017 | -0.002 | 2 | 4 | 4 | 0.33 | 0.67 | 0.2 |
| nbm | 420 | 0.013 | -0.002 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 420 | 0.013 | -0.001 | 1 | 5 | 2 | 0.17 | 0.67 | 0.12 |
| nws | 420 | 0.016 | -0.001 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 411 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 2 | 0.12 | too few |
| heavy | 0.20–0.50 | 3 | 0.38 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 273 | 0.00 | 0.03 |
| any | 0.05–0.20 | 42 | 0.11 | 0.12 |
| any | 0.20–0.50 | 48 | 0.38 | 0.40 |
| any | 0.50–0.80 | 27 | 0.62 | 0.52 |
| any | 0.80–1.00 | 30 | 0.91 | 0.90 |

Card gear vs the gauge (3–6 h): 345 hours · exact 304 · over 20 · under 21 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 4
