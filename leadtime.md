# Lead-time scorecards vs the Mint gauge

Generated 2026-12-21T02:42 UTC · last 60 days · truth: SFOC1 (US Mint) only; hours from its raw accumulator readings, each increment in the clock hour holding most of its interval (v0.24) · heavy = an hour >= 0.20". One verdict per gauge hour per bucket (the latest forecast issued in it). Probabilistic sources say heavy at >= 20% of runs.


## 0–1 h (the hour in progress and the next)

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 891 | 0.007 | -0.000 | 5 | 2 | 10 | 0.71 | 0.67 | 0.29 |
| ens | 891 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| radar | 876 | 0.007 | -0.000 | 5 | 2 | 10 | 0.71 | 0.67 | 0.29 |
| hrrr | 879 | 0.010 | -0.003 | 1 | 6 | 4 | 0.14 | 0.8 | 0.09 |
| nbm | 886 | 0.007 | -0.002 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 889 | 0.007 | -0.001 | 1 | 6 | 3 | 0.14 | 0.75 | 0.1 |
| nws | 891 | 0.008 | -0.001 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Primary forecast by what carried the hour (heavy = the same rule as above):

| carried by | hours | MAE | bias | heavy hits | misses | false alarms |
|---|---|---|---|---|---|---|
| radar-only | 824 | 0.004 | -0.001 | 0 | 2 | 4 |
| radar-corroborated | 33 | 0.085 | +0.013 | 5 | 0 | 6 |
| models | 34 | 0.000 | +0.000 | 0 | 0 | 0 |

Corroborating sources (radar hours): ECMWF 7, Flood Advisory 17, HRRR 12, Mint gauge 0.20" last hour 1, Mint gauge 0.23" last hour 1, Mint gauge 0.26" last hour 1, Mint gauge 0.29" last hour 1, Mint gauge 0.54" last hour 1, Mint gauge 0.93" last hour 1, NBM 5, ensemble 12

76 radar hours predate the corroboration record; inferred from the archived sources at that hour (no gauge or NWS products).

Calibration, primary forecast (0–1 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 869 | 0.02 | 0.00 |
| heavy | 0.05–0.20 | 7 | 0.11 | too few |
| heavy | 0.20–0.50 | 1 | 0.46 | too few |
| heavy | 0.50–0.80 | 9 | 0.67 | too few |
| heavy | 0.80–1.00 | 5 | 0.85 | too few |
| any | 0.00–0.05 | 798 | 0.02 | 0.03 |
| any | 0.05–0.20 | 15 | 0.11 | 0.47 |
| any | 0.20–0.50 | 16 | 0.34 | 0.56 |
| any | 0.50–0.80 | 17 | 0.66 | 0.65 |
| any | 0.80–1.00 | 45 | 0.87 | 0.93 |

Card gear vs the gauge (0–1 h): 816 hours · exact 771 · over 12 · under 33 · heavy hours the card under-geared: 2 · Sandbags the gauge didn't support: 5

## 1–3 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 888 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| ens | 888 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| hrrr | 876 | 0.012 | +0.001 | 1 | 6 | 12 | 0.14 | 0.92 | 0.05 |
| nbm | 883 | 0.006 | -0.001 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 886 | 0.007 | -0.001 | 1 | 6 | 2 | 0.14 | 0.67 | 0.11 |
| nws | 888 | 0.008 | -0.001 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (1–3 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 877 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 4 | 0.09 | too few |
| heavy | 0.20–0.50 | 2 | 0.34 | too few |
| heavy | 0.50–0.80 | 5 | 0.64 | too few |
| any | 0.00–0.05 | 715 | 0.00 | 0.01 |
| any | 0.05–0.20 | 48 | 0.10 | 0.15 |
| any | 0.20–0.50 | 51 | 0.37 | 0.41 |
| any | 0.50–0.80 | 35 | 0.64 | 0.60 |
| any | 0.80–1.00 | 39 | 0.92 | 0.85 |

Card gear vs the gauge (1–3 h): 813 hours · exact 764 · over 22 · under 27 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 4

## 3–6 h ahead

| source | hours | MAE | bias | heavy hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|---|
| rainwatch | 887 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| ens | 887 | 0.006 | -0.003 | 3 | 4 | 4 | 0.43 | 0.57 | 0.27 |
| hrrr | 884 | 0.009 | -0.002 | 2 | 5 | 4 | 0.29 | 0.67 | 0.18 |
| nbm | 887 | 0.007 | -0.001 | 2 | 5 | 1 | 0.29 | 0.33 | 0.25 |
| ecmwf | 887 | 0.007 | -0.001 | 1 | 6 | 2 | 0.14 | 0.67 | 0.11 |
| nws | 887 | 0.008 | -0.001 | 0 | 7 | 0 | 0.0 | – | 0.0 |

Calibration, primary forecast (3–6 h); observed frequency only where a bin has >= 10 hours:

| event | bin | hours | mean forecast | observed |
|---|---|---|---|---|
| heavy | 0.00–0.05 | 878 | 0.00 | 0.01 |
| heavy | 0.05–0.20 | 2 | 0.12 | too few |
| heavy | 0.20–0.50 | 3 | 0.38 | too few |
| heavy | 0.50–0.80 | 4 | 0.65 | too few |
| any | 0.00–0.05 | 717 | 0.00 | 0.02 |
| any | 0.05–0.20 | 48 | 0.10 | 0.10 |
| any | 0.20–0.50 | 50 | 0.38 | 0.42 |
| any | 0.50–0.80 | 34 | 0.63 | 0.53 |
| any | 0.80–1.00 | 38 | 0.91 | 0.87 |

Card gear vs the gauge (3–6 h): 812 hours · exact 760 · over 25 · under 27 · heavy hours the card under-geared: 3 · Sandbags the gauge didn't support: 4
