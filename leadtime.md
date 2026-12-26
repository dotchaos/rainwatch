# Lead-time scorecards vs the Mint gauge

Generated 2026-12-26T16:32 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1025 | 0.007 | -0.000 | 5 | 2 | 12 | 0.71 | 0.71 | 0.26 |
| ens | 1025 | 0.006 | -0.002 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| radar | 1002 | 0.007 | -0.000 | 5 | 2 | 12 | 0.71 | 0.71 | 0.26 |
| hrrr | 1013 | 0.010 | -0.002 | 1 | 6 | 6 | 0.14 | 0.86 | 0.08 |
| nbm | 1020 | 0.007 | -0.001 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 1023 | 0.008 | -0.000 | 1 | 6 | 3 | 0.14 | 0.75 | 0.1 |
| nws | 1025 | 0.009 | -0.000 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 940 | 0.004 | -0.001 | 0 | 2 | 5 |
| radar-corroborated | 37 | 0.082 | +0.016 | 5 | 0 | 7 |
| models | 48 | 0.003 | -0.003 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 7, Flood Advisory 17, HRRR 17, Mint gauge 0.20" last hour 1, Mint gauge 0.23" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 5, ensemble 13

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1000 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 8 | 0.10 | too few |
| heavy | 0.20–0.50 | 3 | 0.36 | too few |
| heavy | 0.50–0.80 | 9 | 0.67 | too few |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 910 | 0.02 | 0.04 |
| any | 0.05–0.20 | 20 | 0.11 | 0.50 |
| any | 0.20–0.50 | 18 | 0.35 | 0.56 |
| any | 0.50–0.80 | 21 | 0.64 | 0.71 |
| any | 0.80–1.00 | 56 | 0.87 | 0.91 |

Card gear vs the gauge (0–1 h): 950 hours · exact 889 · over 14 · under 47 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 5

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1022 | 0.006 | -0.002 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| ens | 1022 | 0.006 | -0.002 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| hrrr | 1010 | 0.012 | +0.002 | 1 | 6 | 14 | 0.14 | 0.93 | 0.05 |
| nbm | 1017 | 0.006 | -0.001 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 1020 | 0.008 | -0.001 | 1 | 6 | 2 | 0.14 | 0.67 | 0.11 |
| nws | 1022 | 0.009 | -0.000 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1011 | 0.00 | 0.00 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 811 | 0.00 | 0.02 |
| any | 0.05–0.20 | 52 | 0.10 | 0.21 |
| any | 0.20–0.50 | 64 | 0.36 | 0.39 |
| any | 0.50–0.80 | 46 | 0.64 | 0.61 |
| any | 0.80–1.00 | 49 | 0.92 | 0.84 |

Card gear vs the gauge (1–3 h): 947 hours · exact 880 · over 29 · under 38 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 4

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 1021 | 0.006 | -0.002 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| ens | 1021 | 0.006 | -0.002 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| hrrr | 1018 | 0.010 | -0.000 | 2 | 5 | 7 | 0.29 | 0.78 | 0.14 |
| nbm | 1021 | 0.007 | -0.001 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 1021 | 0.008 | -0.000 | 1 | 6 | 2 | 0.14 | 0.67 | 0.11 |
| nws | 1021 | 0.009 | -0.000 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 1011 | 0.00 | 0.00 |
| heavy | 0.05–0.20 | 3 | 0.10 | too few |
| heavy | 0.20–0.50 | 3 | 0.38 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 813 | 0.00 | 0.02 |
| any | 0.05–0.20 | 55 | 0.11 | 0.18 |
| any | 0.20–0.50 | 58 | 0.37 | 0.40 |
| any | 0.50–0.80 | 44 | 0.62 | 0.55 |
| any | 0.80–1.00 | 51 | 0.91 | 0.84 |

Card gear vs the gauge (3–6 h): 946 hours · exact 875 · over 34 · under 37 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 4
