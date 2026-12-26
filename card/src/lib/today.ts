import type { Scenario } from '../types';
import { isUnknown, knownUntil } from './rules';
import { coarseAt, hourClass, intervalAt, hourLabel, hourlyIcon, tenths, clockOf, isNowAt, fullDay, dayIndexAt, eventHero, floodStorm, fmtAmount, localHour, nowAt, nowNext, propertyStorm, sevAt, stormAdvisory, stormRounds, type EventHero } from './derive';

/**
 * Today First (PR B). The homepage is composed from one forecast state: every piece here reads the same derivations
 * as the hero (eventHero / nowNext, storms, the timeline's rungs, the engine's rain blocks), so the hero, the timeline,
 * the hourly values and the guidance cannot reach different conclusions. Nothing here changes a forecast value.
 */

/** Hours the Today timeline and the Going outside call cover: from now, a full day ahead (so an evening visit still
 *  sees the night), cut where the forecast ends. */
export const TODAY_H = 24;
export const todayRange = (s: Scenario) => {
  const a = nowAt(s);
  return { from: a, to: Math.max(a, Math.min(a + TODAY_H, knownUntil(s) >= 72 ? a + TODAY_H : knownUntil(s))) };
};

/* ---------- Going outside: Usual clothes / Rain jacket / Rain boots ---------- */
export interface OutsideWindow { level: 1 | 2; label: string; start: number; end: number; again: boolean; detail: string }
/** `level` and `label` are the highest rung in the six hours, as before. `windows` (Dec 26) lists every stretch at Rain
 *  jacket or Rain boots in time order, only when there is more than one; `detail` then covers the highest rung's. */
export interface GoingOutside { level: 0 | 1 | 2 | 'heat'; label: string; detail: string | null; windows?: OutsideWindow[] }
// the established protection ladder's own names (DECISIONS: Rain jacket, Rain boots), never a generic "Rain gear"
// (Nov 30); Sandbags is property protection (Street flood risk), so a Sandbags hour reads Rain boots here
const OUTSIDE = ['Usual clothes', 'Rain jacket', 'Rain boots'] as const;
/** The decision horizon for what to wear or bring (Nov 30): the next six hours, cut where the forecast ends. */
export const OUTSIDE_H = 6;
export const outsideRange = (s: Scenario) => {
  const a = nowAt(s);
  return { from: a, to: Math.max(a, Math.min(a + OUTSIDE_H, knownUntil(s))) };
};

/** One clothing call for the next six hours: the highest gear rung in that window (existing thresholds), and when it
 *  applies, clipped to the window. Needed now: "Now until 3 PM", or "From now" when it lasts past the window. Needed
 *  later: "From 3 PM today", or "3–5 PM today" when it also ends inside the window. Heat is unchanged.
 *
 *  Native resolution (calc 0.29):
 *  - Rain jacket follows the engine's `protection` entry for this hour: the chance of meeting measurable rain anywhere
 *    in the six hours (pInside / pTouching, existing threshold). Rain boots keeps its rate test (the timeline's rung).
 *  - Clock times come only from hourly-resolved hours (radar). A model period's boundary is not an onset or an end:
 *    a rung that rests on model periods wholly inside the window reads "Sometime between 1 and 4 PM" ("Sometime
 *    before 4 PM" when the period starts now; "Sometime after 10 PM" when likely periods also run past the window's
 *    end); one that rests on periods only partly inside the window, or on several
 *    together, reads "Timing uncertain" ("Timing uncertain, not before 4 PM" when rain cannot begin earlier). Nothing
 *    is claimed past the six hours.
 *  Cards without `protection` (older cards, fixtures) keep the hour-by-hour rule. */
export function goingOutside(s: Scenario): GoingOutside {
  const g = outsideCall(s);
  // the call rests on the window as a whole (partial periods, or several together): no stretch can be told apart
  const pr = s.protection?.find(p => p.fromHour === outsideRange(s).from);
  if (g.level === 'heat' || !g.level || (g.level === 1 && pr?.rainJacket === 'touching')) return g;
  const windows = outsideWindows(s);
  if (windows.length < 2) return g;
  const same = windows.filter(w => w.level === g.level).map(w => w.detail);
  return { ...g, detail: same.map((d, i) => i ? `again ${d[0].toLowerCase()}${d.slice(1)}` : d).join(', then '), windows };
}

/** The rung an hour asks for, by the same tests as the call itself: the timeline's rung for hourly hours and for Rain
 *  boots; measurable rain likely at some time in the period for a Rain jacket in a model period. */
function outsideRung(s: Scenario, h: number): 0 | 1 | 2 {
  const sev = Math.min(sevAt(s, h), 2) as 0 | 1 | 2, iv = coarseAt(s, h) ? intervalAt(s, h) : null;
  return sev === 2 || !iv ? sev : iv.occurrenceClass === 'measurable' ? 1 : 0;
}

/** Every stretch of the six hours that asks for a Rain jacket or Rain boots, split wherever the rung changes (Dec 26).
 *  Clock times follow the rules above: from hourly hours only. A stretch resting on model periods says when it may
 *  fall ("Sometime between …"), never that rain, or heavy rain, lasts through it. */
export function outsideWindows(s: Scenario): OutsideWindow[] {
  const { from, to } = outsideRange(s), out: OutsideWindow[] = [];
  for (let a = from; a < to;) {
    const level = outsideRung(s, a);
    let b = a + 1;
    while (b < to && outsideRung(s, b) === level) b++;
    if (level) out.push({ level, label: OUTSIDE[level], start: a, end: b, again: out.some(w => w.level === level), detail: stretchTiming(s, a, b, from, to, out.length ? a === from : isNowAt(s, a)) });
    a = b;
  }
  return out;
}

