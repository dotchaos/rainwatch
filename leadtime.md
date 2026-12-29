# Lead-time scorecards vs the Mint gauge

Generated 2026-12-29T03:08 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1084 | 0.009 | -0.001 | 6 | 4 | 16 | 0.6 | 0.73 | 0.23 |
| ens | 1084 | 0.008 | -0.003 | 4 | 6 | 6 | 0.4 | 0.6 | 0.25 |
| radar | 1061 | 0.009 | -0.001 | 6 | 4 | 16 | 0.6 | 0.73 | 0.23 |
| hrrr | 1072 | 0.011 | -0.003 | 2 | 8 | 6 | 0.2 | 0.75 | 0.12 |
| nbm | 1079 | 0.008 | -0.002 | 2 | 8 | 4 | 0.2 | 0.67 | 0.14 |
| ecmwf | 1082 | 0.009 | -0.001 | 1 | 9 | 3 | 0.1 | 0.75 | 0.08 |
| nws | 1084 | 0.010 | -0.001 | 0 | 10 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 987 | 0.005 | -0.001 | 1 | 2 | 6 |
| radar-corroborated | 46 | 0.094 | +0.010 | 5 | 2 | 10 |
| models | 51 | 0.003 | -0.003 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 8, Flood Advisory 17, HRRR 19, Mint gauge 0.20" last hour 1, Mint gauge 0.23" last hour 2, Mint gauge 0.24" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 2, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 11, ensemble 18

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1052 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 10 | 0.10 | 0.10 |
| heavy | 0.20–0.50 | 5 | 0.34 | too few |
| heavy | 0.50–0.80 | 11 | 0.68 | 0.27 |
| heavy | 0.80–1.00 | 6 | 0.85 | too few |
| any | 0.00–0.05 | 954 | 0.02 | 0.04 |
| any | 0.05–0.20 | 20 | 0.11 | 0.50 |
| any | 0.20–0.50 | 20 | 0.34 | 0.60 |
| any | 0.50–0.80 | 26 | 0.66 | 0.77 |
| any | 0.80–1.00 | 64 | 0.87 | 0.92 |

Card gear vs the gauge (0–1 h): 1009 hours · exact 931 · over 18 · under 60 · heavy hours the card under-geared: 4 · Sandbags the gauge didn't support: 7

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1081 | 0.008 | -0.003 | 4 | 6 | 6 | 0.4 | 0.6 | 0.25 |
| ens | 1081 | 0.008 | -0.003 | 4 | 6 | 6 | 0.4 | 0.6 | 0.25 |
| hrrr | 1069 | 0.015 | +0.002 | 2 | 8 | 17 | 0.2 | 0.89 | 0.07 |
| nbm | 1076 | 0.008 | -0.002 | 2 | 8 | 3 | 0.2 | 0.6 | 0.15 |
| ecmwf | 1079 | 0.009 | -0.002 | 1 | 9 | 2 | 0.1 | 0.67 | 0.08 |
| nws | 1081 | 0.009 | -0.001 | 0 | 10 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1067 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 5 | 0.41 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 850 | 0.00 | 0.02 |
| any | 0.05–0.20 | 55 | 0.10 | 0.26 |
| any | 0.20–0.50 | 64 | 0.36 | 0.39 |
| any | 0.50–0.80 | 49 | 0.64 | 0.59 |
| any | 0.80–1.00 | 63 | 0.93 | 0.87 |

Card gear vs the gauge (1–3 h): 1006 hours · exact 925 · over 32 · under 49 · heavy hours the card under-geared: 5 · Sandbags the gauge didn't support: 5

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1080 | 0.008 | -0.003 | 4 | 6 | 6 | 0.4 | 0.6 | 0.25 |
| ens | 1080 | 0.008 | -0.003 | 4 | 6 | 6 | 0.4 | 0.6 | 0.25 |
| hrrr | 1077 | 0.011 | -0.002 | 2 | 8 | 8 | 0.2 | 0.8 | 0.11 |
| nbm | 1080 | 0.008 | -0.002 | 4 | 6 | 3 | 0.4 | 0.43 | 0.31 |
| ecmwf | 1080 | 0.009 | -0.001 | 1 | 9 | 2 | 0.1 | 0.67 | 0.08 |
| nws | 1080 | 0.010 | -0.001 | 0 | 10 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1064 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 6 | 0.08 | too few |
| heavy | 0.20–0.50 | 6 | 0.39 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 852 | 0.00 | 0.03 |
| any | 0.05–0.20 | 58 | 0.11 | 0.22 |
| any | 0.20–0.50 | 58 | 0.37 | 0.40 |
| any | 0.50–0.80 | 47 | 0.62 | 0.53 |
| any | 0.80–1.00 | 65 | 0.92 | 0.88 |

Card gear vs the gauge (3–6 h): 1005 hours · exact 920 · over 37 · under 48 · heavy hours the card under-geared: 5 · Sandbags the gauge didn't support: 4
