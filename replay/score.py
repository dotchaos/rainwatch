"""Score a replay (replay.gate output) against MRMS at the block, with the SF Mint gauge as a check on the truth.

Definitions are the research's (Dec 27 radar and nowcasting report), unchanged, so baselines compare directly:
  truth          MRMS PrecipRate, 1 km mean at the block, 15-minute centred mean, in/h
  wet / heavy    >= 0.02 / >= 0.20 in/h at an instant; a forecast says yes when >= 50% of its members do
  arrival        30+ min dry, then 15+ min wet          cessation   30+ min wet, then 30+ min dry
  dry window     a dry spell of 30+ min between wet spells
  intensify      from under 0.10 to >= 0.20 in/h within 30 min
  recognised     an issue predicts the event within 15 min of when it happened, or (within 15 min of it) already shows
                 the state after it; "stable" = every later issue up to the event agreed
  all-clear      rain in the last 30 min, forecast dry for the next 60; premature if rain returns for 10+ min
  motion jump    source switches (radar <-> steering) or speed changes more than twofold between consecutive issues
  swing          the 60-minute chance of rain moves 50 points or more between consecutive issues
  responsiveness a sustained change in the frame's own motion estimate (it disagrees with the previous frame's, and
                 the next two frames agree with it): frames until the motion used agrees with it (0 = at once).
                 "Agree": direction within 45 degrees and speed within a factor of 1.6, or both under 10 km/h.

    python -m replay.score replay_out.json [--truth replay/data/truth.json] [--md out.md] [--json metrics.json]
    python -m replay.score replay_out.json --baseline replay/baseline.json    (adds a comparison)
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from datetime import datetime, timedelta
from pathlib import Path

from .storms import ROLES, STORMS

TRUTH = Path(__file__).parent / "data" / "truth.json"
FIVE = timedelta(minutes=5)
WET, HEAVY, P_YES = 0.02, 0.20, 0.5
LEADS = (5, 15, 30, 45, 60, 90, 120)
TOL = timedelta(minutes=15)
MIN_RUN = {"dry_before_arrival": 30, "wet_after_arrival": 15, "wet_before_end": 30, "dry_after_end": 30, "window": 30}


def P(s: str) -> datetime:
    return datetime.fromisoformat(s)


def truth_series(mrms: dict) -> dict:
    raw = {P(k): v[0] for k, v in mrms.items()}
    out = {}
    for t in raw:
        vals = [raw.get(t + k * FIVE) for k in (-1, 0, 1)]
        vals = [v for v in vals if v is not None]
        out[t] = sum(vals) / len(vals) if vals else None
    return out


# ---------- contingency ----------
class Cont:
    def __init__(self):
        self.h = self.m = self.f = self.c = 0
        self.bs = []

    def add(self, yes: bool, obs: bool, p: float | None = None):
        if yes and obs: self.h += 1
        elif obs: self.m += 1
        elif yes: self.f += 1
        else: self.c += 1
        if p is not None:
            self.bs.append((p - (1.0 if obs else 0.0)) ** 2)

    def out(self) -> dict:
        r = lambda x: None if x is None else round(x, 3)  # noqa: E731
        hm, hf, hmf = self.h + self.m, self.h + self.f, self.h + self.m + self.f
        return {"n": self.h + self.m + self.f + self.c, "hits": self.h, "misses": self.m, "false": self.f,
                "pod": r(self.h / hm if hm else None), "far": r(self.f / hf if hf else None),
                "csi": r(self.h / hmf if hmf else None), "brier": r(sum(self.bs) / len(self.bs) if self.bs else None)}


# ---------- events ----------
def runs_of(states):
    out = []
    for t, s in states:
        if s is None:
            out.append(None); continue
        if out and out[-1] is not None and out[-1][2] == s and t - out[-1][1] == FIVE:
            out[-1] = (out[-1][0], t, s)
        else:
            out.append((t, t, s))
    return [r for r in out if r is not None]


def events(tr: dict) -> dict:
    ts = sorted(tr)
    R = runs_of([(t, None if tr[t] is None else tr[t] >= WET) for t in ts])
    dur = lambda r: (r[1] - r[0]) + FIVE  # noqa: E731
    m = lambda k: timedelta(minutes=MIN_RUN[k])  # noqa: E731
    E = {"arrival": [], "cessation": [], "window": [], "intensify": []}
    for a, b in zip(R, R[1:]):
        if b[0] - a[1] != FIVE:
            continue
        if not a[2] and b[2] and dur(a) >= m("dry_before_arrival") and dur(b) >= m("wet_after_arrival"):
            E["arrival"].append(b[0])
        if a[2] and not b[2] and dur(a) >= m("wet_before_end") and dur(b) >= m("dry_after_end"):
            E["cessation"].append(b[0])
    for a, b, c in zip(R, R[1:], R[2:]):
        if a[2] and not b[2] and c[2] and dur(b) >= m("window"):
            E["window"].append((b[0], b[1] + FIVE))
    for t in ts:
        v, prev = tr.get(t), [tr.get(t - k * FIVE) for k in range(1, 7)]
        if v is not None and v >= HEAVY and all(p is not None for p in prev) and max(prev) < HEAVY and \
                min(prev) < 0.10 and (not E["intensify"] or t - E["intensify"][-1] > timedelta(minutes=60)):
            E["intensify"].append(t)
    return E


def predicted(rec: dict, leads: list, kind: str):
    if "pw" not in rec:
        return None
    pw, ph = rec["pw"], rec["ph"]
    if kind == "arrival":
        if pw[0] >= P_YES:
            return None
        return next((L for L, p in zip(leads, pw) if p >= P_YES), None)
    if kind == "cessation":
        if pw[0] < P_YES:
            return None
        return next((L for i, L in enumerate(leads) if i + 6 < len(pw) and all(p < P_YES for p in pw[i:i + 7])), None)
    if kind == "intensify":
        if ph[0] >= P_YES:
            return None
        return next((L for L, p in zip(leads, ph) if p >= P_YES), None)
    return None


POST_STATE = {"arrival": ("pw", True), "cessation": ("pw", False), "intensify": ("ph", True)}


def agrees(rec, t, T, kind, leads) -> bool:
    if "pw" not in rec:
        return False
    L = predicted(rec, leads, kind)
    if L is not None and abs(t + timedelta(minutes=L) - T) <= TOL:
        return True
    key, wet = POST_STATE[kind]
    return T - t <= TOL and (rec[key][0] >= P_YES) == wet


def recognition(issues: dict, T, kind, leads):
    ts = sorted(P(k) for k in issues if T - timedelta(minutes=120) <= P(k) <= T)
    good = [agrees(issues[t.isoformat()], t, T, kind, leads) for t in ts]
    first = next((t for t, g in zip(ts, good) if g), None)
    stable = None
    for t, g in zip(reversed(ts), reversed(good)):
        if not g:
            break
        stable = t
    return first, stable


# ---------- motion responsiveness ----------
def _agree(a, b) -> bool:
    """a, b = [known, source, confidence, speed, toward]"""
    if a[3] < 10 and b[3] < 10:
        return True
    diff = abs((a[4] - b[4] + 180) % 360 - 180)
    return diff <= 45 and max(a[3], b[3]) / max(min(a[3], b[3]), 1e-6) <= 1.6


def responsiveness(iss: dict) -> list[int]:
    keys = sorted(k for k in iss if "c" in iss[k] and iss[k]["c"][0] and iss[k]["m"][0])
    lags = []
    for i in range(1, len(keys) - 2):
        ts = [P(keys[j]) for j in (i - 1, i, i + 1, i + 2)]
        if any(b - a != FIVE for a, b in zip(ts, ts[1:])):
            continue
        c_prev, c, c1, c2 = (iss[keys[j]]["c"] for j in (i - 1, i, i + 1, i + 2))
        if _agree(c_prev, c) or not (_agree(c, c1) and _agree(c, c2)):
            continue
        lag = next((k for k in range(0, 3) if _agree(iss[keys[i + k]]["m"], c)), 3)
        lags.append(lag)
    return lags


# ---------- scoring ----------
def score_set(storms: list[dict], truth: dict, leads: list) -> dict:
    wet = {L: Cont() for L in LEADS}; heavy = {L: Cont() for L in LEADS}; pers = {L: Cont() for L in LEADS}
    tr_ = {"arrival": [], "cessation": [], "intensify": []}
    windows = foreseen = 0
    false_arr = withdrawn = ac = ac_bad = 0
    pairs = jumps = swings = 0
    lags = []
    i60 = leads.index(60)
    for s in storms:
        tr = truth_series(truth[s["name"]]["mrms"])
        iss = s["issues"]
        for k, rec in iss.items():
            if "pw" not in rec:
                continue
            t = P(k)
            now = tr.get(t)
            for L in LEADS:
                v = tr.get(t + timedelta(minutes=L))
                if v is None:
                    continue
                li = leads.index(L)
                wet[L].add(rec["pw"][li] >= P_YES, v >= WET, rec["pw"][li])
                heavy[L].add(rec["ph"][li] >= P_YES, v >= HEAVY, rec["ph"][li])
                if now is not None:
                    pers[L].add(now >= WET, v >= WET, 1.0 if now >= WET else 0.0)
        E = events(tr)
        for kind in tr_:
            for T in E[kind]:
                first, stable = recognition(iss, T, kind, leads)
                tr_[kind].append({"first": None if first is None else (T - first).total_seconds() / 60,
                                  "stable": None if stable is None else (T - stable).total_seconds() / 60})
        for a, _ in E["window"]:
            windows += 1
            for k in sorted(iss):
                t = P(k)
                if a - timedelta(minutes=60) <= t <= a:
                    L = predicted(iss[k], leads, "cessation")
                    if L is not None and abs(t + timedelta(minutes=L) - a) <= TOL:
                        foreseen += 1
                        break
        lags += responsiveness(iss)
        keys = sorted(iss)
        for k in keys:
            t, rec = P(k), iss[k]
            if "pw" not in rec:
                continue
            L = predicted(rec, leads, "arrival")
            if L is not None and L <= 60:
                T = t + timedelta(minutes=L)
                after = [x for x in (tr.get(T + j * FIVE) for j in range(-3, 7)) if x is not None]
                if after and max(after) < WET:
                    false_arr += 1
                    if any(predicted(iss[x], leads, "arrival") is None for x in keys if t < P(x) <= T):
                        withdrawn += 1
            recent = [x for x in (tr.get(t - j * FIVE) for j in range(0, 7)) if x is not None]
            if recent and max(recent) >= WET and all(p < P_YES for p in rec["pw"][1:13]):
                fut = [x for x in (tr.get(t + j * FIVE) for j in range(1, 13)) if x is not None]
                if len(fut) >= 10:
                    ac += 1
                    ac_bad += any((tr.get(t + j * FIVE) or 0) >= WET and (tr.get(t + (j + 1) * FIVE) or 0) >= WET
                                  for j in range(1, 12))
        for a, b in zip(keys, keys[1:]):
            ra, rb = iss[a], iss[b]
            if "pw" not in ra or "pw" not in rb:
                continue
            ma, mb = ra["m"], rb["m"]
            pairs += 1
            big = bool(ma[3] and mb[3] and max(ma[3], mb[3]) / max(1, min(ma[3], mb[3])) > 2)
            jumps += (ma[1] != mb[1]) or big
            swings += abs(ra["pw"][i60] - rb["pw"][i60]) >= 0.5
    med = lambda xs: None if not xs else round(st.median(xs), 1)  # noqa: E731
    trans = {}
    for kind, xs in tr_.items():
        s_ = [x["stable"] for x in xs if x["stable"] is not None]
        f_ = [x["first"] for x in xs if x["first"] is not None]
        trans[kind] = {"n": len(xs), "stable": len(s_), "first": len(f_), "never": len(xs) - len(f_),
                       "median_stable_min": med(s_), "median_first_min": med(f_)}
    return {"issues": sum(sum("pw" in r for r in s["issues"].values()) for s in storms),
            "lead": {str(L): {"wet": wet[L].out(), "heavy": heavy[L].out(), "persistence_wet": pers[L].out()} for L in LEADS},
            "transitions": trans, "dry_windows": {"n": windows, "foreseen": foreseen},
            "false_arrivals": {"n": false_arr, "withdrawn": withdrawn},
            "all_clear": {"n": ac, "premature": ac_bad, "share": round(ac_bad / ac, 3) if ac else None},
            "stability": {"pairs": pairs, "motion_jump": round(jumps / pairs, 3) if pairs else None,
                          "swing60": round(swings / pairs, 3) if pairs else None},
            "responsiveness": {"changes": len(lags), "at_once": sum(x == 0 for x in lags),
                               "within_1": sum(x <= 1 for x in lags), "later": sum(x >= 2 for x in lags)}}


def truth_check(truth: dict) -> dict:
    """MRMS against the Mint gauge, hour by hour: how far the radar-based truth can be trusted at the block."""
    out = {}
    for name, t in truth.items():
        mr = {P(k): v[0] for k, v in t["mrms"].items() if v[0] is not None}
        both = []
        for hk, g in t["mint"].items():
            h = P(hk)
            vals = [mr.get(h + j * FIVE) for j in range(12)]
            if g is None or any(v is None for v in vals):
                continue
            both.append((sum(vals) / 12, g))
        if not both:
            continue
        wm, wg = [m >= 0.01 for m, _ in both], [g >= 0.01 for _, g in both]
        out[name] = {"hours": len(both), "wet_agree": round(sum(a == b for a, b in zip(wm, wg)) / len(both), 3),
                     "mrms_in": round(sum(m for m, _ in both), 2), "mint_in": round(sum(g for _, g in both), 2)}
    return out


def score(replay: dict, truth: dict) -> dict:
    leads = replay["leads_min"]
    S = list(replay["storms"].values())
    sets = {r: [s for s in S if s["role"] == r] for r in ROLES}
    sets["all"] = S
    return {"storms": {s["name"]: {"role": s["role"], "frames": s["frames"], "issues": len(s["issues"])} for s in S},
            "sets": {k: score_set(v, truth, leads) for k, v in sets.items() if v},
            "truth_check": truth_check({s["name"]: truth[s["name"]] for s in S})}


# ---------- report ----------
def _f(x, d=3):
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def markdown(m: dict, base: dict | None = None) -> str:
    L = ["# Replay gate", ""]
    roles = {}
    for n, s in m["storms"].items():
        roles.setdefault(s["role"], []).append(f"{n} ({s['issues']})")
    for r in ROLES:
        if r in roles:
            L.append(f"- **{r}**: {', '.join(roles[r])}")
    L.append("")
    for name, S in m["sets"].items():
        B = (base or {}).get("sets", {}).get(name)
        L += [f"## {name} ({S['issues']} forecasts)", "",
              "| lead (min) | wet Brier | persistence Brier | wet POD | wet FAR | wet CSI | heavy POD | heavy FAR |",
              "|---|---|---|---|---|---|---|---|"]
        for k, v in S["lead"].items():
            w, h, p = v["wet"], v["heavy"], v["persistence_wet"]
            d = ""
            if B and k in B["lead"]:
                bw = B["lead"][k]["wet"]["brier"]
                d = f" ({w['brier'] - bw:+.3f})" if w["brier"] is not None and bw is not None else ""
            L.append(f"| {k} | {_f(w['brier'])}{d} | {_f(p['brier'])} | {_f(w['pod'])} | {_f(w['far'])} | {_f(w['csi'])} | "
                     f"{_f(h['pod'])} | {_f(h['far'])} |")
        L += ["", "| event | n | recognised, stable | median lead, stable | recognised at all | median lead, first | never |",
              "|---|---|---|---|---|---|---|"]
        for k, v in S["transitions"].items():
            L.append(f"| {k} | {v['n']} | {v['stable']} | {_f(v['median_stable_min'], 1)} | {v['first']} | "
                     f"{_f(v['median_first_min'], 1)} | {v['never']} |")
        sb, ac = S["stability"], S["all_clear"]
        L += ["", f"- Dry windows foreseen: {S['dry_windows']['foreseen']} of {S['dry_windows']['n']}",
              f"- False arrivals within 60 min: {S['false_arrivals']['n']} ({S['false_arrivals']['withdrawn']} withdrawn in time)",
              f"- Radar-only all-clears: {ac['n']}, premature {ac['premature']} ({_f(ac['share'])})",
              f"- Motion jumps between consecutive issues: {_f(sb['motion_jump'])}"
              + (f" (baseline {_f(B['stability']['motion_jump'])})" if B else "")
              + f"; 60-min chance swings of 50+ points: {_f(sb['swing60'])}"
              + (f" (baseline {_f(B['stability']['swing60'])})" if B else "")]
        rp = S.get("responsiveness") or {}
        if rp.get("changes"):
            L.append(f"- Sustained changes in storm motion: {rp['changes']}; followed at once {rp['at_once']}, within one "
                     f"frame {rp['within_1']}, later {rp['later']}")
        L.append("")
    L += ["## Truth check: MRMS against the Mint gauge (hourly)", "",
          "| storm | hours | wet/dry agree | MRMS total (in) | Mint total (in) |", "|---|---|---|---|---|"]
    for n, v in m["truth_check"].items():
        L.append(f"| {n} | {v['hours']} | {_f(v['wet_agree'])} | {v['mrms_in']:.2f} | {v['mint_in']:.2f} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("replay")
    ap.add_argument("--truth", default=str(TRUTH))
    ap.add_argument("--baseline")
    ap.add_argument("--md", default="replay_report.md")
    ap.add_argument("--json", default="replay_metrics.json")
    ap.add_argument("--variant", default="production")
    a = ap.parse_args()
    from .gate import select
    m = score(select(json.loads(Path(a.replay).read_text()), a.variant), json.loads(Path(a.truth).read_text())["storms"])
    base = json.loads(Path(a.baseline).read_text()) if a.baseline else None
    Path(a.json).write_text(json.dumps(m, indent=1))
    Path(a.md).write_text(markdown(m, base))
    print(Path(a.md).read_text())