/** `now`: only the first stretch may count the coming hour as now (NOW_H), so no two lines both say "now". */
function stretchTiming(s: Scenario, a: number, b: number, from: number, to: number, now: boolean): string {
  const range = (x: string) => { const k = x.indexOf('–'); return k < 0 ? x : `${x.slice(0, k)} and ${x.slice(k + 1)}`; };
  if (!coarseAt(s, a)) {
    let c = a; while (c < b && !coarseAt(s, c)) c++;                    // the hourly part
    if (c >= to) return now ? 'From now' : `From ${clockOf(s, a)}`;     // nothing is said past the six hours
    // hourly to its end, or handing over to a higher rung: clock times
    if (c === b && (!coarseAt(s, b) || (b < to && outsideRung(s, b) > outsideRung(s, a)))) return now ? `Now until ${clockOf(s, b)}` : clockRange(s, a, b);
    // the hours after it are a model period: its edge is a bound, not an end
    const start = now ? 'From now' : `From ${clockOf(s, a)}`;
    return c === b ? `${start} until at least ${clockOf(s, b)}` : b >= to ? start : `${start}, possibly until ${clockOf(s, b)}`;
  }
  const past = b >= to && (intervalAt(s, b - 1)?.endHour ?? b) > to;
  if (a <= from) return past || b >= to ? 'Timing uncertain' : `Sometime before ${clockOf(s, b)}`;
  return past ? `Sometime after ${clockOf(s, a)}` : `Sometime between ${range(clockRange(s, a, b))}`;
}

/** The one call for the six hours (see above), before its separate stretches are listed. */
function outsideCall(s: Scenario): GoingOutside {
  if (s.hazard === 'heat') {
    const n = nowNext(s);
    if (s.alert) return { level: 'heat', label: 'Limit time outside in the heat', detail: n?.action?.text ?? s.alert.actionTitle };
    return { level: 0, label: OUTSIDE[0], detail: null };
  }
  const { from, to } = outsideRange(s);
  const pr = s.protection?.find(p => p.fromHour === from) ?? null;
  let top = 0;
  for (let h = from; h < to; h++) top = Math.max(top, sevAt(s, h));
  let level = Math.min(top, 2) as 0 | 1 | 2;
  if (pr && level < 2) level = pr.rainJacket ? 1 : 0;      // the window's chance replaces the hours' for Rain jacket
  if (!level) return { level, label: OUTSIDE[0], detail: null };
  const res = { level, label: OUTSIDE[level] };
  // hourly-resolved hours at the rung: clock times as before, never past a model period's edge
  const hourly = (h: number) => !coarseAt(s, h) && Math.min(sevAt(s, h), 2) >= level;
  let a = from; while (a < to && !hourly(a)) a++;
  if (a < to) {
    let b = a; while (b < to && hourly(b)) b++;
    const open = b >= to || coarseAt(s, b);
    const detail = isNowAt(s, a) ? (open ? 'From now' : `Now until ${clockOf(s, b)}`)
      : open ? `From ${atDay(s, a)}` : windowPhrase(s, a, b);
    return { ...res, detail };
  }
  // model periods that establish the rung: Rain jacket, measurable rain likely at some time in the period
  // (occurrence); Rain boots, a heavy average rate (the timeline's rung)
  const est: [number, number][] = [];
  for (let h = from; h < to; h++) {
    const iv = intervalAt(s, h);
    if (!iv || !coarseAt(s, h) || est.some(([x]) => x === iv.startHour)) continue;
    const ok = level === 1 ? iv.occurrenceClass === 'measurable' : Math.min(sevAt(s, h), 2) >= 2;
    if (ok) est.push([iv.startHour, iv.endHour]);
  }
  const inside = est.filter(([x, y]) => x >= from && y <= to), late = est.some(([x, y]) => x >= from && x < to && y > to);
  // periods inside the window establish the call, and more are likely past its end: a bound, not an onset or an end
  if (inside.length && late && est.every(([x]) => x >= from) && !(pr && level === 1 && pr.rainJacket === 'touching')) {
    const A = Math.min(...inside.map(([x]) => x));
    if (A > from) return { ...res, detail: `Sometime after ${clockOf(s, A)}` };
  }
  const partial = est.some(([x, y]) => x < from || y > to);
  if (!est.length || partial || (pr && level === 1 && pr.rainJacket === 'touching')) {
    const starts = (pr?.partialIntervals ?? []).map(([x]) => x).filter(x => x > from && x < to);
    const later = (pr?.insideIntervals.length ?? 0) === 0 && (pr?.partialIntervals ?? []).every(([x]) => x > from) && starts.length > 0;
    return { ...res, detail: later ? `Timing uncertain, not before ${clockOf(s, Math.min(...starts))}` : 'Timing uncertain' };
  }
  const A = Math.min(...est.map(([x]) => x)), B = Math.max(...est.map(([, y]) => y));
  if (A <= from) return { ...res, detail: `Sometime before ${clockOf(s, B)}` };
  const r = clockRange(s, A, B), k = r.indexOf('–');      // within six hours: clock times say which day
  return { ...res, detail: `Sometime between ${r.slice(0, k)} and ${r.slice(k + 1)}` };
}

