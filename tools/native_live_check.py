"""Read-only deployment check for the native-resolution correction: one live forecast for the site, nothing published.

    python tools/native_live_check.py > native_live_check.md     (writes native_live_check.json: the card)

Runs the scheduled job's forecast path (radar nowcast, gauges, forecast_at) against the live sources, without
archiving, alerts or publishing, and reports what the native schedule rests on: each ensemble's run time and its
basis, the common intervals, coverage, the six-hour protection entry and the day allocations.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from zoneinfo import ZoneInfo  # noqa: E402

from rainwatch import forecast, nowcast  # noqa: E402
from rainwatch.sources import gauges, radar  # noqa: E402
from rainwatch.config import Config  # noqa: E402
from rainwatch.model import UTC  # noqa: E402
from rainwatch.net import session  # noqa: E402
from rainwatch.sources import openmeteo  # noqa: E402


def main():
    cfg = Config.load()
    tz = ZoneInfo(cfg.tz)
    now = datetime.now(UTC)
    s = session(cfg.contact)
    ex = forecast.Extras()
    frames, _ = radar.fetch_frames(s, cfg.lat, cfg.lon, cfg.radar_box_deg, now, cfg.radar_frames, cfg.radar_span_min)
    try:
        steering = openmeteo.fetch_steering(s, cfg.lat, cfg.lon, now)
    except Exception:  # noqa: BLE001
        steering = None
    ex.nowcast = nowcast.run(frames, cfg.lat, cfg.lon, cfg.nowcast_max_h, steering)
    ex.gauges = [gauges.fetch_hads(s, cfg.site.hads_station, now), gauges.fetch_asos(s, cfg.site.nws_station, now)]
    fc = forecast.forecast_at(s, cfg, now, ex)
    rep, c = fc.report, fc.card
    Path("native_live_check.json").write_text(json.dumps(c, indent=1, default=str))
    print(f"# Native-resolution live check, {now.astimezone(tz):%a %b %-d %-I:%M %p}\n")
    print("Errors: " + ("; ".join(fc.errors) if fc.errors else "none") + "\n")
    print("## Schedules and run times\n")
    for x in rep["schedules"]:
        print(f"- {x['model']}: {x.get('status')}; run {x.get('run')} ({x.get('runBasis')}); {x.get('note', '')}")
    print("\n## Common intervals (first 20)\n\n| interval (local) | hours | models (members) | reduced | P(measurable at some time) | median in |")
    print("|---|---|---|---|---|---|")
    for v in rep["intervals"][:20]:
        a, b = datetime.fromisoformat(v["start"]).astimezone(tz), datetime.fromisoformat(v["end"]).astimezone(tz)
        print(f"| {a:%a %-I %p}–{b:%-I %p} | {v['hours']} | {v['models']} | {v['reducedCoverage']} | {v.get('pMeasurable')} | {v.get('medianIn')} |")
    steps = sorted({v["hours"] for v in rep["intervals"]})
    switch = next((v["start"] for v in rep["intervals"] if v["hours"] == 6), None)
    print(f"\nInterval lengths: {steps}; first 6-hour interval starts {switch}. "
          f"Intervals with reduced coverage: {sum(v['reducedCoverage'] for v in rep['intervals'])} of {len(rep['intervals'])}; "
          f"with no members: {sum(1 for v in rep['intervals'] if not v['members'])}")
    print("\n## Six-hour protection (first entry)\n")
    print("```\n" + json.dumps((c.get("protection") or [None])[0]) + "\n```")
    print("\n## Calendar days\n\n| day | total p50 (10–90) | models | runs | split steps (share in day) |\n|---|---|---|---|---|")
    for d in rep["strip_days"]:
        t = d.get("total") or {}
        split = "; ".join(f"{a['model']} {datetime.fromisoformat(a['start']).astimezone(tz):%a %-I %p}+{a['hours']}h ({a['shareInDay']})" for a in d.get("allocation") or [])
        print(f"| {d['date']} | {t.get('p50')} ({t.get('p10')}–{t.get('p90')}) | {t.get('models')} | {t.get('runs')} | {split} |")
    hrs = c["rainSignals"]["hours"]
    print("\n## Hourly classes (72 h)\n\n`" + "".join({"dry": ".", "possible": "p", "light": "L", "moderate": "M", "heavy": "H", "unknown": "?"}
                                                      .get(h["state"], "?") for h in hrs[:72]) + "`")


if __name__ == "__main__":
    main()
