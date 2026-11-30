"""Build card/scenarios/lookahead/history.json: the 15 verifiable Looking ahead rows (Nov 17–30) that showed a daily
amount over an all-dry strip, with the engine's hourly states for each card (fixture data for the card's tests).

States are card.signal_state per hour, unchanged: from the saved engine rows (data branch snapshots/2026-11-1*.json;
ensemble-led hours, so the primary's chance and median are the ensemble signal) or the card's own rainSignals
(snapshots/live_*.json). Hours that were not saved are 'unknown'; a row with any unsaved hour is not verifiable and is
left out. Usage: python tools/lookahead_history.py <dir with the snapshot files> <out.json>"""
import glob
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch import card as cm  # noqa: E402
from rainwatch.config import Config  # noqa: E402

cfg = Config.load("config.toml")
src, dst = sys.argv[1], sys.argv[2]
strip_n = lambda start_local: 24 * 5 - start_local  # noqa: E731
out = []


def rows_for(c, states, sc, source, name):
    for k, (s, row) in enumerate(zip(sc, c["days"])):
        r = row.get("rainIn")
        if k == 0 or r is None or r < 0.05 or s["wet_hours"]:
            continue
        start = 24 - c["startHourLocal"] + (k - 1) * 24
        if any(states[h] == "unknown" for h in range(start, start + 24)):
            continue
        out.append({"id": name, "source": source, "startDay": c["startDay"], "startHourLocal": c["startHourLocal"], "k": k,
                    "label": row["label"], "date": s["date"], "rainIn": r, "rainHours": c.get("rainHours") or [], "states": states})


for f in sorted(glob.glob(f"{src}/2026-11-1*.json")):
    d = json.load(open(f))
    c, rows = d["card"], d["rows"]
    t0, by = datetime.fromisoformat(rows[0]["t"]), {r["t"]: r for r in rows}
    states = []
    for h in range(strip_n(c["startHourLocal"])):
        x = by.get((t0 + timedelta(hours=h)).isoformat())
        sig = {"ensemble": {"p": x["p_any"] or 0, "mid": x["mid"] or 0}} if x and x["primary"] == "ens" else {}
        states.append(cm.signal_state({**x, "sig": sig}, False, cfg)[0] if sig else "unknown")
    rows_for(c, states, c["_strip_check"], "engine rows (snapshot)", Path(f).stem)
for f in sorted(glob.glob(f"{src}/live_*.json")):
    c = json.load(open(f))
    st = {x["hour"]: x["state"] for x in c["rainSignals"]["hours"]}
    rows_for(c, [st.get(h, "unknown") for h in range(strip_n(c["startHourLocal"]))], c["_strip_check"], "card rainSignals", Path(f).stem)
json.dump({"note": __doc__.split("\n\n")[0], "rows": out}, open(dst, "w"))
print(len(out), "rows")