/* ---------- Property flooding: No elevated signal / Potential localized flooding / Validated preparation ---------- */
/** Rainwatch's own local signal only (#51, Dec 1 2026). Official NWS flood products are a separate signal, shown with
 *  their own source, times and urgency in the NWS module (officialAlerts), never here and never as a local state. */
export interface PropertyFlood {
  /** none: no elevated signal · potential: a model signal, not validated here (preparation is conditional, never an
   *  instruction for this address) · validated: the local flood level is validated at this address and likely reached. */
  state: 'none' | 'potential' | 'validated';
  label: string; source: string | null; action: string | null; caveat: string | null;
  evidence: { label: string; value: string }[];
}
/** Only for an address with a flood site (flood levels in the evidence, or a flood-hazard card). */
export const hasFloodSite = (s: Scenario) => s.hazard === 'flood' || s.evidence?.pFlood !== undefined;

/** The panel says what the hero says: the hero's preparation line (an instruction only in action voice, otherwise
 *  conditional, #51), the same caveat and evidence. */
export function propertyFlood(s: Scenario, e: EventHero | null = eventHero(s)): PropertyFlood | null {
  if (!hasFloodSite(s)) return null;
  // the hero's own advisory when a storm leads it; otherwise the panel's storm (a transient burst the hero passes over)
  const ps = s.hazard === 'flood' ? propertyStorm(s) : null;
  const a = e?.kind === 'storm' ? e.advisory : ps ? stormAdvisory(s, ps) ?? undefined : undefined;
  const action = a?.action ?? null;
  if (!a || !action) return { state: 'none', label: 'No elevated signal', source: null, action: null, caveat: null, evidence: [] };
  // "risk" is the action voice: a flood level validated at this address and likely (stormVoice)
  if (a.risk && s.evidence?.floodValidated) return { state: 'validated', label: 'Localized flooding likely at this address', source: 'Rainwatch, validated local level', action, caveat: null, evidence: a.evidence };
  return { state: 'potential', label: 'Potential localized flooding', source: 'Rainwatch model signal · not an official warning',
           action, caveat: a.caveat ?? null, evidence: a.evidence };
}

/* ---------- Today timeline: rain at the resolution its source reports ---------- */
export type Src = 'radar' | 'model' | 'nws';
export interface TodayBar {
  /** The interval the amount covers: always the whole interval, never cut (an amount over 3 hours is drawn over 3 hours). */
  start: number; end: number;
  /** The whole interval the amount covers, when it starts earlier than the bar: a model total whose first hours are
   *  already shown by radar. The bar is drawn from where radar ends; the amount still covers the whole interval. */
  coversFrom: number | null;
  in: number; src: Src; res: number;
  kind: 'dry' | 'trace' | 'rain'; intensity: 0 | 1 | 2 | 3;
}
export interface TodayTimeline {
  /** Window edges, on interval boundaries; `now` may sit inside the first interval (an aged card). */
  from: number; to: number; now: number;
  /** When the window skips a dry stretch from now: the hour the rain starts (the window opens one interval before). */
  dryUntil: number | null;
  bars: TodayBar[];
  /** The heavy period of the storm the hero is about (same storm, same hours); null without one. */
  heavy: { start: number; end: number } | null;
  sources: { src: Src; start: number; end: number; res: number }[];
  ticks: { at: number; text: string; bold: boolean; day?: string | null }[];
}
const SRC_OF = (b: { src?: Src; res: number }): Src => b.src ?? (b.res === 6 ? 'nws' : 'model');
/** A dry lead-in at least this long is skipped (the window opens one interval before the rain), to give the rain room. */
export const DRY_SKIP_H = 6;

