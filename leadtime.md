# Lead-time scorecards vs the Mint gauge

Generated 2026-12-26T22:35 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1031 | 0.008 | -0.000 | 5 | 4 | 15 | 0.56 | 0.75 | 0.21 |
| ens | 1031 | 0.007 | -0.002 | 4 | 5 | 6 | 0.44 | 0.6 | 0.27 |
| radar | 1008 | 0.008 | +0.000 | 5 | 4 | 15 | 0.56 | 0.75 | 0.21 |
| hrrr | 1019 | 0.010 | -0.002 | 2 | 7 | 6 | 0.22 | 0.75 | 0.13 |
| nbm | 1026 | 0.007 | -0.001 | 2 | 7 | 3 | 0.22 | 0.6 | 0.17 |
| ecmwf | 1029 | 0.008 | -0.000 | 1 | 8 | 3 | 0.11 | 0.75 | 0.08 |
| nws | 1031 | 0.009 | -0.000 | 0 | 9 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 941 | 0.004 | -0.001 | 0 | 2 | 5 |
| radar-corroborated | 42 | 0.094 | +0.020 | 5 | 2 | 10 |
| models | 48 | 0.003 | -0.003 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 8, Flood Advisory 17, HRRR 18, Mint gauge 0.20" last hour 1, Mint gauge 0.23" last hour 3, Mint gauge 0.24" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 9, ensemble 18

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1002 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 9 | 0.11 | too few |
| heavy | 0.20–0.50 | 4 | 0.34 | too few |
| heavy | 0.50–0.80 | 11 | 0.68 | 0.27 |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 911 | 0.02 | 0.04 |
| any | 0.05–0.20 | 20 | 0.11 | 0.50 |
| any | 0.20–0.50 | 18 | 0.35 | 0.56 |
| any | 0.50–0.80 | 21 | 0.64 | 0.71 |
| any | 0.80–1.00 | 61 | 0.87 | 0.92 |

Card gear vs the gauge (0–1 h): 956 hours · exact 889 · over 17 · under 50 · heavy hours the card under-geared: 4 · Sandbags the gauge didn't support: 7

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1028 | 0.007 | -0.002 | 4 | 5 | 6 | 0.44 | 0.6 | 0.27 |
| ens | 1028 | 0.007 | -0.002 | 4 | 5 | 6 | 0.44 | 0.6 | 0.27 |
| hrrr | 1016 | 0.014 | +0.003 | 2 | 7 | 17 | 0.22 | 0.89 | 0.08 |
| nbm | 1023 | 0.007 | -0.001 | 2 | 7 | 2 | 0.22 | 0.5 | 0.18 |
| ecmwf | 1026 | 0.008 | -0.001 | 1 | 8 | 2 | 0.11 | 0.67 | 0.09 |
| nws | 1028 | 0.009 | -0.000 | 0 | 9 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1014 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 5 | 0.41 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 811 | 0.00 | 0.02 |
| any | 0.05–0.20 | 52 | 0.10 | 0.21 |
| any | 0.20–0.50 | 64 | 0.36 | 0.39 |
| any | 0.50–0.80 | 46 | 0.64 | 0.61 |
| any | 0.80–1.00 | 55 | 0.93 | 0.85 |

Card gear vs the gauge (1–3 h): 953 hours · exact 884 · over 30 · under 39 · heavy hours the card under-geared: 4 · Sandbags the gauge didn't support: 5

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1027 | 0.007 | -0.002 | 4 | 5 | 6 | 0.44 | 0.6 | 0.27 |
| ens | 1027 | 0.007 | -0.002 | 4 | 5 | 6 | 0.44 | 0.6 | 0.27 |
| hrrr | 1024 | 0.010 | -0.001 | 2 | 7 | 7 | 0.22 | 0.78 | 0.12 |
| nbm | 1027 | 0.007 | -0.001 | 4 | 5 | 2 | 0.44 | 0.33 | 0.36 |
| ecmwf | 1027 | 0.008 | -0.000 | 1 | 8 | 2 | 0.11 | 0.67 | 0.09 |
| nws | 1027 | 0.009 | -0.000 | 0 | 9 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1013 | 0.00 | 0.00 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 6 | 0.39 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 813 | 0.00 | 0.02 |
| any | 0.05–0.20 | 55 | 0.11 | 0.18 |
| any | 0.20–0.50 | 58 | 0.37 | 0.40 |
| any | 0.50–0.80 | 44 | 0.62 | 0.55 |
| any | 0.80–1.00 | 57 | 0.91 | 0.86 |

Card gear vs the gauge (3–6 h): 952 hours · exact 879 · over 35 · under 38 · heavy hours the card under-geared: 4 · Sandbags the gauge didn't support: 4
