"""Radar and nowcasting research, analysis pass (read-only). Reads nowcast_study.json (from tools/nowcast_study.py)
and the archived hourly forecasts (forecasts/*.jsonl), and reports:

  1. skill by actual lead time (5..120 min): radar nowcast, persistence, the archived models, the published blend;
  2. transition events: arrival, cessation, dry windows, rapid intensification, false arrivals (approaching rain that
     missed or came late), all-clear reliability, and how soon each was recognised;
  3. 5- vs 15-minute refresh: when each recognised event would have been published, using measured latencies;
  4. a reconstruction of one storm's issue times (default Dec 26).

  python tools/nowcast_analysis.py STUDY_JSON FORECASTS_DIR OUT_MD [--dec26]

Truth is MRMS PrecipRate at the block (1 km mean), a radar analysis, not a gauge: "wet" = 15-minute centred mean
>= 0.02 in/h, "heavy" = >= 0.20 in/h. Every definition is printed with the results.
"""
import json
import statistics as st
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

UTC = timezone.utc
PST = timezone(timedelta(hours=-8))
FIVE = timedelta(minutes=5)
WET, HEAVY = 0.02, 0.20
P_YES = 0.5
EVAL_LEADS = [5, 15, 30, 45, 60, 90, 120]
TOL = timedelta(minutes=15)           # a predicted transition counts if within 15 min of the observed one
MIN_RUN = {"dry_before_arrival": 30, "wet_after_arrival": 15, "wet_before_end": 30, "dry_after_end": 30, "window": 30}
# Measured pipeline latency (seconds). IEM N0Q: from this study's Last-Modified headers (filled in at run time).
# Processing: job start -> radar fetch 46 s, -> deployed 78 s (median of 25 runs, Dec 27). Browser: polls every 5 min.
FETCH_AFTER_START_S, DEPLOY_AFTER_START_S = 46, 78


def P(s):
    return datetime.fromisoformat(s)


def pst(t):
    return t.astimezone(PST).strftime("%a %-I:%M %p")


def load(study_path, fdir):
    S = json.loads(Path(study_path).read_text())
    fc_arch = []
    for f in sorted(Path(fdir).glob("*.jsonl")):
        for line in f.open():
            d = json.loads(line)
            fc_arch.append((P(d["issued"]), d["hours"]))
    fc_arch.sort(key=lambda x: x[0])
    return S, fc_arch


def truth_series(storm):
    """5-min truth: 15-min centred mean of MRMS 1 km rate (in/h); None where missing."""
    raw = {P(k): v[0] for k, v in storm["obs"].items()}
    out = {}
    for t in raw:
        vals = [raw.get(t + k * FIVE) for k in (-1, 0, 1)]
        vals = [v for v in vals if v is not None]
        out[t] = sum(vals) / len(vals) if vals else None
    return out


def model_at(fc_arch, issue, valid):
    """Latest archived hourly forecast issued at or before `issue` (within 2 h), for the clock hour holding `valid`."""
    lo, hi = 0, len(fc_arch)
    while lo < hi:
        mid = (lo + hi) // 2
        if fc_arch[mid][0] <= issue:
            lo = mid + 1
        else:
            hi = mid
    if lo == 0 or issue - fc_arch[lo - 1][0] > timedelta(hours=2):
        return None
    hours = fc_arch[lo - 1][1]
    key = valid.replace(minute=0, second=0, microsecond=0).isoformat()
    return hours.get(key)


def val(h, src, field="v"):
    if not h or src not in h or h[src] is None:
        return None
    x = h[src]
    return x.get(field) if isinstance(x, dict) else (x if field == "v" else None)