export function todayTimeline(s: Scenario): TodayTimeline | null {
  if (!s.rainBlocks || s.hazard === 'heat') return null;
  const now = nowAt(s), r = todayRange(s);
  if (r.to - now < 3) return null;
  const whole = s.rainBlocks.map(b => ({ start: b.blockStartHour ?? b.startHour, end: b.blockEndHour ?? b.endHour, b }))
    .filter(x => x.end > now && !isUnknown(s, Math.max(now, x.start)));
  const firstWet = whole.find(x => x.b.in >= 0.01 && x.start < r.to);
  if (!firstWet) return null;                                       // no rain worth a bar in the next day
  let i0 = 0, dryUntil: number | null = null;
  const k = whole.indexOf(firstWet);
  if (firstWet.start - now >= DRY_SKIP_H && k > 0) { i0 = k - 1; dryUntil = firstWet.start; }
  const from = whole[i0].start, span = r.to - now;
  const bars: TodayBar[] = [];
  for (const x of whole.slice(i0)) {
    if (x.start >= from + span) break;                            // whole intervals only: the window ends on an edge
    if ([...Array(x.end - x.start).keys()].some(j => isUnknown(s, x.start + j) && x.start + j >= now)) break;
    // the category is the existing intensity (rainHours) over the interval; it never comes from the amount
    const intensity = (s.rainHours ?? []).filter(q => q.startHour < x.end && x.start < q.endHour).reduce((m: number, q) => Math.max(m, q.intensity), 0);
    const kind = x.b.in >= 0.01 ? 'rain' : x.b.in > 0 ? 'trace' : 'dry';
    // a model interval that began under radar hours is drawn after them (never over them); its amount keeps its whole span
    const prev = bars[bars.length - 1], start = prev && prev.end > x.start ? prev.end : x.start;
    if (start >= x.end) continue;
    bars.push({ start, end: x.end, coversFrom: start > x.start ? x.start : null, in: x.b.in, src: SRC_OF(x.b), res: x.b.res, kind, intensity: kind === 'rain' ? Math.max(1, intensity) as 1 | 2 | 3 : 0 });
  }
  const to = bars[bars.length - 1].end;
  const sources: TodayTimeline['sources'] = [];
  for (const b of bars) {
    const last = sources[sources.length - 1];
    if (last && last.src === b.src && last.res === b.res) last.end = b.end; else sources.push({ src: b.src, start: b.start, end: b.end, res: b.res });
  }
  const e = eventHero(s), st = e?.kind === 'storm' ? floodStorm(s) : null;
  // the heavy period, widened to the whole intervals it touches: the outline never cuts a 3-hour bar in two
  // an interval counts when at least half of it lies in the heavy period, so a mostly-light edge interval is not
  // outlined as "heaviest" (Nov 18: the 1–4 AM block touches the 3 AM start of the heavy period by one hour)
  const inHeavy = (b: TodayBar) => Math.min(b.end, st!.heavy!.end) - Math.max(b.start, st!.heavy!.start) >= (b.end - b.start) / 2;
  const hv = st?.heavy && st.heavy.end > from && st.heavy.start < to ? bars.filter(inHeavy) : [];
  const heavy = hv.length ? { start: hv[0].start, end: hv[hv.length - 1].end } : null;
  // ticks: interval edges about every 6 hours from the window's start (the model grid need not meet local 6 AM / noon);
  // the first tick after midnight names its day; a label too near the right edge is dropped rather than clipped
  const edges = [...new Set(bars.flatMap(b => [b.start, b.end]))].sort((p, q) => p - q);
  const ticks: TodayTimeline['ticks'] = [{ at: from, text: from <= now && now - from < 1 ? 'Now' : clockOf(s, from), bold: false }];
  let day = dayIndexAt(s, from);
  for (const h of edges) {
    if (h - ticks[ticks.length - 1].at < 6 || to - h < 3) continue;
    const d = dayIndexAt(s, h), newDay = d !== day; day = d;
    ticks.push({ at: h, text: clockOf(s, h), bold: newDay, day: newDay ? dayName(s, h) : null });
  }
  return { from, to, now, dryUntil, bars, heavy, sources, ticks };
}
function dayName(s: Scenario, h: number) {
  // calendar arithmetic, not the card's day rows: an alert can end after the last day the card covers (or have started
  // before its first), where the row lookup finds no day (-1) and the name came out "undefined" (Nov 22 fix)
  const i = Math.floor((s.startHourLocal + h) / 24);
  return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][(((dowOf(s.startDay) + i) % 7) + 7) % 7];
}
const dowOf = (d: string) => ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(d);

/** One line: which source covers which hours, and that each amount is for its own interval. */
export function sourcesCaption(t: TodayTimeline): string {
  const what = (x: TodayTimeline['sources'][number]) => x.src === 'radar' ? 'radar, hour by hour' : x.src === 'nws' ? 'National Weather Service 6-hour totals' : x.res === 1 ? 'model runs, hour by hour' : `${x.res}-hour model totals`;
  const merged = t.sources.filter((x, i) => i === 0 || x.src !== t.sources[i - 1].src || x.res !== t.sources[i - 1].res);
  const text = merged.map(what).join(', then ');
  const ov = t.bars.find(b => b.coversFrom !== null && b.kind === 'rain');
  return `Each bar is one forecast interval: ${text}. Amounts are for that interval alone and aren't added together.`
    + (ov ? ` The first model amount covers its whole 3-hour interval, including hours radar already shows; the two are separate estimates.` : '');
}
export const barAmount = (b: TodayBar) => b.kind === 'rain' ? fmtAmount(b.in) : b.kind === 'trace' ? 'Trace' : '';
/** "1 AM" today, "1 AM Wed" on a later day. */
export const hourText = (s: Scenario, h: number) => dayIndexAt(s, h) === 0 ? clockOf(s, h) : `${clockOf(s, h)} ${dayName(s, h)}`;

/** The rainfall timeline's lead line (v0.27), from the engine's hourly states only (rainSignals):
 *   "Showers possible 11 AM–1 PM, then dry until 1 AM Fri"  the current or next hour is possible; the run of possible
 *        hours, then (when the dry stretch after it lasts DRY_SKIP_H or more and ends in possible or measurable rain) its end
 *   "Dry until 1 AM Fri"  the engine's dryUntilHour, at least DRY_SKIP_H away (as before)
 *  Neither when measurable rain starts within DRY_SKIP_H: storm guidance stays as it was.
 *  Whole hours only: the range is the classified hours, never minutes. Cards without rainSignals keep the old rule. */
export function nearTermLead(s: Scenario, t: TodayTimeline): string | null {
  const rs = s.rainSignals;
  if (!rs) return t.dryUntil !== null ? `Dry until ${hourText(s, t.dryUntil)}` : null;
  const st = (h: number) => rs.hours[h]?.state, now = nowAt(s);
  // measurable rain inside the lead window: the timeline and the rain guidance already say what is coming (unchanged)
  if ([...Array(DRY_SKIP_H).keys()].some(k => st(now + k) === 'measurable')) return null;
  const a = [now, now + 1].find(h => st(h) === 'possible');
  if (a !== undefined) {
    let b = a; while (st(b) === 'possible') b++;
    let T = b; while (st(T) === 'dry') T++;
    const then = T - b >= DRY_SKIP_H && (st(T) === 'possible' || st(T) === 'measurable');
    return `Showers possible ${clockRange(s, a, b)}${then ? `, then dry until ${hourText(s, T)}` : ''}`;
  }
  const T = rs.dryUntilHour;
  return T !== null && st(now) === 'dry' && T - now >= DRY_SKIP_H ? `Dry until ${hourText(s, T)}` : null;
}

