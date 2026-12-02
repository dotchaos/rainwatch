# Lead-time scorecards vs the Mint gauge

Generated 2026-12-02T07:01 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 445 | 0.012 | +0.001 | 5 | 1 | 10 | 0.83 | 0.67 | 0.31 |
| ens | 445 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| radar | 439 | 0.012 | +0.001 | 5 | 1 | 10 | 0.83 | 0.67 | 0.31 |
| hrrr | 434 | 0.017 | -0.005 | 1 | 5 | 4 | 0.17 | 0.8 | 0.1 |
| nbm | 441 | 0.012 | -0.003 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 443 | 0.013 | -0.002 | 1 | 5 | 3 | 0.17 | 0.75 | 0.11 |
| nws | 445 | 0.015 | -0.001 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 397 | 0.006 | -0.000 | 0 | 1 | 4 |
| radar-corroborated | 32 | 0.087 | +0.014 | 5 | 0 | 6 |
| models | 16 | 0.000 | +0.000 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 7, Flood Advisory 17, HRRR 12, Mint gauge 0.23" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 5, ensemble 12

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 424 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 6 | 0.11 | too few |
| heavy | 0.20–0.50 | 1 | 0.46 | too few |
| heavy | 0.50–0.80 | 9 | 0.67 | too few |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 364 | 0.02 | 0.05 |
| any | 0.05–0.20 | 13 | 0.12 | 0.54 |
| any | 0.20–0.50 | 13 | 0.35 | 0.61 |
| any | 0.50–0.80 | 15 | 0.66 | 0.60 |
| any | 0.80–1.00 | 40 | 0.88 | 0.93 |

Card gear vs the gauge (0–1 h): 370 hours · exact 331 · over 12 · under 27 · heavy hours the card under-geared: 1 · Sandbags the gauge didn't support: 5

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 443 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| ens | 443 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| hrrr | 432 | 0.020 | +0.001 | 1 | 5 | 10 | 0.17 | 0.91 | 0.06 |
| nbm | 439 | 0.012 | -0.002 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 441 | 0.013 | -0.002 | 1 | 5 | 2 | 0.17 | 0.67 | 0.12 |
| nws | 443 | 0.015 | -0.001 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 432 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 287 | 0.00 | 0.02 |
| any | 0.05–0.20 | 45 | 0.10 | 0.16 |
| any | 0.20–0.50 | 51 | 0.37 | 0.41 |
| any | 0.50–0.80 | 28 | 0.62 | 0.57 |
| any | 0.80–1.00 | 32 | 0.92 | 0.88 |

Card gear vs the gauge (1–3 h): 368 hours · exact 327 · over 18 · under 23 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 4

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 441 | 0.011 | -0.005 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| ens | 441 | 0.011 | -0.004 | 3 | 3 | 4 | 0.5 | 0.57 | 0.3 |
| hrrr | 438 | 0.016 | -0.002 | 2 | 4 | 4 | 0.33 | 0.67 | 0.2 |
| nbm | 441 | 0.012 | -0.002 | 2 | 4 | 1 | 0.33 | 0.33 | 0.29 |
| ecmwf | 441 | 0.013 | -0.001 | 1 | 5 | 2 | 0.17 | 0.67 | 0.12 |
| nws | 441 | 0.015 | -0.001 | 0 | 6 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 432 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 2 | 0.12 | too few |
| heavy | 0.20–0.50 | 3 | 0.38 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 289 | 0.00 | 0.03 |
| any | 0.05–0.20 | 45 | 0.10 | 0.11 |
| any | 0.20–0.50 | 50 | 0.38 | 0.42 |
| any | 0.50–0.80 | 27 | 0.62 | 0.52 |
| any | 0.80–1.00 | 30 | 0.91 | 0.90 |

Card gear vs the gauge (3–6 h): 366 hours · exact 323 · over 20 · under 23 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 4