class Cont:
    def __init__(self):
        self.h = self.m = self.f = self.c = 0
        self.bs = []

    def add(self, fc_yes, obs_yes, p=None):
        if fc_yes and obs_yes: self.h += 1
        elif obs_yes: self.m += 1
        elif fc_yes: self.f += 1
        else: self.c += 1
        if p is not None: self.bs.append((p - (1.0 if obs_yes else 0.0)) ** 2)

    def row(self):
        n = self.h + self.m + self.f + self.c
        pod = self.h / (self.h + self.m) if self.h + self.m else None
        far = self.f / (self.h + self.f) if self.h + self.f else None
        csi = self.h / (self.h + self.m + self.f) if self.h + self.m + self.f else None
        bs = sum(self.bs) / len(self.bs) if self.bs else None
        f = lambda x: "–" if x is None else f"{x:.2f}"  # noqa: E731
        return n, self.h, self.m, self.f, f(pod), f(far), f(csi), ("–" if bs is None else f"{bs:.3f}")


def lead_skill(S, fc_arch, lines):
    lines.append("## 1. Skill by actual lead time\n")
    lines.append(f"Issue times every 5 min through {len(S['storms'])} storms. Truth: MRMS at the block, 15-min mean; wet "
                 f">= {WET} in/h, heavy >= {HEAVY} in/h. Radar = the production member set at that lead (yes if >= 50% of "
                 "735 members). Persistence = the truth at issue time carried forward. Models = the latest archived "
                 "hourly forecast issued at or before the issue time, for the clock hour holding the valid time "
                 "(ensemble: chance of a measurable hour >= 50%; HRRR / NBM: hourly amount >= 0.01\"; Rainwatch "
                 "published = the blend the card used, radar-led for its first two hours). Hourly sources are scored "
                 "against an instant, which favours sub-hourly sources; section 1b scores everything over clock hours.\n")
    srcs = ["radar", "persistence", "ens", "hrrr", "nbm", "rainwatch"]
    for event, thr in (("wet", WET), ("heavy", HEAVY)):
        lines.append(f"### {event.capitalize()} (instant state at the valid time)\n")
        lines.append("| lead (min) | source | n | hits | misses | false alarms | POD | FAR | CSI | Brier |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|")
        for L in EVAL_LEADS:
            C = {s: Cont() for s in srcs}
            for name, storm in S["storms"].items():
                tr = truth_series(storm)
                li = S["leads_min"].index(L)
                for k, rec in storm["fc"].items():
                    if "pw" not in rec:
                        continue
                    t = P(k)
                    v = tr.get(t + timedelta(minutes=L)); now = tr.get(t)
                    if v is None:
                        continue
                    obs = v >= thr
                    p = rec["pw" if event == "wet" else "ph"][li]
                    C["radar"].add(p >= P_YES, obs, p)
                    if now is not None:
                        C["persistence"].add(now >= thr, obs)
                    h = model_at(fc_arch, t, t + timedelta(minutes=L))
                    if h:
                        if event == "wet":
                            pa = val(h, "ens", "pa")
                            if pa is not None: C["ens"].add(pa >= P_YES, obs, pa)
                            for s_ in ("hrrr", "nbm"):
                                x = val(h, s_)
                                if x is not None: C[s_].add(x >= 0.01, obs)
                            pr = val(h, "rainwatch", "pa")
                            if pr is not None: C["rainwatch"].add(pr >= P_YES, obs, pr)
                        else:
                            pp = val(h, "ens", "p")
                            if pp is not None: C["ens"].add(pp >= P_YES, obs, pp)
                            for s_ in ("hrrr", "nbm"):
                                x = val(h, s_)
                                if x is not None: C[s_].add(x >= HEAVY, obs)
                            pr = val(h, "rainwatch", "p")
                            if pr is not None: C["rainwatch"].add(pr >= P_YES, obs, pr)
            for s_ in srcs:
                n, h_, m_, f_, pod, far, csi, bs = C[s_].row()
                if n:
                    lines.append(f"| {L} | {s_} | {n} | {h_} | {m_} | {f_} | {pod} | {far} | {csi} | {bs} |")
        lines.append("")
    # 1b: clock hours, so hourly sources are scored on their own terms
    lines.append("### 1b. Measurable rain in a clock hour (>= 0.01\", truth = MRMS integrated over the hour)\n")
    lines.append("Lead = minutes from issue to the middle of the hour. Radar: its median member rates integrated over "
                 "the hour (only where the whole hour is within 120 min).\n")
    lines.append("| lead (min) | source | n | hits | misses | false alarms | POD | FAR | CSI |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    buckets = defaultdict(lambda: defaultdict(Cont))
    for name, storm in S["storms"].items():
        raw = {P(k): v[0] for k, v in storm["obs"].items() if v[0] is not None}
        for k, rec in storm["fc"].items():
            if "md" not in rec:
                continue
            t = P(k)
            H = t.replace(minute=0) + timedelta(hours=1)
            while (H + timedelta(hours=1) - t) <= timedelta(minutes=125):
                steps = [H + j * FIVE for j in range(12)]
                if not all(s_ in raw for s_ in steps):
                    H += timedelta(hours=1); continue
                obs = sum(raw[s_] for s_ in steps) / 12 >= 0.01
                lead = int(((H + timedelta(minutes=30)) - t).total_seconds() // 60)
                b = 30 if lead <= 45 else 60 if lead <= 75 else 90 if lead <= 105 else 120
                idx = [int((s_ - t).total_seconds() // 300) for s_ in steps]
                if max(idx) < len(rec["md"]):
                    buckets[b]["radar"].add(sum(rec["md"][i] for i in idx) / 12 >= 0.01, obs)
                h = model_at(fc_arch, t, H)
                if h:
                    pa = val(h, "ens", "pa")
                    if pa is not None: buckets[b]["ens"].add(pa >= P_YES, obs)
                    for s_ in ("hrrr", "nbm"):
                        x = val(h, s_)
                        if x is not None: buckets[b][s_].add(x >= 0.01, obs)
                    x = val(h, "rainwatch")
                    if x is not None: buckets[b]["rainwatch"].add(x >= 0.01, obs)
                H += timedelta(hours=1)
    for b in sorted(buckets):
        for s_ in ("radar", "ens", "hrrr", "nbm", "rainwatch"):
            n, h_, m_, f_, pod, far, csi, _ = buckets[b][s_].row()
            if n:
                lines.append(f"| ~{b} | {s_} | {n} | {h_} | {m_} | {f_} | {pod} | {far} | {csi} |")
    lines.append("")


# ---------- transitions ----------
def runs_of(states):
    """[(start, end, state)] over consecutive 5-min times, state True/False; gaps (None) split runs."""
    out = []
    for t, s in states:
        if s is None:
            out.append(None); continue
        if out and out[-1] is not None and out[-1][2] == s and t - out[-1][1] == FIVE:
            out[-1] = (out[-1][0], t, s)
        else:
            out.append((t, t, s))
    return [r for r in out if r is not None]


def events(storm):
    tr = truth_series(storm)
    ts = sorted(tr)
    wet = [(t, None if tr[t] is None else tr[t] >= WET) for t in ts]
    R = runs_of(wet)
    dur = lambda r: (r[1] - r[0]) + FIVE  # noqa: E731
    E = {"arrival": [], "cessation": [], "window": [], "intensify": []}
    for a, b in zip(R, R[1:]):
        if b[0] - a[1] != FIVE:
            continue
        if not a[2] and b[2] and dur(a) >= timedelta(minutes=MIN_RUN["dry_before_arrival"]) and \
                dur(b) >= timedelta(minutes=MIN_RUN["wet_after_arrival"]):
            E["arrival"].append(b[0])
        if a[2] and not b[2] and dur(a) >= timedelta(minutes=MIN_RUN["wet_before_end"]) and \
                dur(b) >= timedelta(minutes=MIN_RUN["dry_after_end"]):
            E["cessation"].append(b[0])
    for a, b, c in zip(R, R[1:], R[2:]):
        if a[2] and not b[2] and c[2] and dur(b) >= timedelta(minutes=MIN_RUN["window"]):
            E["window"].append((b[0], b[1] + FIVE))
    for t in ts:
        v, prev = tr.get(t), [tr.get(t - k * FIVE) for k in range(1, 7)]
        if v is not None and v >= HEAVY and all(p is not None for p in prev) and max(prev) < HEAVY and \
                min(prev) < 0.10 and (not E["intensify"] or t - E["intensify"][-1] > timedelta(minutes=60)):
            E["intensify"].append(t)
    return tr, E


def predicted(rec, leads, kind):
    """Predicted transition time (minutes after issue) from one forecast, or None."""
    if "pw" not in rec:
        return None
    pw, ph = rec["pw"], rec["ph"]
    if kind == "arrival":
        if pw[0] >= P_YES:
            return None
        for L, p in zip(leads, pw):
            if p >= P_YES:
                return L
    elif kind == "cessation":
        if pw[0] < P_YES:
            return None
        for i, L in enumerate(leads):
            if all(p < P_YES for p in pw[i:i + 7]) and i + 6 < len(pw):
                return L
    elif kind == "intensify":
        if ph[0] >= P_YES:
            return None
        for L, p in zip(leads, ph):
            if p >= P_YES:
                return L
    return None


POST_STATE = {"arrival": ("pw", True), "cessation": ("pw", False), "intensify": ("ph", True)}


def agrees(rec, t, T, kind, leads):
    """This issue foresaw the event (predicted time within TOL), or, within TOL of it, already shows the post-event
    state at the block (the radar sees it happening)."""
    if "pw" not in rec:
        return False
    L = predicted(rec, leads, kind)
    if L is not None and abs(t + timedelta(minutes=L) - T) <= TOL:
        return True
    key, wet = POST_STATE[kind]
    return T - t <= TOL and (rec[key][0] >= P_YES) == wet


def recognition(storm, T, kind, leads, issue_ok):
    """Earliest issue time from which every later issue (up to T) predicted this event within TOL ('stable'), and
    the earliest that ever did ('first'). Only issue times passing issue_ok (the refresh cadence) count."""
    issues = sorted(P(k) for k in storm["fc"] if issue_ok(P(k)) and T - timedelta(minutes=120) <= P(k) <= T)
    good = []
    for t in issues:
        good.append(agrees(storm["fc"][t.isoformat()], t, T, kind, leads))
    first = next((t for t, g in zip(issues, good) if g), None)
    stable = None
    for t, g in zip(reversed(issues), reversed(good)):
        if not g:
            break
        stable = t
    return first, stable


def cadence(minutes, phase):
    return lambda t: (t.minute - phase) % minutes == 0


def transitions(S, lines, lag_iem_s):
    leads = S["leads_min"]
    lines.append("## 2. Transition events and how soon the radar nowcast recognised them\n")
    lines.append(f"Events from the truth series (15-min mean, wet >= {WET} in/h): arrival = {MIN_RUN['dry_before_arrival']}+ "
                 f"min dry then {MIN_RUN['wet_after_arrival']}+ min wet; cessation = {MIN_RUN['wet_before_end']}+ min wet "
                 f"then {MIN_RUN['dry_after_end']}+ min dry; dry window = a dry spell of {MIN_RUN['window']}+ min between wet "
                 "spells; rapid intensification = from under 0.10 to >= 0.20 in/h within 30 min. A forecast 'predicts' "
                 "the event if its predicted time is within 15 min of the observed one (arrival: first lead with P(wet) "
                 ">= 50% while dry now; cessation: first lead after which P(wet) < 50% for 30 min while wet now; "
                 "intensification: first lead with P(heavy) >= 50%). 'Stable' = every later issue up to the event agreed. "
                 "Times are frame times; section 3 adds publication latency.\n")
    lines.append("| event | n | recognised (stable) | median lead, stable (min) | recognised at all | median lead, first (min) | never before it happened |")
    lines.append("|---|---|---|---|---|---|---|")
    per = {}
    for kind in ("arrival", "cessation", "intensify"):
        n = rec_s = rec_f = 0; ls, lf = [], []
        for name, storm in S["storms"].items():
            _, E = events(storm)
            for T in E[kind]:
                n += 1
                first, stable = recognition(storm, T, kind, leads, cadence(5, 0))
                if stable: rec_s += 1; ls.append((T - stable).total_seconds() / 60)
                if first: rec_f += 1; lf.append((T - first).total_seconds() / 60)
                per.setdefault(kind, []).append((name, T, first, stable))
        md = lambda xs: "–" if not xs else f"{st.median(xs):.0f}"  # noqa: E731
        lines.append(f"| {kind} | {n} | {rec_s} | {md(ls)} | {rec_f} | {md(lf)} | {n - rec_f} |")
    lines.append("")
    # dry windows: was each one foreseen, and was the all-clear premature?
    lines.append("### Dry windows (usable breaks of 30+ min inside a storm)\n")
    lines.append("For each observed break: the last issue before it began that said 'dry for the next 30 min' starting "
                 "within 15 min of the break's start, and how long before the break that was.\n")
    lines.append("| storm | break (PST) | length (min) | foreseen | said by (min before) |")
    lines.append("|---|---|---|---|---|")
    for name, storm in S["storms"].items():
        _, E = events(storm)
        for a, b in E["window"]:
            hit = None
            for k in sorted(storm["fc"]):
                t = P(k)
                if not (a - timedelta(minutes=60) <= t <= a):
                    continue
                L = predicted(storm["fc"][k], leads, "cessation")
                if L is not None and abs(t + timedelta(minutes=L) - a) <= TOL:
                    hit = hit or t
            lines.append(f"| {name} | {pst(a)}–{pst(b).split(' ', 1)[1]} | {int((b - a).total_seconds() // 60)} | "
                         f"{'yes' if hit else 'no'} | {'' if not hit else int((a - hit).total_seconds() // 60)} |")
    lines.append("")
    # false arrivals and all-clears
    lines.append("### Rain that was forecast to arrive but did not (or came much later), and all-clear reliability\n")
    fa = withdrawn = 0; hold = []
    ac = ac_bad = 0; ac_by_lead = defaultdict(lambda: [0, 0])
    for name, storm in S["storms"].items():
        tr = truth_series(storm)
        keys = sorted(storm["fc"])
        streak = []
        for k in keys:
            t, rec = P(k), storm["fc"][k]
            if "pw" not in rec:
                continue
            L = predicted(rec, leads, "arrival")
            if L is not None and L <= 60:
                T = t + timedelta(minutes=L)
                after = [tr.get(T + j * FIVE) for j in range(-3, 7)]
                after = [x for x in after if x is not None]
                if after and max(after) < WET:
                    fa += 1; streak.append(t)
                    nxt = [x for x in keys if t < P(x) <= T]
                    if any(predicted(storm["fc"][x], leads, "arrival") is None for x in nxt):
                        withdrawn += 1
            # all-clear: wet in the last 30 min (or now), and the forecast says dry for the next 60 min
            recent = [tr.get(t - j * FIVE) for j in range(0, 7)]
            recent = [x for x in recent if x is not None]
            if recent and max(recent) >= WET and all(p < P_YES for p in rec["pw"][1:13]):
                fut = [tr.get(t + j * FIVE) for j in range(1, 13)]
                fut = [x for x in fut if x is not None]
                if len(fut) >= 10:
                    ac += 1
                    bad = any((tr.get(t + j * FIVE) or 0) >= WET and (tr.get(t + (j + 1) * FIVE) or 0) >= WET
                              for j in range(1, 12))   # rain back for at least two 5-min steps
                    ac_bad += bad
                    first_wet = next((j for j in range(1, 13) if (tr.get(t + j * FIVE) or 0) >= WET), None)
                    if first_wet:
                        ac_by_lead[(first_wet * 5 - 1) // 15][0] += 1
    lines.append(f"- Forecasts (any issue) that put rain at the block within 60 min when none came within 15 min of "
                 f"that time and for 30 min after: **{fa}** issue times. In {withdrawn} of them a later issue withdrew "
                 "the arrival before the predicted time.")
    lines.append(f"- All-clears (rain in the last 30 min, forecast dry for the next 60 min): **{ac}** issue times; "
                 f"**{ac_bad}** were premature (rain returned within the hour for at least 10 min"
                 f"{'' if not ac else f', {ac_bad / ac:.0%}'}).")
    if ac_bad:
        lines.append("  When premature, rain returned after: " + ", ".join(
            f"{15 * b}–{15 * b + 15} min: {v[0]}" for b, v in sorted(ac_by_lead.items())))
    lines.append("")
    return per


def refresh(S, per, lines, lag_iem_s):
    lines.append("## 3. Five- versus fifteen-minute refresh\n")
    lag = st.median(lag_iem_s) if lag_iem_s else 300
    lines.append(f"Publication time of a forecast made from frame t = when the first scheduled run after the frame is "
                 f"available picks it up, plus processing. Measured: IEM N0Q frame published a median {lag / 60:.1f} min "
                 f"after its valid time (n={len(lag_iem_s)}); radar fetched {FETCH_AFTER_START_S} s and the page deployed "
                 f"{DEPLOY_AFTER_START_S} s after a run starts (median of 25 runs, Dec 27). Runs every 15 min (as now) or "
                 "every 5 min, at a uniformly random phase. Lead = published time before the observed event (negative "
                 "= after it).\n")
    import random
    rnd = random.Random(7)
    res = {}
    for every in (5, 15):
        for kind, rows in per.items():
            out = []
            for name, T, first, stable in rows:
                storm = S["storms"][name]
                frames = sorted(P(k) for k in storm["fc"])
                for _ in range(20):                     # random run phases
                    ph = rnd.uniform(0, every * 60)
                    runs = []                           # (publication time, agrees)
                    r = T - timedelta(minutes=150) + timedelta(seconds=ph)
                    while r <= T + timedelta(minutes=45):
                        fetch_t = r + timedelta(seconds=FETCH_AFTER_START_S)
                        avail = [f for f in frames if f <= fetch_t and f + timedelta(seconds=lag) <= fetch_t]  # production takes the newest label at or before now
                        if avail:
                            f = avail[-1]
                            runs.append((r + timedelta(seconds=DEPLOY_AFTER_START_S),
                                         agrees(storm["fc"][f.isoformat()], f, T, kind, S["leads_min"])))
                        r += timedelta(minutes=every)
                    # communicated = start of the final unbroken run of agreeing publications that reaches the
                    # event; if the event was not foreseen, the first agreeing publication after it
                    best = None
                    for pt, ok in runs:
                        if pt > T:
                            if best is None and ok:
                                best = pt
                            if best is not None:
                                break
                            continue
                        best = (best or pt) if ok else None
                    if best is None:
                        continue
                    out.append((T - best).total_seconds() / 60)
            res[(every, kind)] = out
    lines.append("| event | n | 15-min refresh: median lead (min) | 5-min refresh: median lead (min) | gain (min) | events communicated before they happened: 15 / 5 |")
    lines.append("|---|---|---|---|---|---|")
    for kind in per:
        a, b = res[(15, kind)], res[(5, kind)]
        if not a:
            continue
        n = len(per[kind])
        lines.append(f"| {kind} | {n} | {st.median(a):.1f} | {st.median(b):.1f} | {st.median(b) - st.median(a):.1f} | "
                     f"{sum(x > 0 for x in a) / len(a):.0%} / {sum(x > 0 for x in b) / len(b):.0%} |")
    lines.append("\nEach event is simulated at 20 random run phases; n counts events. The page polls every 5 min while "
                 "open (and on opening), so a reader sees an update up to 5 min after publication, at either cadence.\n")


def reconstruct(S, name, lines, a=None, b=None):
    storm = S["storms"].get(name)
    if not storm:
        lines.append(f"## 4. {name}: not in the data\n"); return
    tr, E = events(storm)
    leads = S["leads_min"]
    lines.append(f"## 4. {name}, issue by issue\n")
    lines.append("Truth (MRMS at the block, 15-min mean, in/h) and what each 5-minute issue said: P(wet) at 15/30/60/90 "
                 "min, the predicted arrival or end, and the motion used. Rows every 15 min are the ones today's "
                 "cadence could have published (phase :00).\n")
    lines.append("| frame (PST) | truth now | P(wet) +15 / +30 / +60 / +90 | predicts | motion |")
    lines.append("|---|---|---|---|---|")
    for k in sorted(storm["fc"]):
        t = P(k)
        if a and t < a or b and t > b:
            continue
        rec = storm["fc"][k]
        if "pw" not in rec:
            lines.append(f"| {pst(t)} | {tr.get(t)} | no extrapolation | | {rec['m']} |"); continue
        pw = rec["pw"]
        g = lambda L: pw[leads.index(L)]  # noqa: E731
        arr, end = predicted(rec, leads, "arrival"), predicted(rec, leads, "cessation")
        what = f"rain from {pst(t + timedelta(minutes=arr)).split(' ', 1)[1]}" if arr is not None else \
            f"dry from {pst(t + timedelta(minutes=end)).split(' ', 1)[1]}" if end is not None else ""
        m = rec["m"]
        mv = f"{m[1]} {m[2]}, {m[3]:.0f} km/h toward {m[4]}°" if m[0] else "unknown"
        mark = "**" if t.minute % 15 == 0 else ""
        tv = tr.get(t)
        lines.append(f"| {mark}{pst(t)}{mark} | {'' if tv is None else f'{tv:.2f}'} | {g(15):.2f} / {g(30):.2f} / "
                     f"{g(60):.2f} / {g(90):.2f} | {what} | {mv} |")
    lines.append("\nObserved transitions: " + "; ".join(
        f"{k}: " + ", ".join(pst(x) if not isinstance(x, tuple) else f"{pst(x[0])}–{pst(x[1]).split(' ', 1)[1]}" for x in v)
        for k, v in E.items() if v) + "\n")


def main():
    global P_YES
    study, fdir, out = sys.argv[1], sys.argv[2], sys.argv[3]
    if "--p" in sys.argv:
        P_YES = float(sys.argv[sys.argv.index("--p") + 1])
    S, fc_arch = load(study, fdir)
    lags = [x for s in S["storms"].values() for x in s.get("n0q_lag_s", []) if -600 < x < 3600]
    lines = [f"# Radar and nowcasting research: findings (read-only), decision threshold P >= {P_YES}\n",
             f"Storms: {', '.join(f'{n} ({s['frames']}/{s['frames_expected']} frames, {s['mrms']} MRMS)' for n, s in S['storms'].items())}.\n"]
    lead_skill(S, fc_arch, lines)
    per = transitions(S, lines, lags)
    refresh(S, per, lines, lags)
    if lags:
        lags.sort()
        lines.append(f"IEM N0Q file time minus label time (negative = written before its label): median {st.median(lags) / 60:.1f} min, 90th percentile "
                     f"{lags[int(0.9 * len(lags))] / 60:.1f} min, n={len(lags)}.\n")
    if "--dec26" in sys.argv:
        reconstruct(S, "Dec 26", lines, datetime(2026, 12, 26, 17, tzinfo=UTC), datetime(2026, 12, 26, 23, tzinfo=UTC))
    Path(out).write_text("\n".join(lines))


if __name__ == "__main__":
    main()
