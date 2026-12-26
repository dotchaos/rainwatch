# Lead-time scorecards vs the Mint gauge

Generated 2026-12-26T21:34 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1030 | 0.007 | +0.000 | 5 | 3 | 15 | 0.62 | 0.75 | 0.22 |
| ens | 1030 | 0.007 | -0.002 | 4 | 4 | 6 | 0.5 | 0.6 | 0.29 |
| radar | 1007 | 0.007 | +0.000 | 5 | 3 | 15 | 0.62 | 0.75 | 0.22 |
| hrrr | 1018 | 0.010 | -0.002 | 2 | 6 | 6 | 0.25 | 0.75 | 0.14 |
| nbm | 1025 | 0.007 | -0.001 | 2 | 6 | 3 | 0.25 | 0.6 | 0.18 |
| ecmwf | 1028 | 0.008 | -0.000 | 1 | 7 | 3 | 0.12 | 0.75 | 0.09 |
| nws | 1030 | 0.009 | -0.000 | 0 | 8 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 941 | 0.004 | -0.001 | 0 | 2 | 5 |
| radar-corroborated | 41 | 0.092 | +0.025 | 5 | 1 | 10 |
| models | 48 | 0.003 | -0.003 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 8, Flood Advisory 17, HRRR 18, Mint gauge 0.20" last hour 1, Mint gauge 0.23" last hour 1, Mint gauge 0.24" last hour 2, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 9, ensemble 18

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1001 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 9 | 0.11 | too few |
| heavy | 0.20–0.50 | 4 | 0.34 | too few |
| heavy | 0.50–0.80 | 11 | 0.68 | 0.27 |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 911 | 0.02 | 0.04 |
| any | 0.05–0.20 | 20 | 0.11 | 0.50 |
| any | 0.20–0.50 | 18 | 0.35 | 0.56 |
| any | 0.50–0.80 | 21 | 0.64 | 0.71 |
| any | 0.80–1.00 | 60 | 0.87 | 0.92 |

Card gear vs the gauge (0–1 h): 955 hours · exact 889 · over 17 · under 49 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 7

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1027 | 0.007 | -0.002 | 4 | 4 | 6 | 0.5 | 0.6 | 0.29 |
| ens | 1027 | 0.007 | -0.002 | 4 | 4 | 6 | 0.5 | 0.6 | 0.29 |
| hrrr | 1015 | 0.014 | +0.004 | 2 | 6 | 17 | 0.25 | 0.89 | 0.08 |
| nbm | 1022 | 0.007 | -0.001 | 2 | 6 | 2 | 0.25 | 0.5 | 0.2 |
| ecmwf | 1025 | 0.008 | -0.000 | 1 | 7 | 2 | 0.12 | 0.67 | 0.1 |
| nws | 1027 | 0.009 | -0.000 | 0 | 8 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1013 | 0.00 | 0.00 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 5 | 0.41 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 811 | 0.00 | 0.02 |
| any | 0.05–0.20 | 52 | 0.10 | 0.21 |
| any | 0.20–0.50 | 64 | 0.36 | 0.39 |
| any | 0.50–0.80 | 46 | 0.64 | 0.61 |
| any | 0.80–1.00 | 54 | 0.93 | 0.85 |

Card gear vs the gauge (1–3 h): 952 hours · exact 883 · over 31 · under 38 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 5

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1026 | 0.007 | -0.002 | 4 | 4 | 6 | 0.5 | 0.6 | 0.29 |
| ens | 1026 | 0.007 | -0.002 | 4 | 4 | 6 | 0.5 | 0.6 | 0.29 |
| hrrr | 1023 | 0.010 | -0.000 | 2 | 6 | 7 | 0.25 | 0.78 | 0.13 |
| nbm | 1026 | 0.007 | -0.001 | 3 | 5 | 2 | 0.38 | 0.4 | 0.3 |
| ecmwf | 1026 | 0.008 | -0.000 | 1 | 7 | 2 | 0.12 | 0.67 | 0.1 |
| nws | 1026 | 0.009 | -0.000 | 0 | 8 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1013 | 0.00 | 0.00 |
| heavy | 0.05–0.20 | 3 | 0.10 | too few |
| heavy | 0.20–0.50 | 6 | 0.39 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 813 | 0.00 | 0.02 |
| any | 0.05–0.20 | 55 | 0.11 | 0.18 |
| any | 0.20–0.50 | 58 | 0.37 | 0.40 |
| any | 0.50–0.80 | 44 | 0.62 | 0.55 |
| any | 0.80–1.00 | 56 | 0.91 | 0.86 |

Card gear vs the gauge (3–6 h): 951 hours · exact 878 · over 36 · under 37 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 4
