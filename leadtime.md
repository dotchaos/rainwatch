# Lead-time scorecards vs the Mint gauge

Generated 2026-12-21T10:27 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 899 | 0.007 | -0.000 | 5 | 2 | 11 | 0.71 | 0.69 | 0.28 |
| ens | 899 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| radar | 884 | 0.007 | -0.000 | 5 | 2 | 11 | 0.71 | 0.69 | 0.28 |
| hrrr | 887 | 0.010 | -0.003 | 1 | 6 | 4 | 0.14 | 0.8 | 0.09 |
| nbm | 894 | 0.007 | -0.002 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 897 | 0.007 | -0.001 | 1 | 6 | 3 | 0.14 | 0.75 | 0.1 |
| nws | 899 | 0.009 | -0.001 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 832 | 0.004 | -0.001 | 0 | 2 | 5 |
| radar-corroborated | 33 | 0.085 | +0.013 | 5 | 0 | 6 |
| models | 34 | 0.000 | +0.000 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 7, Flood Advisory 17, HRRR 12, Mint gauge 0.20" last hour 1, Mint gauge 0.23" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 5, ensemble 12

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 875 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 8 | 0.10 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 9 | 0.67 | too few |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 801 | 0.02 | 0.03 |
| any | 0.05–0.20 | 16 | 0.11 | 0.50 |
| any | 0.20–0.50 | 17 | 0.34 | 0.53 |
| any | 0.50–0.80 | 18 | 0.65 | 0.67 |
| any | 0.80–1.00 | 47 | 0.87 | 0.94 |

Card gear vs the gauge (0–1 h): 824 hours · exact 777 · over 12 · under 35 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 5

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 896 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| ens | 896 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| hrrr | 884 | 0.012 | +0.001 | 1 | 6 | 12 | 0.14 | 0.92 | 0.05 |
| nbm | 891 | 0.007 | -0.001 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 894 | 0.007 | -0.002 | 1 | 6 | 2 | 0.14 | 0.67 | 0.11 |
| nws | 896 | 0.008 | -0.001 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 885 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 715 | 0.00 | 0.01 |
| any | 0.05–0.20 | 48 | 0.10 | 0.15 |
| any | 0.20–0.50 | 54 | 0.36 | 0.41 |
| any | 0.50–0.80 | 39 | 0.65 | 0.61 |
| any | 0.80–1.00 | 40 | 0.92 | 0.85 |

Card gear vs the gauge (1–3 h): 821 hours · exact 770 · over 24 · under 27 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 4

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 895 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| ens | 895 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| hrrr | 892 | 0.010 | -0.001 | 2 | 5 | 5 | 0.29 | 0.71 | 0.17 |
| nbm | 895 | 0.007 | -0.001 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 895 | 0.007 | -0.001 | 1 | 6 | 2 | 0.14 | 0.67 | 0.11 |
| nws | 895 | 0.009 | -0.001 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 886 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 2 | 0.12 | too few |
| heavy | 0.20–0.50 | 3 | 0.38 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 717 | 0.00 | 0.02 |
| any | 0.05–0.20 | 48 | 0.10 | 0.10 |
| any | 0.20–0.50 | 53 | 0.37 | 0.41 |
| any | 0.50–0.80 | 35 | 0.64 | 0.54 |
| any | 0.80–1.00 | 42 | 0.90 | 0.86 |

Card gear vs the gauge (3–6 h): 820 hours · exact 765 · over 28 · under 27 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 4