/** A time with its day: "2 PM today", "9 PM Friday", "midnight Thursday"→ "12 AM Thursday". */
const atDay = (s: Scenario, h: number) => `${clockOf(s, h)} ${dayIndexAt(s, h) === 0 ? 'today' : fullDay[dayName(s, h)]}`;
/** "3–10 AM", "11 AM–1 PM": a clock range on one day (end exclusive, as everywhere on the card). */
export function clockRange(s: Scenario, a: number, b: number) {
  const x = clockOf(s, a), y = clockOf(s, b), [xn, xm] = x.split(' '), [, ym] = y.split(' ');
  return xm === ym && localHour(s, a) < localHour(s, b) ? `${xn}–${y}` : `${x}–${y}`;
}
/** An action window in words, by shape:
 *   now, same day      "Now until 1 PM"            later today   "11 AM–1 PM today"
 *   another single day "Wednesday 3–10 AM"         across days   "2 PM today until 9 PM Friday"
 *   past the forecast  "From 2 PM today, through the end of the forecast" */
export function windowPhrase(s: Scenario, a: number, b: number): string {
  if (isUnknown(s, b) || b >= 72) return `From ${isNowAt(s, a) ? 'now' : atDay(s, a)}, through the end of the forecast`;
  const sameDay = dayIndexAt(s, a) === dayIndexAt(s, b - 1) && (dayIndexAt(s, a) === dayIndexAt(s, b) || localHour(s, b) === 0);
  if (isNowAt(s, a)) return `Now until ${sameDay && dayIndexAt(s, a) === 0 ? clockOf(s, b) : atDay(s, b)}`;
  if (sameDay) return dayIndexAt(s, a) === 0 ? `${clockRange(s, a, b)} today` : `${fullDay[dayName(s, a)]} ${clockRange(s, a, b)}`;
  return `${atDay(s, a)} until ${atDay(s, b)}`;
}

/* ---------- Option B (docs/spec-rainfall-timeline.md) ---------- */
export const INTENSITY_NAME = ['', 'Light', 'Moderate', 'Heavy'] as const;
/** The card's intensity scale (engine shading.intensity): three tiers. The evidence page's 0.50"/h "very heavy" is a
 *  method note there, not a card category, so the legend shows these three (verified 2026-11-19). */
export const INTENSITY_LEGEND = [
  { level: 1, name: 'Light', range: 'under 0.10"/h' },
  { level: 2, name: 'Moderate', range: '0.10–0.20"/h' },
  { level: 3, name: 'Heavy', range: '0.20"/h and up' },
] as const;
export const SRC_LABEL: Record<Src, string> = { radar: 'Radar nowcast', model: 'Model forecast', nws: 'National Weather Service' };

/** Bars that can be selected: rain, and not a model total shortened by radar hours (its amount is stated in words). */
export const eligibleBars = (t: TodayTimeline) => t.bars.filter(b => b.kind === 'rain' && b.coversFrom === null);
/** Initial selection: the heaviest eligible interval (intensity, then amount, then the earlier one). This drives the
 *  detail card only; the heaviest PERIOD (annotation, outline) comes from the storm rule and may differ. */
export function initialSelection(t: TodayTimeline): TodayBar | null {
  return eligibleBars(t).reduce<TodayBar | null>((best, b) => !best || b.intensity > best.intensity
    || (b.intensity === best.intensity && b.in > best.in) ? b : best, null);
}
/** The engine's rain event hours: its timeline intervals, i.e. the hours at "Umbrella or jacket" or higher that make
 *  hazard 'rain' or 'flood' (the same stretches as rainTotals' startHour/endHour). Empty without a rain event. */
export function rainEventHours(s: Scenario): { start: number; end: number }[] {
  if (!rainEventExpected(s)) return [];
  return (s.timeline?.intervals ?? []).filter(iv => iv.severity > 0).map(iv => ({ start: iv.startHour, end: iv.endHour }));
}
/** The default selection belongs to the rain event: the existing priority (initialSelection), applied only to eligible
 *  intervals whose hours overlap the engine's event hours. None when no eligible interval covers the event (e.g. its
 *  only interval is a radar-shortened model block), and none without a rain event. No rainfall threshold here. */
