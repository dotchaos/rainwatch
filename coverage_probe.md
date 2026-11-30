# Source coverage probe (2026-11-30 22:10 UTC)

Local days: day 1 = today. Seven-day target ends Mon Dec 7 midnight ; 72 h ends Thu 2 PM 

| Source | Series | Last hour with a value (local) | Day 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Spacing after day 4 (h: count) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ensemble ecmwf_ifs025 | 51 | Tue Dec 8 3 PM | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | {1: 333} |
| ensemble gfs_seamless | 31 | Tue Dec 8 3 PM | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | {1: 333} |
| ensemble icon_seamless | 40 | Mon Dec 7 4 PM | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 71% | {1: 264} |
| deterministic HRRR (ncep_hrrr_conus) | 1 | Wed Dec 2 10 AM | 100% | 100% | 46% | 0% | 0% | 0% | 0% | 0% | {} |
| deterministic NBM (ncep_nbm_conus) | 1 | Tue Dec 8 3 PM | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | {1: 111} |
| deterministic ECMWF (ecmwf_ifs025) | 1 | Tue Dec 8 3 PM | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | {1: 111} |
| conditions temperature_2m (best match) | 1 | Tue Dec 8 3 PM | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | {1: 111} |
| conditions weather_code (best match) | 1 | Tue Dec 8 3 PM | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | {1: 111} |
| NWS gridpoint quantitativePrecipitation | 31 periods | last period starts Mon Dec 7 4 PM | | | | | | | | | |
| NWS gridpoint probabilityOfPrecipitation | 49 periods | last period starts Mon Dec 7 4 PM | | | | | | | | | |
| NWS gridpoint temperature | 112 periods | last period starts Mon Dec 7 4 PM | | | | | | | | | |

The engine currently fetches ensembles with ENS_DAYS = 6 and deterministic runs with 2 days.
