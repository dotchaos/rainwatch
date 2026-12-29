"""Run one update: fetch -> nowcast -> combine -> archive/score -> page -> alerts.

    python -m rainwatch [--out site] [--data data] [--no-alerts]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from . import alerts, archive, forecast, nowcast, provenance, render, shading, storms, shadow
from . import now as now_mod
from . import observed as observed_mod
from .config import Config
from .model import UTC
from .net import session
from .sources import openmeteo
from .sources import gauges, nws, openmeteo, radar


def afd_excerpt(text: str) -> str:
    secs = nws.afd_sections(text)
    keep = [k for k in secs if any(w in k for w in ("KEY MESSAGES", "SYNOPSIS", "SHORT TERM", "DISCUSSION"))][:3]
    return "\n\n".join(f".{k}...\n{secs[k]}" for k in keep)[:2500]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rainwatch")
    ap.add_argument("--out", default="site")
    ap.add_argument("--data", default="data")
    ap.add_argument("--config", default=None)
    ap.add_argument("--no-alerts", action="store_true")
    ap.add_argument("--frames", default=None, help="radar frame cache shared with the fast cycle")
    ap.add_argument("--now-log", default=None, help="fast-cycle records to archive in this run's data commit")
    a = ap.parse_args(argv)

    cfg = Config.load(a.config)
    now = datetime.now(UTC)
    s = session(cfg.contact)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    # --- Local extras for this site: radar nowcast and gauges (general forecasts run without them)
    ex = forecast.Extras()
    fstats: dict = {}
    cache = Path(a.frames) if a.frames else None
    frames, errs = radar.fetch_frames(s, cfg.lat, cfg.lon, cfg.radar_box_deg, now, cfg.radar_frames, cfg.radar_span_min,
                                      cache=cache, stats=fstats)
    if cache:
        radar.prune_cache(cache, now, cfg.radar_span_min + 15)
    # observed conditions now (five-minute cycle): written by every run, fast or full; observation only
    now_mod.write(now_mod.now_record(frames, cfg, now, fstats), out, Path(a.now_log) if a.now_log else None)
    if errs and not frames:
        ex.errors += [f"radar {x}" for x in errs[:3]]
    steering = None
    try:
        steering = openmeteo.fetch_steering(s, cfg.lat, cfg.lon, now)
    except Exception as e:
        ex.errors.append(f"700 hPa wind: {e}")
    nc = ex.nowcast = nowcast.run(frames, cfg.lat, cfg.lon, cfg.nowcast_max_h, steering)
    if cache:   # the fast cycle reuses this 700 hPa wind for its shadow nowcast (it makes no model requests)
        shadow.write_steering(cache.parent / "steering.json", steering, now)
    overlay = None
    if frames:
        sw, ne = nowcast.overlay_png(frames[-1], str(out / "radar.png"))
        overlay = {"img": "radar.png", "v": frames[-1].time.strftime("%H%M"), "bounds": [sw, ne],
                   "lat": cfg.lat, "lon": cfg.lon, "upstream": nowcast.upstream_points(nc, frames[-1], cfg.lat, cfg.lon)}
        ex.sources.append({"name": "NEXRAD mosaic (IEM N0Q, includes KMUX)",
                           "url": "https://mesonet.agron.iastate.edu/docs/nexrad_mosaic/",
                           "detail": f"{len(frames)} frames", "time": frames[-1].time.isoformat()})
    gs = []
    if cfg.site:
        gs = [gauges.fetch_hads(s, cfg.site.hads_station, now), gauges.fetch_asos(s, cfg.site.nws_station, now)]
    ex.gauges = gs
    for g in gs:
        ex.sources.append({"name": g.label, "url": g.url, "detail": g.error or "hourly totals",
                           "time": g.last_obs.isoformat() if g.last_obs else None})

    # --- The forecast itself: the same function any location uses
    fc = forecast.forecast_at(s, cfg, now, ex)
    report, nb, ens, det, errors, meta_sources = fc.report, fc.nws, fc.ensemble, fc.deterministic, fc.errors, fc.sources
    if fc.card is not None:
        live_card = fc.card
        # observed rain at the gauge (card architecture, Dec 28): rain so far today and recent wet days, from the
        # archived hourly totals plus this run's completed hours; observation only
        try:
            hist = json.loads((Path(a.data) / "obs.json").read_text()) if (Path(a.data) / "obs.json").is_file() else {}
            live_card.update(observed_mod.observed(hist, gs, cfg.site.hads_station if cfg.site else None, cfg.tz, now, cfg.any_in))
        except Exception as e:  # noqa: BLE001 - an observation problem never stops the card
            print("observed rain unavailable:", e)
        (out / "live.json").write_text(json.dumps(live_card, indent=1))
        print("card:", live_card["hazard"], "·", len((live_card.get("timeline") or {}).get("intervals", [])), "intervals")
        for d in live_card["_diagnostics"]["rain_periods"]:
            note = " (bridged uncertain hours)" if d["bridged"] else ""
            share = d["runs_with_break"]
            runs = "" if share is None else f" · {share:.0%} of raining runs have their own dry break"
            print(f"  rain period {d['start_local']}–{d['end_local']}: {d['pattern']}{note}{runs}")

    # --- archive + scoring
    arc = archive.Archive(a.data)
    series = [x for x in [nc.series, ens, *det, nb.qpf if nb else None] if x]
    try:    # the HRRR run label Open-Meteo is serving (one extra call, scheduled job only): archive only
        for d in det:
            if d.key == "hrrr" and d.issued is None:
                d.issued = openmeteo.run_time(s, cfg.deterministic_models["HRRR"][0])
    except Exception as e:  # noqa: BLE001
        print(f"hrrr run label: {e}")
    prov, run_recs = None, []
    try:    # provenance (v0.28): what this forecast was computed from, to recompute it later; archive only
        t_p = time.perf_counter()
        prov, run_recs = provenance.build(cfg, now, report, ens, fc.ensemble_parts, det)
        prov["overhead_ms"] = round((time.perf_counter() - t_p) * 1000, 1)
    except Exception as e:  # noqa: BLE001
        print(f"provenance: {e}")
    arc.snapshot(now, series, report, cfg.heavy_in, cfg.any_in, prov=prov)
    try:
        print("runs archived:", arc.runs(run_recs))
    except Exception as e:  # noqa: BLE001
        print(f"runs record: {e}")
    try:    # strip shading trial (v0.13): record A and B for scoring; never blocks the update
        arc.shading(now, shading.record(fc.ensemble_parts, ens, now, cfg.any_in, cfg.heavy_in))
    except Exception as e:  # noqa: BLE001
        print(f"shading record: {e}")
    try:    # flood potential (v0.19 exploration): raw evidence for later scoring; never blocks the update
        arc.flood(now, fc.card)
    except Exception as e:  # noqa: BLE001
        print(f"flood record: {e}")
    try:    # HRRR archive (v0.23): each run once, with its run label, for lead-time scoring; never blocks the update
        arc.hrrr(now, det)
    except Exception as e:  # noqa: BLE001
        print(f"hrrr record: {e}")
    try:    # other forecast signals (v0.24): NWS hourly chance of rain and the sky model's codes, archive only
        arc.signals(now, nb, fc.conditions)
    except Exception as e:  # noqa: BLE001
        print(f"signals record: {e}")
    obs = arc.merge_obs(gs, now)
    order = [cfg.site.hads_station] if cfg.site else []      # scoring uses the nearby gauge only, never SFO
    truth, alignment = archive.truth(obs, order), "legacy"
    try:    # verification hours from the gauge's raw readings (v0.24): each increment filed in the clock hour that
            # holds most of its interval; the forecast never reads these
        raw = arc.merge_raw(gs, now)
        if cfg.site:
            first = min((f["issued"] for f in arc.forecasts(now - timedelta(days=60))), default=None)
            if first and arc.backfill_raw(cfg.site.hads_station, lambda st, a_, b_: gauges.fetch_hads_raw(s, st, a_, b_),
                                          datetime.fromisoformat(first) - timedelta(hours=2), now):
                raw = arc._read("obs_raw.json", {})
        vt, _ = archive.verification_truth(raw, order)
        if vt:
            truth, alignment = vt, "raw"
    except Exception as e:  # noqa: BLE001
        print(f"verification truth: {e} (kept the earlier hour alignment)")
    scores = archive.score(arc.forecasts(now - timedelta(days=30)), truth, cfg.heavy_in, cfg.any_in)
    storm_card = storms.report(truth, arc.forecasts(now - timedelta(days=120)), now, cfg.any_in, cfg.heavy_in)
    if a.now_log:
        # shadow nowcast by lead time (plan step 4): this run's record with its fresh report, then archive the batch
        sh_log = Path(a.now_log).with_name("shadow-log.jsonl")
        try:
            shadow.append(shadow.record(frames, cfg, now, report, steering), sh_log)
        except Exception as e:  # noqa: BLE001 - shadow work never affects the forecast
            print("shadow nowcast:", e)
        print("fast-cycle records archived:", now_mod.flush_log(Path(a.now_log), Path(a.data)))
        print("shadow records archived:", now_mod.flush_log(sh_log, Path(a.data), "shadow"))
    (Path(a.data) / "storms.json").write_text(json.dumps(storm_card, default=str, indent=1))
    scores["_storms"] = storm_card
    try:    # lead-time scorecards (1–3 h, 3–6 h) against the Mint gauge; never blocks the update
        from . import scorecard
        scorecard.leadtime(a.data, truth, cfg, now, alignment=alignment)
    except Exception as e:  # noqa: BLE001
        print(f"leadtime scorecard: {e}")

    # --- page
    meta = {"sources": meta_sources}
    if nb and nb.afd_text and not nb.afd_text.startswith("(AFD unavailable"):
        meta["afd"] = {"excerpt": afd_excerpt(nb.afd_text), "office": nb.office,
                       "time": nb.afd_time.isoformat() if nb.afd_time else None, "url": nb.afd_url}
    # The card (built by the workflow from card/) is the front page; this detailed page lives at /details/.
    (out / "details").mkdir(exist_ok=True)
    ov_d = {**overlay, "img": "../" + overlay["img"]} if overlay else None
    (out / "details" / "index.html").write_text(render.page(report, cfg, meta, scores, ov_d))
    # Fallback front page: the workflow replaces it with the card; if the card build fails, people land on details.
    (out / "index.html").write_text('<!doctype html><meta charset=utf-8><meta http-equiv="refresh" content="0; url=details/">'
                                    '<a href="details/">Rain forecast details</a>')
    # Old addresses keep working: /card/ and /preview/ forward to the front page.
    for old in ("card", "preview"):
        (out / old).mkdir(exist_ok=True)
        (out / old / "index.html").write_text('<!doctype html><meta charset=utf-8><meta http-equiv="refresh" content="0; url=../">'
                                              '<link rel=canonical href="../"><a href="../">Rain · 18th &amp; Shotwell</a>')
    (out / "latest.json").write_text(json.dumps({**{k: v for k, v in report.items() if k != "_native"}, "scores": scores}, default=str, indent=1))

    # --- alerts
    if not a.no_alerts:
        st = arc.state()
        msgs = alerts.decide(report, st, now, cfg)
        for line in alerts.send(msgs, st, now, cfg, s):
            print(line)
        arc.save_state(st)

    print("radar:", nc.status, "/ 700 hPa from, km/h:", steering)
    print(report["bottom_line"])
    for x in errors:
        print("WARN", x, file=sys.stderr)
    # Fail the run only if we have nothing at all to show.
    return 0 if any(not r.get("missing") for r in report["rows"]) else 1


if __name__ == "__main__":
    sys.exit(main())
