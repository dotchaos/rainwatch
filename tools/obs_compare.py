"""Is it raining here now? Five observation rules compared over November 2026 (read-only). John, Nov 30 2026.

Inputs: archive/obs_compare/raw_p1..6.json from tools/obs_compare_fetch.py (what each source had published at each
evaluation time, no hindsight) and the Mint gauge SFOC1 accumulator (IEM HADS, ~1.5 km from 18th & Shotwell).

Rules (every rule gives Y = rain, N = no rain, M = missing; footprint for all: the engine's 5x5 N0Q box,
+/-0.0125 deg around 37.761, -122.415; MRMS cells whose centres fall in the same box):
  R1 radar      the existing engine rule: newest N0Q frame published by t and <= 20 min old; Y if box max >= 15 dBZ.
                N if the frame is there but the box is below 15 dBZ or empty (the engine itself reports an empty box
                as None, which is a negative reading, not missing data). M if no frame within 20 minutes.
  R2 MRMS       newest readable PrecipRate file published by t with valid time <= 10 min old; Y if box max > 0 mm/h.
                M if no such file or every cell in the box is a no-coverage value.
  R3 radar OR MRMS   Y if either is Y; M if both are M; otherwise N (a single available N decides).
  R4 radar AND MRMS  Y if both are Y; N if either is N; otherwise M.
  R5 MRMS 2-of-3     the newest three PrecipRate files published by t (valid <= 10 min old); Y if at least two are > 0;
                     N otherwise; M if fewer than two are readable. Files are 2 minutes apart and published ~3 minutes
                     after their valid time, so R5 turns on one file (2 min) after R2 would and turns off one file
                     (2 min) after R2 would; a single isolated positive or negative file never changes it.
Truth: SFOC1 accumulator intervals (normally hourly at :43, 0.01" resolution). Not minute-level truth: an interval
  says only that at least 0.01" fell somewhere inside it, or that less than 0.01" did.
  wet = interval >= 0.01" (light 0.01-0.02", heavier >= 0.03"); dry = 0.00" in the interval and both neighbours;
  dry_day = dry, and the whole local day 0.00" with the gauge reporting all day; edge/gap = everything else.
Events: wet intervals less than 3 hours apart. Onset/cessation, verifiable parts only: true onset is before the end
  of the first wet interval, so a rule whose first Y comes later is late by at least that much; true cessation is
  after the start of the last wet interval, so a rule with no Y after that is early by at least that much. Anything
  finer cannot be established from this gauge and is reported as such.
Usage: python tools/obs_compare.py [raw_dir]   (default data/archive/obs_compare). Writes obs_compare.json.
"""
import csv
import os
import io
import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

TZ = ZoneInfo("America/Los_Angeles")
UTC = ZoneInfo("UTC")
RULES = ["R1 radar (existing)", "R2 MRMS", "R3 radar OR MRMS", "R4 radar AND MRMS", "R5 MRMS 2-of-3"]
SHORT = ["R1", "R2", "R3", "R4", "R5"]
RAW = Path(sys.argv[1] if len(sys.argv) > 1 else "data/archive/obs_compare")
P = lambda s: datetime.fromisoformat(s)  # noqa: E731


def load():
    ev, n0q, mrms, lat_r, lat_m = [], {}, {}, [], []
    for k in range(1, 7):
        if not (RAW / f"raw_p{k}.json").exists() and os.environ.get("ALLOW_PARTIAL"):
            continue
        d = json.loads((RAW / f"raw_p{k}.json").read_text())
        ev += d["evals"]
        n0q.update(d["n0q"])
        mrms.update(d["mrms"])
        lat_r += d["n0q_latency_min"]
        lat_m += d["mrms_latency_min"]
    ev.sort(key=lambda r: (r["kind"], r["t"]))
    return ev, n0q, mrms, sorted(lat_r), sorted(lat_m)