export function defaultSelection(s: Scenario, t: TodayTimeline): TodayBar | null {
  const ev = rainEventHours(s);
  const inEvent = (b: TodayBar) => ev.some(e => b.start < e.end && e.start < b.end);
  return initialSelection({ ...t, bars: eligibleBars(t).filter(inEvent) });
}
/** "1–4 AM Thursday" (today's intervals say "today"). */
export function intervalName(s: Scenario, b: { start: number; end: number }) {
  const i = dayIndexAt(s, b.start);
  const r = clockRange(s, b.start, b.end);
  return `${r[0].toUpperCase()}${r.slice(1)} ${i === 0 ? 'today' : fullDay[dayName(s, b.start)]}`;   // "Noon–3 PM today"
}
export function intervalDetail(s: Scenario, b: TodayBar) {
  const h = b.end - b.start;
  return { title: intervalName(s, b), amount: `${barAmount(b)} over ${h === 1 ? '1 hour' : `${h} hours`}`,
           source: SRC_LABEL[b.src], intensity: `${INTENSITY_NAME[b.intensity]} rain` };
}
/** The heaviest-period annotation, from the storm rule (t.heavy, whole intervals mostly inside it). */
export function heaviestNote(s: Scenario, t: TodayTimeline): string | null {
  if (!t.heavy) return null;
  const n = t.bars.filter(b => b.start >= t.heavy!.start && b.end <= t.heavy!.end).length;
  // the hero's own test for "heavy rain now" (the storm's heavy period, not the widened intervals), so the two never disagree
  const st = floodStorm(s), rounds = st ? stormRounds(s, st) : null;
  // rounds that can't be ranked are listed, none called the heaviest (Dec 26)
  if (rounds && rounds.others.length && !rounds.heaviest) {
    const w = (r: { start: number; end: number }) => isNowAt(s, r.start) ? `now until about ${hourText(s, r.end)}` : `about ${clockRange(s, r.start, r.end)}${dayIndexAt(s, r.start) ? ` ${fullDay[dayName(s, r.start)]}` : ''}`;
    return `Heavy rain possible ${rounds.all.map(w).join(', and ')}.`;
  }
  if ((st?.heavy && isNowAt(s, st.heavy.start)) || t.heavy.start <= t.now) return `Heaviest rain is underway, through about ${hourText(s, t.heavy.end)}${n > 1 ? ` (${n === 2 ? 'two' : n === 3 ? 'three' : n} intervals)` : ''}.`;
  const span = t.heavy.start <= t.now ? `now through about ${hourText(s, t.heavy.end)}` : `about ${clockRange(s, t.heavy.start, t.heavy.end)}${dayIndexAt(s, t.heavy.start) ? ` ${fullDay[dayName(s, t.heavy.start)]}` : ''}`;
  return `Heaviest rain expected ${span}${n > 1 ? ` (${n === 2 ? 'two' : n === 3 ? 'three' : n} intervals)` : ''}.`;
}

/** The hours the hero's storm total covers: the one rainTotals stretch inside the hero storm (stormFigure's rule). */
export function stormTotalWindow(s: Scenario): { from: number; to: number; inches: number } | null {
  const e = eventHero(s), st = e?.kind === 'storm' ? floodStorm(s) : null;
  if (!st) return null;
  const inside = (s.rainTotals ?? []).filter(x => x.startHour < st.end && st.start < x.endHour);
  if (inside.length !== 1) return null;
  const x = inside[0];
  return { from: x.fromHour ?? x.startHour, to: x.toHour ?? x.endHour, inches: x.medianIn };
}
/** Looking ahead: a day whose hours overlap the storm total's window is labelled as included in it. */
export function dayInStormTotal(s: Scenario, dayIndex: number): string | null {
  const w = stormTotalWindow(s);
  if (!w || dayIndex < 1) return null;
  const start = 24 - s.startHourLocal + (dayIndex - 1) * 24, end = start + 24;
  return start < w.to && w.from < end ? `Included in ${tenths(w.inches)}" storm total` : null;
}

/** "Wed 12 AM": weekday and clock time, always explicit (no "midnight", "noon" or "today"). */
export function dayClock(s: Scenario, h: number) {
  const L = localHour(s, h), c = `${L % 12 === 0 ? 12 : L % 12} ${L < 12 ? 'AM' : 'PM'}`;
  return `${dayName(s, h)} ${c}`;
}

/* ---------- Official NWS alerts (Nov 19): issued by the National Weather Service, shown apart from Rainwatch's signals ---------- */
export type AlertKind = 'warning' | 'watch' | 'advisory' | 'statement' | 'other';
export interface OfficialAlert { event: string; kind: AlertKind; when: string; now: boolean; url?: string; severity?: string }
/** The NWS product type, from the event name's own last word (never inferred from severity). */
export const alertKind = (event: string): AlertKind => /Warning$/.test(event) ? 'warning' : /Watch$/.test(event) ? 'watch'
  : /Advisory$/.test(event) ? 'advisory' : /Statement$/.test(event) ? 'statement' : 'other';
/** Every NWS alert in force or coming within the card's range, flood products included (#51, Dec 1 2026: official
 *  authority is its own signal, shown here with its source, times and urgency; Street flood risk is Rainwatch's local
 *  signal only). An alert whose time has passed on an aged card is dropped (its end is the engine's clipped endHour).
 *  Wording is the alert's own event name; times from its own NWS record (ends, else expires: "Expires …");
 *  "Until further notice" only when NWS gave no end or expiry time. */
export function officialAlerts(s: Scenario): OfficialAlert[] {
  return (s.evidence?.alerts ?? []).filter(a => a.open || a.endHour > nowAt(s)).map(a => {
    const now = a.startHour <= nowAt(s) + 0.5;
    // times from the alert's own NWS record (Nov 22); endHour is clipped to the card's window and is only a fallback
    // for cards built before the record's times were passed through
    const end = a.endsText ? `until ${a.endsText}` : a.expiresText ? `expires ${a.expiresText}`
      : a.open ? 'until further notice' : `until ${hourText(s, a.endHour)}`;
    const when = now ? `${end[0].toUpperCase()}${end.slice(1)}` : `From ${a.onsetText ?? hourText(s, a.startHour)} ${end}`;
    return { event: a.event, kind: alertKind(a.event), now, when, ...(a.url ? { url: a.url } : {}), ...(a.severity ? { severity: a.severity } : {}) };
  });
}
const KIND_ORDER: AlertKind[] = ['warning', 'watch', 'advisory', 'statement', 'other'];
const KIND_WORD: Record<AlertKind, [string, string]> = { warning: ['warning', 'warnings'], watch: ['watch', 'watches'],
  advisory: ['advisory', 'advisories'], statement: ['statement', 'statements'], other: ['alert', 'alerts'] };
