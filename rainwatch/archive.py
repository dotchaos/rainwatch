"""Forecast/observation archive and source scoring.

data/forecasts/YYYY-MM.jsonl  one snapshot per clock hour: every source's hourly values for the next 12 h
data/obs.json                 merged hourly gauge totals {station: {hour_iso: inches}}
data/state.json               alert bookkeeping
data/alerts/YYYY-MM.jsonl     every triggered alert and its outcome: delivered, disabled or failed (from Dec 30 2026)
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from . import CALC_VERSION
from .model import UTC, Series

LEADS = [(0, 1, "0–1 h"), (1, 3, "1–3 h"), (3, 6, "3–6 h"), (6, 12, "6–12 h")]
KEEP_DAYS = 3650     # gauge history is small; keep it for storm-by-storm scoring
LONG_H = 72          # combined product + ensemble are saved this far ahead (other sources 12 h)


# What the archived hourly figures mean (calc 0.29). Older records have no "defs".
DEFS = {
    "rainwatch.p": "share of runs at or above the heavy rate this hour; model hours: over their native interval's average rate",
    "rainwatch.pa": "share of runs at or above the measurable rate this hour; model hours: over their native interval's average rate",
    "ens.p/pa": "share of pooled members at or above the level in Open-Meteo's hourly values (3- and 6-hour amounts spread evenly)",
    "intervals.pMeasurable": "share of members with measurable rain at some time in the interval (occurrence; interval only)",
}


class Archive:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        (self.root / "forecasts").mkdir(parents=True, exist_ok=True)

    # ---------- generic json ----------
    def _read(self, name, default):
        p = self.root / name
        try:
            return json.loads(p.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            return default

    def _write(self, name, obj):
        (self.root / name).write_text(json.dumps(obj, indent=1, sort_keys=True))

    def state(self) -> dict:
        return self._read("state.json", {})

    def save_state(self, st: dict):
        self._write("state.json", st)

    def record_alerts(self, events: list[dict], now: datetime) -> None:
        """Append this run's triggered alerts, each with its outcome (alerts.send)."""
        if events:
            (self.root / "alerts").mkdir(exist_ok=True)
            with open(self.root / "alerts" / f"{now.astimezone(UTC):%Y-%m}.jsonl", "a") as f:
                f.write("".join(json.dumps(e) + "\n" for e in events))

    # ---------- forecasts ----------
    def snapshot(self, now: datetime, series: list[Series], report: dict, heavy: float, anyt: float,
                 force: bool = False, prov: dict | None = None) -> bool:
        """Store at most one snapshot per clock hour (the first run in it)."""
        hour_key = now.astimezone(UTC).strftime("%Y-%m-%dT%H")
        st = self.state()
        if st.get("last_snapshot") == hour_key and not force:
            return False
        horizon = now + timedelta(hours=12)
        long_horizon = now + timedelta(hours=LONG_H)
        hrs: dict[str, dict] = {}
        for s in series:
            for t, v in s.values.items():
                h_end = long_horizon if s.key == "ens" else horizon
                if now - timedelta(hours=1) <= t < h_end:
                    e = {"v": round(v, 3)}
                    ph, pa = s.p_exceed(t, heavy), s.p_exceed(t, anyt)
                    if ph is not None:
                        e["p"], e["pa"] = round(ph, 3), round(pa, 3)
                    hrs.setdefault(t.isoformat(), {})[s.key] = e
        for r in report["rows"]:            # the combined product the page shows, full window
            if r.get("missing") or datetime.fromisoformat(r["t"]) >= long_horizon:
                continue
            hrs.setdefault(r["t"], {})
            e = {"v": r["mid"]}
            if r["p_heavy"] is not None:
                e["p"] = round(r["p_heavy"], 3)
            if r["p_any"] is not None:
                e["pa"] = round(r["p_any"], 3)
            lv = r.get("levels")
            if lv:      # drainage levels as published (after the radar safeguard), and what radar alone said
                e["lv"] = {"b": lv["behind"], "d": lv["driveway"]}
                if lv.get("gated"):
                    e["lv"]["radar_raw"] = {"b": lv["radar_raw"]["behind"], "d": lv["radar_raw"]["driveway"]}
            if r.get("primary") == "radar":     # which sources backed up the radar (0–1 h scoring, review)
                e["src"] = "radar"
                e["rc"] = {"heavy": (r.get("radar_heavy") or {}).get("corroborated", []),
                           **((lv or {}).get("corroborated") or {})}
            hrs[r["t"]]["rainwatch"] = e
        ol = report.get("outlook") or {}
        keep = {k: ol[k] for k in ("p_rain", "n_rain", "runs", "onset", "peak", "peak_rate", "event_total", "threshold")
                if k in ol}
        rec = {"issued": now.astimezone(UTC).isoformat(), "hours": hrs, "outlook": keep}
        # calc 0.29 (native-resolution correction): what each hourly figure means, and the ensemble's own intervals with
        # their occurrence probability (never stored per hour). Records before 0.29 have hourly spread-value shares in
        # rainwatch p/pa; scoring must not mix the two definitions (rainwatch.CALC_VERSION).
        rec["calc"] = CALC_VERSION
        rec["defs"] = DEFS
        ivs = [{k: v[k] for k in ("start", "end", "hours", "members", "configuredMembers", "models", "reducedCoverage",
                                  "pMeasurable", "pRate", "medianIn", "p10In", "p90In") if k in v}
               for v in report.get("intervals") or []
               if now - timedelta(hours=6) <= datetime.fromisoformat(v["end"]) and datetime.fromisoformat(v["start"]) < long_horizon]
        if ivs:
            rec["intervals"] = ivs
        if prov:        # v0.28: what this forecast was computed from (rainwatch/provenance.py)
            rec["prov"] = prov
        line = json.dumps(rec)
        with open(self.root / "forecasts" / f"{now.astimezone(UTC):%Y-%m}.jsonl", "a") as f:
            f.write(line + "\n")
        st["last_snapshot"] = hour_key
        self.save_state(st)
        return True

    def shading(self, now: datetime, stretches: list[dict], force: bool = False) -> bool:
        """data/shading/YYYY-MM.jsonl: once per clock hour, how the strip would shade each wet stretch ahead
        (A hourly median, B probability-matched; rainwatch/shading.py), to score against the gauge."""
        hour_key = now.astimezone(UTC).strftime("%Y-%m-%dT%H")
        st = self.state()
        if st.get("last_shading") == hour_key and not force:
            return False
        (self.root / "shading").mkdir(exist_ok=True)
        with open(self.root / "shading" / f"{now.astimezone(UTC):%Y-%m}.jsonl", "a") as f:
            f.write(json.dumps({"issued": now.astimezone(UTC).isoformat(), "stretches": stretches}) + "\n")
        st["last_shading"] = hour_key
        self.save_state(st)
        return True

    def runs(self, recs: list[dict]) -> int:
        """data/runs/YYYY-MM.jsonl (v0.28): each distinct model run once, keyed by sha256 (rainwatch/provenance.py).
        Returns how many records were new."""
        if not recs:
            return 0
        st = self.state()
        seen = st.get("runs_seen", [])
        new = [r for r in recs if r["sha"] not in seen]
        if new:
            (self.root / "runs").mkdir(exist_ok=True)
            month = datetime.fromisoformat(new[0]["t0"]).astimezone(UTC).strftime("%Y-%m")
            with open(self.root / "runs" / f"{month}.jsonl", "a") as f:
                for r in new:
                    f.write(json.dumps(r, separators=(",", ":")) + "\n")
            st["runs_seen"] = (seen + [r["sha"] for r in new])[-400:]
            self.save_state(st)
        return len(new)

    def run_records(self) -> dict[str, dict]:
        out = {}
        for p in sorted((self.root / "runs").glob("*.jsonl")) if (self.root / "runs").exists() else []:
            for line in p.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    out[r["sha"]] = r
        return out

    def hrrr(self, now: datetime, series: list[Series]) -> bool:
        """data/hrrr/YYYY-MM.jsonl (v0.23): every HRRR run once, as Open-Meteo served it for this point: the run's own
        initialisation time, when it was fetched, and its hourly precipitation (inches, hour-start keys) for every hour
        it covers, past the forecast's 12-hour snapshot window. Lets HRRR be scored by lead time against the gauge.
        Saved again only when the served content changes (v0.28.1); without a run label, marked run=None."""
        h = next((x for x in series if x.key == "hrrr" and x.values), None)
        if h is None:
            return False
        from .provenance import content_sha
        csha = content_sha(h.key, h.values)
        # v0.28.1: a new record when the served run's content changes (model + whole series), not when the window moves
        key = (h.issued.isoformat() if h.issued else "unlabelled") + ":" + csha[:16]
        st = self.state()
        if st.get("last_hrrr") == key:
            return False
        rec = {"run": h.issued.isoformat() if h.issued else None, "fetched": now.astimezone(UTC).isoformat(),
               "values": {t.isoformat(): round(v, 3) for t, v in sorted(h.values.items()) if t >= now - timedelta(hours=1)}}
        if h.issued:    # v0.28: "run" is Open-Meteo's metadata label, read in a separate call; it repeats across runs
            rec["run_source"] = "metadata label (last_run_initialisation_time), not verified against the values"
        rec["run_verified"] = False
        rec["content_sha"] = csha
        (self.root / "hrrr").mkdir(exist_ok=True)
        with open(self.root / "hrrr" / f"{now.astimezone(UTC):%Y-%m}.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        st["last_hrrr"] = key
        self.save_state(st)
        return True

    def flood(self, now: datetime, card: dict | None, force: bool = False) -> bool:
        """data/flood/YYYY-MM.jsonl (v0.19 exploration): once per clock hour, the raw flood evidence on the card
        (per-hour shares of runs at the flood and drains-falling-behind levels, model systems agreeing, and each
        Sandbags peak window counted per run), with real times, so the flood-potential thresholds can be scored
        later against the gauge (hits, false alarms, misses) and re-run with other cutoffs. Nothing when no hour
        reaches a level."""
        ev = (card or {}).get("evidence") or {}
        if "pFlood" not in ev or not card.get("provenance", {}).get("generated"):
            return False
        hour_key = now.astimezone(UTC).strftime("%Y-%m-%dT%H")
        st = self.state()
        if st.get("last_flood") == hour_key and not force:
            return False
        t0 = datetime.fromisoformat(card["provenance"]["generated"]).astimezone(UTC).replace(minute=0, second=0, microsecond=0)
        at = lambda h: (t0 + timedelta(hours=h)).isoformat()   # noqa: E731
        hours = {at(i): {"pFlood": f, "pBehind": (ev.get("pBehind") or [None] * 72)[i],
                         "systems": (ev.get("floodSystems") or [None] * 72)[i], "pHeavy": ev["pHeavy"][i]}
                 for i, f in enumerate(ev["pFlood"]) if (f or 0) > 0 or ((ev.get("pBehind") or [0] * 72)[i] or 0) > 0}
        rec = {"issued": now.astimezone(UTC).isoformat(), "systems": ev.get("systems"), "hours": hours,
               "windows": [{**w, "start": at(w["startHour"]), "end": at(w["endHour"])} for w in ev.get("potential", [])],
               "official": ev.get("official", []), "validated": ev.get("floodValidated", False)}
        (self.root / "flood").mkdir(exist_ok=True)
        with open(self.root / "flood" / f"{now.astimezone(UTC):%Y-%m}.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        st["last_flood"] = hour_key
        self.save_state(st)
        return True

    def forecasts(self, since: datetime) -> list[dict]:
        out = []
        for p in sorted((self.root / "forecasts").glob("*.jsonl")):
            for line in p.read_text().splitlines():
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if datetime.fromisoformat(d["issued"]) >= since:
                    out.append(d)
        return out

    # ---------- observations ----------
    def merge_obs(self, gauges, now: datetime) -> dict:
        obs = self._read("obs.json", {})
        cutoff = (now - timedelta(days=KEEP_DAYS)).isoformat()
        for g in gauges:
            d = obs.setdefault(g.station, {})
            for t, v in g.hourly.items():
                if t + timedelta(hours=1) <= now:     # only completed hours
                    d[t.isoformat()] = round(v, 3)
            obs[g.station] = {k: v for k, v in d.items() if k >= cutoff}
        self._write("obs.json", obs)
        return obs


    # ---------- raw gauge readings (verification, v0.24) ----------
    def merge_raw(self, gauges, now: datetime) -> dict:
        """data/obs_raw.json: every gauge reading exactly as the source sent it ({station: {code, kind, readings}}),
        so verification hours can be rebuilt from first principles. The forecast never reads it."""
        raw = self._read("obs_raw.json", {})
        for g in gauges:
            if not getattr(g, "raw", None):
                continue
            st = raw.setdefault(g.station, {"code": g.raw["code"], "kind": g.raw["kind"], "readings": {}})
            st["code"], st["kind"] = g.raw["code"], g.raw["kind"]
            st["readings"].update(g.raw["readings"])
            st["readings"] = dict(sorted(st["readings"].items()))
        self._write("obs_raw.json", raw)
        return raw

    def backfill_raw(self, station: str, fetch, since: datetime, now: datetime) -> bool:
        """Once: the station's raw readings back to `since` (the oldest saved forecast), from the source's own archive,
        so past scorecards can be recomputed on the corrected hours. `fetch(station, since, until)` -> raw dict."""
        st = self.state()
        if st.get(f"raw_backfill_{station}"):
            return False
        r = fetch(station, since, now)
        if not r:
            return False
        raw = self._read("obs_raw.json", {})
        cur = raw.setdefault(station, {"code": r["code"], "kind": r["kind"], "readings": {}})
        cur["readings"] = dict(sorted({**r["readings"], **cur["readings"]}.items()))
        self._write("obs_raw.json", raw)
        st[f"raw_backfill_{station}"] = now.astimezone(UTC).isoformat()
        self.save_state(st)
        return True

    # ---------- other forecast signals (v0.24) ----------
    def signals(self, now: datetime, nws_b, cond, horizon_h: int = 48) -> bool:
        """data/signals/YYYY-MM.jsonl, once per clock hour: the NWS hourly chance of precipitation and the sky model's
        hourly weather code and icon, which the forecast does not use as rain. Each source keeps its identity, its
        issue time (NWS updateTime; the sky model's blend has none, recorded as null) and whether it was missing."""
        hour_key = now.astimezone(UTC).strftime("%Y-%m-%dT%H")
        st = self.state()
        if st.get("last_signals") == hour_key:
            return False
        lo, hi = now - timedelta(hours=1), now + timedelta(hours=horizon_h)
        keep = lambda t: lo <= t < hi   # noqa: E731
        q = getattr(nws_b, "qpf", None) if nws_b else None
        nws_rec = ({"source": f"NWS gridpoint {getattr(nws_b, 'office', '')}", "issued": q.issued.isoformat() if q.issued else None,
                    "missing": not q.prob, "pop": {t.isoformat(): round(p, 2) for t, p in sorted(q.prob.items()) if keep(t)}}
                   if q is not None else {"source": "NWS gridpoint", "issued": None, "missing": True, "pop": {}})
        from .sources.conditions import describe
        sky_h = {}
        for t, c in sorted((cond.hourly or {}).items()) if cond else []:
            if keep(t) and c and c.get("code") is not None:
                icon, words = describe(c["code"], c.get("day", True))
                sky_h[t.isoformat()] = {"code": c["code"], "icon": icon, "words": words}
        sky_rec = {"source": "Open-Meteo best_match (sky model)", "issued": None, "missing": not sky_h,
                   **({"error": cond.error} if cond and cond.error else {}), "hours": sky_h}
        (self.root / "signals").mkdir(exist_ok=True)
        with open(self.root / "signals" / f"{now.astimezone(UTC):%Y-%m}.jsonl", "a") as f:
            f.write(json.dumps({"fetched": now.astimezone(UTC).isoformat(), "nws": nws_rec, "sky": sky_rec}) + "\n")
        st["last_signals"] = hour_key
        self.save_state(st)
        return True


def verification_truth(raw: dict, order: list[str]) -> tuple[dict[str, float], dict[str, dict]]:
    """One verification value per hour from raw readings (rainwatch/verify.py): the first station in `order` with it."""
    from . import verify
    out: dict[str, float] = {}
    meta: dict[str, dict] = {}
    for stn in reversed(order):
        t, m = verify.hourly(raw.get(stn))
        out.update(t)
        meta.update({k: {**v, "station": stn} for k, v in m.items()})
    return out, meta


def truth(obs: dict, order: list[str]) -> dict[str, float]:
    """One observed value per hour: first station in `order` that reported it."""
    out: dict[str, float] = {}
    for st in reversed(order):
        out.update(obs.get(st, {}))
    return out


def score(fcs: list[dict], observed: dict[str, float], heavy: float, anyt: float) -> dict:
    """Per source and lead bucket: Brier (heavy, any), MAE, bias, and mean P on observed heavy hours.
    Deterministic sources are scored as 0/1 probabilities."""
    best: dict[tuple, dict] = {}   # (source, bucket, hour) -> latest entry in that bucket
    for fc in fcs:
        issued = datetime.fromisoformat(fc["issued"])
        for t_iso, srcs in fc["hours"].items():
            if t_iso not in observed:
                continue
            lead = (datetime.fromisoformat(t_iso) - issued).total_seconds() / 3600
            for lo, hi, name in LEADS:
                if lo <= lead < hi or (lo == 0 and -1 < lead < 0):
                    for src, e in srcs.items():
                        k = (src, name, t_iso)
                        if k not in best or best[k]["issued"] < issued:
                            best[k] = {"issued": issued, **e}
                    break
    acc: dict[tuple, dict] = {}
    for (src, bucket, t_iso), e in best.items():
        o = observed[t_iso]
        ph = e.get("p", 1.0 if e["v"] >= heavy else 0.0)
        pa = e.get("pa", 1.0 if e["v"] >= anyt else 0.0)
        oh, oa = float(o >= heavy), float(o >= anyt)
        a = acc.setdefault((src, bucket), {"n": 0, "bh": 0.0, "ba": 0.0, "ae": 0.0, "bias": 0.0,
                                           "wet": 0, "heavy_n": 0, "heavy_p": 0.0})
        a["n"] += 1
        a["bh"] += (ph - oh) ** 2
        a["ba"] += (pa - oa) ** 2
        a["ae"] += abs(e["v"] - o)
        a["bias"] += e["v"] - o
        a["wet"] += int(oa)
        if oh:
            a["heavy_n"] += 1
            a["heavy_p"] += ph
    out = {}
    for (src, bucket), a in acc.items():
        n = a["n"]
        out.setdefault(src, {})[bucket] = {
            "n": n, "wet_hours": a["wet"], "heavy_hours": a["heavy_n"],
            "brier_heavy": round(a["bh"] / n, 4), "brier_any": round(a["ba"] / n, 4),
            "mae": round(a["ae"] / n, 3), "bias": round(a["bias"] / n, 3),
            "mean_p_on_heavy": round(a["heavy_p"] / a["heavy_n"], 2) if a["heavy_n"] else None,
        }
    return out