def sfoc1(t0, t1):
    r = requests.get("https://mesonet.agron.iastate.edu/cgi-bin/request/hads.py",
                     params={"network": "CA_DCP", "stations": "SFOC1", "what": "txt",
                             "sts": (t0 - timedelta(hours=26)).strftime("%Y-%m-%dT%H:%MZ"),
                             "ets": (t1 + timedelta(hours=3)).strftime("%Y-%m-%dT%H:%MZ")}, timeout=120)
    acc = []
    for x in csv.DictReader(io.StringIO(r.text)):
        for k in [k for k in x if k and k.upper().startswith("PC")]:
            try:
                v = float(x[k])
                if v > -9000:
                    acc.append((datetime.strptime(x["utc_valid"][:16], "%Y-%m-%d %H:%M").replace(tzinfo=UTC), v))
            except (ValueError, TypeError):
                pass
    acc = sorted(set(acc))
    return [(a, b, round(vb - va, 2)) for (a, va), (b, vb) in zip(acc, acc[1:])
            if 0 <= vb - va < 5 and b - a <= timedelta(hours=2)]


def mread(mrms, v):
    m = mrms.get(v)
    if not m or "error" in m or m.get("max") is None:
        return "M", None
    return ("Y" if m["max"] > 0 else "N"), m["max"]


def rules(r, n0q, mrms):
    # R1
    if r["radar"] is None:
        r1, dbz = "M", None
    else:
        f = n0q.get(r["radar"]["v"], {})
        if "error" in f or not f:
            r1, dbz = "M", None
        else:
            dbz = f["max"]
            r1 = "Y" if dbz is not None and dbz >= 15 else "N"
    reads = [(m["v"],) + mread(mrms, m["v"]) for m in r["mrms"]]      # newest first
    ok = [x for x in reads if x[1] != "M"]
    r2, rate = (ok[0][1], ok[0][2]) if ok else ("M", None)
    r3 = "Y" if "Y" in (r1, r2) else ("M" if r1 == r2 == "M" else "N")
    r4 = "Y" if r1 == r2 == "Y" else ("N" if "N" in (r1, r2) else "M")
    r5 = "M" if len(ok) < 2 else ("Y" if sum(x[1] == "Y" for x in ok) >= 2 else "N")
    return [r1, r2, r3, r4, r5], {"dbz": dbz, "rate": rate, "reads": reads}


def pct(k, n):
    return f"{100 * k / n:.1f}% ({k}/{n})" if n else "—"