/** Collapsed summary from the actual products: distinct events, counted by product type. One type: "2 weather
 *  advisories"; mixed: "1 warning · 2 advisories" (most serious first). Names keep the type word, so products of one hazard stay distinct:
 *  "Coastal flood warning · High surf warning · Coastal flood advisory". */
export function alertSummary(al: OfficialAlert[]): { label: string; names: string; top: AlertKind } | null {
  const events = [...new Map(al.map(a => [a.event, a.kind])).entries()];
  if (!events.length) return null;
  const counts = KIND_ORDER.map(k => [k, events.filter(([, kk]) => kk === k).length] as const).filter(([, n]) => n);
  const word = (k: AlertKind, n: number) => KIND_WORD[k][n === 1 ? 0 : 1];
  const label = counts.length === 1 ? `${counts[0][1]} weather ${word(counts[0][0], counts[0][1])}` : counts.map(([k, n]) => `${n} ${word(k, n)}`).join(' · ');
  const sorted = [...events].sort((x, y) => KIND_ORDER.indexOf(x[1]) - KIND_ORDER.indexOf(y[1]));
  const names = sorted.map(([e]) => e[0] + e.slice(1).toLowerCase()).join(' · ');   // full name, type word kept (Nov 22)
  return { label, names, top: counts[0][0] };
}

/* ---------- Radar vs models, next hours (Nov 19): the engine's existing comparison, in plain language ---------- */
/** A disagreement is worth a line when it changes a near-term decision: one source says rain and the other says dry,
 *  or both say rain but the larger amount reaches the Moderate tier for the period (0.10"), where gear changes.
 *  The comparison itself (0.02" wet test, 3x rule) is the engine's; this only decides whether to say it. */
export const DISAGREE_SHOW_IN = 0.10;
export function nearDisagreement(s: Scenario): string | null {
  const d = s.evidence?.nearDisagree;
  if (!d) return null;
  const h = `the next ${d.hours} hour${d.hours === 1 ? '' : 's'}`;
  if (d.kind === 'radar_only') return `Radar shows rain moving toward you in ${h}; the models don't have it.`;
  if (d.kind === 'models_only') return `The models expect rain in ${h}; radar shows none on the way yet.`;
  const hi = Math.max(d.radarIn ?? 0, d.modelsIn ?? 0);
  if (hi < DISAGREE_SHOW_IN) return null;
  return `Both show rain in ${h}, but not how much; amounts for these hours are less certain.`;
}

/** Looking ahead, a day the forecast only partly covers: name the hours with no data, so "Incomplete" is never read as dry. */
export function dayCoverage(s: Scenario, dayIndex: number): string | null {
  const start = dayIndex === 0 ? 0 : 24 - s.startHourLocal + (dayIndex - 1) * 24, end = dayIndex === 0 ? 24 - s.startHourLocal : start + 24;
  const gaps: [number, number][] = [];
  for (let h = start; h < end; h++) if (isUnknown(s, h)) {
    const g = gaps[gaps.length - 1];
    if (g && g[1] === h) g[1] = h + 1; else gaps.push([h, h + 1]);
  }
  if (!gaps.length) return null;
  if (gaps.length === 1 && gaps[0][0] === start && gaps[0][1] === end) return 'No forecast data for this day yet';
  return `No forecast data ${gaps.map(([a, b]) => clockRange(s, a, b)).join(' or ')}`;
}

/* ---------- Validation fixes (Nov 19) ---------- */
/** An interval's absolute identity: hours since the epoch at its start, in forecast-local wall time. Hour offsets are
 *  relative to each forecast's own start, so a selection kept as an offset points at a different time after the
 *  5-minute refresh; keeping it as this key does not. Fixtures without a startDate fall back to the offset. */
export function absHour(s: Scenario, h: number): number {
  if (!s.startDate) return h;
  const [y, m, d] = s.startDate.split('-').map(Number);
  return Date.UTC(y, m - 1, d) / 3.6e6 + s.startHourLocal + h;
}
/** The selected interval for this forecast: the one the reader chose if it still exists and is selectable, else the
 *  approved default (heaviest eligible). */
/** The engine's own classification: hazard 'rain' or 'flood' means at least one hour in the 72-hour outlook reaches
 *  its gear level ("Umbrella or jacket" or higher). 'none' is the "Dry" / "Only a slight chance of showers" card.
 *  The card adds no rainfall threshold of its own; only this decides whether an interval is selected by default. */
export const rainEventExpected = (s: Scenario) => s.hazard === 'rain' || s.hazard === 'flood';
export function resolveSelection(s: Scenario, t: TodayTimeline, chosen: number | null): TodayBar | null {
  const el = eligibleBars(t);
  return (chosen !== null && el.find(b => absHour(s, b.start) === chosen)) || defaultSelection(s, t);
}
/** Hourly heading for the interval at hour h, in the forecast location's calendar (never the device's). */
export function hourlyDayHeading(s: Scenario, h: number): string {
  // calendar arithmetic from the forecast-local start (dayIndexAt only covers the five rows, and gave -1 past them)
  const i = Math.floor((s.startHourLocal + h) / 24);
  return i <= 0 ? 'Today' : i === 1 ? 'Tomorrow' : fullDay[DAY3[(DAY3.indexOf(s.startDay) + i) % 7]];
}
/** The first tile at least half visible in a horizontally scrolled row (offsets relative to the row's content). */
export function firstVisibleTile(tiles: { left: number; width: number }[], scrollLeft: number): number {
  const i = tiles.findIndex(r => r.left + r.width - scrollLeft >= r.width / 2);
  return i < 0 ? Math.max(0, tiles.length - 1) : i;
}

