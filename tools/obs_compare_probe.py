"""Probe for obs_compare (read-only): are archive Last-Modified times usable as publish times, and does the MRMS
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
AWS bucket still hold early November? Also times one decode of each source."""
import time
from datetime import datetime, timedelta
import obs_compare_fetch as F
from rainwatch.sources import radar

s = F.sess()
for d in (datetime(2026, 11, 2, 12, 0, tzinfo=F.UTC), datetime(2026, 11, 16, 15, 0, tzinfo=F.UTC),
          datetime(2026, 11, 30, 15, 50, tzinfo=F.UTC)):
    for k in range(3):
        v = d + timedelta(minutes=5 * k)
        lm = F.head_lm(s, radar.URL.format(t=v))
        print("N0Q", v, "LM", lm, "lag_min", round((lm - v).total_seconds() / 60, 1) if hasattr(lm, "year") else None)
for day in (datetime(2026, 11, 1, tzinfo=F.UTC), datetime(2026, 11, 16, tzinfo=F.UTC), datetime(2026, 11, 30, tzinfo=F.UTC)):
    L = F.aws_listing(day)
    lags = sorted((lm - v).total_seconds() / 60 for v, (u, lm, src) in L.items())
    print("AWS", day.date(), "files", len(L), "lag median/p90/max", lags[len(lags) // 2] if lags else None,
          lags[int(.9 * len(lags))] if lags else None, lags[-1] if lags else None)
    if L and day.day == 30:
        v = sorted(L)[480]
        t = time.time(); print("MRMS decode", F.decode_mrms((v, L[v][0])), round(time.time() - t, 1), "s")
        lm = F.head_lm(s, F.MTA.format(t=v)); print("mtarchive LM lag", (lm - v).total_seconds() / 60 if hasattr(lm, "year") else lm)
t = time.time(); print("N0Q decode", F.decode_n0q(datetime(2026, 11, 30, 15, 50, tzinfo=F.UTC)), round(time.time() - t, 1), "s")
