"""Push notifications through ntfy (https://ntfy.sh). Subscribe to your topic in the ntfy app.

Sends:
* a heavy-rain alert when an hour within the alert window reaches the probability threshold,
  once per event; re-sends only if the peak moves by 2+ hours or the chance climbs sharply;
* each new NWS alert for the point (Flood Advisory, Wind Advisory, ...), once, in its own words and urgency;
* Rainwatch's own local flood-risk alerts (driveway risk, long soaker) only when the site's flood levels are
  validated (flood_validated); until then the card may show a potential state, but nothing is pushed for it.
A heavy hour carried by the radar nowcast alone (nothing corroborates it: rainwatch/escalation.py) is worded
"Heavy rain possible in the next hour", not by its probability; corroborated, the probability wording stands.
"""
from __future__ import annotations

from .model import UTC
from .outlook import chance
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def _triggered(last: dict) -> datetime:
    """When this alert last triggered. State written before Dec 30 2026 called it `sent`, delivered or not."""
    return datetime.fromisoformat(last.get("triggered") or last["sent"])


def decide(report: dict, state: dict, now: datetime, cfg) -> list[dict]:
    msgs = []
    window_end = now + timedelta(hours=cfg.alert_window_h)
    cands = [r for r in report["rows"] if not r.get("missing") and r["p_heavy"] is not None
             and r["p_heavy"] >= cfg.alert_prob and datetime.fromisoformat(r["t"]) < window_end]
    last = state.get("heavy")
    if cands:
        pk = max(cands, key=lambda r: r["p_heavy"])
        pk_t = datetime.fromisoformat(pk["t"])
        fresh = True
        if last:
            last_t = datetime.fromisoformat(last["peak"])
            same_event = abs((pk_t - last_t).total_seconds()) < 2 * 3600 and now - _triggered(last) < timedelta(hours=12)
            if same_event and pk["p_heavy"] - last["p"] < cfg.alert_reraise_pts:
                fresh = False
        radar_only = pk.get("primary") == "radar" and not (pk.get("radar_heavy") or {}).get("corroborated")
        if fresh and radar_only:
            # radar extrapolation alone: say "possible", whatever its sample share (John, Nov 16 2026); still sent
            when = "in the next hour" if pk_t < now + timedelta(hours=1) else pk["label"]
            msgs.append({
                "kind": "heavy", "peak": pk["t"], "p": pk["p_heavy"], "radar_only": True,
                "title": f"Heavy rain possible {when}",
                "message": (f"Radar shows a burst heading this way (~{pk['mid']:.2f}\"/hr). No model or the Mint gauge "
                            f"shows it yet, so it may weaken or miss. {pk['basis']}"),
                "priority": 3, "tags": ["cloud_with_rain"],
            })
        elif fresh and pk.get("basis_kind") == "interval":
            # a model interval's average rate, not a peak hourly rate (calc 0.29): same eligibility, period wording
            v = (report.get("intervals") or [])[pk["iv"]]
            tz = ZoneInfo(cfg.tz)
            a, b = datetime.fromisoformat(v["start"]).astimezone(tz), datetime.fromisoformat(v["end"]).astimezone(tz)
            span = f"{a:%a %-I %p}–{b:%-I %p}"
            msgs.append({
                "kind": "heavy", "peak": pk["t"], "p": pk["p_heavy"],
                "title": f"Rain at your .20\" threshold {chance(pk['p_heavy'])} {span}",
                "message": (f"{chance(pk['p_heavy']).capitalize()} to average {cfg.heavy_in:.2f}\"/hr or more over "
                            f"{span} (~{pk['mid']:.2f}\"/hr on average, {pk['tier'].lower()}; the models give "
                            f"{v['hours']}-hour amounts, so a heavier burst inside it can't be ruled out or timed). "
                            f"{pk['basis']}\n"
                            f"Total {report['total']['mid']:.2f}\" ({report['total']['lo']:.2f}–"
                            f"{report['total']['hi']:.2f}\") through {report['total']['through']}."),
                "priority": 3, "tags": ["cloud_with_rain"],
            })
        elif fresh:
            msgs.append({
                "kind": "heavy", "peak": pk["t"], "p": pk["p_heavy"],
                "title": f"Rain at your .20\" threshold {chance(pk['p_heavy'])} {pk['label']}",
                "message": (f"{chance(pk['p_heavy']).capitalize()} to reach {cfg.heavy_in:.2f}\" in that hour "
                            f"(~{pk['mid']:.2f}\"/hr, {pk['tier'].lower()}). {pk['basis']}\n"
                            f"Total {report['total']['mid']:.2f}\" ({report['total']['lo']:.2f}–"
                            f"{report['total']['hi']:.2f}\") through {report['total']['through']}."),
                "priority": 3, "tags": ["cloud_with_rain"],
            })
    # Rainwatch's own local flood-risk pushes (driveway, long soaker) only once the levels are validated at the site,
    # the same standard the card applies (Nov 25 2026); NWS flood products are still pushed below, on their own path
    if cfg.flood_site and cfg.site.flood_validated:
        msgs += block_alerts(report, state, now, cfg)
    seen = set(state.get("nws_seen", []))
    groups: dict[str, list[dict]] = {}          # NWS often issues one event under several ids
    for a in report.get("alerts", []):
        if a.get("id"):
            groups.setdefault(a.get("event") or "NWS alert", []).append(a)
    for event, items in groups.items():
        new = [a for a in items if a["id"] not in seen]
        if new:
            msgs.append({"kind": "nws", "ids": [a["id"] for a in items], "title": event,
                         "message": new[0].get("headline") or "", "priority": 4, "tags": ["warning"]})
    return msgs


