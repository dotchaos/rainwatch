# Lead-time scorecards vs the Mint gauge

Generated 2026-12-31T06:01 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1135 | 0.009 | -0.001 | 7 | 4 | 20 | 0.64 | 0.74 | 0.23 |
| ens | 1135 | 0.009 | -0.003 | 5 | 6 | 10 | 0.45 | 0.67 | 0.24 |
| radar | 1112 | 0.009 | -0.001 | 7 | 4 | 20 | 0.64 | 0.74 | 0.23 |
| hrrr | 1123 | 0.013 | -0.003 | 2 | 9 | 9 | 0.18 | 0.82 | 0.1 |
| nbm | 1130 | 0.009 | -0.002 | 2 | 9 | 5 | 0.18 | 0.71 | 0.12 |
| ecmwf | 1133 | 0.010 | -0.001 | 1 | 10 | 3 | 0.09 | 0.75 | 0.07 |
| nws | 1135 | 0.010 | -0.001 | 0 | 11 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 1026 | 0.005 | -0.001 | 1 | 2 | 7 |
| radar-corroborated | 58 | 0.082 | +0.007 | 6 | 2 | 13 |
| models | 51 | 0.003 | -0.003 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 8, Flood Advisory 17, HRRR 24, Mint gauge 0.20" last hour 1, Mint gauge 0.23" last hour 2, Mint gauge 0.24" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 2, Mint gauge 0.32" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 13, ensemble 26

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1096 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 12 | 0.10 | 0.08 |
| heavy | 0.20–0.50 | 7 | 0.35 | too few |
| heavy | 0.50–0.80 | 12 | 0.68 | 0.25 |
| heavy | 0.80–1.00 | 8 | 0.85 | too few |
| any | 0.00–0.05 | 977 | 0.02 | 0.05 |
| any | 0.05–0.20 | 28 | 0.11 | 0.50 |
| any | 0.20–0.50 | 25 | 0.34 | 0.64 |
| any | 0.50–0.80 | 28 | 0.66 | 0.79 |
| any | 0.80–1.00 | 77 | 0.87 | 0.94 |

Card gear vs the gauge (0–1 h): 1060 hours · exact 967 · over 21 · under 72 · heavy hours the card under-geared: 4 · Sandbags the gauge didn't support: 7

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1132 | 0.009 | -0.003 | 4 | 7 | 9 | 0.36 | 0.69 | 0.2 |
| ens | 1132 | 0.009 | -0.003 | 5 | 6 | 10 | 0.45 | 0.67 | 0.24 |
| hrrr | 1120 | 0.016 | +0.001 | 2 | 9 | 18 | 0.18 | 0.9 | 0.07 |
| nbm | 1127 | 0.009 | -0.002 | 3 | 8 | 3 | 0.27 | 0.5 | 0.21 |
| ecmwf | 1130 | 0.010 | -0.001 | 1 | 10 | 2 | 0.09 | 0.67 | 0.08 |
| nws | 1132 | 0.010 | -0.001 | 0 | 11 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1112 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 7 | 0.13 | too few |
| heavy | 0.20–0.50 | 8 | 0.37 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 852 | 0.00 | 0.02 |
| any | 0.05–0.20 | 59 | 0.10 | 0.27 |
| any | 0.20–0.50 | 76 | 0.36 | 0.37 |
| any | 0.50–0.80 | 66 | 0.63 | 0.53 |
| any | 0.80–1.00 | 79 | 0.93 | 0.89 |

Card gear vs the gauge (1–3 h): 1057 hours · exact 956 · over 46 · under 55 · heavy hours the card under-geared: 5 · Sandbags the gauge didn't support: 5

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1131 | 0.009 | -0.003 | 4 | 7 | 9 | 0.36 | 0.69 | 0.2 |
| ens | 1131 | 0.009 | -0.003 | 5 | 6 | 10 | 0.45 | 0.67 | 0.24 |
| hrrr | 1128 | 0.013 | -0.002 | 2 | 9 | 11 | 0.18 | 0.85 | 0.09 |
| nbm | 1131 | 0.009 | -0.001 | 5 | 6 | 4 | 0.45 | 0.44 | 0.33 |
| ecmwf | 1131 | 0.010 | -0.001 | 1 | 10 | 2 | 0.09 | 0.67 | 0.08 |
| nws | 1131 | 0.011 | -0.001 | 0 | 11 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1108 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 10 | 0.11 | 0.20 |
| heavy | 0.20–0.50 | 9 | 0.36 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 852 | 0.00 | 0.03 |
| any | 0.05–0.20 | 63 | 0.11 | 0.24 |
| any | 0.20–0.50 | 71 | 0.37 | 0.38 |
| any | 0.50–0.80 | 62 | 0.61 | 0.50 |
| any | 0.80–1.00 | 83 | 0.92 | 0.87 |

Card gear vs the gauge (3–6 h): 1056 hours · exact 948 · over 53 · under 55 · heavy hours the card under-geared: 6 · Sandbags the gauge didn't support: 4
