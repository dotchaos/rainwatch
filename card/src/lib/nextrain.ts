import type { Scenario } from '../types';
import { isUnknown } from './rules';
import { clockOf, criticalWindows, floodStorm, fullDay, localHour, nowAt, sevAt } from './derive';
import { absHour } from './today';

/**
 * Next rain (final implementation specification, Nov 29). Presentation only: every period, class and amount here is
 * read from what the engine already produced, and nothing here changes a forecast value.
 *
 *   segmentation  rainSignals.hours[].state, hour by hour (the authoritative basis)
 *   intensity     rainHours (the engine's shading.intensity over the wet stretch)
 *   action level  timeline.intervals severity (the gear rungs), via sevAt
 *   boundaries    the flood storm's heavy period and the top-rung (critical) windows are never merged across
 *   amounts       rainBlocks, the engine's native intervals, summed only when they tile the period exactly
 */

export type PeriodClass = 'dry' | 'possible' | 'light' | 'moderate' | 'heavy' | 'unknown';
export const CLASS_NAME: Record<PeriodClass, string> = {
  dry: 'Dry', possible: 'Possible rain', light: 'Light rain', moderate: 'Moderate rain', heavy: 'Heavy rain', unknown: 'Unknown',
};
export const WET: PeriodClass[] = ['light', 'moderate', 'heavy'];
/** Hours the bar covers from now: the existing Next rain horizon (TODAY_H in today.ts). */
export const HORIZON_H = 24;
/** A dry stretch shorter than this is not pointed out on its own (the card's existing DRY_MIN_H). */
export const DRY_STRETCH_MIN_H = 2;

export interface NativeInterval { start: number; end: number; in: number; src: 'radar' | 'model' | 'nws'; res: number }
export interface Period {
  /** Card hour offsets; `start` may be fractional (the actual current time) for the first period, `end` for the last. */
  start: number; end: number;
  cls: PeriodClass; gear: number;
  /** Sum of the native intervals that tile the period exactly (inches), or null when that is not supported. */
  amountIn: number | null;
  /** The native intervals overlapping the period, as the engine gave them (amounts never split). */
  intervals: NativeInterval[];
  /** The engine's hourly chance of measurable rain for each whole hour in the period (primary source). */
  hourly: { hour: number; p: number | null }[];
}
export interface NextRain {
  from: number; to: number;
  periods: Period[];
  /** No measurable or possible rain over the horizon and no missing data: the card says so instead of drawing a bar. */
  dryDay: boolean;
}

const stateAt = (s: Scenario, h: number) => s.rainSignals?.hours.find(x => x.hour === h)?.state;
const intensityAt = (s: Scenario, h: number) =>
  (s.rainHours ?? []).filter(q => q.startHour <= h && h < q.endHour).reduce((m, q) => Math.max(m, q.intensity), 0);

/** The display class of one whole hour (spec section 4). Missing data is never dry. */
export function hourClass(s: Scenario, h: number): PeriodClass {
  const st = stateAt(s, h);
  if (!st || st === 'unknown' || isUnknown(s, h)) return 'unknown';
  const i = intensityAt(s, h);
  // an engine-identified moderate or heavy hour takes precedence over a lower class
  if (i >= 3) return 'heavy';
  if (i === 2) return 'moderate';
  if (st === 'measurable') return 'light';      // measurable hours without a stronger intensity are light (as before)
  return st === 'possible' ? 'possible' : 'dry';
}

/** Hours that always start a new period: the edges of the flood storm's heavy period and of top-rung windows. */
function hazardEdges(s: Scenario): Set<number> {
  const e = new Set<number>();
  const hv = floodStorm(s)?.heavy;
  if (hv) { e.add(hv.start); e.add(hv.end); }
  for (const w of criticalWindows(s)) { e.add(w.startHour); e.add(w.endHour); }
  return e;
}

/** The actual current time as a card hour offset (fractional). From `nowMs` when given (the device clock), else the
 *  card's own generation time; never before the card's aged first hour. */
