import type { Scenario } from '../types';
import { timeAt } from './rules';
import { CLASS_NAME, clockOf, coarseAt, criticalWindows, intensityAt, intervalAt, nextRainEnd, stripEnd, floodStorm, fullDay, hourClass, localHour, nowAt, periodClass, sevAt, type PeriodClass } from './derive';
// the hourly classification lives in derive.ts, shared with Looking ahead (Nov 30); re-exported for existing imports
export { CLASS_NAME, hourClass, type PeriodClass };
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
  /** The engine's hourly chance of measurable rain for each whole hour in the period, from an hourly source (radar)
   *  only; null for hours whose chance belongs to a multi-hour interval (see `chances`). */
  hourly: { hour: number; p: number | null }[];
  /** The ensemble intervals overlapping the period, each with its own chance of measurable rain at some time in the
   *  interval (Nov 30): interval figures, never per hour. */
  chances: { start: number; end: number; p: number | null; members: number; reduced: boolean }[];
}
export interface NextRain {
  from: number; to: number;
  periods: Period[];
  /** No measurable or possible rain over the horizon and no missing data: the card says so instead of drawing a bar. */
  dryDay: boolean;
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

/** The end of the card's rain-state coverage: the first hour from the card's start with no state (Nov 30). */
export function coverageEnd(s: Scenario): number {
  const have = new Set((s.rainSignals?.hours ?? []).map(x => x.hour));
  let k = 0; while (have.has(k)) k++;
  // never past Next rain's horizon (`nextRainDays`: the end of the seventh future day, as Looking ahead)
  return Math.min(k, nextRainEnd(s));
}

export function nextRain(s: Scenario, nowMs?: number): NextRain | null {
  if (!s.rainSignals || s.hazard === 'heat') return null;
  // the whole available coverage (Nov 30; was the next 24 hours): every hour the card has a rain state for
  const from = nowFrac(s, nowMs), to = Math.max(from, coverageEnd(s)), edges = hazardEdges(s), xs = nativeIntervals(s);
  // native interval edges: moderate and heavy rain keep the engine's own intervals (adjacent heavy radar hours stay apart)
  const native = new Set(xs.flatMap(x => [x.start, x.end]));
  const hours: { a: number; b: number; cls: PeriodClass; gear: number }[] = [];
  for (let h = Math.floor(from); h < to; h++) {
    const a = Math.max(h, from), b = Math.min(h + 1, to);
    // the period's class (occurrence, calc 0.29): rain likely or possible at some time in a model interval
    if (b > a) hours.push({ a, b, cls: periodClass(s, h), gear: sevAt(s, h) });
  }
  const periods: Period[] = [];
  for (const x of hours) {
    const last = periods[periods.length - 1];
    const strong = x.cls === 'moderate' || x.cls === 'heavy';
    const brk = !last || last.cls !== x.cls || last.gear !== x.gear || edges.has(Math.floor(x.a)) || (strong && native.has(Math.floor(x.a)));
    if (brk) periods.push({ start: x.a, end: x.b, cls: x.cls, gear: x.gear, amountIn: null, intervals: [], hourly: [], chances: [] });
    else last.end = x.b;
  }
  for (const p of periods) {
    p.intervals = xs.filter(x => x.start < p.end && p.start < x.end);
    p.amountIn = p.cls === 'dry' || p.cls === 'unknown' ? null : periodAmount(xs, p.start, p.end);
    for (let h = Math.ceil(p.start); h < p.end; h++) {
      const hr = s.rainSignals.hours.find(q => q.hour === h);
      const sig = hr && hr.primary ? (hr.signals[hr.primary === 'ens' ? 'ensemble' : hr.primary] as { pMeasurable?: number } | undefined) : undefined;
      p.hourly.push({ hour: h, p: typeof sig?.pMeasurable === 'number' ? sig.pMeasurable : null });
      const iv = intervalAt(s, h);
      if (iv && !p.chances.some(c => c.start === iv.startHour))
        p.chances.push({ start: iv.startHour, end: iv.endHour, p: iv.pMeasurable ?? null, members: iv.members, reduced: iv.reducedCoverage });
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
/** A window rather than an onset and end (Nov 30): "between 7 PM and 4 AM", for times that come from multi-hour
 *  forecast periods, where rain may fall at some time in the window, not throughout it. */
export function betweenText(s: Scenario, a: number, b: number, ref = nowAt(s)): string {
  const r = rangeText(s, a, b, ref), k = r.indexOf('–'), x = r.slice(0, k);
  return `between ${x === 'Noon' ? 'noon' : x === 'Midnight' ? 'midnight' : x} and ${r.slice(k + 1)}`;
}
/** A window far ahead in parts of days, never an onset (Nov 30): "Thursday morning" when it lies in one part of a day,
 *  the main part when it is short, else "Thursday morning to early Friday". */
export function partWindow(s: Scenario, a: number, b: number, ref = nowAt(s), oneDay = true): string {
  const pa = partPhrase(s, a, a + 1, ref), pb = partPhrase(s, Math.ceil(b) - 1, Math.ceil(b), ref);
  if (pa === pb) return pa;
  if (b - a <= 6) return partPhrase(s, a, b, ref);
  // a window within one calendar day names the day once (Dec 1): "Thursday, early morning to evening", "tomorrow,
  // morning to night", "today, morning to evening"; never "early Thursday to Thursday evening". Across days both days
  // stay ("Thursday evening to Friday morning"); "tonight" and "overnight" already name their night and are kept.
  if (oneDay && calDay(s, Math.floor(a)) === calDay(s, Math.ceil(b) - 1)) {
    const da = dayAndPart(pa), db = dayAndPart(pb);
    if (da && db && da.day === db.day) return `${da.day === 'this' ? 'today' : da.day}, ${da.part} to ${db.part}`;
  }
  return `${pa} to ${pb}`;
}
/** A partPhrase split into its day and its part: "early Thursday" → Thursday, early morning; "tomorrow evening" →
 *  tomorrow, evening; "this afternoon" → this, afternoon. null for "tonight" and "overnight" (no separate day word). */
function dayAndPart(p: string): { day: string; part: string } | null {
  const e = /^early (\S+)$/.exec(p);
  if (e) return { day: e[1], part: 'early morning' };
  const m = /^(\S+) (morning|afternoon|evening|night)$/.exec(p);
  return m ? { day: m[1], part: m[2] } : null;
}
const PART_BOUNDS: [number, number][] = PARTS.map(([x, y]) => [x, y]);
/** The first and last whole parts of day inside [a, b) (card offsets), or null. */
function wholeParts(s: Scenario, a: number, b: number): { first: [number, number]; last: [number, number] } | null {
  const xs: [number, number][] = [];
  for (let h = Math.ceil(a); h < b; h++) {
    const L = localHour(s, h), [x, y] = PART_BOUNDS.find(([p, q]) => L >= p && L < q)!;
    const hs = h - (L - x), he = hs + (y - x);
    if (hs >= a && he <= b && !xs.some(([p]) => p === hs)) xs.push([hs, he]);
  }
  return xs.length ? { first: xs[0], last: xs[xs.length - 1] } : null;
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
  /** "Heaviest rain: 7–11 AM": the first heavy window, only when the event mixes classes and contains heavy rain;
   *  "Heaviest: moderate rain around 11 AM–1 PM" when its strongest rain is moderate (Dec 28). */
  heaviest: string | null;
  /** Rain that carries on intermittently after the event's steady rain (Dec 28): "Then on and off through Friday
   *  afternoon". The event itself ends where the steady rain does; the pattern after it is said separately. */
  continues: string | null;
  /** "Today's total: about 0.6″": the forecast total for today's calendar day, when the event starts today (Dec 28).
   *  Always labelled as today's; never the event's or the storm's total. Shown only when it differs from the event's
   *  own amount as displayed. */
  today: string | null;
  /** Possible rain before a model-derived event (Dec 28 review): "Rain possible before 10 AM." Its own line, so the
   *  headline names the rain itself. */
  onset: string | null;
  /** The next round after a short possible-rain gap (Dec 28, 9 AM review): when rain returns and how heavy, at native
   *  resolution: "Moderate rain returns between 10 AM and 1 PM." (the model period it starts in); a radar hour keeps its
   *  clock time ("Light rain returns from 11 AM."). */
  resumes: string | null;
  /** Where the event's evidence ends: the end of the rain at times after it, else the event's end (Dec 28 review). */
  through: number;
}

/** Steady rain in a period: some hour with the engine's interval-average intensity (rainHours), as opposed to rain
 *  that is only likely at some time in a long model period (occurrence) with an average below measurable. */
const steady = (s: Scenario, p: Period) => { for (let h = Math.floor(p.start); h < p.end; h++) if (intensityAt(s, h) > 0) return true; return false; };
/** The longest possible-rain gap after which rain that resumes still counts as the same pattern (hours). */
const RESUME_GAP_H = 3;
const RANK: Record<PeriodClass, number> = { unknown: -1, dry: 0, possible: 1, light: 2, moderate: 3, heavy: 4 };
/** The forecast total for today's calendar day (the daily row `Today`), shown only with its label (Dec 28). */
export function todayTotal(s: Scenario): number | null {
  const d = s.days?.[0];
  return d && d.label === 'Today' && typeof d.rainIn === 'number' && d.rainIn >= 0.005 ? d.rainIn : null;
}
/**
 * The plain-language headline (spec section 7; review corrections Nov 29; module "Next weather event", Nov 30). The
 * event is the earliest one in the whole coverage: a run of adjacent measurable-rain periods (light, moderate, heavy),
 * or a run of adjacent possible-rain periods, whichever starts first. Later measurable rain never displaces earlier
 * possible rain. Possible hours running straight into measurable rain are that event's onset and keep their own words.
 *   one class throughout   that class and the whole window       "Light rain this afternoon · 1–7 PM · About 0.2″"
 *   several classes        "Rain" and the whole window            "Rain this morning · 2 AM–4 PM"
 *   possible onset         onset, then the measurable part        "Possible rain from 1 AM · Rain 2–4 AM"
 *   spanning now, observed "… continuing" and its end             "Rain continuing · Until 4 AM"
 *   spanning now, forecast only (no current observation of rain): the end in the headline, no second time line
 *                                                                  "Possible rain until 10 PM", "Light rain until 7 PM"
 *     with heavy rain      plus the first heavy window, apart     "Heaviest rain: 7–11 AM"
 *   two or more local days ahead (the upcoming-event lead-time rule): the part of day it starts in, no clock or end
 *                                                                  "Light rain from Thursday morning · About 0.3″"
 * The event is never described by its maximum intensity. The amount, when supported, covers the whole event.
 */
export function headline(s: Scenario, n: NextRain): Headline | null {
  const ps = n.periods;
  const i = ps.findIndex(p => WET.includes(p.cls) || p.cls === 'possible');
  if (i < 0) return null;
  const next = (k: number, ok: (c: PeriodClass) => boolean) => k + 1 < ps.length && ok(ps[k + 1].cls) && ps[k + 1].start === ps[k].end;
  let j = i;
  while (next(j, c => c === ps[i].cls || (WET.includes(ps[i].cls) && WET.includes(c)))) j++;   // its own kind first
  // possible hours running straight into measurable rain are that event's onset: one event, but the onset keeps its
  // own words ("Possible rain from 1 AM · Rain 2–4 AM"), never folded into the measurable rain (Nov 30)
  let m = -1;
  if (ps[i].cls === 'possible' && next(j, c => WET.includes(c))) { m = j + 1; j = m; while (next(j, c => WET.includes(c))) j++; }
  // the next meaningful rainfall period (Dec 28): measurable rain that carries on intermittently for days is not one
  // event from Monday's onset to Friday's end. The event ends with its steady rain (the engine's interval-average
  // intensity); occurrence-only rain after it is reported separately ("Then on and off through Friday afternoon").
  let continues: { a: number; b: number } | null = null;
  let resumeAt: number | null = null;
  {
    const w = m >= 0 ? m : i;
    if (WET.includes(ps[w].cls) && steady(s, ps[w])) {
      let k = w; while (k + 1 <= j && WET.includes(ps[k + 1].cls) && steady(s, ps[k + 1])) k++;
      if (k < j) { continues = { a: ps[k].end, b: ps[j].end }; j = k; }
    }
    // rain that resumes after a short possible-rain gap (Dec 28, 9 AM: observed rain until 10 AM, an hour the radar
    // nowcast leaves near zero, then model rain from 11 AM to Friday) is the same pattern, not a new event: it is
    // reported as the rain at times after the event, never left out of Next rain
    if (!continues && WET.includes(ps[j].cls)) {
      let g = j; while (next(g, c => c === 'possible')) g++;
      if (g > j && ps[g].end - ps[j].end <= RESUME_GAP_H && next(g, c => WET.includes(c))) {
        let k = g + 1; while (next(k, c => WET.includes(c))) k++;
        continues = { a: ps[j].end, b: ps[k].end };
        resumeAt = ps[g + 1].start;
      }
    }
  }
  const run = ps.slice(i, j + 1), a = run[0].start, b = run[run.length - 1].end;
  const wet = m >= 0 ? ps.slice(m, j + 1) : run;                    // the measurable part, or the whole single-kind run
  const uniform = wet.every(p => p.cls === wet[0].cls);
  const cls = m < 0 && uniform ? wet[0].cls : 'mixed' as const;
  const name = uniform ? CLASS_NAME[wet[0].cls] : 'Rain';
  const now = a <= n.from + 1e-9;
  const amount = run.length === 1 ? run[0].amountIn : periodAmount(nativeIntervals(s), a, b);
  // spanning now (review, Nov 29): "continuing" only when current observations show rain at the point (observedNow,
  // the fresh radar frame); a forecast classification alone reads "Possible rain until 10 PM", with no second line
  const observed = now && s.observedNow?.rainingNow === true;
  // lead time (the upcoming-event rule, DISPLAY-RULES "Upcoming weather"): two or more local days ahead, day parts
  // only: no clock time, no end time
  const far = (h: number) => calDay(s, Math.floor(h)) - calDay(s, Math.floor(n.from)) >= 2;
  const end = `${clockAtFrac(s, b)}${calDay(s, Math.floor(b)) !== calDay(s, Math.floor(n.from)) && b - n.from >= 12 ? ` ${dayName(s, Math.floor(b))}` : ''}`;
  let heaviest: string | null = null;
  if (!uniform) {
    const k = wet.findIndex(p => p.cls === 'heavy');
    if (k >= 0) {
      let q = k; while (q + 1 < wet.length && wet[q + 1].cls === 'heavy') q++;      // the whole first heavy window
      const ha = wet[k].start, hb = wet[q].end;
      heaviest = `Heaviest rain: ${ha <= n.from + 1e-9 ? `until ${clockAtFrac(s, hb)}` : far(ha) ? partPhrase(s, ha, hb, n.from) : rangeText(s, ha, hb, n.from)}`;
    } else {
      // moderate at most (Dec 28): the first moderate window, "around" (the engine's shading inside a model period)
      const km = wet.findIndex(p => p.cls === 'moderate');
      if (km >= 0) {
        let q = km; while (q + 1 < wet.length && wet[q + 1].cls === 'moderate') q++;
        const ha = wet[km].start, hb = wet[q].end;
        heaviest = `Heaviest ${ha <= n.from + 1e-9 ? `until ${clockAtFrac(s, hb)}`
          : far(ha) ? partPhrase(s, ha, hb, n.from) : `around ${rangeText(s, ha, hb, n.from)}`} (moderate).`;
      }
    }
  }
  // far ahead the start carries the timing: the part of day it begins in ("from Tuesday night"), as the upcoming-event
  // rule's "beginning …" did; never a majority part that could name a later day than the rain starts
  const fromPart = (h: number) => `from ${partPhrase(s, h, h + 1, n.from)}`;
  // native resolution (Nov 30): an edge that comes from a multi-hour forecast period is not an onset or an end time.
  // Near: the window ("between 7 PM and 4 AM", "ending by 4 PM"); far: the parts of days it covers ("Rain Thursday
  // morning"), never "from Thursday morning". Radar (hourly) edges keep their clock times.
  const coarseA = (h: number) => coarseAt(s, Math.floor(h)), coarseB = (h: number) => coarseAt(s, Math.ceil(h) - 1);
  const win = (x: number, y: number) => coarseA(x) || coarseB(y) ? betweenText(s, x, y, n.from) : rangeText(s, x, y, n.from);
  const farText = (x: number, y: number) => coarseA(x) ? partWindow(s, x, y, n.from) : fromPart(x);
  let text: string, range: string, onsetLine: string | null = null;
  const wa = m >= 0 ? ps[m].start : a;
  // a near event whose rain comes from model periods (Dec 28 review): occurrence says rain at some time in each
  // period, not throughout, so it reads "Rain at times today", with the window ("Between 10 AM and 10 PM") and amount
  // below; possible rain before it is its own line. Radar-resolved, under-way and far events keep their wording
  const modelNear = WET.includes(wet[0].cls) && wa > n.from + 1e-9 && !far(wa) && coarseA(wa);
  if (modelNear) {
    const d = calDay(s, Math.floor(wa)) - calDay(s, Math.floor(n.from));
    const oneDay = calDay(s, Math.floor(wa)) === calDay(s, Math.ceil(b) - 1);
    const when = b - wa <= 6 ? partPhrase(s, wa, b, n.from)
      : oneDay ? (d === 0 ? 'today' : d === 1 ? 'tomorrow' : fullDay[dayName(s, Math.floor(wa))]) : partWindow(s, wa, b, n.from);
    text = `${name} at times ${when}`;
    const w = betweenText(s, wa, b, n.from);
    range = w[0].toUpperCase() + w.slice(1);
    if (m >= 0) onsetLine = `Rain possible ${a <= n.from + 1e-9 ? `before ${clockAtFrac(s, wa)}` : betweenText(s, a, wa, n.from)}.`;
  } else if (m < 0) {
    const til = coarseB(b) ? 'ending by' : 'until';
    // a model-derived window over 12 hours is named by where it starts and ends, not by its majority part ("Light rain this
    // afternoon to tomorrow afternoon", never "Light rain overnight" for rain from 1 PM to 4 PM tomorrow)
    const near = coarseA(a) && b - a > 12 ? partWindow(s, a, b, n.from) : partPhrase(s, a, b, n.from);
    text = `${name} ${!now ? (far(a) ? farText(a, b) : near) : observed ? 'continuing' : `${til} ${end}`}`;
    const w = win(a, b);
    range = !now ? (far(a) ? '' : w[0].toUpperCase() + w.slice(1)) : observed ? `${til[0].toUpperCase()}${til.slice(1)} ${end}` : '';
  } else {
    const ma = ps[m].start;
    const onset = now ? (observed ? 'continuing' : 'now') : far(a) ? farText(a, ma)
      : coarseA(a) ? betweenText(s, a, ma, n.from) : `from ${clockAtFrac(s, a)}`;
    // mid-sentence: rangeText capitalises for standalone use ("Noon–8 PM"), here it reads "Rain noon–8 PM"
    const r = win(ma, b), mid = r[0].toLowerCase() + r.slice(1);
    const wetText = far(ma) ? farText(ma, b) : mid;
    // far ahead, an onset window in the same part of day as the rain is not a separate time ("Possible rain, then
    // light rain Tuesday afternoon to early Wednesday", not "Possible rain Tuesday afternoon · Light rain Tuesday …")
    // (judged on the two-day form, so naming the day once does not change which wording is chosen)
    const wetFull = far(ma) ? (coarseA(ma) ? partWindow(s, ma, b, n.from, false) : fromPart(ma)) : mid;
    text = far(a) && coarseA(a) && wetFull.startsWith(onset) ? `Possible rain, then ${name.toLowerCase()} ${wetText}`
      : `Possible rain ${onset} · ${name} ${wetText}`;
    range = '';
  }
  // today's total (Dec 28): labelled, for an event that starts today; the event keeps its own amount (whole model
  // periods only; with a possible onset, the measurable part's). When the two would read the same, only the labelled
  // today's total is shown, so the card never repeats one figure for two different spans
  const tt = calDay(s, Math.floor(a)) === calDay(s, Math.floor(n.from)) ? todayTotal(s) : null;
  const own = shownAmount(amount ?? (m >= 0 ? periodAmount(nativeIntervals(s), ps[m].start, b) : null));
  const today = tt === null || (own !== null && amountText(own) === amountText(tt)) ? null : `Today’s total: ${amountText(tt).toLowerCase()}`;
  const shown = own;
  let cont: string | null = null;
  if (continues) {
    // occurrence-only rain after the event (Dec 28 review): "Rain at times through Friday." Far ahead the day only;
    // near, the part of day; never a clock time from a model period's edge
    const cb = continues.b, last = Math.ceil(cb) - 1;
    const strongest = ps.filter(p => p.start >= continues!.a && p.end <= cb).reduce((x, p) => Math.max(x, RANK[p.cls]), 0);
    const until = far(last) ? fullDay[dayName(s, last)] : partPhrase(s, last, last + 1, n.from);
    cont = `Rain at times through ${until}${strongest > Math.max(...wet.map(p => RANK[p.cls])) ? ', with heavier periods' : ''}.`;
  }
  let resumes: string | null = null;
  if (resumeAt !== null) {
    // the model period the next round starts in (a partial block keeps its full span), else the radar hour
    const r0 = resumeAt, blk = coarseAt(s, Math.floor(r0))
      ? (s.rainBlocks ?? []).find(x => x.res > 1 && (x.blockStartHour ?? x.startHour) <= r0 && r0 < (x.blockEndHour ?? x.endHour)) : undefined;
    const ra = blk ? (blk.blockStartHour ?? blk.startHour) : r0, rb = blk ? (blk.blockEndHour ?? blk.endHour) : r0 + 1;
    const top = ps.filter(p => p.end > r0 && p.start < rb && WET.includes(p.cls)).reduce<PeriodClass>((x, p) => RANK[p.cls] > RANK[x] ? p.cls : x, 'light');
    const when = far(ra) ? partPhrase(s, ra, rb, n.from) : blk ? betweenText(s, ra, rb, n.from) : `from ${clockAtFrac(s, r0)}`;
    resumes = `${CLASS_NAME[top]} returns ${when}.`;
  }
  return { text, summary: [range, shown === null ? '' : amountText(shown)].filter(Boolean).join(' · '),
           start: a, end: b, cls, heaviest, continues: cont, today, onset: onsetLine, resumes, through: continues?.b ?? b };
}

/** A useful dry stretch (spec section 10; Nov 30): the first run of engine-dry periods of at least DRY_STRETCH_MIN_H
 *  after rain (measurable or possible) has begun, that ends where rain is again possible or forecast. It never crosses
 *  possible rain or missing data, and is not named when it only runs to the end of the coverage or into a data gap.
 *  Wording follows lead time (the upcoming-event rule):
 *    today and tomorrow      "Dry stretch overnight · 10 PM–4 AM" (as before)
 *    a far start or end      clock times only where near: "Dry from 1 AM tomorrow until Thursday morning" */
export function dryStretch(s: Scenario, n: NextRain): string | null {
  return dryStretchAt(s, n)?.text ?? null;
}

/**
 * Dry windows for planning (Dec 28; review the same day). A dry stretch is shown only when it is nearby: it starts
 * within Next rain's horizon (HORIZON_H, the next 24 hours). A distant break is never substituted: Looking ahead
 * already shows those days. When no nearby stretch is established and today's rain comes from multi-hour model
 * periods, the card says the breaks' timing is uncertain; the reason (the periods' length) belongs to the evidence.
 */
export function dryWindows(s: Scenario, n: NextRain): { line: string | null; evidence: string | null } {
  const found = dryStretchAt(s, n);
  if (found && found.a < n.from + HORIZON_H) return { line: found.text, evidence: null };
  const endToday = (calDay(s, Math.floor(n.from)) + 1) * 24 - s.startHourLocal;
  const first = n.periods.find(p => p.start < endToday && WET.includes(p.cls));
  if (!first) return { line: null, evidence: null };
  const res: number[] = [];
  for (let h = Math.max(Math.ceil(first.start), Math.ceil(n.from)); h < Math.min(endToday, n.to); h++) if (coarseAt(s, h)) {
    // the model period holding the hour (a radar hour can share a partial model block's span: Dec 28 9 AM)
    const iv = (s.rainBlocks ?? []).find(b => b.res > 1 && (b.blockStartHour ?? b.startHour) <= h && h < (b.blockEndHour ?? b.endHour));
    res.push(iv?.res ?? 3);
  }
  if (!res.length) return { line: null, evidence: null };
  const lo = Math.min(...res), hi = Math.max(...res);
  return { line: 'Timing of dry breaks today is uncertain.',
           evidence: `Today’s forecast comes in ${lo === hi ? `${lo}-hour` : `${lo}- to ${hi}-hour`} periods, so a dry break inside a period can’t be placed.` };
}

function dryStretchAt(s: Scenario, n: NextRain): { a: number; text: string } | null {
  const r = (a: number, text: string) => ({ a, text });
  const ps = n.periods, firstWet = ps.findIndex(p => p.cls !== 'dry' && p.cls !== 'unknown');
  if (firstWet < 0) return null;
  for (let i = firstWet + 1; i < ps.length; i++) {
    if (ps[i].cls !== 'dry') continue;
    let j = i; while (j + 1 < ps.length && ps[j + 1].cls === 'dry') j++;          // adjacent dry periods are one stretch
    const a = ps[i].start, b = ps[j].end, after = ps[j + 1];
    if (b - a >= DRY_STRETCH_MIN_H && after && after.cls !== 'unknown') {
      const far = (h: number) => calDay(s, Math.floor(h)) - calDay(s, Math.floor(n.from)) >= 2;
      if (!far(a) && !far(b - 1e-9)) return r(a, `Dry stretch ${partPhrase(s, a, b, n.from)} · ${rangeText(s, a, b, n.from)}`);
      const at = (h: number) => far(h) ? partPhrase(s, h, h + 1, n.from)
        : `${clockAtFrac(s, h)}${calDay(s, Math.floor(h)) === calDay(s, Math.floor(n.from)) ? '' : ' tomorrow'}`;
      // an edge from a multi-hour forecast period far ahead is not when rain stops or starts (Nov 30): the stretch is
      // named by the whole parts of days it covers ("Dry from 4 AM tomorrow through Wednesday night")
      const wp = wholeParts(s, a, b);
      if (wp && ((far(a) && coarseAt(s, Math.floor(a) - 1)) || (far(b - 1e-9) && coarseAt(s, Math.ceil(b)))))
        return r(a, `Dry from ${far(a) && coarseAt(s, Math.floor(a) - 1) ? partPhrase(s, wp.first[0], wp.first[1], n.from) : at(a)}`
          + (far(b - 1e-9) && coarseAt(s, Math.ceil(b)) ? ` through ${partPhrase(s, wp.last[0], wp.last[1], n.from)}` : ` until ${at(b)}`));
      return r(a, `Dry from ${at(a)} until ${at(b)}`);
    }
    i = j;
  }
  return null;
}

/** No rain event in the coverage (Nov 30): how far the forecast is dry. A forecast that reaches its normal horizon
 *  (the end of its search: the seventh future day, as Looking ahead) is simply dry through its last day ("Dry through Friday"); only an actual gap or a
 *  shortened forecast is called out, with the last hour known to be dry. */
export function dryStatement(s: Scenario, n: NextRain): { text: string; note: string | null } {
  const gap = n.periods.find(p => p.cls !== 'dry');                  // only missing data can be left here
  const k = gap ? gap.start : n.to;
  if (k <= n.from + 1e-9) return { text: 'Rain forecast unavailable', note: 'No forecast data for the coming hours.' };
  const last = Math.ceil(k) - 1;
  if (!gap && k >= Math.min(stripEnd(s), nextRainEnd(s))) {
    const d = calDay(s, last) - calDay(s, Math.floor(n.from));
    return { text: `Dry through ${d === 0 ? 'tonight' : d === 1 ? 'tomorrow' : fullDay[dayName(s, last)]}`, note: null };
  }
  // a card whose hourly states stop before its daily rows (cards from before Nov 30): only the hourly forecast ends
  return { text: `Dry through ${timeAt(s, last)}`,
           note: gap ? 'Forecast data is missing after that.' : s.rainHours?.some(r => r.endHour > k)
             ? 'The hourly rain forecast ends there.' : 'No forecast after that yet.' };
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

