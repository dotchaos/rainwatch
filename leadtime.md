# Lead-time scorecards vs the Mint gauge

Generated 2026-12-25T01:04 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 986 | 0.007 | -0.000 | 5 | 2 | 11 | 0.71 | 0.69 | 0.28 |
| ens | 986 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| radar | 963 | 0.007 | -0.000 | 5 | 2 | 11 | 0.71 | 0.69 | 0.28 |
| hrrr | 974 | 0.009 | -0.003 | 1 | 6 | 4 | 0.14 | 0.8 | 0.09 |
| nbm | 981 | 0.006 | -0.002 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 984 | 0.007 | -0.001 | 1 | 6 | 3 | 0.14 | 0.75 | 0.1 |
| nws | 986 | 0.008 | -0.001 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 906 | 0.004 | -0.001 | 0 | 2 | 5 |
| radar-corroborated | 33 | 0.085 | +0.013 | 5 | 0 | 6 |
| models | 47 | 0.003 | -0.003 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 7, Flood Advisory 17, HRRR 12, Mint gauge 0.20" last hour 1, Mint gauge 0.23" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 5, ensemble 12

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 962 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 8 | 0.10 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 9 | 0.67 | too few |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 880 | 0.02 | 0.03 |
| any | 0.05–0.20 | 18 | 0.10 | 0.56 |
| any | 0.20–0.50 | 17 | 0.34 | 0.53 |
| any | 0.50–0.80 | 20 | 0.64 | 0.70 |
| any | 0.80–1.00 | 51 | 0.88 | 0.94 |

Card gear vs the gauge (0–1 h): 911 hours · exact 860 · over 12 · under 39 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 5

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 983 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| ens | 983 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| hrrr | 971 | 0.012 | +0.001 | 1 | 6 | 13 | 0.14 | 0.93 | 0.05 |
| nbm | 978 | 0.006 | -0.001 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 981 | 0.007 | -0.002 | 1 | 6 | 2 | 0.14 | 0.67 | 0.11 |
| nws | 983 | 0.008 | -0.001 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 972 | 0.00 | 0.00 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 794 | 0.00 | 0.01 |
| any | 0.05–0.20 | 51 | 0.10 | 0.20 |
| any | 0.20–0.50 | 54 | 0.36 | 0.41 |
| any | 0.50–0.80 | 42 | 0.64 | 0.64 |
| any | 0.80–1.00 | 42 | 0.92 | 0.86 |

Card gear vs the gauge (1–3 h): 908 hours · exact 852 · over 24 · under 32 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 4

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 982 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| ens | 982 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| hrrr | 979 | 0.009 | -0.001 | 2 | 5 | 6 | 0.29 | 0.75 | 0.15 |
| nbm | 982 | 0.007 | -0.001 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 982 | 0.007 | -0.001 | 1 | 6 | 2 | 0.14 | 0.67 | 0.11 |
| nws | 982 | 0.008 | -0.001 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 973 | 0.00 | 0.00 |
| heavy | 0.05–0.20 | 2 | 0.12 | too few |
| heavy | 0.20–0.50 | 3 | 0.38 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 796 | 0.00 | 0.02 |
| any | 0.05–0.20 | 51 | 0.10 | 0.16 |
| any | 0.20–0.50 | 53 | 0.37 | 0.41 |
| any | 0.50–0.80 | 38 | 0.63 | 0.58 |
| any | 0.80–1.00 | 44 | 0.90 | 0.86 |

Card gear vs the gauge (3–6 h): 907 hours · exact 847 · over 28 · under 32 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 4