export function nowFrac(s: Scenario, nowMs?: number): number {
  const base = nowAt(s), g = s.provenance.generated;
  const ms = nowMs ?? (g ? new Date(g).getTime() : undefined);
  if (ms === undefined || !g) return base;
  const hour0 = Math.floor(new Date(g).getTime() / 3.6e6) * 3.6e6;
  // the same effective time as the rest of the card: inside its aged hour (nowAt). A device clock past that hour means
  // ageCard could not advance the card (isStale); the card then shows its stale state instead of this section
  return Math.min(base + 1 - 1e-9, Math.max(base, (ms - hour0) / 3.6e6));
}

/** True when the device clock has passed the hours the card can be aged to (ageCard stops at its age limit and at
 *  local midnight). Every time-sensitive section is then suppressed: no old guidance is shown as current. */
export function isStale(s: Scenario, nowMs?: number): boolean {
  const g = s.provenance.generated;
  if (nowMs === undefined || !g) return false;
  const hour0 = Math.floor(new Date(g).getTime() / 3.6e6) * 3.6e6;
  return Math.floor((nowMs - hour0) / 3.6e6) > nowAt(s);
}

function nativeIntervals(s: Scenario): NativeInterval[] {
  return (s.rainBlocks ?? []).map(b => ({
    start: b.blockStartHour ?? b.startHour, end: b.blockEndHour ?? b.endHour, in: b.in,
    src: b.src ?? (b.res === 6 ? 'nws' : 'model'), res: b.res,
  }));
}

/**
 * The amount for a period (spec section 7; review decision Nov 29): the sum of complete, non-overlapping native
 * intervals that exactly tile the period, whatever their source (successive radar hours then model blocks are summed).
 * Anything else gives null and the amount is omitted: an interval that runs past either edge (3-hour amounts are never
 * split), one that began before now (part of it has fallen), overlapping intervals, or a gap.
 */
export function periodAmount(xs: NativeInterval[], a: number, b: number): number | null {
  if (b - a < 1 || !Number.isInteger(a) || !Number.isInteger(b)) return null;
  const inside = xs.filter(x => x.start < b && a < x.end).sort((p, q) => p.start - q.start);
  if (!inside.length || inside.some(x => x.start < a || x.end > b)) return null;
  let at = a;
  for (const x of inside) { if (x.start !== at) return null; at = x.end; }
  return at === b ? inside.reduce((n, x) => n + x.in, 0) : null;
}

export function nextRain(s: Scenario, nowMs?: number): NextRain | null {
  if (!s.rainSignals || s.hazard === 'heat') return null;
  const from = nowFrac(s, nowMs), to = from + HORIZON_H, edges = hazardEdges(s), xs = nativeIntervals(s);
  // native interval edges: moderate and heavy rain keep the engine's own intervals (adjacent heavy radar hours stay apart)
  const native = new Set(xs.flatMap(x => [x.start, x.end]));
  const hours: { a: number; b: number; cls: PeriodClass; gear: number }[] = [];
  for (let h = Math.floor(from); h < to; h++) {
    const a = Math.max(h, from), b = Math.min(h + 1, to);
    if (b > a) hours.push({ a, b, cls: hourClass(s, h), gear: sevAt(s, h) });
  }
  const periods: Period[] = [];
  for (const x of hours) {
    const last = periods[periods.length - 1];
    const strong = x.cls === 'moderate' || x.cls === 'heavy';
    const brk = !last || last.cls !== x.cls || last.gear !== x.gear || edges.has(Math.floor(x.a)) || (strong && native.has(Math.floor(x.a)));
    if (brk) periods.push({ start: x.a, end: x.b, cls: x.cls, gear: x.gear, amountIn: null, intervals: [], hourly: [] });
    else last.end = x.b;
  }
  for (const p of periods) {
    p.intervals = xs.filter(x => x.start < p.end && p.start < x.end);
    p.amountIn = p.cls === 'dry' || p.cls === 'unknown' ? null : periodAmount(xs, p.start, p.end);
    for (let h = Math.ceil(p.start); h < p.end; h++) {
      const hr = s.rainSignals.hours.find(q => q.hour === h);
      const sig = hr && hr.primary ? (hr.signals[hr.primary === 'ens' ? 'ensemble' : hr.primary] as { pMeasurable?: number } | undefined) : undefined;
      p.hourly.push({ hour: h, p: typeof sig?.pMeasurable === 'number' ? sig.pMeasurable : null });
    }
  }
  const dryDay = periods.every(p => p.cls === 'dry');
  return { from, to, periods, dryDay };
}

