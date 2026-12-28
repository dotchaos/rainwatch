"""The archived storms and their roles. Windows (UTC) are the Mint gauge's wet hours, 3 h either side; forecasts are
issued every 5 min from A to B and scored against truth up to B + 2 h.

Roles (Dec 27):
  tune        thresholds and parameters may be chosen on these
  holdout     never tuned on; the independent check
  regression  Nov 18 (street flood) and Dec 26 (southward shift): known outcomes the approved plan names. They guard
              against regressions and are never used to choose parameters, so they are not independent validation.
New live storms are added as holdout.
"""
from __future__ import annotations

from datetime import datetime, timezone

UTC = timezone.utc

STORMS = [  # name, A, B, role
    ("Nov 13", "2026-11-13T05:00", "2026-11-14T17:00", "tune"),
    ("Nov 15", "2026-11-15T18:00", "2026-11-16T11:00", "tune"),
    ("Nov 18", "2026-11-18T06:00", "2026-11-19T21:00", "regression"),
    ("Nov 24", "2026-11-25T03:00", "2026-11-25T11:00", "tune"),
    ("Nov 29", "2026-11-29T12:00", "2026-11-30T06:00", "tune"),
    ("Dec 1", "2026-11-30T22:00", "2026-12-01T13:00", "tune"),
    ("Dec 3", "2026-12-03T10:00", "2026-12-04T00:00", "tune"),
    ("Dec 20", "2026-12-20T16:00", "2026-12-21T21:00", "holdout"),
    ("Dec 24", "2026-12-24T21:00", "2026-12-25T17:00", "holdout"),
    ("Dec 26", "2026-12-26T06:00", "2026-12-27T08:00", "regression"),
]
ROLES = ("tune", "holdout", "regression")
FRAME_LOOKBACK_MIN = 30     # production searches back this far for its frames (config radar_span_min)
TRUTH_AFTER_MIN = 125       # truth runs this long past the last issue


def t_of(s: str) -> datetime:
    return datetime.fromisoformat(s).replace(tzinfo=UTC)


def slug(name: str) -> str:
    return name.lower().replace(" ", "")


def by_name(name: str):
    return next(x for x in STORMS if x[0] == name)
