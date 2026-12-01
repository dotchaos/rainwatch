# Native-resolution live check, Mon Nov 30 8:01 PM

Errors: none

## Schedules and run times

- ECMWF: verified; run 2026-11-30T18:00:00+00:00 (Open-Meteo metadata (ecmwf_ifs025_ensemble)); ECMWF: 0-144 h by 3, 150-360 h by 6 (00/12 UTC runs); 06/18 UTC runs end at 144 h
- GFS: empirical; run 2026-11-30T18:00:00+00:00 (Open-Meteo metadata (ncep_gefs025)); 3-hourly confirmed in the data to 216 h; documentary support indirect
- ICON: assumed-switch; run 2026-11-30T12:00:00+00:00 (inferred: end of run (2026-12-08 00 UTC) minus 180 h); 6-hourly from 30 h assumed (actual switch 30-48 h); 6-hourly product documented by DWD

## Common intervals (first 20)

| interval (local) | hours | models (members) | reduced | P(measurable at some time) | median in |
|---|---|---|---|---|---|
| Mon 7 PM–10 PM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.434 | 0.006 |
| Mon 10 PM–1 AM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.557 | 0.015 |
| Tue 1 AM–4 AM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.508 | 0.012 |
| Tue 4 AM–7 AM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.221 | 0.0 |
| Tue 7 AM–10 AM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.033 | 0.0 |
| Tue 10 AM–4 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.041 | 0.0 |
| Tue 4 PM–10 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Tue 10 PM–4 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Wed 4 AM–10 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Wed 10 AM–4 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Wed 4 PM–10 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Wed 10 PM–4 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.025 | 0.0 |
| Thu 4 AM–10 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.631 | 0.039 |
| Thu 10 AM–4 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.73 | 0.144 |
| Thu 4 PM–10 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.492 | 0.009 |
| Thu 10 PM–4 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.402 | 0.0 |
| Fri 4 AM–10 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.262 | 0.0 |
| Fri 10 AM–4 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.156 | 0.0 |
| Fri 4 PM–10 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.049 | 0.0 |
| Fri 10 PM–4 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.016 | 0.0 |

Interval lengths: [3, 6]; first 6-hour interval starts 2026-12-01T18:00:00+00:00. Intervals with reduced coverage: 0 of 20; with no members: 0

## Six-hour protection (first entry)

```
{"fromHour": 0, "toHour": 6, "pHourly": 0.178, "pInside": 0.557, "pTouching": 0.648, "members": 122, "basis": "members", "rainJacket": "inside", "insideIntervals": [[2, 5]], "partialIntervals": [[5, 8]]}
```

## Calendar days

| day | total p50 (10–90) | models | runs | split steps (share in day) |
|---|---|---|---|---|
| 2026-11-30 | 0.011 (0.002–0.06) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Mon 7 PM+3h (0.667); ECMWF Mon 10 PM+3h (0.667); GFS Mon 7 PM+3h (0.667); GFS Mon 10 PM+3h (0.667) |
| 2026-12-01 | 0.029 (0.0–0.165) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Mon 10 PM+3h (0.333); ECMWF Tue 10 PM+3h (0.667); GFS Mon 10 PM+3h (0.333); GFS Tue 10 PM+3h (0.667); ICON Tue 10 PM+6h (0.333) |
| 2026-12-02 | 0.0 (0.0–0.0) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Tue 10 PM+3h (0.333); ECMWF Wed 10 PM+3h (0.667); GFS Tue 10 PM+3h (0.333); GFS Wed 10 PM+3h (0.667); ICON Tue 10 PM+6h (0.667); ICON Wed 10 PM+6h (0.333) |
| 2026-12-03 | 0.273 (0.041–0.641) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Wed 10 PM+3h (0.333); ECMWF Thu 10 PM+3h (0.667); GFS Wed 10 PM+3h (0.333); GFS Thu 10 PM+3h (0.667); ICON Wed 10 PM+6h (0.667); ICON Thu 10 PM+6h (0.333) |
| 2026-12-04 | 0.009 (0.0–0.263) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Thu 10 PM+3h (0.333); ECMWF Fri 10 PM+3h (0.667); GFS Thu 10 PM+3h (0.333); GFS Fri 10 PM+3h (0.667); ICON Thu 10 PM+6h (0.667); ICON Fri 10 PM+6h (0.333) |

## Hourly classes (72 h)

`..pppppp................................................pppppp??????pppp`