/* ---------- Words ---------- */

const PARTS: [number, number, string][] = [[0, 6, 'overnight'], [6, 12, 'morning'], [12, 17, 'afternoon'], [17, 22, 'evening'], [22, 24, 'night']];
const partOf = (L: number) => PARTS.find(([x, y]) => L >= x && L < y)![2];
const dayName = (s: Scenario, h: number) => ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][
  (((['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(s.startDay) + Math.floor((s.startHourLocal + h) / 24)) % 7) + 7) % 7];
const calDay = (s: Scenario, h: number) => Math.floor((s.startHourLocal + h) / 24);

/**
 * The part of day a period is named by (user decision, Nov 29): the part covering most of its hours; a tie goes to the
 * earlier part. Then the day: "this afternoon", "tonight", "overnight" (the night after today), "tomorrow morning",
 * "Tuesday evening", "early Tuesday" (a later overnight).
 */
export function partPhrase(s: Scenario, a: number, b: number, ref = nowAt(s)): string {
  const count = new Map<string, { n: number; first: number }>();
  for (let h = Math.floor(a); h < b; h++) {
    const w = Math.min(h + 1, b) - Math.max(h, a), key = `${calDay(s, h)}:${partOf(localHour(s, h))}`;
    const c = count.get(key) ?? { n: 0, first: h }; c.n += w; count.set(key, c);
  }
  const [key, { first }] = [...count.entries()].reduce((x, y) => y[1].n > x[1].n + 1e-9 ? y : x);
  const part = key.split(':')[1], d = calDay(s, first) - calDay(s, Math.floor(ref));
  if (part === 'overnight') return d <= 1 ? 'overnight' : `early ${fullDay[dayName(s, first)]}`;
  if (d === 0) return part === 'night' ? 'tonight' : `this ${part}`;
  if (d === 1) return `tomorrow ${part === 'night' ? 'night' : part}`;
  return `${fullDay[dayName(s, first)]} ${part}`;
}

/** A clock time at a card offset, to the minute for the fractional now ("11:44 AM"). */
export function clockAtFrac(s: Scenario, h: number): string {
  if (Number.isInteger(h)) return clockOf(s, h);
  const L = localHour(s, Math.floor(h)), m = Math.floor((h - Math.floor(h)) * 60 + 1e-6);
  if (m === 60) return clockOf(s, Math.floor(h) + 1);
  return `${L % 12 || 12}:${String(m).padStart(2, '0')} ${L < 12 ? 'AM' : 'PM'}`;
}
/** "1–7 PM", "10 PM–4 AM", "4–10 AM Mon", "10 PM Mon–4 AM Tue": the day is named when the range starts after today. */
export function rangeText(s: Scenario, a: number, b: number, ref = nowAt(s)): string {
  const x = clockAtFrac(s, a), y = clockAtFrac(s, b), [xn, xm] = x.split(' '), ym = y.split(' ')[1];
  const sameCal = calDay(s, a) === calDay(s, b) || (Number.isInteger(b) && localHour(s, b) === 0 && b - a <= 24 && calDay(s, b) - calDay(s, a) === 1);
  const r = sameCal && xm === ym && localHour(s, Math.floor(a)) < (localHour(s, b) || 24) ? `${xn}–${y}` : `${x}–${y}`;
  const today = calDay(s, Math.floor(a)) === calDay(s, Math.floor(ref));
  // a range starting today that runs 12 hours or more into another day names its end day ("9 AM–9 AM Fri")
  const endDay = today && !sameCal && b - a >= 12 ? ` ${dayName(s, Math.floor(b))}` : '';
  const out = today ? `${r}${endDay}` : sameCal ? `${r} ${dayName(s, Math.floor(a))}` : `${x} ${dayName(s, Math.floor(a))}–${y} ${dayName(s, b)}`;
  return out[0].toUpperCase() + out.slice(1);
}
/** "About 0.2″" (tenths from 0.05″), "About 0.02″" below that. */
/** The amount as shown, or null: a supported amount that would read "About 0.00″" (under 0.005″) is not shown anywhere
 *  (headline, accessible names, panel). The period's class is unaffected. */
export const shownAmount = (x: number | null): number | null => x === null || x < 0.005 ? null : x;
export function amountText(x: number): string {
  return x >= 0.05 ? `About ${(Math.round(x * 10 + 1e-9) / 10).toFixed(1)}″` : `About ${x.toFixed(2)}″`;
}

export interface Headline {
  text: string; summary: string; start: number; end: number; cls: PeriodClass | 'mixed';
  /** "Heaviest rain: 7–11 AM": the first heavy window, only when the event mixes classes and contains heavy rain. */
  heaviest: string | null;
}
/**
 * The plain-language headline (spec section 7; review corrections Nov 29). The event is the first run of adjacent
 * measurable-rain periods (light, moderate, heavy); without one, the first possible-rain period.
 *   one class throughout   that class and the whole window       "Light rain this afternoon · 1–7 PM · About 0.2″"
 *   several classes        "Rain" and the whole window            "Rain this morning · 2 AM–4 PM"
 *   spanning now, observed "… continuing" and its end             "Rain continuing · Until 4 AM"
 *   spanning now, forecast only (no current observation of rain): the end in the headline, no second time line
 *                                                                  "Possible rain until 10 PM", "Light rain until 7 PM"
 *     with heavy rain      plus the first heavy window, apart     "Heaviest rain: 7–11 AM"
 * The event is never described by its maximum intensity. The amount, when supported, covers the whole window.
 */
export function headline(s: Scenario, n: NextRain): Headline | null {
  const ps = n.periods;
  let i = ps.findIndex(p => WET.includes(p.cls)), j = i;
  if (i >= 0) { while (j + 1 < ps.length && WET.includes(ps[j + 1].cls) && ps[j + 1].start === ps[j].end) j++; }
  else { i = j = ps.findIndex(p => p.cls === 'possible'); }
  if (i < 0) return null;
  const run = ps.slice(i, j + 1), a = run[0].start, b = run[run.length - 1].end;
  const uniform = run.every(p => p.cls === run[0].cls), cls = uniform ? run[0].cls : 'mixed' as const;
  const now = a <= n.from + 1e-9;
  const amount = run.length === 1 ? run[0].amountIn : periodAmount(nativeIntervals(s), a, b);
  // spanning now (review, Nov 29): "continuing" only when current observations show rain at the point (observedNow,
  // the fresh radar frame); a forecast classification alone reads "Possible rain until 10 PM", with no second line
  const observed = now && s.observedNow?.rainingNow === true;
  const end = `${clockAtFrac(s, b)}${calDay(s, Math.floor(b)) !== calDay(s, Math.floor(n.from)) && b - n.from >= 12 ? ` ${dayName(s, Math.floor(b))}` : ''}`;
  const range = !now ? rangeText(s, a, b, n.from) : observed ? `Until ${end}` : '';
  let heaviest: string | null = null;
  if (!uniform) {
    const k = run.findIndex(p => p.cls === 'heavy');
    if (k >= 0) {
      let m = k; while (m + 1 < run.length && run[m + 1].cls === 'heavy') m++;     // the whole first heavy window
      const ha = run[k].start, hb = run[m].end;
      heaviest = `Heaviest rain: ${ha <= n.from + 1e-9 ? `until ${clockAtFrac(s, hb)}` : rangeText(s, ha, hb, n.from)}`;
    }
  }
  const name = uniform ? CLASS_NAME[cls as PeriodClass] : 'Rain';
  const text = `${name} ${!now ? partPhrase(s, a, b, n.from) : observed ? 'continuing' : `until ${end}`}`;
  const shown = shownAmount(amount);
  return { text, summary: [range, shown === null ? '' : amountText(shown)].filter(Boolean).join(' · '),
           start: a, end: b, cls, heaviest };
}

/** A useful dry stretch (spec section 10): the first engine-dry period of at least DRY_STRETCH_MIN_H after rain
 *  (measurable or possible) has begun, ending before the horizon. Never a stretch that contains missing data. */
export function dryStretch(s: Scenario, n: NextRain): string | null {
  const firstWet = n.periods.findIndex(p => p.cls !== 'dry' && p.cls !== 'unknown');
  if (firstWet < 0) return null;
  const p = n.periods.slice(firstWet + 1).find(q => q.cls === 'dry' && q.end - q.start >= DRY_STRETCH_MIN_H && q.end < n.to - 1e-9);
  return p ? `Dry stretch ${partPhrase(s, p.start, p.end, n.from)} · ${rangeText(s, p.start, p.end, n.from)}` : null;
}

/** The dry-day statement (spec section 12), with its supported duration. Missing data ends it ("Dry until …") and is
 *  never called dry. */
export function dryStatement(s: Scenario, n: NextRain): string {
  const firstOther = n.periods.find(p => p.cls !== 'dry');
  if (!firstOther) return `Dry for the next ${HORIZON_H} hours`;
  const h = firstOther.start, sameDay = calDay(s, Math.floor(h)) === calDay(s, Math.floor(n.from));
  return `Dry until ${clockAtFrac(s, h)}${sameDay ? '' : ` ${dayName(s, Math.floor(h))}`}`;
}

/* ---------- Axis (spec section 6) ---------- */
export interface Tick { at: number; text: string }
export type Ticks = Tick[] & { from: number; to: number };
export interface DaySpan { from: number; to: number; text: string }
/** Regular 6-hour local ticks (12 AM, 6 AM, Noon, 6 PM) inside the bar, and the day names over their visible spans. */
export function axis(s: Scenario, n: NextRain): { ticks: Ticks; days: DaySpan[] } {
  const ticks = Object.assign([] as Tick[], { from: n.from, to: n.to });
  for (let h = Math.ceil(n.from); h < n.to; h++) {
    const L = localHour(s, h);
    if (L % 6) continue;
    ticks.push({ at: h, text: L === 0 ? '12 AM' : L === 12 ? 'Noon' : L === 6 ? '6 AM' : '6 PM' });
  }
  const days: DaySpan[] = [];
  for (let a = n.from; a < n.to;) {
    const next = Math.min(n.to, (calDay(s, Math.floor(a)) + 1) * 24 - s.startHourLocal);
    const d = calDay(s, Math.floor(a)) - calDay(s, Math.floor(n.from));
    days.push({ from: a, to: next, text: d === 0 ? 'Today' : d === 1 ? 'Tomorrow' : fullDay[dayName(s, Math.floor(a))] });
    a = next;
  }
  return { ticks, days };
}
/** Ticks that fit `widthPx` (default the narrowest supported card, 320px): a tick too close to the left edge's "Now"
 *  or to the right edge is left out, and alternate ticks are dropped until labels of `labelPx` fit. Never staggered. */
export function fitTicks(ticks: Ticks, span: number, widthPx = 320, labelPx = 48): Tick[] {
  const px = (h: number) => (h / span) * widthPx;
  const room = ticks.filter(t => px(t.at - ticks.from) >= labelPx && px(ticks.to - t.at) >= labelPx / 2);
  let step = 1, out = room;
  const fits = (xs: Tick[]) => xs.every((t, i) => i === 0 || px(t.at - xs[i - 1].at) >= labelPx);
  while (!fits(out) && step < room.length) { step *= 2; out = room.filter((_, i) => i % step === 0); }
  return out;
}

/* ---------- Selection (spec section 8) ---------- */
/** A period is identified across refreshes by the absolute hour of its first whole hour. */
export const periodKey = (s: Scenario, p: Period) => absHour(s, Math.floor(p.start));
export function resolvePeriod(s: Scenario, n: NextRain, key: number | null): Period | null {
  if (key === null) return null;
  return n.periods.find(p => absHour(s, Math.floor(p.start)) <= key && key < absHour(s, Math.floor(p.start)) + Math.ceil(p.end - Math.floor(p.start))) ?? null;
}

/* ---------- Uncertain burst (spec section 9): fixture only ---------- */
export interface Burst { start: number; end: number }
/** Not derived from live data: there is no approved rule. Only fixtures and the lab pass a burst. */
export const burstHeading = (s: Scenario, b: Burst) => `Potential heavy rain around ${clockOf(s, b.start)}`;
export const BURST_TEXT = 'One model predicts a heavy burst. Other models predict substantially less rain.';