def _first_window(rows, key, prob, until):
    hit = [r for r in rows if not r.get("missing") and r.get("levels")
           and r["levels"][key] >= prob and datetime.fromisoformat(r["t"]) < until]
    return (hit[0], max(hit, key=lambda r: r["levels"][key])) if hit else (None, None)


def block_alerts(report: dict, state: dict, now: datetime, cfg) -> list[dict]:
    """17th & Folsom levels: an early 'long soaker' heads-up and an urgent 'driveway risk'."""
    out = []
    rows = report["rows"]
    for key, prob, horizon, title, prio, tags in (
        ("driveway", cfg.site.driveway_alert_prob, 6, f"Driveway risk: flash-flood setup at {cfg.flood_site}", 5, ["rotating_light"]),
        ("behind", cfg.site.behind_alert_prob, 24, "Long soaker coming: drains may fall behind", 4, ["droplet"]),
    ):
        first, peak = _first_window(rows, key, prob, now + timedelta(hours=horizon))
        if not first:
            continue
        last = state.get(f"block_{key}")
        if last:
            same = abs((datetime.fromisoformat(first["t"]) - datetime.fromisoformat(last["start"])).total_seconds()) < 3 * 3600
            recent = now - _triggered(last) < timedelta(hours=12)
            if same and recent and peak["levels"][key] - last["p"] < cfg.alert_reraise_pts:
                continue
        evid = ", ".join(f"{k} says {v}" for k, v in (peak.get("model_flags") or {}).items()) or "no single model run agrees yet"
        out.append({"kind": f"block_{key}", "start": first["t"], "p": peak["levels"][key], "title": title,
                    "message": (f"Starts around {first['label']}; worst {peak['label']}: "
                                f"{chance(peak['levels'][key])} ({peak['mid']:.2f}\"/hr expected). "
                                f"Evidence: {peak['basis']}; {evid}."),
                    "priority": prio, "tags": tags})
        if key == "driveway":
            break       # the urgent alert supersedes the heads-up for the same run
    return out


def send(msgs: list[dict], state: dict, now: datetime, cfg, session, events: list[dict] | None = None) -> list[str]:
    """Push each triggered alert when a topic is configured. `events` collects one record per triggered alert, saying
    what became of it (issue #71): a triggered alert is never recorded as sent merely because it triggered.
      delivered  the push service accepted it (not proof that a phone showed it)
      disabled   push is off (no NTFY_TOPIC): nothing was attempted
      failed     attempted and refused or unreachable; the next run tries again while it still applies
    Which alerts trigger, and when they repeat, does not depend on the record."""
    log = []
    for m in msgs:
        outcome, delivered, error = "disabled", None, None
        if cfg.ntfy_topic:
            body = {"topic": cfg.ntfy_topic, "title": m["title"], "message": m["message"],
                    "priority": m["priority"], "tags": m["tags"]}
            if cfg.site_url:
                body["click"] = cfg.site_url
            try:
                session.post(cfg.ntfy_server.rstrip("/"), json=body, timeout=15).raise_for_status()
                outcome, delivered = "delivered", datetime.now(UTC).isoformat()
            except Exception as e:
                # the archive is public: the kind of error only, never its text
                outcome, error = "failed", type(e).__name__
                log.append(f"ntfy failed: {e}")
        else:
            log.append(f"(no NTFY_TOPIC) would send: {m['title']}")
        if events is not None:
            events.append({"triggered": now.isoformat(), "kind": m["kind"], "title": m["title"], "outcome": outcome,
                           "delivered": delivered, **({"error": error} if error else {}),
                           **{k: m[k] for k in ("peak", "start", "p", "radar_only", "ids") if k in m}})
        if outcome != "failed":
            if m["kind"] == "heavy":
                state["heavy"] = {"peak": m["peak"], "p": m["p"], "triggered": now.isoformat(), "delivered": delivered}
            elif m["kind"].startswith("block_"):
                state[m["kind"]] = {"start": m["start"], "p": m["p"], "triggered": now.isoformat(), "delivered": delivered}
            else:
                state.setdefault("nws_seen", []).extend(m["ids"])
    state["nws_seen"] = state.get("nws_seen", [])[-200:]
    return log
