# Lead-time scorecards vs the Mint gauge

Generated 2026-12-30T02:43 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1107 | 0.009 | -0.001 | 6 | 4 | 17 | 0.6 | 0.74 | 0.22 |
| ens | 1107 | 0.008 | -0.003 | 4 | 6 | 8 | 0.4 | 0.67 | 0.22 |
| radar | 1084 | 0.009 | -0.001 | 6 | 4 | 17 | 0.6 | 0.74 | 0.22 |
| hrrr | 1095 | 0.013 | -0.002 | 2 | 8 | 8 | 0.2 | 0.8 | 0.11 |
| nbm | 1102 | 0.009 | -0.002 | 2 | 8 | 4 | 0.2 | 0.67 | 0.14 |
| ecmwf | 1105 | 0.010 | -0.001 | 1 | 9 | 3 | 0.1 | 0.75 | 0.08 |
| nws | 1107 | 0.010 | -0.001 | 0 | 10 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 1005 | 0.005 | -0.001 | 1 | 2 | 7 |
| radar-corroborated | 51 | 0.088 | +0.006 | 5 | 2 | 10 |
| models | 51 | 0.003 | -0.003 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 8, Flood Advisory 17, HRRR 23, Mint gauge 0.20" last hour 1, Mint gauge 0.23" last hour 2, Mint gauge 0.24" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 2, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 11, ensemble 23

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1073 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 11 | 0.10 | 0.09 |
| heavy | 0.20–0.50 | 5 | 0.34 | too few |
| heavy | 0.50–0.80 | 11 | 0.68 | 0.27 |
| heavy | 0.80–1.00 | 7 | 0.85 | too few |
| any | 0.00–0.05 | 958 | 0.02 | 0.05 |
| any | 0.05–0.20 | 25 | 0.11 | 0.52 |
| any | 0.20–0.50 | 24 | 0.33 | 0.62 |
| any | 0.50–0.80 | 28 | 0.66 | 0.79 |
| any | 0.80–1.00 | 72 | 0.87 | 0.93 |

Card gear vs the gauge (0–1 h): 1032 hours · exact 946 · over 19 · under 67 · heavy hours the card under-geared: 4 · Sandbags the gauge didn't support: 7

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1104 | 0.008 | -0.003 | 4 | 6 | 8 | 0.4 | 0.67 | 0.22 |
| ens | 1104 | 0.008 | -0.003 | 4 | 6 | 8 | 0.4 | 0.67 | 0.22 |
| hrrr | 1092 | 0.015 | +0.002 | 2 | 8 | 18 | 0.2 | 0.9 | 0.07 |
| nbm | 1099 | 0.008 | -0.002 | 2 | 8 | 3 | 0.2 | 0.6 | 0.15 |
| ecmwf | 1102 | 0.009 | -0.001 | 1 | 9 | 2 | 0.1 | 0.67 | 0.08 |
| nws | 1104 | 0.010 | -0.001 | 0 | 10 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1088 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 7 | 0.38 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 852 | 0.00 | 0.02 |
| any | 0.05–0.20 | 59 | 0.10 | 0.27 |
| any | 0.20–0.50 | 67 | 0.36 | 0.40 |
| any | 0.50–0.80 | 55 | 0.63 | 0.60 |
| any | 0.80–1.00 | 71 | 0.93 | 0.89 |

Card gear vs the gauge (1–3 h): 1029 hours · exact 939 · over 36 · under 54 · heavy hours the card under-geared: 5 · Sandbags the gauge didn't support: 5

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1103 | 0.008 | -0.003 | 4 | 6 | 8 | 0.4 | 0.67 | 0.22 |
| ens | 1103 | 0.008 | -0.003 | 4 | 6 | 8 | 0.4 | 0.67 | 0.22 |
| hrrr | 1100 | 0.012 | -0.002 | 2 | 8 | 9 | 0.2 | 0.82 | 0.11 |
| nbm | 1103 | 0.009 | -0.002 | 4 | 6 | 3 | 0.4 | 0.43 | 0.31 |
| ecmwf | 1103 | 0.009 | -0.001 | 1 | 9 | 2 | 0.1 | 0.67 | 0.08 |
| nws | 1103 | 0.010 | -0.001 | 0 | 10 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1085 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 6 | 0.08 | too few |
| heavy | 0.20–0.50 | 8 | 0.36 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 852 | 0.00 | 0.03 |
| any | 0.05–0.20 | 63 | 0.11 | 0.24 |
| any | 0.20–0.50 | 62 | 0.37 | 0.42 |
| any | 0.50–0.80 | 53 | 0.61 | 0.55 |
| any | 0.80–1.00 | 73 | 0.92 | 0.89 |

Card gear vs the gauge (3–6 h): 1028 hours · exact 934 · over 41 · under 53 · heavy hours the card under-geared: 5 · Sandbags the gauge didn't support: 4
