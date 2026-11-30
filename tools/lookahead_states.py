"""Read-only: the Next rain hourly classification applied over the whole Looking ahead horizon (five local days).

For a fresh forecast run (the same pipeline as tools/snapshot.py) every hour of the five-day strip gets the card's
existing Next rain display class, from the engine's own rules and thresholds, unchanged:
  state      card.signal_state on the engine row (radar and ensemble signals, any_in, RAIN_ANY_P, DRY_P)
  intensity  the card's rainHours (engine strip(): only hours that reach the first gear rung)
  class      unknown | heavy (3) | moderate (2) | light (measurable) | possible | dry   (card/src/lib/nextrain.ts hourClass)
Per local day it reports the classes, the card's day total and its run percentiles, and whether every hour carries
the probabilistic signals the classification needs. Writes lookahead_states.json and prints a table. Changes nothing.
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch import card as cardmod, forecast, nowcast  # noqa: E402
from rainwatch.config import Config  # noqa: E402
from rainwatch.model import UTC  # noqa: E402
from rainwatch.net import session  # noqa: E402
from rainwatch.sources import gauges, openmeteo, radar  # noqa: E402


def display_class(state: str, intensity: int) -> str:
    if state == "unknown":
        return "unknown"
    if intensity >= 3:
        return "heavy"
    if intensity == 2:
        return "moderate"
    if state == "measurable":
        return "light"
    return "possible" if state == "possible" else "dry"


def main():
    cfg = Config.load("config.toml")
    now = datetime.now(UTC)
    s = session(cfg.contact)
    ex = forecast.Extras()
    frames, _ = radar.fetch_frames(s, cfg.lat, cfg.lon, cfg.radar_box_deg, now, cfg.radar_frames, cfg.radar_span_min)
    try:
        steering = openmeteo.fetch_steering(s, cfg.lat, cfg.lon, now)
    except Exception:  # noqa: BLE001
        steering = None
    ex.nowcast = nowcast.run(frames, cfg.lat, cfg.lon, cfg.nowcast_max_h, steering)
    if cfg.site:
        ex.gauges = [gauges.fetch_hads(s, cfg.site.hads_station, now), gauges.fetch_asos(s, cfg.site.nws_station, now)]
    fc = forecast.forecast_at(s, cfg, now, ex)
    c, rep = fc.card, fc.report
    tz = ZoneInfo(fc.cfg.tz)
    rows = rep["rows"] + rep.get("strip_rows", [])
    t0 = datetime.fromisoformat(rows[0]["t"])
    local0 = t0.astimezone(tz)
    end = datetime.combine(local0.date() + timedelta(days=cardmod.STRIP_DAYS), datetime.min.time(), tz)
    n = int((end - local0.replace(minute=0, second=0, microsecond=0)).total_seconds() // 3600)
    by_t = {r["t"]: r for r in rows}
    inten = [0] * n
    for q in c.get("rainHours") or []:
        for h in range(q["startHour"], min(q["endHour"], n)):
            inten[h] = q["intensity"]
    hours = []
    for h in range(n):
        t = t0 + timedelta(hours=h)
        r = by_t.get(t.isoformat())
        st, why = cardmod.signal_state(r, False, fc.cfg)
        sig = (r or {}).get("sig") or {}
        hours.append({"h": h, "t": t.isoformat(), "local": t.astimezone(tz).strftime("%a %-I %p"),
                      "date": t.astimezone(tz).date().isoformat(), "state": st, "why": why,
                      "class": display_class(st, inten[h]), "gear": cardmod.rain_level(r, fc.cfg) if r else 0,
                      "primary": (r or {}).get("primary"), "p_any": (r or {}).get("p_any"), "mid": (r or {}).get("mid"),
                      "ens": sig.get("ensemble"), "radar": sig.get("radar"), "sig_missing": (r or {}).get("sig_missing")})
    checks = {d["date"]: d for d in c.get("_strip_check") or []}
    days = []
    for k, d in enumerate(sorted({x["date"] for x in hours})):
        hs = [x for x in hours if x["date"] == d]
        cls = {}
        for x in hs:
            cls.setdefault(x["class"], []).append(x["local"].split(" ", 1)[1])
        row = (c.get("days") or [{}] * 5)[k] if k < len(c.get("days") or []) else {}
        sc = checks.get(d, {})
        days.append({"date": d, "label": row.get("label"), "rainIn": row.get("rainIn"),
                     "total_p10": sc.get("total_p10"), "total_p50": sc.get("total_p50"), "total_p90": sc.get("total_p90"),
                     "hours": len(hs), "classes": {k2: len(v) for k2, v in cls.items()}, "class_hours": cls,
                     "max_ens_p": max(((x["ens"] or {}).get("p") or 0) for x in hs),
                     "hours_without_ensemble_signal": sum(1 for x in hs if not x["ens"]),
                     "measurable_total_dry_strip_before": (row.get("rainIn") or 0) >= 0.05 and not any(x["gear"] for x in hs),
                     "still_all_dry_after": (row.get("rainIn") or 0) >= 0.05 and all(x["class"] == "dry" for x in hs)})
    out = {"taken": now.isoformat(), "generated": c["provenance"].get("generated"), "start": f"{c['startDay']} {c['startHourLocal']}",
           "rainSignals_hours_in_card": len((c.get("rainSignals") or {}).get("hours") or []), "strip_hours": n,
           "days": days, "hours": hours}
    Path("lookahead_states.json").write_text(json.dumps(out, default=str))
    print(f"# Looking ahead with Next rain classes ({now:%Y-%m-%d %H:%M} UTC)\n")
    print(f"Card generated {out['generated']}; start {out['start']}; strip hours {n}; rainSignals hours in the card {out['rainSignals_hours_in_card']}\n")
    print("| Day | Total (p10/p50/p90) | Classes | Max ensemble p | Hours without ensemble signal | Dry strip before | Still all dry |")
    print("|---|---|---|---|---|---|---|")
    for d in days:
        print(f"| {d['label']} {d['date']} | {d['rainIn']} ({d['total_p10']}/{d['total_p50']}/{d['total_p90']}) | "
              f"{', '.join(f'{k}: {v}' for k, v in d['classes'].items())} | {d['max_ens_p']} | {d['hours_without_ensemble_signal']} | "
              f"{d['measurable_total_dry_strip_before']} | {d['still_all_dry_after']} |")
    for d in days:
        print(f"\n## {d['label']} {d['date']}")
        for k2, v in d["class_hours"].items():
            print(f"- {k2}: {', '.join(v)}")


if __name__ == "__main__":
    main()