const DAY3 = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

/** An NWS coastal flood advisory, watch or warning in force now (Nov 19 design decision): Street flood risk then notes
 *  that coastal products cover a different hazard. Reads the alert list as issued; no risk calculation is involved. */
export function coastalFloodActive(s: Scenario): boolean {
  const now = nowAt(s);
  return (s.evidence?.alerts ?? []).some(a => /^Coastal Flood (Advisory|Watch|Warning|Statement)$/.test(a.event) && a.startHour <= now + 0.5 && now < a.endHour);
}

/* ---------- Hourly forecast: continuous hourly scale (presentation refinement, Nov 19) ---------- */
export const HOURLY_MAX_H = 72;   // the hourly forecast's horizon: the next 72 hours (Nov 30; was 48)
export interface HourCell { at: number; text: string; day: string | null; icon: string; temp: number | null; unknown: boolean }
export interface RainBand { start: number; end: number; wholeStart: number; wholeEnd: number; res: number; src: Src;
  amount: string; kind: 'rain' | 'trace' | 'dry'; shortened: boolean }
/** Every hour gets one equal cell (temperature and condition are genuinely hourly). Rain is one band per actual source
 *  interval: a radar hour spans one cell, a model 3-hour total spans its three cells, shown once. The scale stops at
 *  48 hours, on the end of a complete interval. Missing hours stay missing (no interpolation). */
export function hourlyGrid(s: Scenario): { from: number; hours: number; cells: HourCell[]; bands: RainBand[]; noData: { start: number; end: number }[] } {
  // the row starts at "now" (Nov 22): on an aged card (left open, or first opened after the hour turned) the hours
  // before now were cleared by ageCard; they get no column and no "No data" band. Hours stay absolute card hours.
  const from = nowAt(s);
  const blocks = [...(s.rainBlocks ?? [])].sort((a, b) => a.startHour - b.startHour);
  const last = [...blocks].reverse().find(b => b.startHour < HOURLY_MAX_H);
  let hours = !last ? Math.min(HOURLY_MAX_H, s.hourly.length) : last.endHour <= HOURLY_MAX_H ? last.endHour : last.startHour;
  // when the forecast data stops before 48 hours, the scale runs on through the missing hours (shown as No data,
  // never as dry) instead of ending where the data ends; still at most 48 hours
  const next = blocks.find(b => b.startHour >= hours);
  hours = Math.max(hours, Math.min(HOURLY_MAX_H, s.hourly.length, next ? next.startHour : Infinity));
  const byHour = new Map(s.hourly.map((h, i) => [h.hour ?? i, h]));
  const cells: HourCell[] = [];
  for (let at = from; at < hours; at++) {
    const h = byHour.get(at), unknown = isUnknown(s, at) || !h, l = hourLabel(s, at);
    cells.push({ at, text: l.text, day: l.day,
                 icon: unknown ? 'unknown' : hourlyIcon(s, at, h!.icon), temp: unknown ? null : h!.temperatureF, unknown });
  }
  const bands: RainBand[] = blocks.filter(b => b.startHour < hours && !isUnknown(s, b.startHour)).map(b => {
    const ws = b.blockStartHour ?? b.startHour, we = b.blockEndHour ?? b.endHour;
    const kind = b.in >= 0.01 ? 'rain' : b.in > 0 ? 'trace' : 'dry';
    return { start: b.startHour, end: Math.min(b.endHour, hours), wholeStart: ws, wholeEnd: we, res: b.res, src: SRC_OF(b),
             amount: kind === 'rain' ? fmtAmount(b.in) : kind === 'trace' ? 'Trace' : '', kind, shortened: ws < b.startHour };
  });
  // hours with no precipitation value (no source interval, or a missing-data hour) are No data, never dry
  const covered = (h: number) => bands.some(b => b.start <= h && h < b.end);
  const noData: { start: number; end: number }[] = [];
  for (let h = from; h < hours; h++) {
    if (covered(h)) continue;
    const prev = noData[noData.length - 1];
    if (prev && prev.end === h) prev.end = h + 1; else noData.push({ start: h, end: h + 1 });
  }
  return { from, hours, cells, bands, noData };
}

/** The accessible description of an hour inside a multi-hour model period (calc 0.29). The icon shows the period's
 *  average rate, not a resolved hourly forecast; the description names the period and, from its occurrence, whether
 *  rain is likely or possible at some time in it ("forecast average for 7–10 PM; rain likely at some time in that
 *  period"). Visual presentation is unchanged; null for hourly-resolved and unknown hours. */
export function periodNote(s: Scenario, h: number): string | null {
  if (!coarseAt(s, h) || hourClass(s, h) === 'unknown') return null;
  const iv = intervalAt(s, h);
  const a = iv?.startHour ?? h, b = iv?.endHour ?? h + 1;
  const occ = iv?.occurrenceClass ?? s.rainSignals?.hours.find(x => x.hour === h)?.occurrence;
  const tail = occ === 'measurable' ? '; rain likely at some time in that period' : occ === 'possible' ? '; rain possible at some time in that period' : '';
  return `forecast average for ${clockRange(s, a, b)}${tail}`;
}
