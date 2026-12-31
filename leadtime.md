# Lead-time scorecards vs the Mint gauge

Generated 2026-12-31T22:21 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1151 | 0.009 | -0.001 | 7 | 5 | 22 | 0.58 | 0.76 | 0.21 |
| ens | 1151 | 0.009 | -0.003 | 5 | 7 | 10 | 0.42 | 0.67 | 0.23 |
| radar | 1128 | 0.010 | -0.001 | 7 | 5 | 22 | 0.58 | 0.76 | 0.21 |
| hrrr | 1139 | 0.014 | -0.003 | 2 | 10 | 9 | 0.17 | 0.82 | 0.1 |
| nbm | 1146 | 0.010 | -0.002 | 2 | 10 | 5 | 0.17 | 0.71 | 0.12 |
| ecmwf | 1149 | 0.010 | -0.001 | 1 | 11 | 3 | 0.08 | 0.75 | 0.07 |
| nws | 1151 | 0.011 | -0.001 | 0 | 12 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 1041 | 0.006 | -0.001 | 1 | 3 | 9 |
| radar-corroborated | 59 | 0.082 | +0.006 | 6 | 2 | 13 |
| models | 51 | 0.003 | -0.003 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 8, Flood Advisory 17, HRRR 24, Mint gauge 0.20" last hour 2, Mint gauge 0.23" last hour 2, Mint gauge 0.24" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 2, Mint gauge 0.32" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 13, ensemble 26

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1109 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 13 | 0.11 | 0.08 |
| heavy | 0.20–0.50 | 8 | 0.33 | too few |
| heavy | 0.50–0.80 | 13 | 0.68 | 0.23 |
| heavy | 0.80–1.00 | 8 | 0.85 | too few |
| any | 0.00–0.05 | 984 | 0.02 | 0.05 |
| any | 0.05–0.20 | 28 | 0.11 | 0.50 |
| any | 0.20–0.50 | 27 | 0.34 | 0.67 |
| any | 0.50–0.80 | 30 | 0.66 | 0.80 |
| any | 0.80–1.00 | 82 | 0.87 | 0.94 |

Card gear vs the gauge (0–1 h): 1076 hours · exact 977 · over 24 · under 75 · heavy hours the card under-geared: 5 · Sandbags the gauge didn't support: 7

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1148 | 0.009 | -0.003 | 4 | 8 | 9 | 0.33 | 0.69 | 0.19 |
| ens | 1148 | 0.009 | -0.003 | 5 | 7 | 10 | 0.42 | 0.67 | 0.23 |
| hrrr | 1136 | 0.016 | +0.001 | 3 | 9 | 18 | 0.25 | 0.86 | 0.1 |
| nbm | 1143 | 0.009 | -0.002 | 3 | 9 | 3 | 0.25 | 0.5 | 0.2 |
| ecmwf | 1146 | 0.010 | -0.001 | 1 | 11 | 2 | 0.08 | 0.67 | 0.07 |
| nws | 1148 | 0.011 | -0.001 | 0 | 12 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1128 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 7 | 0.13 | too few |
| heavy | 0.20–0.50 | 8 | 0.37 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 852 | 0.00 | 0.02 |
| any | 0.05–0.20 | 60 | 0.10 | 0.27 |
| any | 0.20–0.50 | 79 | 0.36 | 0.38 |
| any | 0.50–0.80 | 72 | 0.63 | 0.53 |
| any | 0.80–1.00 | 85 | 0.93 | 0.88 |

Card gear vs the gauge (1–3 h): 1073 hours · exact 965 · over 50 · under 58 · heavy hours the card under-geared: 6 · Sandbags the gauge didn't support: 5

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1147 | 0.009 | -0.003 | 4 | 8 | 9 | 0.33 | 0.69 | 0.19 |
| ens | 1147 | 0.009 | -0.003 | 5 | 7 | 10 | 0.42 | 0.67 | 0.23 |
| hrrr | 1144 | 0.014 | -0.001 | 2 | 10 | 12 | 0.17 | 0.86 | 0.08 |
| nbm | 1147 | 0.010 | -0.001 | 5 | 7 | 4 | 0.42 | 0.44 | 0.31 |
| ecmwf | 1147 | 0.010 | -0.001 | 1 | 11 | 2 | 0.08 | 0.67 | 0.07 |
| nws | 1147 | 0.011 | -0.001 | 0 | 12 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1124 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 10 | 0.11 | 0.20 |
| heavy | 0.20–0.50 | 9 | 0.36 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 852 | 0.00 | 0.03 |
| any | 0.05–0.20 | 64 | 0.11 | 0.23 |
| any | 0.20–0.50 | 74 | 0.37 | 0.39 |
| any | 0.50–0.80 | 68 | 0.62 | 0.50 |
| any | 0.80–1.00 | 89 | 0.92 | 0.86 |

Card gear vs the gauge (3–6 h): 1072 hours · exact 957 · over 57 · under 58 · heavy hours the card under-geared: 7 · Sandbags the gauge didn't support: 4
