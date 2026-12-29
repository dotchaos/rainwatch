"""Read-only (signal audit, Dec 29): score what replayed cards say about heavy rain against the Mint gauge.

    python tools/signal_score.py SIGNALS_JSONL FORECASTS_JSONL OBS_RAW_JSON OUT.md [OUT.json]

SIGNALS_JSONL comes from `card/scripts/signal-hours.ts` run over cards rebuilt by tools/native_replay.py (with
HRRR_JSONL, so the engine's peak check runs as it does live). Truth is the engine's own verification truth
(archive.verification_truth, nearby gauge only) and its own storm detection (storms.detect); heavy is cfg.heavy_in.
Nothing here is a new threshold: the scoring compares signals the card already has.

Two questions, kept apart:
  - communication (same forecast, different words): which hours the card calls heavy
      hourly     the shared sustained intensity: the engine's hourly figure (rainHours); what the blocks say before
                 and after this PR
      average    the alternative measured and not adopted: a model period's average rate
      burst      the credible burst (peakRate: two independent hourly families); not stated by the blocks before
                 this PR (only the retired hero said it), stated as a possibility after it
      hourly+burst   what the card says after this PR
  - forecast accuracy (the forecast itself, unchanged by this PR): the engine's hourly median >= heavy, and its own
    chance of a heavy hour >= cfg.alert_prob, from the archived forecast record.

For each, by storm and lead time:
  missed heavy   gauge heavy hours with no heavy said within +-1 h, over every forecast covering the hour at that lead
  false heavy    hours said heavy with no gauge heavy within +-1 h (hours with no gauge reading are left out)
  peak timing    hours between the stated heaviest time and the gauge's peak hour, per storm and forecast
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainwatch import archive, storms  # noqa: E402
from rainwatch.config import Config  # noqa: E402

LEADS = [(0, 6, "0-6 h"), (6, 12, "6-12 h"), (12, 24, "12-24 h"), (24, 48, "24-48 h")]
TOL = 1                          # hours either side when matching a said-heavy hour to a gauge-heavy hour
H = timedelta(hours=1)


def bucket(lead: float) -> str | None:
    return next((n for a, b, n in LEADS if a <= lead < b), None)


def main():
    cfg = Config.load("config.toml")
    heavy, any_in = cfg.heavy_in, cfg.any_in
    sig = [json.loads(x) for x in open(sys.argv[1])]
    fcs = {json.loads(x)["issued"][:16]: json.loads(x) for x in open(sys.argv[2])}
    truth, _ = archive.verification_truth(json.load(open(sys.argv[3])), [cfg.site.hads_station])
    obs = {datetime.fromisoformat(k): v for k, v in truth.items()}
    last = max(obs)
    found = storms.detect(truth, last + timedelta(hours=12), any_in, heavy)
    first = min(datetime.fromisoformat(r["generated"]) for r in sig)
    storm_list = [s for s in found if datetime.fromisoformat(s["end"]) >= first]
    names = {}
    for s in storm_list:
        a = datetime.fromisoformat(s["start"]).astimezone(ZONE)
        names[s["start"]] = f"{a:%b} {a.day}{' (heavy)' if s['heavy'] else ''}"

    def storm_of(t: datetime) -> str:
        for s in storm_list:
            if datetime.fromisoformat(s["start"]) - 3 * H <= t <= datetime.fromisoformat(s["end"]) + 3 * H:
                return names[s["start"]]
        return "outside storms"

    heavy_obs = {t for t, v in obs.items() if v >= heavy}
    near_heavy = lambda t: any(t + k * H in heavy_obs for k in range(-TOL, TOL + 1))  # noqa: E731

    SIGS = ["hourly", "average", "burst", "hourly+burst", "forecast median", "forecast chance"]
    miss = defaultdict(lambda: [0, 0])        # (signal, storm, lead) -> [missed, gauge-heavy pairs]
    false = defaultdict(lambda: [0, 0])       # (signal, storm, lead) -> [false, said-heavy hours]
    peak = defaultdict(list)                  # (signal, storm, lead) -> [abs hours]
    for r in sig:
        gen = datetime.fromisoformat(r["generated"])
        t0 = gen.replace(minute=0, second=0, microsecond=0)
        stem = Path(r["file"]).stem                      # 2026-12-29T1709 -> the forecast issued 2026-12-29T17:09
        fc = fcs.get(f"{stem[:13]}:{stem[13:15]}")
        said: dict[str, set] = {k: set() for k in SIGS}
        b = r.get("burst")
        for h, (hourly, avg) in enumerate(r["hours"]):
            t = t0 + h * H
            if hourly >= 3:
                said["hourly"].add(t)
            if avg >= 3:
                said["average"].add(t)
        if b and b["heavy"]:
            for h in range(b["hour"], b["hourEnd"] + 1):
                said["burst"].add(t0 + h * H)
        said["hourly+burst"] = said["hourly"] | said["burst"]
        if fc:
            for k, e in fc["hours"].items():
                rw = e.get("rainwatch") or {}
                t = datetime.fromisoformat(k)
                if (rw.get("v") or 0) >= heavy:
                    said["forecast median"].add(t)
                if (rw.get("p") or 0) >= cfg.alert_prob:
                    said["forecast chance"].add(t)
        horizon = t0 + 48 * H
        for name in SIGS:
            if name.startswith("forecast") and not fc:
                continue
            s_h = said[name]
            for t in heavy_obs:
                if t0 <= t < horizon and (L := bucket((t - gen).total_seconds() / 3600)):
                    c = miss[(name, storm_of(t), L)]
                    c[1] += 1
                    c[0] += not any(t + k * H in s_h for k in range(-TOL, TOL + 1))
            for t in s_h:
                if t0 <= t < horizon and t in obs and (L := bucket((t - gen).total_seconds() / 3600)):
                    c = false[(name, storm_of(t), L)]
                    c[1] += 1
                    c[0] += not near_heavy(t)
            # peak timing: the stated heaviest time inside each gauge storm with a peak worth timing
            for s in storm_list:
                if not s["heavy"]:
                    continue
                a, z = datetime.fromisoformat(s["start"]) - 3 * H, datetime.fromisoformat(s["end"]) + 3 * H
                P = datetime.fromisoformat(s["peak_t"])
                if not (t0 <= P < horizon) or not (L := bucket((P - gen).total_seconds() / 3600)):
                    continue
                inside = sorted(t for t in s_h if a <= t <= z)
                if inside:
                    pt = inside[len(inside) // 2] if name != "burst" else inside[0]
                    peak[(name, names[s["start"]], L)].append(abs((pt - P).total_seconds()) / 3600)

    out = {"heavy_in": heavy, "tolerance_h": TOL, "cards": len(sig), "first": first.isoformat(), "last_obs": last.isoformat(),
           "storms": [{**{k: s[k] for k in ("start", "end", "total", "peak_t", "peak", "heavy")}, "name": names[s["start"]]}
                      for s in storm_list],
           "missed": {"|".join(k): v for k, v in miss.items()}, "false": {"|".join(k): v for k, v in false.items()},
           "peak": {"|".join(k): v for k, v in peak.items()}}
    if len(sys.argv) > 5:
        Path(sys.argv[5]).write_text(json.dumps(out, indent=1))
    Path(sys.argv[4]).write_text(report(out, SIGS, [n for *_, n in LEADS]))


def pct(c):
    return f"{c[0]}/{c[1]}" + (f" ({100 * c[0] / c[1]:.0f}%)" if c[1] else "") if c[1] else "–"


def report(o, SIGS, leads) -> str:
    L = [f"# Signal audit: heavy rain said by the card vs the Mint gauge ({o['cards']} replayed cards)", "",
         f"Heavy = {o['heavy_in']:.2f}\"/h at the gauge (cfg.heavy_in); a said-heavy hour matches a gauge-heavy hour within "
         f"±{o['tolerance_h']} h. Cards from {o['first'][:16]} UTC; gauge through {o['last_obs'][:16]} UTC.", "",
         "Gauge storms: " + "; ".join(f"{s['name']}: {s['total']:.2f}\" peak {s['peak']:.2f}\"/h" for s in o["storms"]), ""]
    for title, key in (("Missed heavy (gauge-heavy hours with nothing heavy said)", "missed"),
                       ("False heavy (said-heavy hours with no gauge-heavy hour)", "false")):
        L += [f"## {title}", ""]
        groups = sorted({k.split("|")[1] for k in o[key]} | {"outside storms"})   # shown even when nothing was said
        for g in groups:
            L += [f"**{g}**", "", "| signal | " + " | ".join(leads) + " | all |", "|---" * (len(leads) + 2) + "|"]
            for sname in SIGS:
                row, tot = [], [0, 0]
                for ld in leads:
                    c = o[key].get(f"{sname}|{g}|{ld}", [0, 0])
                    row.append(pct(c)); tot[0] += c[0]; tot[1] += c[1]
                L.append(f"| {sname} | " + " | ".join(row) + f" | {pct(tot)} |")
            L.append("")
    L += ["## Peak timing (hours from the gauge peak; median, n)", ""]
    groups = sorted({k.split("|")[1] for k in o["peak"]})
    for g in groups:
        L += [f"**{g}**", "", "| signal | " + " | ".join(leads) + " |", "|---" * (len(leads) + 1) + "|"]
        for sname in SIGS:
            cells = []
            for ld in leads:
                v = o["peak"].get(f"{sname}|{g}|{ld}")
                cells.append(f"{statistics.median(v):.1f} (n={len(v)})" if v else "–")
            L.append(f"| {sname} | " + " | ".join(cells) + " |")
        L.append("")
    return "\n".join(L) + "\n"


from zoneinfo import ZoneInfo  # noqa: E402
ZONE = ZoneInfo("America/Los_Angeles")

if __name__ == "__main__":
    main()
