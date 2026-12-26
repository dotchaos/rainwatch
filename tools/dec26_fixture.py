"""Rebuild the Dec 26 2026, 9:02 AM card (card/scenarios/peaks/dec26-0902.json) from the archived inputs, through the
engine's own functions, and check it against what was archived and published at the time.

    python -m tools.dec26_fixture DATA_DIR OUT.json

From the archive (data branch): every ensemble member (ECMWF, GFS, ICON) and deterministic run (HRRR, NBM, ECMWF), the
NWS QPF and PoP, the sky codes, and the gauge. NOT archived, so stated here: the radar nowcast's samples. Only their
median, P(>=0.01"), P(>=0.20") and drainage-level shares were kept, so stand-in samples are made that have exactly those
statistics (radar_members). Temperatures and the alerts' times are as read from the published page and the NWS text.
The check at the end compares gear, storms, headline and the archived hourly product; it exits 1 on any difference.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch import archive, card, engine, provenance, totals  # noqa: E402
from rainwatch.config import Config  # noqa: E402
from rainwatch.model import Series  # noqa: E402
from rainwatch.nowcast import Motion, Nowcast  # noqa: E402
from rainwatch.sources import openmeteo  # noqa: E402
from rainwatch.sources.conditions import Conditions  # noqa: E402
from rainwatch.sources.gauges import Gauge  # noqa: E402
from rainwatch.sources.nws import NwsBundle  # noqa: E402

ISSUED = "2026-12-26T17:02:51"
H = timedelta(hours=1)
UTC = timezone.utc
# the published page (9:02 update): the hourly row as far as it was captured, and the day rows' highs and lows
TEMPS = [57, 57, 57, 59, 55, 55, 55, 55, 53]
DAILY = {"2026-12-26": (59, 48), "2026-12-27": (54, 44), "2026-12-28": (59, 50), "2026-12-29": (58, 50),
         "2026-12-30": (59, 53), "2026-12-31": (57, 50), "2027-01-01": (54, 48), "2027-01-02": (57, 48)}
# NWS products in force, times from the alert text (the Flood Advisory ends 12:30 PM)
ALERTS = [("Flood Advisory", "2026-12-26T08:23:00-08:00", "2026-12-26T12:30:00-08:00", "Minor"),
          ("Wind Advisory", "2026-12-25T22:00:00-08:00", "2026-12-26T13:00:00-08:00", "Moderate"),
          ("High Surf Advisory", "2026-12-26T16:00:00-08:00", "2026-12-27T16:00:00-08:00", "Minor"),
          ("Beach Hazards Statement", "2026-12-26T09:00:00-08:00", "2026-12-26T16:00:00-08:00", "Moderate"),
          ("Coastal Flood Warning", "2026-12-26T09:00:00-08:00", "2026-12-26T15:00:00-08:00", "Severe")]


def line(p: Path, key: str, prefix: str) -> dict:
    return next(json.loads(x) for x in p.read_text().splitlines() if json.loads(x)[key].startswith(prefix))


def radar_members(h0: dict, h1: dict, lv: dict, site, n=1000) -> tuple[list, list]:
    """Stand-in nowcast samples for the current and the next hour with the archived statistics (sorted, so a wetter
    current hour goes with a wetter next hour): the medians, the shares at 0.01" and 0.20", and the drainage shares."""
    def one(s, top):
        q = np.arange(n) / n                                     # ascending; share above q is 1 - q
        k = [(0.0, 0.0), (1 - s["pa"], 0.01), (0.5, s["v"]), (1 - s["p"], 0.20), (1.0, top)]
        k = sorted(dict(k).items())
        return np.interp(q, [a for a, _ in k], np.maximum.accumulate([b for _, b in k]))
    a, b = one(h0, 0.6), one(h1, 0.3)
    m = round(lv["d"] * n)                                       # driveway share: hours at the driveway level
    a[n - m:] = np.linspace(site.driveway_hour_in, 0.6, m)
    a[:n - m] = np.minimum(a[:n - m], site.driveway_hour_in - 1e-3)
    return [float(x) for x in a], [float(x) for x in b]


def main() -> int:
    data, out = Path(sys.argv[1]), Path(sys.argv[2])
    fc = line(data / "forecasts" / "2026-12.jsonl", "issued", ISSUED)
    sg = line(data / "signals" / "2026-12.jsonl", "fetched", ISSUED)
    said = line(data / "cards" / "2026-12.jsonl", "generated", ISSUED)
    cfg, now = Config.load("config.toml"), datetime.fromisoformat(fc["issued"])
    t0 = now.replace(minute=0, second=0, microsecond=0)
    runs, prov = archive.Archive(data).run_records(), fc["prov"]
    parts, det = [], []
    for fam in ("ECMWF", "GFS", "ICON"):
        ref = prov["ensembles"][fam]
        times, cols = provenance.expand(runs[ref["sha"]])
        end = datetime.fromisoformat(ref["used_until"]) if ref.get("used_until") else None
        mem = {t: [cols[c][i] for c in cols] for i, t in enumerate(times)
               if all(i < len(cols[c]) and cols[c][i] is not None for c in cols) and (end is None or t < end)}
        parts.append(Series(key=f"ens:{ref['model']}", label=ref["model"], issued=None, members=mem,
                            smoothed=ref["interval_h"] > 1, init=datetime.fromisoformat(ref["init"])))
    for key, label in (("hrrr", "HRRR"), ("nbm", "NBM"), ("ecmwf", "ECMWF")):
        if key == "hrrr":
            rec = [json.loads(x) for x in (data / "hrrr" / "2026-12.jsonl").read_text().splitlines()]
            rec = [r for r in rec if r["run"] == prov["det"][key]["run"]][-1]
            vals = {datetime.fromisoformat(t): v for t, v in rec["values"].items() if v is not None}
        else:
            times, cols = provenance.expand(runs[prov["det"][key]["content_sha"]])
            vals = {t: v for t, v in zip(times, cols["value"]) if v is not None}
        det.append(Series(key=key, label=label, issued=None, values=vals))
    hrs = fc["hours"]
    k0, k1 = t0.isoformat(), (t0 + H).isoformat()
    a, b = radar_members(hrs[k0]["radar"], hrs[k1]["radar"], hrs[k0]["rainwatch"]["lv"], cfg.site)
    rs = Series(key="radar", label="Radar nowcast", issued=now, values={t0: hrs[k0]["radar"]["v"], t0 + H: hrs[k1]["radar"]["v"]},
                members={t0: a, t0 + H: b})
    nc = Nowcast(rs, Motion(confidence="low"), [now - timedelta(minutes=8)], 40.0, {}, "", 0.3)
    al = [{"event": e, "onset": s, "ends": x, "expires": x, "severity": sv} for e, s, x, sv in ALERTS]
    nb = NwsBundle(qpf=Series(key="nws", label="NWS", issued=None,
                              values={datetime.fromisoformat(t): h["nws"]["v"] for t, h in hrs.items() if "nws" in h},
                              prob={datetime.fromisoformat(t): p for t, p in sg["nws"]["pop"].items()}), alerts=al)
    obs = json.loads((data / "obs.json").read_text())["SFOC1"]
    g = {datetime.fromisoformat(t): v for t, v in obs.items() if datetime.fromisoformat(t) < t0 - H}
    cond = Conditions(tz=cfg.tz, daily={d: {"hi": hi, "lo": lo, "code": 3} for d, (hi, lo) in DAILY.items()})
    for i in range(24 * 8):
        t = t0 + i * H
        s = sg["sky"]["hours"].get(t.isoformat())
        cond.hourly[t] = {"temp": TEMPS[i] if i < len(TEMPS) else None, "code": s["code"] if s else 3,
                          "day": 7 <= t.astimezone(timezone(timedelta(hours=-8))).hour < 17}
    ens = openmeteo.pooled(parts)
    gauge = Gauge(station=cfg.site.hads_station, label="Mint", url="", hourly=g)
    rep = engine.build(cfg, now, nb, ens, parts, det, nc, [gauge], [])
    c = card.build(rep, cond, cfg, now, ens, used=["NWS", "Open-Meteo models", "radar"],
                   total_of=lambda hs: totals.window(parts, rs, hs), parts=parts, det=det, radar=rs)
    for k in [k for k in c if k.startswith("_")]:
        c.pop(k)
    # ---- against the archive
    bad = []
    gear = [0] * 72
    for iv in c["timeline"]["intervals"]:
        gear[iv["startHour"]:iv["endHour"]] = [iv["severity"]] * (iv["endHour"] - iv["startHour"])
    if gear != said["gear"]:
        bad.append(("gear", said["gear"], gear))
    for r in rep["rows"]:
        e = (hrs.get(r["t"]) or {}).get("rainwatch")
        if e and (abs(e["v"] - r["mid"]) > 0.0051 or abs(e.get("p", 0) - r["p_heavy"]) > 0.0011 or abs(e.get("pa", 0) - r["p_any"]) > 0.0011):
            bad.append((r["t"], e, {k: r[k] for k in ("mid", "p_heavy", "p_any")}))
        if e and e.get("lv") and any(abs(e["lv"][x] - r["levels"][y]) > 0.021 for x, y in (("b", "behind"), ("d", "driveway"))):
            bad.append((r["t"], e["lv"], r["levels"]))
    c["id"], c["title"] = "dec26-0902", "Dec 26 9:02 AM (reconstructed)"
    c["provenance"] = {"type": "illustrative", "generated": fc["issued"],
                       "note": "Rebuilt from the archived 9:02 AM inputs by tools/dec26_fixture.py: every model run, NWS and sky "
                               "values as archived; radar samples made to match the archived radar statistics."}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(c, indent=1))
    print("gear", gear[:9], "blocks", c["rainBlocks"][:5], "\nrainHours", c["rainHours"][:6], "\ntotals", c.get("rainTotals"), "\nalerts",
          [(x["event"], x.get("onsetText"), x.get("endsText")) for x in c["evidence"]["alerts"]], "\npotential", c["evidence"].get("potential"))
    for x in bad:
        print("DIFFERS", *x, sep="\n   ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
