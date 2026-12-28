"""Observed rain at the gauge for the card (card architecture, Dec 28): rain so far today and recent wet days.

Observations only, from the archived hourly gauge totals (data/obs.json) plus this run's completed hours. A day is wet
when the gauge measured at least the measurable amount (`any_in`); dry only when it reported nearly every hour
(MIN_HOURS) and measured less; otherwise unknown, never dry. Used for the prevailing pattern (Next event: dry weather
returning) and for rain already fallen today; never to change the forecast.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

MIN_HOURS = 22          # a day with fewer reported hours is unknown, not dry
RECENT_DAYS = 3


def _hours(history: dict[str, float], gauges, station: str, now: datetime) -> dict[datetime, float]:
    out = {datetime.fromisoformat(k): v for k, v in (history.get(station) or {}).items()}
    for g in gauges or []:
        if g.station == station:
            for t, v in g.hourly.items():
                if t + timedelta(hours=1) <= now:          # completed hours only
                    out[t] = v
    return out


def observed(history: dict, gauges, station: str | None, tz: str, now: datetime, any_in: float,
             label: str = "Mint gauge") -> dict:
    """{"recentDays": [{date, label, wet, in, hours}] oldest first, "observedToday": {in, hours, through, station}}."""
    if not station:
        return {}
    z = ZoneInfo(tz)
    hrs = _hours(history, gauges, station, now)
    today = now.astimezone(z).date()

    def day(d):
        a = datetime.combine(d, datetime.min.time(), z)
        b = a + timedelta(days=1)
        xs = [(t, v) for t, v in hrs.items() if a <= t < b]
        tot = round(sum(v for _, v in xs), 2)
        return xs, tot

    recent = []
    for k in range(RECENT_DAYS, 0, -1):
        d = today - timedelta(days=k)
        xs, tot = day(d)
        wet = True if tot >= any_in else (False if len(xs) >= MIN_HOURS else None)
        recent.append({"date": d.isoformat(), "label": d.strftime("%A"), "wet": wet, "in": tot, "hours": len(xs)})
    xs, tot = day(today)
    out: dict = {"recentDays": recent}
    if xs:
        last = max(t for t, _ in xs) + timedelta(hours=1)
        out["observedToday"] = {"in": tot, "hours": len(xs), "through": last.isoformat(), "station": label}
    return out