def main():
    ev, n0q, mrms, lat_r, lat_m = load()
    grid = [r for r in ev if r["kind"] == "grid"]
    replay = [r for r in ev if r["kind"] == "replay"]
    t0, t1 = P(grid[0]["t"]), P(grid[-1]["t"])
    if os.environ.get("SFOC1_JSON"):       # offline re-run from a saved copy (obs_compare.json / obs_backtest.json)
        iv = [(P(a), P(b), v) for a, b, v in json.loads(Path(os.environ["SFOC1_JSON"]).read_text())["sfoc1"]]
    else:
        iv = sfoc1(t0, t1)

    # ---- labels
    def find(t):
        for k, (a, b, v) in enumerate(iv):
            if a < t <= b:
                return k
        return None

    day_ok = {}
    byday = defaultdict(list)
    for a, b, v in iv:
        byday[b.astimezone(TZ).date()].append((a, b, v))
    for d, xs in byday.items():
        cov = sum((b - a).total_seconds() for a, b, _ in xs) / 3600
        day_ok[d] = cov >= 22 and all(v == 0 for _, _, v in xs)

    def label(t):
        k = find(t)
        if k is None:
            return "gap", None
        a, b, v = iv[k]
        if v >= 0.01:
            return ("light" if v <= 0.02 else "heavier"), k
        pv = iv[k - 1] if k > 0 and iv[k - 1][1] == a else None
        nv = iv[k + 1] if k + 1 < len(iv) and iv[k + 1][0] == b else None
        if v == 0 and pv and nv and pv[2] == 0 and nv[2] == 0:
            return ("dry_day" if day_ok.get(t.astimezone(TZ).date()) else "dry"), k
        return "edge", k

    rows = []
    for r in grid:
        t = P(r["t"])
        out, info = rules(r, n0q, mrms)
        lab, k = label(t)
        rows.append({"t": t, "lab": lab, "k": k, "out": out, **info})
    reprow = []
    for r in replay:
        out, info = rules(r, n0q, mrms)
        reprow.append({"t": P(r["t"]), "out": out, "radar_v": r["radar"]["v"] if r["radar"] else None,
                       "mrms_v": r["mrms"][0]["v"] if r["mrms"] else None, **info})

    L = []
    w = L.append
    w("# Is it raining here now? Five observation rules, November 2026 (read-only)\n")
    w(f"Evaluation times: {len(grid)} (every 10 minutes, {t0.astimezone(TZ):%b %-d %-I:%M %p} – "
      f"{t1.astimezone(TZ):%b %-d %-I:%M %p} PST), the same timestamps and footprint for every rule; each rule sees only "
      "files already published at that time (publish time = archive Last-Modified). Truth: Mint gauge SFOC1 "
      f"accumulator, {len(iv)} intervals.\n")
    w("Rules: R1 existing radar rule (N0Q 5x5 box max >= 15 dBZ, frame <= 20 min old); R2 MRMS PrecipRate > 0 in the "
      "same box (newest readable file <= 10 min old); R3 R1 OR R2; R4 R1 AND R2; R5 MRMS 2-of-3 (at least two of the "
      "newest three 2-minute files > 0). Full definitions in tools/obs_compare.py.\n")
    labs = defaultdict(int)
    for x in rows:
        labs[x["lab"]] += 1
    w("Gauge labels (evaluation times): " + ", ".join(f"{k} {v}" for k, v in sorted(labs.items())) + "\n")

    # ---- sources
    q = lambda a, p: a[int(p * (len(a) - 1))] if a else float("nan")  # noqa: E731
    nb = [v["bytes"] for v in n0q.values() if "bytes" in v]
    mb = [v["bytes"] for v in mrms.values() if "bytes" in v]
    w("## Sources and latency\n")
    w("| Source | Cadence | Published vs its own timestamp (min): median / p90 / max | File size (MB, median) | Files per check |")
    w("|---|---|---|---|---|")
    w(f"| N0Q mosaic (IEM) | 5 min | {q(lat_r, .5):.1f} / {q(lat_r, .9):.1f} / {q(lat_r, 1):.1f} | "
      f"{statistics.median(nb) / 1e6:.1f} | 1 (already fetched by the engine for the nowcast) |")
    w(f"| MRMS PrecipRate (NOAA AWS) | 2 min | {q(lat_m, .5):.1f} / {q(lat_m, .9):.1f} / {q(lat_m, 1):.1f} | "
      f"{statistics.median(mb) / 1e6:.1f} | 1 (R2, R3, R4) or 3 (R5) |")
    ages = defaultdict(list)
    for r in grid:
        t = P(r["t"])
        if r["radar"]:
            ages["N0Q"].append((t - P(r["radar"]["v"])).total_seconds() / 60)
        if r["mrms"]:
            ages["MRMS"].append((t - P(r["mrms"][0]["v"])).total_seconds() / 60)
    w("\nN0Q files appear about 1.3 minutes *before* their nominal time (IEM stamps the composite with the upcoming "
      "5-minute mark), so their timestamp does not give the age of the radar scans inside them.\n")
    w("| At evaluation time | Age of newest available file (min): median / p90 | Evaluations with nothing fresh |")
    w("|---|---|---|")
    for s_ in ("N0Q", "MRMS"):
        a = sorted(ages[s_])
        miss = sum(1 for r in grid if (not r["radar"] if s_ == "N0Q" else not r["mrms"]))
        w(f"| {s_} | {q(a, .5):.1f} / {q(a, .9):.1f} | {miss} |")

    # ---- pooled table
    def counts(sel, i):
        y = sum(1 for x in sel if x["out"][i] == "Y")
        n = sum(1 for x in sel if x["out"][i] == "N")
        m = sum(1 for x in sel if x["out"][i] == "M")
        return y, n, m

    def flips(seq):
        f, last = 0, None
        for o in seq:
            if o == "M":
                last = None
                continue
            if last is not None and o != last:
                f += 1
            last = o
        return f

    def blips(seq, a, b):  # single-evaluation a between two b's
        return sum(1 for x, y, z in zip(seq, seq[1:], seq[2:]) if x == b and y == a and z == b)

    w("\n## Pooled results\n")
    w("| Rule | Detection, all gauge-wet | Light (0.01–0.02\") | Heavier (>= 0.03\") | Wet intervals with any Y "
      "| False positive, dry | False positive, dry days | Missing (all evaluations) |")
    w("|---|---|---|---|---|---|---|---|")
    wet_k = sorted({x["k"] for x in rows if x["lab"] in ("light", "heavier")})
    pooled = {}
    for i, name in enumerate(RULES):
        res = {}
        for key, sel in (("wet", [x for x in rows if x["lab"] in ("light", "heavier")]),
                         ("light", [x for x in rows if x["lab"] == "light"]),
                         ("heavier", [x for x in rows if x["lab"] == "heavier"]),
                         ("dry", [x for x in rows if x["lab"] == "dry"]),
                         ("dry_day", [x for x in rows if x["lab"] == "dry_day"])):
            y, n, m = counts(sel, i)
            res[key] = (y, n, m)
        det_iv = [k for k in wet_k if any(x["out"][i] == "Y" for x in rows if x["k"] == k)]
        light_iv = [k for k in wet_k if iv[k][2] <= 0.02]
        allm = counts(rows, i)[2]
        pooled[SHORT[i]] = {**{k: list(v) for k, v in res.items()}, "intervals": [len(det_iv), len(wet_k)],
                            "light_intervals": [len([k for k in det_iv if k in light_iv]), len(light_iv)],
                            "missing": [allm, len(rows)]}
        w(f"| {name} | {pct(res['wet'][0], res['wet'][0] + res['wet'][1])} | "
          f"{pct(res['light'][0], res['light'][0] + res['light'][1])} | "
          f"{pct(res['heavier'][0], res['heavier'][0] + res['heavier'][1])} | "
          f"{len(det_iv)}/{len(wet_k)} (light {len([k for k in det_iv if k in light_iv])}/{len(light_iv)}) | "
          f"{pct(res['dry'][0], res['dry'][0] + res['dry'][1])} | "
          f"{pct(res['dry_day'][0], res['dry_day'][0] + res['dry_day'][1])} | {pct(allm, len(rows))} |")
    w("\nRates exclude missing evaluations from the denominator. A wet interval only says >= 0.01\" fell somewhere in "
      "about an hour; showers are intermittent inside it, so no rule should reach 100% per evaluation.\n")

    # ---- oscillation
    even = [x for x in rows if x["t"].minute % 10 != 1]   # drop the evaluation 2 min after its predecessor
    w("## Oscillation\n")
    w("Computed on the evenly spaced evaluations only (every 12–14 minutes; one in five grid times sits 2 minutes "
      "after the previous one and is left out here), close to the card's 15-minute update cycle.\n")
    w("| Rule | Rain/no-rain changes per day, whole month | During gauge events, per event-hour | "
      "Single-evaluation 'rain' blips | Single-evaluation 'no rain' dropouts inside rain |")
    w("|---|---|---|---|---|")
    days = (t1 - t0).total_seconds() / 86400
    events = []
    wk = [k for k in range(len(iv)) if iv[k][2] >= 0.01]
    for k in wk:
        if events and iv[k][0] - iv[events[-1][-1]][1] <= timedelta(hours=3):
            events[-1].append(k)
        else:
            events.append([k])
    events = [e for e in events if any(iv[e[0]][0] < x["t"] <= iv[e[-1]][1] for x in rows)]
    ev_hours = sum((iv[e[-1]][1] - iv[e[0]][0]).total_seconds() / 3600 for e in events)
    osc = {}
    for i, name in enumerate(RULES):
        seq = [x["out"][i] for x in even]
        f_all = flips(seq)
        f_ev = 0
        for e in events:
            f_ev += flips([x["out"][i] for x in even if iv[e[0]][0] < x["t"] <= iv[e[-1]][1]])
        b1, b2 = blips(seq, "Y", "N"), blips(seq, "N", "Y")
        osc[SHORT[i]] = {"flips_per_day": f_all / days, "flips_per_event_hour": f_ev / ev_hours if ev_hours else None,
                         "rain_blips": b1, "dropouts": b2}
        w(f"| {name} | {f_all / days:.2f} | {f_ev / ev_hours:.2f} | {b1} | {b2} |")

    # ---- events
    w("\n## By rain event (gauge-defined)\n")
    w("Onset: first Y from 1 hour before the first wet interval. 'Late >=' is the verifiable minimum delay (first Y "
      "after the first wet interval ended). Cessation: last Y up to 1 hour after the last wet interval. 'Early >=' "
      "is the verifiable minimum (no Y after the last wet interval began). '–' = nothing verifiable either way; "
      "finer timing cannot be established from an hourly gauge.\n")
    evout = []
    events = [e for e in events if any(iv[e[0]][0] < x["t"] <= iv[e[-1]][1] for x in rows)]
    for n_, e in enumerate(events, 1):
        a0, b0 = iv[e[0]][0], iv[e[0]][1]
        aL, bL = iv[e[-1]][0], iv[e[-1]][1]
        tot = round(sum(iv[k][2] for k in range(e[0], e[-1] + 1) if iv[k][2] > 0), 2)
        peak = max(iv[k][2] for k in e)
        nl = sum(1 for k in e if iv[k][2] <= 0.02)
        w(f"### Event {n_}: {a0.astimezone(TZ):%a %b %-d %-I:%M %p} – {bL.astimezone(TZ):%a %-I:%M %p} PST · "
          f"{tot}\" · {len(e)} wet intervals ({nl} light) · peak {peak}\"/interval\n")
        w("| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | "
          "Last Y (PST) | Early >= | Changes | Missing |")
        w("|---|---|---|---|---|---|---|---|---|---|---|")
        er = {"start": a0.isoformat(), "end": bL.isoformat(), "total": tot, "wet_intervals": len(e), "light": nl,
              "peak": peak, "rules": {}}
        for i, name in enumerate(RULES):
            inside = [x for x in rows if a0 < x["t"] <= bL]
            wet = [x for x in inside if x["lab"] in ("light", "heavier")]
            lt = [x for x in inside if x["lab"] == "light"]
            hv = [x for x in inside if x["lab"] == "heavier"]
            y, n, m = counts(wet, i)
            yl, nl_, _ = counts(lt, i)
            yh, nh, _ = counts(hv, i)
            ivy = sum(1 for k in e if any(x["out"][i] == "Y" for x in rows if x["k"] == k))
            ys = [x["t"] for x in rows if x["out"][i] == "Y" and a0 - timedelta(hours=1) <= x["t"] <= bL]
            ye = [x["t"] for x in rows if x["out"][i] == "Y" and a0 < x["t"] <= bL + timedelta(hours=1)]
            fy = min(ys) if ys else None
            ly = max(ye) if ye else None
            late = (fy - b0) if fy and fy > b0 else (None if fy else "never")
            early = (aL - ly) if ly and ly < aL else (None if ly else "never")
            fmt = lambda d: "never Y" if d == "never" else ("–" if d is None else f"{d.total_seconds() / 60:.0f} min")  # noqa: E731
            ch = flips([x["out"][i] for x in inside if x["t"].minute % 10 != 1])
            mm = sum(1 for x in inside if x["out"][i] == "M")
            w(f"| {SHORT[i]} | {pct(y, y + n)} | {pct(yl, yl + nl_)} | {pct(yh, yh + nh)} | {ivy}/{len(e)} | "
              f"{fy.astimezone(TZ):%-I:%M %p} | {fmt(late)} | " if fy else
              f"| {SHORT[i]} | {pct(y, y + n)} | {pct(yl, yl + nl_)} | {pct(yh, yh + nh)} | {ivy}/{len(e)} | — | {fmt(late)} | ")
            L[-1] += (f"{ly.astimezone(TZ):%-I:%M %p} | {fmt(early)} | {ch} | {mm} |" if ly else f"— | {fmt(early)} | {ch} | {mm} |")
            er["rules"][SHORT[i]] = {"det": [y, n, m], "light": [yl, nl_], "heavier": [yh, nh], "intervals": ivy,
                                     "first_y": fy.isoformat() if fy else None, "last_y": ly.isoformat() if ly else None,
                                     "late_min": None if late in (None, "never") else late.total_seconds() / 60,
                                     "early_min": None if early in (None, "never") else early.total_seconds() / 60,
                                     "changes": ch, "missing": mm}
        evout.append(er)
        w("")

    # ---- dry false positives, listed
    w("## Dry-period 'rain' indications, listed\n")
    w("| PST | Label | R1 | R2 | R3 | R4 | R5 | N0Q box max dBZ | MRMS box max mm/h |")
    w("|---|---|---|---|---|---|---|---|---|")
    for x in rows:
        if x["lab"] in ("dry", "dry_day") and "Y" in x["out"]:
            w(f"| {x['t'].astimezone(TZ):%a %b %-d %-I:%M %p} | {x['lab']} | " + " | ".join(x["out"]) +
              f" | {x['dbz'] if x['dbz'] is not None else '—'} | {x['rate'] if x['rate'] is not None else '—'} |")

    # ---- replay
    w("\n## Replay: Mon Nov 30, 6:31–9:29 AM PST, every 2 minutes\n")
    w("Independent check: rain observed in person at 18th & Shotwell about 7:53–7:57 AM (start and end not "
      "observed). Gauge: SFOC1 rose 0.01\" between 6:43 and 7:43 AM.\n")
    w("| PST | N0Q frame (nominal) | box max dBZ | Newest MRMS (valid) | box mm/h, newest 3 | R1 | R2 | R3 | R4 | R5 |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for x in reprow:
        rv = P(x["radar_v"]).astimezone(TZ).strftime("%-I:%M") if x["radar_v"] else "none fresh"
        mv = P(x["mrms_v"]).astimezone(TZ).strftime("%-I:%M") if x["mrms_v"] else "none"
        rr = ", ".join("—" if v is None else f"{v:g}" for _, _, v in x["reads"])
        mark = " ◀ observed rain" if "07:53" <= x["t"].astimezone(TZ).strftime("%H:%M") <= "07:57" else ""
        w(f"| {x['t'].astimezone(TZ):%-I:%M}{mark} | {rv} | {x['dbz'] if x['dbz'] is not None else '—'} | {mv} | {rr} | "
          + " | ".join(x["out"]) + " |")
    obs = [x for x in reprow if "07:53" <= x["t"].astimezone(TZ).strftime("%H:%M") <= "07:57"]
    w("\nDuring the observed rain (7:53, 7:55, 7:57): " +
      "; ".join(f"{s} {''.join(x['out'][i] for x in obs)}" for i, s in enumerate(SHORT)) + "\n")
    for i, s in enumerate(SHORT):
        seq = [x["out"][i] for x in reprow]
        w(f"- {s}: {flips(seq)} changes over the 3-hour replay; Y from " +
          ", ".join(f"{a}–{b}" for a, b in runs(reprow, i)) if "Y" in seq else f"- {s}: never Y")

    print("\n".join(L))
    Path("obs_compare.json").write_text(json.dumps({
        "pooled": pooled, "oscillation": osc, "events": evout,
        "latency_min": {"n0q": [q(lat_r, .5), q(lat_r, .9)], "mrms": [q(lat_m, .5), q(lat_m, .9)]},
        "evaluations": [{"t": x["t"].isoformat(), "label": x["lab"], "rules": "".join(x["out"]), "dbz": x["dbz"],
                         "mrms_mm_h": x["rate"]} for x in rows],
        "replay": [{"t": x["t"].isoformat(), "rules": "".join(x["out"]), "dbz": x["dbz"],
                    "mrms_newest3": [v for _, _, v in x["reads"]]} for x in reprow],
        "sfoc1": [(a.isoformat(), b.isoformat(), v) for a, b, v in iv]}, default=str))


def runs(rr, i):
    out, start, prev = [], None, None
    for x in rr:
        lt = x["t"].astimezone(TZ).strftime("%-I:%M")
        if x["out"][i] == "Y":
            start = start or lt
            prev = lt
        elif start:
            out.append((start, prev))
            start = None
    if start:
        out.append((start, prev))
    return out


if __name__ == "__main__":
    main()
