# Native-resolution live check, Tue Dec 1 8:29 AM

Errors: none

## Schedules and run times

- ECMWF: verified; run 2026-12-01T06:00:00+00:00 (Open-Meteo metadata (ecmwf_ifs025_ensemble)); ECMWF: 0-144 h by 3, 150-360 h by 6 (00/12 UTC runs); 06/18 UTC runs end at 144 h
- GFS: empirical; run 2026-12-01T06:00:00+00:00 (Open-Meteo metadata (ncep_gefs025)); 3-hourly confirmed in the data to 216 h; documentary support indirect
- ICON: assumed-switch; run 2026-12-01T00:00:00+00:00 (inferred: end of run (2026-12-08 12 UTC) minus 180 h); 6-hourly from 30 h assumed (actual switch 30-48 h); 6-hourly product documented by DWD

## Common intervals (first 20)

| interval (local) | hours | models (members) | reduced | P(measurable at some time) | median in |
|---|---|---|---|---|---|
| Tue 7 AM–10 AM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.008 | 0.0 |
| Tue 10 AM–1 PM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Tue 1 PM–4 PM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.008 | 0.0 |
| Tue 4 PM–7 PM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Tue 7 PM–10 PM | 3 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Tue 10 PM–4 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Wed 4 AM–10 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Wed 10 AM–4 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Wed 4 PM–10 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Wed 10 PM–4 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.008 | 0.0 |
| Thu 4 AM–10 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.738 | 0.082 |
| Thu 10 AM–4 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.852 | 0.177 |
| Thu 4 PM–10 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.607 | 0.024 |
| Thu 10 PM–4 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.541 | 0.024 |
| Fri 4 AM–10 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.328 | 0.0 |
| Fri 10 AM–4 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.123 | 0.0 |
| Fri 4 PM–10 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.033 | 0.0 |
| Fri 10 PM–4 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.008 | 0.0 |
| Sat 4 AM–10 AM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.0 | 0.0 |
| Sat 10 AM–4 PM | 6 | {'ECMWF': 51, 'GFS': 31, 'ICON': 40} | False | 0.008 | 0.0 |

Interval lengths: [3, 6]; first 6-hour interval starts 2026-12-02T06:00:00+00:00. Intervals with reduced coverage: 0 of 30; with no members: 0

## Six-hour protection (first entry)

```
{"fromHour": 0, "toHour": 6, "pHourly": 0.02, "pInside": 0.0, "pTouching": 0.008, "members": 122, "basis": "members", "rainJacket": null, "insideIntervals": [[2, 5]], "partialIntervals": [[5, 8]]}
```

## Calendar days

| day | total p50 (10–90) | models | runs | split steps (share in day) |
|---|---|---|---|---|
| 2026-12-01 | 0.0 (0.0–0.003) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Tue 7 AM+3h (0.667); ECMWF Tue 10 PM+3h (0.667); GFS Tue 7 AM+3h (0.667); GFS Tue 10 PM+3h (0.667); ICON Tue 10 PM+6h (0.333) |
| 2026-12-02 | 0.0 (0.0–0.0) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Tue 10 PM+3h (0.333); ECMWF Wed 10 PM+3h (0.667); GFS Tue 10 PM+3h (0.333); GFS Wed 10 PM+3h (0.667); ICON Tue 10 PM+6h (0.667); ICON Wed 10 PM+6h (0.333) |
| 2026-12-03 | 0.383 (0.129–0.795) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Wed 10 PM+3h (0.333); ECMWF Thu 10 PM+3h (0.667); GFS Wed 10 PM+3h (0.333); GFS Thu 10 PM+3h (0.667); ICON Wed 10 PM+6h (0.667); ICON Thu 10 PM+6h (0.333) |
| 2026-12-04 | 0.02 (0.0–0.344) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Thu 10 PM+3h (0.333); ECMWF Fri 10 PM+3h (0.667); GFS Thu 10 PM+3h (0.333); GFS Fri 10 PM+3h (0.667); ICON Thu 10 PM+6h (0.667); ICON Fri 10 PM+6h (0.333) |
| 2026-12-05 | 0.0 (0.0–0.006) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Fri 10 PM+3h (0.333); ECMWF Sat 10 PM+3h (0.667); GFS Fri 10 PM+3h (0.333); GFS Sat 10 PM+3h (0.667); ICON Fri 10 PM+6h (0.667); ICON Sat 10 PM+6h (0.333) |
| 2026-12-06 | 0.0 (0.0–0.112) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Sat 10 PM+3h (0.333); ECMWF Sun 10 PM+6h (0.333); GFS Sat 10 PM+3h (0.333); GFS Sun 10 PM+3h (0.667); ICON Sat 10 PM+6h (0.667); ICON Sun 10 PM+6h (0.333) |
| 2026-12-07 | 0.0 (0.0–0.006) | ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless'] | 122 | ECMWF Sun 10 PM+6h (0.667); ECMWF Mon 10 PM+6h (0.333); GFS Sun 10 PM+3h (0.333); GFS Mon 10 PM+3h (0.667); ICON Sun 10 PM+6h (0.667); ICON Mon 10 PM+6h (0.333) |

## Hourly classes (72 h)

`............................................????????????pppppppppppp....`
