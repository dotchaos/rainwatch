"""Read-only replay for #51 (property protection guidance): the archived cards that said "Protect your driveway".

    python tools/property_guidance_replay.py ARCHIVE_DIR OUT_DIR ISSUED [ISSUED ...]

ARCHIVE_DIR holds copies of the data branch's cards/2026-11.jsonl, forecasts/2026-11.jsonl and flood/2026-11.jsonl
(as cards_2026-11.jsonl, forecasts_2026-11.jsonl, flood_2026-11.jsonl). The ensemble runs behind the Nov 18–19 cards
were not archived (run provenance starts Nov 22), so the engine cannot be re-run for them. Instead, each published
card is rebuilt at the level the property guidance is decided on, from what was archived for that exact issue:
  * hazard, and the gear rung of every graph hour (cards/: what the card said);
  * per hour, the chance of a heavy hour and the shares of runs at the drains-falling-behind and flood levels, as the
    engine computed them (forecasts/: rainwatch p, lv.b, lv.d);
  * the official NWS flood products in force, the flood-potential windows and whether the local levels were
    validated (flood/).
Timing confidence is 'unknown' (as the live engine sends); temperatures, sky and amounts are neutral placeholders, so
only the guidance (voice, headline, preparation line, caveat, official products) is compared, by
card/scripts/property-guidance.ts under the code before and after the change. The published headline and action are
kept in `_published` so the script can confirm the old code reproduces them. Writes OUT_DIR/<issued>.json.
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Los_Angeles")
H = 72
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def runs(gear):
    out, i = [], 0
    while i < len(gear):
        j = i
        while j < len(gear) and gear[j] == gear[i]:
            j += 1
        if gear[i] > 0:
            out.append((i, j, gear[i]))
        i = j
    return out


def build(pub: dict, fc: dict, fl: dict) -> dict:
    gen = datetime.fromisoformat(pub["generated"])
    t0 = gen.replace(minute=0, second=0, microsecond=0)
    loc = t0.astimezone(TZ)
    gear = (pub["gear"] + [0] * H)[:H]
    rw = [((fc["hours"].get((t0 + timedelta(hours=i)).isoformat()) or {}).get("rainwatch") or {}) for i in range(H)]
    iv = [{"startHour": a, "endHour": b, "severity": g, "confidence": "unknown"} for a, b, g in runs(gear)]
    first_mid = 24 - loc.hour
    days = []
    for k in range(5):
        d = loc.date() + timedelta(days=k)
        a, b = (0, first_mid) if k == 0 else (first_mid + 24 * (k - 1), first_mid + 24 * k)
        wet = max(gear[a:min(b, H)] or [0])
        days.append({"label": "Today" if k == 0 else "Tomorrow" if k == 1 else d.strftime("%A"),
                     "icon": "heavy-rain" if wet >= 2 else "rain" if wet else "cloudy",
                     "description": "Rain, heavy at times possible" if wet >= 2 else "Rain at times" if wet else "Cloudy",
                     "highF": 60, "lowF": 50})
    ev = {"pHeavy": [r.get("p") for r in rw],
          "pFlood": [(r.get("lv") or {}).get("d") for r in rw],
          "pBehind": [(r.get("lv") or {}).get("b") for r in rw],
          "floodValidated": bool(fl.get("validated")),
          "systems": fl.get("systems"),
          "potential": [{k: w[k] for k in ("startHour", "endHour", "pBehindAny", "pFloodAny", "systems")}
                        for w in fl.get("windows", [])]}
    off = fl.get("official") or []
    if off:
        ev["official"] = off
        ev["alerts"] = [{**o, "flood": True} for o in off]
    return {
        "id": f"replay-{pub['generated'][:16]}", "title": f"Replay {pub['generated'][:16]}Z", "season": "November",
        "location": "18th & Shotwell", "observedAt": f"{DAYS[loc.weekday()]} · {loc:%-I:%M %p}",
        "startDay": DAYS[loc.weekday()], "startHourLocal": loc.hour, "startDate": loc.date().isoformat(),
        "hazard": pub["hazard"],
        "current": {"temperatureF": 55, "condition": "Rain" if gear[0] else "Cloudy", "icon": "heavy-rain" if gear[0] >= 2 else "rain" if gear[0] else "cloudy",
                    "highF": 60, "lowF": 50},
        "hourly": [{"hour": i, "temperatureF": 55, "icon": "heavy-rain" if g >= 2 else "rain" if g else "cloudy"} for i, g in enumerate(gear)],
        "days": days,
        "rainHours": [{"startHour": a, "endHour": b, "intensity": 2 if g >= 2 else 1} for a, b, g in runs(gear)],
        "timeline": {"title": "Rain & flood outlook", "intervals": iv},
        "alert": {"actionTitle": "Driveway · 18th & Shotwell",
                  "action": "Consider flood barriers and moving your car to higher ground before heavy rain arrives.",
                  "prepare": "Consider checking flood barriers before the storm.",
                  "context": "Local driveway risk isn't validated yet."},
        "evidence": ev,
        "provenance": {"type": "live", "generated": pub["generated"], "note": "Replay of an archived card's guidance inputs (#51)."},
        "_published": {k: pub.get(k) for k in ("headline", "detail", "action", "note")},
    }


def main():
    arc, out, keys = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    out.mkdir(parents=True, exist_ok=True)
    load = lambda n: [json.loads(x) for x in open(arc / n)]  # noqa: E731
    cards, fcs, flood = load("cards_2026-11.jsonl"), load("forecasts_2026-11.jsonl"), load("flood_2026-11.jsonl")
    for key in keys:
        pub = next(c for c in cards if c["generated"].startswith(key))
        fc = next(f for f in fcs if f["issued"] == pub["generated"])
        fl = next((f for f in flood if f["issued"] == pub["generated"]), {})
        s = build(pub, fc, fl)
        (out / f"{key.replace(':', '')}.json").write_text(json.dumps(s))
        print(f"{key}: {pub['hazard']}, published '{pub['headline']}', official {[o['event'] for o in fl.get('official') or []]}")


if __name__ == "__main__":
    main()
