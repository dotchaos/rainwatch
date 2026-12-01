# ECMWF ensemble tail probe, 2026-12-01 18:16 UTC

## Open-Meteo metadata (ecmwf_ifs025_ensemble), as served

```
{
 "chunk_time_length": 104,
 "crs_wkt": "GEOGCRS[\"WGS 84\",\n    DATUM[\"World Geodetic System 1984\",\n        ELLIPSOID[\"WGS 84\",6378137,298.257223563]],\n    CS[ellipsoidal,2],\n        AXIS[\"latitude\",north],\n        AXIS[\"longitude\",east],\n        ANGLEUNIT[\"degree\",0.0174532925199433]\n    USAGE[\n        SCOPE[\"grid\"],\n        BBOX[-90.0,-180.0,90.0,179.75]]]",
 "data_end_time": 1796634000,
 "last_run_availability_time": 1796140154,
 "last_run_initialisation_time": 1796104800,
 "last_run_modification_time": 1796140154,
 "temporal_resolution_seconds": 10800,
 "update_interval_seconds": 21600
}
```

## Served series

- Reported run: 2026-12-01 06 UTC; ECMWF documented horizon for that run: 144 h, to 2026-12-07 06 UTC
- Served values (all 51 members) end: 2026-12-16 00 UTC = run + 354 h; any member: 2026-12-16 00 UTC
- Hours served beyond the documented horizon: 210
- Tail values flat within 6-hour UTC steps (all members): True
- Tail runs from 2026-12-07 06 UTC to 2026-12-16 00 UTC (210 h)

The Ensemble API has no run parameter, so the run behind the tail cannot be requested or confirmed.
