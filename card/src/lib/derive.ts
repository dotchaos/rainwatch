/**
 * Everything time-based on the card is derived here from the scenario's forecast (the 72-hour
 * timeline, hourly snapshots and daily rows). Fixtures supply forecast data and non-timing advice;
 * they never type a time, a window, a "hottest period" or an "outdoor window" by hand.
 */
import type { RainInterval, Scenario } from '../types';
import { ICON_WORDS, PRECIP, resolveIcon } from './icons';
import { clockAt, clockText, daysAt, isUnknown, knownUntil, levelLabels, timeAt, windowLabel } from './rules';

/** Hours of warning before the first top-rung window ("prepare before"). Provisional design constant. */
export const PREPARE_LEAD_H = 2;
/** Minimum length of a dry stretch worth pointing out, and the daytime it must fall in (local hours). */
export const DRY_MIN_H = 2;
const DAY_START = 7, DAY_END = 19;   // daylight for errands and walks (7 AM–7 PM)

export const sevAt = (s: Scenario, h: number) =>
  s.timeline?.intervals.find(p => p.startHour <= h && h < p.endHour)?.severity ?? 0;

/** Contiguous runs of the top rung (Sandbags / Extreme). `sure` only if every hour in the run is 'higher'. */
export function criticalWindows(s: Scenario) {
  const iv = [...(s.timeline?.intervals ?? [])].filter(p => p.severity === 3).sort((a, b) => a.startHour - b.startHour);
  const out: { startHour: number; endHour: number; sure: boolean; label: string }[] = [];
  for (const p of iv) {
    const last = out[out.length - 1];
    if (last && last.endHour === p.startHour) { last.endHour = p.endHour; last.sure = last.sure && p.confidence === 'higher'; }
    else out.push({ startHour: p.startHour, endHour: p.endHour, sure: p.confidence === 'higher', label: '' });
  }
  return out.map(w => ({ ...w, label: windowLabel(s, w) }));
}

const fullDay: Record<string, string> = { Sun: 'Sunday', Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday', Sat: 'Saturday' };
const localHour = (s: Scenario, h: number) => (s.startHourLocal + h) % 24;
const dayIndexAt = (s: Scenario, h: number) => daysAt(s.startDay, s.startHourLocal).findIndex(d => d.start <= h && h < d.end);
/** "today", "tomorrow" or a day name, relative to the scenario's start. */
function relDay(s: Scenario, h: number) {
  const i = dayIndexAt(s, h);
  return i === 0 ? 'today' : i === 1 ? 'tomorrow' : clockAt(s.startDay, s.startHourLocal, h).day;
}
const clock = (s: Scenario, h: number) => clockText(clockAt(s.startDay, s.startHourLocal, h));
const span = (s: Scenario, a: number, b: number) => windowLabel(s, { startHour: a, endHour: b }).replace(/^\w+ /, '');
export const cap = (t: string) => t[0].toUpperCase() + t.slice(1);
const joinAnd = (xs: string[]) => xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`;

/**
 * The next action window, from the same intervals the chart draws: the next rain event (contiguous rain hours
 * from now), its highest rung, and the hours of that rung's first run. `sure` only if every hour is 'higher'.
 */
export function actionWindow(s: Scenario) {
  const iv = s.timeline?.intervals ?? [];
  let a = 0; while (a < 72 && sevAt(s, a) === 0) a++;
  if (a >= 72) return null;
  let b = a; while (b < 72 && sevAt(s, b) > 0) b++;                       // the event: a..b
  let rung = 0; for (let h = a; h < b; h++) rung = Math.max(rung, sevAt(s, h));
  let ra = a; while (sevAt(s, ra) !== rung) ra++;
  let rb = ra; while (rb < b && sevAt(s, rb) === rung) rb++;               // first run of the top rung: ra..rb
  const sure = iv.filter(p => p.endHour > ra && p.startHour < rb).every(p => p.confidence === 'higher');
  return { rung, action: levelLabels(s)[rung], startHour: ra, endHour: rb, eventStart: a, eventEnd: b, sure,
           label: windowLabel(s, { startHour: ra, endHour: rb }) };
}

/** Rain events: maximal runs of hours with any interval (a gap is a forecast-dry stretch). */
export function rainEvents(s: Scenario) {
  const out: { start: number; end: number; rung: number; sure: boolean; intermittent: boolean }[] = [];
  let h = 0;
  while (h < 72) {
    if (sevAt(s, h) === 0) { h++; continue; }
    const a = h; while (h < 72 && sevAt(s, h) > 0) h++;
    const iv = (s.timeline?.intervals ?? []).filter(p => p.severity > 0 && p.endHour > a && p.startHour < h);
    out.push({ start: a, end: h, rung: Math.max(...iv.map(p => p.severity)),
               sure: iv.every(p => p.confidence === 'higher'), intermittent: iv.some(p => p.pattern === 'intermittent') });
  }
  return out;
}

const PARTS: [number, number, string][] = [[0, 6, 'overnight'], [6, 12, 'morning'], [12, 17, 'afternoon'], [17, 22, 'evening'], [22, 24, 'night']];
/** "this afternoon and evening", "tomorrow morning", "Monday afternoon": parts of day an event touches, no hours. */
function partsPhrase(s: Scenario, a: number, b: number) {
  const parts: string[] = [];
  for (let h = a; h < b; h++) { const p = PARTS.find(([x, y]) => localHour(s, h) >= x && localHour(s, h) < y)![2]; if (!parts.includes(p)) parts.push(p); }
  const d = relDay(s, a), list = joinAnd(parts);
  if (d === 'today') return parts.length === 1 && parts[0] === 'night' ? 'tonight' : `this ${list}`;
  return `${d} ${list}`;
}

/** One start-to-end range for an event that spans days (Nov 22): "Tuesday evening through early Wednesday".
 *  Start: the part of day it begins ("this evening", "tonight", "tomorrow evening", "Tuesday evening"). End: the part
 *  of day of its last hour; midnight–6 AM reads "early <day>", so it never implies the next morning. From the existing
 *  event hours only: no new timing. */
export function rangePhrase(s: Scenario, a: number, b: number) {
  const part = (h: number) => PARTS.find(([x, y]) => localHour(s, h) >= x && localHour(s, h) < y)![2];
  const name = (h: number) => { const d = relDay(s, h); return d === 'today' || d === 'tomorrow' ? d : fullDay[d] ?? d; };
  const d0 = name(a), p0 = part(a);
  const start = d0 === 'today' ? (p0 === 'night' ? 'tonight' : `this ${p0}`) : `${d0} ${p0}`;
  const e = b - 1, d1 = name(e), p1 = part(e);
  return `${start} through ${p1 === 'overnight' ? `early ${d1}` : `${d1} ${p1}`}`;
}

/**
 * Plan for a day whose rain stays at the first rung: the next rain day's events.
 *   continuous   one steady event                      "Rain jacket, about 1–10 PM"
 *   separate     2+ events split by forecast-dry hours "Rain jacket, 1–3 PM and 6–10 PM"
 *   intermittent showers without reliable timing      "Rain jacket this afternoon and evening. Breaks possible."
 * Returns null when that day reaches Rain boots or higher (the existing action-window wording applies).
 */
export function jacketPlan(s: Scenario) {
  const ev = rainEvents(s);
  if (!ev.length) return null;
  const day = dayIndexAt(s, ev[0].start);
  const today = ev.filter(e => dayIndexAt(s, e.start) === day);
  if (today.some(e => e.rung > 1)) return null;
  const sure = today.every(e => e.sure);
  const kind: 'continuous' | 'separate' | 'intermittent' =
    today.some(e => e.intermittent) && !sure ? 'intermittent' : today.length > 1 ? 'separate' : 'continuous';
  return { kind, events: today, sure, day };
}

/** True when rain up to hour b has no forecast end: the data stops (unknown) or the graph ends there. Its last hour
 *  is where the forecast runs out, not when the rain stops, so it is never worded as an end time. */
export const openEnd = (s: Scenario, b: number) => b >= 72 || isUnknown(s, b);
/** Rain starting within this many hours counts as happening now: "Rain until about 11 PM", never "from about 8–11 PM"
 *  read at 8, and never "Dry until then" (v0.17). */
export const NOW_H = 1;
/** The current hour as an offset from the card's start: 0 when fresh, more as the card ages between updates (ageCard). */
export const nowAt = (s: Scenario) => s.nowOffset ?? 0;
export const isNowAt = (s: Scenario, h: number) => h <= nowAt(s) + NOW_H;
/** Plain-language "when" for hours a..b: "now until 2 PM", "11 AM–1 PM"; prefixed "about" when timing may shift.
 *  Open-ended rain gives only its start: "from about 5 PM", or "now". */
function when(s: Scenario, a: number, b: number, sure: boolean) {
  if (openEnd(s, b)) return isNowAt(s, a) ? 'now' : `from ${sure ? '' : 'about '}${clock(s, a)}`;
  if (isNowAt(s, a)) return sure ? `until ${clock(s, b)}` : `until about ${clock(s, b)}`;
  return sure ? span(s, a, b) : `about ${span(s, a, b)}`;
}

/** "Thu 4–9 PM and Fri 8 AM–4 PM", hedged once ("around …") when all are uncertain, per window when mixed. */
function windowList(ws: { label: string; sure: boolean }[]) {
  if (ws.every(w => !w.sure)) return `around ${joinAnd(ws.map(w => w.label))}`;
  return joinAnd(ws.map(w => w.sure ? w.label : `about ${w.label}`));
}

/** Labelled chart windows: top-rung peaks when there are any (v0.19: one per burst), otherwise the next action window. */
export function labelledWindows(s: Scenario) {
  const crit = s.hazard === 'rain' || s.hazard === 'flood' ? peakWindows(s) : criticalWindows(s);
  if (crit.length || s.hazard !== 'rain') return crit.map(w => ({ ...w, rung: 3 }));
  const plan = jacketPlan(s);
  if (plan) return plan.events.map(e => ({ startHour: e.start, endHour: e.end, sure: e.sure, rung: 1,
    label: plan.kind === 'intermittent' ? `${clockAt(s.startDay, s.startHourLocal, e.start).day} on and off` : windowLabel(s, { startHour: e.start, endHour: e.end }) }));
  const w = actionWindow(s);
  return w ? [{ startHour: w.startHour, endHour: w.endHour, sure: w.sure, label: w.label, rung: w.rung }] : [];
}

const MAY_SHIFT = 'Timing is approximate.';   // (was "Timing may shift.", v0.17)

export interface DerivedAlert { level: string; headline: string; summary: string; }

/** The action-first alert, or null when the forecast never reaches the top rung. */
export function deriveAlert(s: Scenario): DerivedAlert | null {
  const wins = criticalWindows(s);
  if (!wins.length || !s.alert) return null;
  if (s.hazard === 'flood') {
    const h = floodHero(s);
    if (!h) return null;
    return { level: h.voice === 'action' ? 'SANDBAGS · DRIVEWAY FLOOD RISK' : 'POTENTIAL DRAINAGE FLOODING',
             headline: `${h.headline}.`, summary: h.detail };
  }
  if (s.hazard === 'heat') {
    const days = [...new Set(wins.map(w => clockAt(s.startDay, s.startHourLocal, w.startHour).day))];
    const num = (v: number | null): v is number => v !== null;
    const maxHigh = Math.max(...s.days.map(d => d.highF).filter(num)), maxLow = Math.max(...s.days.map(d => d.lowF).filter(num));
    const hottest = windowList(wins);
    return {
      level: `EXTREME HEAT · ${days.map(d => fullDay[d].toUpperCase()).join(' & ')}`,
      headline: `Plan to stay cool. ${maxHigh >= 100 ? '100°+' : `${maxHigh}°`} ahead.`,
      summary: `Hottest ${hottest}.` + (wins.every(w => w.sure) ? '' : ` ${MAY_SHIFT}`)
        + (maxLow >= 70 ? ` Lows near ${maxLow}° may offer little relief overnight.` : ''),
    };
  }
  return null;
}

/** The one practical line: next dry stretch (rain), best outdoor window (heat), or the fixture's calm-day note. */
/** '~0.5"', '<0.1"' or null (nothing worth a number). Tenths: the runs don't support more precision. */
/**
 * The one rounding policy for every displayed rain amount (v0.16): tenths, rounded half up (0.15 → 0.2, 0.85 → 0.9)
 * from the engine's two-decimal values. Under 0.05" nothing; 0.05–0.09" is "under 0.1". toFixed is never used for
 * amounts: its binary rounding gave 0.15 → 0.1 but 0.25 → 0.3, so equal-looking amounts rounded different ways.
 */
export const tenths = (x: number) => (Math.floor(x * 10 + 0.5 + 1e-9) / 10).toFixed(1);
export function rainAmount(x: number | undefined): string | null {
  if (x === undefined || x < 0.05) return null;
  return x < 0.1 ? '<0.1"' : `~${tenths(x)}"`;
}
const amountOf = (s: Scenario, a: number, b: number) => s.rainTotals?.find(t => t.startHour === a && t.endHour === b)?.medianIn;
function amountNote(s: Scenario, a: number, b: number): string | null {
  if (openEnd(s, b)) return null;           // a total that stops where the forecast stops is not the event's total
  const x = amountOf(s, a, b);
  return x === undefined || x < 0.05 ? null : x < 0.1 ? 'Under 0.1" of rain.' : `About ${tenths(x)}" of rain.`;
}
/** The next rain stretch, when it is more than a day after hour `from`, as "More rain Wed 1–9 AM, about 0.9".".
 *  Sooner rain is already implied by "Then dry …", so it is not repeated. */
function laterRain(s: Scenario, from: number): string | null {
  const e = rainEvents(s).find(x => x.start >= from);
  if (!e || e.start - from < 24) return null;
  if (openEnd(s, e.end)) return `More rain from ${timeAt(s, e.start)}.`;   // no end time and no partial amount
  const x = amountOf(s, e.start, e.end);
  const amt = x === undefined || x < 0.05 ? '' : x < 0.1 ? ', under 0.1"' : `, about ${tenths(x)}"`;
  return `More rain ${windowLabel(s, { startHour: e.start, endHour: e.end })}${amt}.`;
}

export function deriveInsight(s: Scenario): { headline: string; detail: string } | null {
  if (s.hazard === 'rain' || s.hazard === 'flood') {
    if (s.hazard === 'flood') return floodStorm(s) ? null : deriveInsight(asRainDay(s));   // the alert leads when a storm does
    const aw = actionWindow(s);
    if (!aw) return knownUntil(s) < 72 ? partialDry(s)
      : dryRange(s, nowAt(s), 72) ? { headline: 'Dry for the next 3 days', detail: 'No rain worth a jacket in the forecast.' } : s.insight ?? null;
    const plan = jacketPlan(s);
    if (plan && plan.kind === 'intermittent') {
      const jacket = levelLabels(s)[1], first = plan.events[0], last = plan.events[plan.events.length - 1];
      const notes: string[] = [];
      if (plan.events.length === 1) { const amt = amountNote(s, first.start, first.end); if (amt) notes.push(amt); }
      const later = laterRain(s, last.end); if (later) notes.push(later);
      if (!plan.sure) notes.push(MAY_SHIFT);
      const cov = coverageNote(s); if (cov) notes.push(cov);
      return { headline: `${jacket} ${partsPhrase(s, first.start, last.end)}`, detail: notes.join(' ') };
    }
    if (plan) {
      const jacket = levelLabels(s)[1], first = plan.events[0], last = plan.events[plan.events.length - 1];
      const notes: string[] = [];
      if (plan.events.length === 1) { const amt = amountNote(s, first.start, first.end); if (amt) notes.push(amt); }
      // "after" needs hours after the rain: an event that runs to the end of the 72 hours has none (Nov 30)
      const more = dryUntil(s, last.end), after = last.end < 72 && more >= 72;
      const times = plan.events.length === 1
        ? when(s, first.start, first.end, plan.sure)
        : (plan.sure ? '' : 'about ') + joinAnd(plan.events.map(e => openEnd(s, e.end) ? (isNowAt(s, e.start) ? 'now' : `from ${clock(s, e.start)}`)
          : isNowAt(s, e.start) ? `until ${clock(s, e.end)}` : span(s, e.start, e.end)));
      const head = `${isNowAt(s, first.start) ? 'Now' : cap(relDay(s, first.start))}: ${jacket}, ${times}`;
      if (plan.kind === 'separate' && plan.events.slice(1).every((e, i) => dryRange(s, plan.events[i].end, e.start))) notes.push('Dry in between.');
      if (!isNowAt(s, first.start) && knownBefore(s, first.start) && dryRange(s, nowAt(s), first.start)) notes.push(after ? 'Dry before and after.' : 'Dry until then.');
      else if (after) notes.push('Dry after that.');
      const later = laterRain(s, last.end);
      if (later) notes.push(later);                      // the next rain matters more than the next dry spell
      else if (more < 72 && !dryCut(s, last.end)) { const dry = nextDry(s, last.end); if (dry) notes.push(`Then dry ${dry}.`); }
      if (!plan.sure) notes.push(MAY_SHIFT);
      const cov = coverageNote(s); if (cov) notes.push(cov);
      return { headline: head, detail: notes.join(' ') };
    }
    const day = cap(relDay(s, aw.startHour));
    const headline = `${isNowAt(s, aw.startHour) ? 'Now' : day}: ${aw.action}, ${when(s, aw.startHour, aw.endHour, aw.sure)}`;
    const notes: string[] = [];
    { const amt = amountNote(s, aw.eventStart, aw.eventEnd); if (amt) notes.push(amt); }
    const more = dryUntil(s, aw.eventEnd), after = aw.eventEnd < 72 && more >= 72;   // see the plan branch (Nov 30)
    const dryBefore = !isNowAt(s, aw.eventStart) && knownBefore(s, aw.eventStart) && dryRange(s, nowAt(s), aw.eventStart);
    if (dryBefore) notes.push(after ? 'Dry before and after.' : 'Dry until then.');
    if (aw.rung > 1 && (aw.eventStart < aw.startHour || aw.eventEnd > aw.endHour))
      notes.push(`${levelLabels(s)[1]} ${when(s, aw.eventStart, aw.eventEnd, aw.sure)}.`);
    const later = laterRain(s, aw.eventEnd);
    const dry = more >= 72 || later || dryCut(s, aw.eventEnd) ? null : nextDry(s, aw.eventEnd);
    // after-only sentence: when the rain is now, or (v0.28) when the hours before it are not all dry
    if (after && !dryBefore && (isNowAt(s, aw.eventStart) || knownBefore(s, aw.eventStart))) notes.push('Dry after that.');
    else if (later) notes.push(later);
    else if (dry) notes.push(`Then dry ${dry}.`);
    if (!aw.sure) notes.push(MAY_SHIFT);
    const cov = coverageNote(s); if (cov) notes.push(cov);
    return { headline, detail: notes.join(' ') };
  }
  if (s.hazard === 'heat') {
    const dayNames: string[] = [], ends: number[] = [];
    for (const w of criticalWindows(s)) {
      const di = dayIndexAt(s, w.startHour), d = daysAt(s.startDay, s.startHourLocal)[di];
      let h = d.start; while (h < d.end && sevAt(s, h) < 2) h++;           // first Very hot or worse hour that day
      if (localHour(s, h) <= DAY_START) continue;
      dayNames.push(fullDay[clockAt(s.startDay, s.startHourLocal, h).day]); ends.push(h);
    }
    if (!ends.length) return null;
    const same = new Set(ends.map(h => localHour(s, h))).size === 1;
    return same
      ? { headline: `Best outdoor window: Before ${clock(s, ends[0])}`, detail: `On ${joinAnd(dayNames)}, mornings are the safer choice.` }
      : { headline: 'Best outdoor window: mornings', detail: joinAnd(ends.map((h, i) => `${dayNames[i]} before ${clock(s, h)}`)) + '.' };
  }
  if (s.hazard === 'none' && knownUntil(s) < 72) return partialDry(s);
  return s.insight ?? null;
}

/** When rain (or heat) is still forecast in the outlook's last hour: say where the outlook ends, and nothing
 *  about what comes after it. Unknown hours never count. Shown in More information, not the hero (v0.12.3). */
export function edgeNote(s: Scenario): string | null {
  if ((s.hazard !== 'rain' && s.hazard !== 'flood' && s.hazard !== 'heat') || sevAt(s, 71) === 0 || isUnknown(s, 71)) return null;
  return `Still ${s.hazard === 'heat' ? 'hot' : 'raining'} at ${timeAt(s, 72)}, where this outlook ends.`;
}

/** First hour at or after `from` that is rain or has no forecast (72 if dry and known to the end). */
/** The engine classifies hour h dry (rainSignals, v0.27). Cards without rainSignals keep the earlier wording. */
const sigDry = (s: Scenario, h: number) => !s.rainSignals || s.rainSignals.hours[h]?.state === 'dry';
/** Every hour in [a, b) is dry by the engine's states: the only basis for a categorical dry sentence (v0.28). */
const dryRange = (s: Scenario, a: number, b: number) => { for (let h = a; h < b; h++) if (!sigDry(s, h)) return false; return true; };
function dryUntil(s: Scenario, from: number) {
  let h = from; while (h < 72 && sevAt(s, h) === 0 && !isUnknown(s, h) && sigDry(s, h)) h++;
  return h;
}
/** The dry stretch was cut short only by hours the engine calls possible or unknown (no rain worth gear follows):
 *  omit the dry sentence rather than substitute a shorter "Then dry …" (v0.28). */
function dryCut(s: Scenario, from: number) {
  let h = from; while (h < 72 && sevAt(s, h) === 0 && !isUnknown(s, h)) h++;
  return h >= 72 && dryUntil(s, from) < 72;
}
const knownBefore = (s: Scenario, h: number) => { for (let k = 0; k < h; k++) if (isUnknown(s, k)) return false; return true; };
/** "Forecast only covers through Tue 11 PM." (the last hour with data) when the chart is not fully covered. */
export function coverageNote(s: Scenario): string | null {
  const k = knownUntil(s);
  return k >= 72 ? null : k === 0 ? 'No rain forecast available right now.' : `Forecast only covers through ${timeAt(s, k - 1)}.`;
}
/** Calm or rain-free start with a gap: dry only as far as the data goes, never "the next 3 days". */
function partialDry(s: Scenario) {
  const k = knownUntil(s);
  if (k === 0) return { headline: 'Rain forecast unavailable', detail: 'Check back shortly.' };
  // possible hours before the gap: never "Dry through …"; the engine's own state-aware headline stands (Nov 30)
  if (!dryRange(s, nowAt(s), k)) return s.insight ?? null;
  return { headline: `Dry through ${timeAt(s, k - 1)}`, detail: 'No forecast after that yet.' };
}

/** The next daylight dry stretch of DRY_MIN_H+ hours at or after hour `from`, as "2–7 PM" / "tomorrow 7 AM–12 PM". */
function nextDry(s: Scenario, from: number): string | null {
  let a = -1;
  for (let h = from; h <= 72; h++) {
    const ok = h < 72 && sevAt(s, h) === 0 && !isUnknown(s, h) && sigDry(s, h) && localHour(s, h) >= DAY_START && localHour(s, h) < DAY_END
      && (a < 0 || dayIndexAt(s, h) === dayIndexAt(s, a));
    if (ok && a < 0) a = h;
    if (!ok && a >= 0) {
      // name the day unless the dry stretch is on the same day as the last rain hour (rain ending at midnight ends the day before)
      if (h - a >= DRY_MIN_H) return (dayIndexAt(s, a) === dayIndexAt(s, Math.max(0, from - 1)) ? '' : `${relDay(s, a)} `) + span(s, a, h);
      a = (h < 72 && sevAt(s, h) === 0 && !isUnknown(s, h) && sigDry(s, h) && localHour(s, h) >= DAY_START && localHour(s, h) < DAY_END) ? h : -1;
    }
  }
  return null;
}

/** Label for an hour of the Next hours row: "Now" for the current (partial) hour, then "1 PM", "Noon", "Midnight".
 *  `day` is set at each midnight so the row can mark where a new day starts. */
export function hourLabel(s: Scenario, at: number): { text: string; day: string | null } {
  const c = clockAt(s.startDay, s.startHourLocal, at);
  return { text: at === nowAt(s) ? 'Now' : cap(clockText(c)), day: at > nowAt(s) && c.hour === 12 && c.meridiem === 'AM' ? c.day : null };
}

/** Subtitle for the 3-day list, from the daily rows and timeline (empty when there is no clear story). */
export function deriveDaysSummary(s: Scenario): string {
  if (s.hazard === 'heat') {
    const i = s.days.reduce((b, d, k) => (d.highF ?? -999) > (s.days[b].highF ?? -999) ? k : b, 0);
    return i === 0 ? 'Hottest today' : `Heat peaks ${s.days[i].label.toLowerCase() === 'tomorrow' ? 'tomorrow' : s.days[i].label}`;
  }
  if ((s.hazard === 'rain' || s.hazard === 'flood') && s.timeline && knownUntil(s) >= 72) {
    const ranges = daysAt(s.startDay, s.startHourLocal).slice(0, 3);
    const worst = ranges.map(d => { let m = 0; for (let h = d.start; h < d.end; h++) m = Math.max(m, sevAt(s, h)); return m; });
    const top = Math.max(...worst);
    const names = s.days.map((d, k) => k < 2 ? d.label.toLowerCase() : d.label);
    if (top >= 2 && worst[2] < top) return cap(`worst ${joinAnd(names.filter((_, k) => worst[k] === top))}, easing ${names[2]}`);
  }
  return '';
}

// ---------------------------------------------------------------------------------------------------------------
// Integrated design (v0.12): Now & next, and the calendar-day block graph. Both are built only from the derivations
// above, so the hero, the graph and the advice can never disagree.

export interface NowNext {
  headline: string;
  detail: string;
  /** One actionable line: gear with its window, Sandbags with its window, or the heat action. */
  action?: { icon: 'boots' | 'shield' | 'sun'; text: string; risk: boolean };
  /** Required small print (flood: what to do and the local-validation caveat). */
  note?: string;
  /** The headline is about rain that has not started (its first hour is past the "now" hours): the hero labels it
   *  "Next rain" (Nov 22). Uses the same isNowAt test as the headline's own wording, so the two cannot disagree. */
  upcoming?: boolean;
}
/** "6–9 PM" today; "Fri 8 AM–4 PM" on another day. */
const windowShort = (s: Scenario, a: number, b: number) => dayIndexAt(s, a) === 0 ? span(s, a, b) : windowLabel(s, { startHour: a, endHour: b });
const NUMBER_WORDS = ['', 'One', 'Two', 'Three', 'Four'];

export function nowNext(s: Scenario): NowNext | null {
  const ins = deriveInsight(s), al = deriveAlert(s);
  if (al && s.alert) {
    const w = criticalWindows(s)[0];
    if (s.hazard === 'flood') {
      const h = floodHero(s)!;
      return { headline: h.headline, detail: h.detail, action: { icon: 'shield', text: h.action, risk: h.voice === 'action' }, note: h.note };
    }
    const d = relDay(s, w.startHour), at = `${w.sure ? '' : 'about '}${span(s, w.startHour, w.endHour)}`;
    return {                                                     // extreme heat: the event and its first window
      headline: `Dangerous heat ${d === 'today' ? `from ${at}` : `${d}, ${at}`}`,
      detail: al.summary,
      // the outdoor window is the actionable advice, so it becomes the action line (not one more sentence)
      action: { icon: 'sun', text: ins ? ins.headline.replace(': Before', ': before') : s.alert.actionTitle, risk: false },
    };
  }
  if (s.hazard === 'flood' && !floodStorm(s)) return nowNext(asRainDay(s));   // no storm leads: an ordinary rain day
  if (s.hazard !== 'rain') return ins;                           // calm and ordinary heat: the insight as is
  const aw = actionWindow(s);
  if (!aw || !ins) return ins;
  const plan = jacketPlan(s);
  // the detail keeps every note except the one that restates the gear window (the headline and action carry it)
  const notes = ins.detail.split(/(?<=\.)\s+/).filter(n => n && !n.startsWith(levelLabels(s)[1]) && !n.startsWith(levelLabels(s)[2]));
  let headline: string, upcoming = false;
  if (plan?.kind === 'separate' && plan.events.length <= 4) {
    headline = `${NUMBER_WORDS[plan.events.length]} rounds of rain ${relDay(s, plan.events[0].start)}`;
    upcoming = !isNowAt(s, plan.events[0].start);
    notes.unshift(`Rain ${joinAnd(plan.events.map(e => when(s, e.start, e.end, e.sure)))}.`.replace(' and ', ', then '));
  } else {
    const multi = plan?.kind === 'intermittent';
    const a = multi ? plan!.events[0].start : aw.eventStart, b = multi ? plan!.events[plan!.events.length - 1].end : aw.eventEnd;
    const d = relDay(s, a), word = rainWord(s, a, b), sure = multi ? plan!.sure : aw.sure;
    upcoming = !isNowAt(s, a);
    headline = !isNowAt(s, a) && dayIndexAt(s, a) !== dayIndexAt(s, Math.max(a, b - 1)) && !openEnd(s, b)
      ? `${word} ${rangePhrase(s, a, b)}`                                   // spans days: one start-to-end range (Nov 22)
      : openEnd(s, b) ? (isNowAt(s, a) ? `${word} now` : `${word} ${d === 'today' ? '' : `${d} `}from ${sure ? '' : 'about '}${clock(s, a)}`)
      : isNowAt(s, a) ? `${word} ${when(s, a, b, sure)}`
      : `${word} ${d === 'today' ? '' : `${d} `}from ${sure ? '' : 'about '}${span(s, a, b)}`;
    // the forecast has rain now but the radar sees none over the point: say so (words only, the forecast stands)
    if (isNowAt(s, a) && s.observedNow?.rainingNow === false) notes.unshift('Dry right now.');
  }
  // rain still falling when the data stops: say so in place of the bare coverage line
  if (isUnknown(s, aw.eventEnd)) {
    const k = notes.findIndex(n => n.startsWith('Forecast only covers through'));
    const still = `Still raining at ${timeAt(s, aw.eventEnd - 1)}, where the forecast ends.`;
    if (k >= 0) notes[k] = still; else notes.push(still);
  }
  const gearWhen = openEnd(s, aw.endHour) && aw.endHour === aw.eventEnd
    ? `from ${dayIndexAt(s, aw.startHour) === 0 ? clock(s, aw.startHour) : timeAt(s, aw.startHour)}` : windowShort(s, aw.startHour, aw.endHour);
  // the upcoming-event module carries the later event: don't also name it in the detail ("More rain …")
  const up = upcomingEvent(s);
  if (up) {
    const from = plan?.events.length ? plan.events[plan.events.length - 1].end : aw.eventEnd;
    const next = rainEvents(s).find(e => e.start >= from);
    if (next && next.start === up.startHour) {
      const k = notes.findIndex(n => n.startsWith('More rain'));
      if (k >= 0) notes.splice(k, 1);
    }
  }
  const gear = aw.rung >= 2 ? `${aw.action} · ${gearWhen}` : aw.action;
  return { headline, detail: notes.join(' '), action: { icon: 'boots', text: gear, risk: false }, ...(upcoming ? { upcoming } : {}) };
}

/**
 * The hero is for exceptional weather only (architecture check-in, Nov 30). Rain that merely reaches the first gear
 * rung (or a flood-hazard card with no storm leading, read as an ordinary rain day) no longer gets a hero headline:
 * Next rain is the single chronological readout of precipitation events. Heat, flood and official-alert heroes are
 * unchanged, as are calm and ordinary-heat insights.
 *
 * This is the one place that decides whether rain earns the hero. A conditional significant-weather module (not built;
 * no significance threshold exists yet) would plug in here and return true for the events it escalates.
 */
export function ordinaryRainHero(s: Scenario): boolean {
  if (deriveAlert(s) && s.alert) return false;                      // flood or heat alert: its own hero, unchanged
  return s.hazard === 'rain' || (s.hazard === 'flood' && !floodStorm(s));
}
/** What the hero shows: nowNext, except on an ordinary rain day (see ordinaryRainHero) or a calm day, which show no
 *  headline (Nov 30): the persistent modules already answer those questions. Heat keeps its headline (an alert, or the
 *  "Best outdoor window" guidance), as does a flood alert. */
export function heroNowNext(s: Scenario): NowNext | null {
  if (ordinaryRainHero(s) || s.hazard === 'none') return null;
  return nowNext(s);
}

/**
 * How to name rain by what the evidence supports (v0.17):
 *   "Rain on and off"  breaks are supported: the runs show their own dry breaks (pattern intermittent), or the radar
 *                      sees no rain now right after the gauge measured some (it stopped and may start again);
 *   "Rain at times"    light rain throughout, whose pattern the hourly models can't resolve (they smear showers);
 *   "Rain"             moderate or heavier somewhere in it (continuous is credible), or no intensity data.
 */
export function rainWord(s: Scenario, a: number, b: number): string {
  const iv = (s.timeline?.intervals ?? []).filter(p => p.severity > 0 && p.startHour < b && a < p.endHour);
  const observedBreak = isNowAt(s, a) && s.observedNow?.rainingNow === false && s.observedNow?.recentRain === true;
  if (iv.some(p => p.pattern === 'intermittent') || observedBreak) return 'Rain on and off';
  if (s.rainHours) { let top = 0; for (let h = a; h < b; h++) top = Math.max(top, intensityAt(s, h)); if (top <= 1) return 'Rain at times'; }
  return 'Rain';
}

export interface ChartBlock { start: number; end: number; level: number; shifting: boolean; unknown: boolean }
/**
 * The graph's discrete blocks over the rolling 72 hours from now, in 3-hour blocks aligned to the local clock
 * (midnight, 3 AM, 6 AM …); the first and last blocks are clipped to the outlook. A block takes the highest rung
 * of any forecast hour in it, dashed when that rung's timing may shift; a block with no forecast at all is
 * unknown (hatched), never dry. Nothing is drawn past hour 72.
 */
export function chartBlocks(s: Scenario): ChartBlock[] {
  const out: ChartBlock[] = [];
  const shown = shownRungs(s);
  const raw = (h: number) => s.timeline?.intervals.find(q => q.startHour <= h && h < q.endHour);
  const at = (h: number) => { const p = raw(h); return p && shown(h, p.severity) !== p.severity ? { ...p, severity: shown(h, p.severity) as 0 | 1 | 2 | 3 } : p; };
  /** One piece of the graph over hours a..b: its highest rung, dashed when that rung may shift. */
  const piece = (a: number, b: number): ChartBlock => {
    let level = 0, shifting = false, unknown = false;
    for (let h = a; h < b; h++) {
      if (isUnknown(s, h)) { unknown = true; continue; }
      const p = at(h);
      if (!p || p.severity === 0) continue;
      if (p.severity > level) { level = p.severity; shifting = p.confidence !== 'higher'; }
      else if (p.severity === level && p.confidence !== 'higher') shifting = true;
    }
    return { start: a, end: b, level, shifting, unknown: unknown && level === 0 };
  };
  for (let a = -(s.startHourLocal % 3); a < 72; a += 3) {
    const start = Math.max(a, nowAt(s)), end = Math.min(a + 3, 72);
    if (end <= start) continue;                               // already past (an aging card)
    const block = piece(start, end);
    // Sandbags is a risk window, so when it is shown its edges are drawn at the hour, not rounded to the block
    if (s.hazard === 'flood' && block.level === 3) {
      let h = start;
      while (h < end) {
        const top = (at(h)?.severity ?? 0) === 3 && !isUnknown(s, h);
        let k = h; while (k < end && ((at(k)?.severity ?? 0) === 3 && !isUnknown(s, k)) === top) k++;
        out.push(piece(h, k)); h = k;
      }
    } else out.push(block);
  }
  return out;
}

/** Graph callouts: Sandbags risk windows on validated local flood days only (never other rungs, never heat).
 *  Each names the risk window itself ("Thu 4–9 PM"), not the time to prepare by. */
export function sandbagsCallouts(s: Scenario) {
  return s.hazard === 'flood' && s.alert ? storms(s).filter(st => stormVoice(s, st) === 'action').flatMap(st => st.peaks) : [];
}

/**
 * The rung the graph shows for an hour (v0.19). Sandbags is a recommendation, not a rain intensity: it is shown only
 * in a storm whose voice is action (a validated and likely local flood level; #51). Anywhere
 * else a top-rung hour shows as Rain boots, the rain-driven level, and the possible flooding is said in words (the hero).
 * Heat cards are unchanged.
 */
export function shownRungs(s: Scenario): (h: number, rung: number) => number {
  if (s.hazard !== 'flood') return (_h, r) => r;
  const act = storms(s).filter(st => stormVoice(s, st) === 'action');
  return (h, r) => r === 3 && !act.some(st => st.start <= h && h < st.end) ? 2 : r;
}

/** Half-day labels for the rolling axis: AM or PM centred on each half-day with at least 6 hours in view. */
export function halfDayLabels(s: Scenario) {
  const out: { at: number; text: 'AM' | 'PM' }[] = [];
  for (let a = -s.startHourLocal; a < 72; a += 12) {
    const lo = Math.max(a, 0), hi = Math.min(a + 12, 72);
    if (hi - lo >= 6) out.push({ at: (lo + hi) / 2, text: ((a + s.startHourLocal) / 12) % 2 === 0 ? 'AM' : 'PM' });
  }
  return out;
}

export type PeriodClass = 'dry' | 'possible' | 'light' | 'moderate' | 'heavy' | 'unknown';
export const CLASS_NAME: Record<PeriodClass, string> = {
  dry: 'Dry', possible: 'Possible rain', light: 'Light rain', moderate: 'Moderate rain', heavy: 'Heavy rain', unknown: 'Unknown',
};
/** The engine's state for hour h (rainSignals), or undefined when the card has none for that hour. */
const stateAt = (s: Scenario, h: number) => s.rainSignals?.hours.find(x => x.hour === h)?.state;

/** The ensemble interval an hour belongs to (Nov 30, native resolution): its figures are the interval's, never the
 *  hour's. Null for cards without intervals, and for hours the ensemble does not cover. */
export function intervalAt(s: Scenario, h: number): RainInterval | null {
  const k = (s.rainSignals?.hours.find(x => x.hour === h)?.signals?.ensemble as { interval?: number } | undefined)?.interval;
  return typeof k === 'number' ? s.rainSignals?.intervals?.[k] ?? null : null;
}
/** True when an hour's state comes from a multi-hour forecast period (a 3- or 6-hour model interval, an NWS 6-hour
 *  period): the forecast says rain may fall at some time in that period, not at this hour. Radar hours are hourly. */
export function coarseAt(s: Scenario, h: number): boolean {
  const hr = s.rainSignals?.hours.find(x => x.hour === h);
  if (!hr || !s.rainSignals?.intervals) return false;
  if (hr.primary === 'nws') return true;
  const multi = (intervalAt(s, h)?.hours ?? 1) > 1;
  if (hr.primary === 'ens') return multi;
  // a radar-led hour whose state comes from the ensemble's interval, not the radar (which alone would read dry, or
  // below measurable): the period's timing, not the radar's (engine signal_state: possible above 0.2 or a 0.01″ median)
  const r = hr.signals.radar as { pMeasurable?: number; medianIn?: number } | undefined;
  if (!multi || !r) return false;
  const radarClass = (r.pMeasurable ?? 0) >= 0.5 ? 'measurable' : (r.pMeasurable ?? 0) > 0.2 || (r.medianIn ?? 0) >= 0.01 ? 'possible' : 'dry';
  const st = hr.occurrence ?? hr.state;
  return st !== radarClass && st !== 'unknown';
}

/**
 * The display class of one whole hour, shared by Next rain and Looking ahead (one rule for both, Nov 30):
 *   unknown   no state for the hour, an engine 'unknown' state, or an unknownHours hour (never dry)
 *   heavy / moderate   the engine's rainHours intensity 3 / 2 (takes precedence over a lower class)
 *   light     a measurable hour (the primary source says measurable rain is likely: the first gear rung's test)
 *   possible  any probabilistic signal is not dry (card.py signal_state; DRY_P, any_in)
 *   dry       every available signal is dry
 */
export function hourClass(s: Scenario, h: number): PeriodClass {
  const st = stateAt(s, h);
  if (!st || st === 'unknown' || isUnknown(s, h)) return 'unknown';
  // the strongest engine intensity covering the hour (rainHours entries may overlap in hand-built fixtures)
  const i = (s.rainHours ?? []).filter(q => q.startHour <= h && h < q.endHour).reduce((m, q) => Math.max(m, q.intensity), 0);
  if (i >= 3) return 'heavy';
  if (i === 2) return 'moderate';
  if (st === 'measurable') return 'light';
  return st === 'possible' ? 'possible' : 'dry';
}

/** The class of the period an hour lies in (calc 0.29): from the interval's occurrence, rain at some time in it, for
 *  Next rain and the daily words; the intensity name is still the interval average's ("light" when it is below
 *  light). Hours without an occurrence state (radar, NWS, older cards) read as hourClass. Never an hourly claim. */
export function periodClass(s: Scenario, h: number): PeriodClass {
  const hr = s.rainSignals?.hours.find(x => x.hour === h);
  if (!hr?.occurrence || hr.occurrence === hr.state) return hourClass(s, h);
  if (hr.occurrence === 'unknown' || isUnknown(s, h)) return 'unknown';
  if (hr.occurrence === 'measurable') {
    const i = (s.rainHours ?? []).filter(q => q.startHour <= h && h < q.endHour).reduce((m, q) => Math.max(m, q.intensity), 0);
    return i >= 3 ? 'heavy' : i === 2 ? 'moderate' : 'light';
  }
  return hr.occurrence === 'possible' ? 'possible' : 'dry';
}

/** The precipitation icon of one hour from the shared hourly class, not the gear rung (Nov 30), so the hourly row,
 *  Next rain and Looking ahead agree. The producer's icon still supplies the sky on dry hours and the precipitation
 *  type (snow, hail, freezing rain …) on wet ones. Cards without hourly states keep the producer's icon.
 *   unknown          'unknown' (dashed cloud), never a dry sky
 *   dry              the producer's sky; a precipitation icon there falls back to 'overcast'
 *   possible         'possible-rain' (cloud with one outlined drop)
 *   light, moderate  the producer's precipitation type, else 'rain' (a gear-rung 'heavy-rain' is not intensity)
 *   heavy            the producer's precipitation type, else 'heavy-rain' */
export function hourlyIcon(s: Scenario, h: number, producer: string): string {
  if (!s.rainSignals) return producer;
  const c = hourClass(s, h), icon = resolveIcon(producer), typed = PRECIP.has(icon) && icon !== 'rain' && icon !== 'heavy-rain';
  if (c === 'unknown') return 'unknown';
  if (c === 'dry') return PRECIP.has(icon) ? 'overcast' : producer;
  if (c === 'possible') return 'possible-rain';
  if (typed) return icon;
  return c === 'heavy' ? 'heavy-rain' : 'rain';
}

/* ---------- Daily rows (five from v0.13, seven with `stripDays`) ---------- */

/** Daily rows on cards that don't say (`stripDays`): five, as before the seven-day coverage. */
export const STRIP_DAYS = 5;
/** How many local days the daily rows cover, today included: the card's `stripDays` (eight since the seven-day
 *  coverage: today, hidden on the card, and seven future days), else five. The hourly forecast (72 h), Going outside (6 h) and hazards keep their horizons. */
export const stripDayCount = (s: Scenario) => s.stripDays ?? STRIP_DAYS;
/** Hour offset where the last local day ends: the end of the daily rows. */
export const stripEnd = (s: Scenario) => 24 * stripDayCount(s) - s.startHourLocal;
/** Hour offset where Next rain's search ends (`nextRainDays`, local days from today): the end of the seventh future
 *  day, the same endpoint as Looking ahead; older cards: the end of the daily rows. Within it, the search stops where
 *  contiguous forecast coverage stops (coverageEnd). */
export const nextRainEnd = (s: Scenario) => s.nextRainDays ? 24 * s.nextRainDays - s.startHourLocal : stripEnd(s);
/** The local days as hour-offset spans (today starts now). Unlike daysAt, not clipped to the graph's 72 hours. */
export function stripDays(s: Scenario) {
  const names = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const first = names.findIndex(n => n.toLowerCase() === s.startDay.slice(0, 3).toLowerCase());
  const firstEnd = 24 - s.startHourLocal;
  return Array.from({ length: stripDayCount(s) }, (_, i) => ({
    name: names[(first + i) % 7], start: i === 0 ? 0 : firstEnd + (i - 1) * 24, end: firstEnd + i * 24,
    /** local clock hour at `start` */ localStart: i === 0 ? s.startHourLocal : 0,
  }));
}
/** Typical rain intensity at hour offset h: 0 none, 1 light, 2 moderate, 3 heavy. Never derived from the gear rung. */
export const intensityAt = (s: Scenario, h: number): 0 | 1 | 2 | 3 => s.rainHours?.find(r => r.startHour <= h && h < r.endHour)?.intensity ?? 0;

export type StripKind = 'past' | 'dry' | 'possible' | 'rain' | 'unknown';
/** A piece of one day's strip in local clock hours (0–24). `intensity` only on rain. */
export interface StripSeg { from: number; to: number; kind: StripKind; intensity?: 1 | 2 | 3 }
export interface DayTotal { text: string; kind: 'amount' | 'quiet' | 'dry' | 'incomplete' }
export interface FiveDayRow {
  label: string; description: string; highF: number | null; lowF: number | null;
  segs: StripSeg[]; now: number | null; continuesFromPrev: boolean; continuesIntoNext: boolean; total: DayTotal;
  /** A fully covered day with a measurable total but no possible-or-wetter hour (Nov 30): the strip is replaced by
   *  "Rain timing uncertain". The amount stays; the day is never called dry. */
  timingUncertain: boolean;
}
const LOCAL = (L: number) => L % 24 === 0 ? 'midnight' : L === 12 ? 'noon' : `${L % 12 || 12} ${L < 12 ? 'AM' : 'PM'}`;
export const INTENSITY_WORDS = ['', 'light', 'moderate', 'heavy'] as const;

/** True when the card's hourly rain states cover every hour of the five-day rows (cards from Nov 30 on). The strips
 *  are then drawn from those states with Next rain's own classification; older cards keep the gear-based strips. */
export const statesCoverStrip = (s: Scenario) => {
  const hs = s.rainSignals?.hours; if (!hs) return false;
  const have = new Set(hs.map(x => x.hour));
  for (let h = 0; h < stripEnd(s); h++) if (!have.has(h)) return false;
  return true;
};
const CLASS_STRIP: Record<PeriodClass, [StripKind, 0 | 1 | 2 | 3]> = {
  dry: ['dry', 0], possible: ['possible', 0], light: ['rain', 1], moderate: ['rain', 2], heavy: ['rain', 3], unknown: ['unknown', 0],
};

/** One day's strip: past hours (today before now) are empty, not dry; hours with no forecast are unknown, never dry. */
function stripSegs(s: Scenario, d: ReturnType<typeof stripDays>[number]): StripSeg[] {
  const out: StripSeg[] = [], byState = statesCoverStrip(s);
  for (let L = 0; L < 24; L++) {
    const h = d.start + L - d.localStart;
    const past = h < nowAt(s);                              // before now: the card's start, or later as it ages
    let kind: StripKind, i: number;
    if (past) { kind = 'past'; i = 0; }
    else if (byState) [kind, i] = CLASS_STRIP[hourClass(s, h)];
    else { i = intensityAt(s, h); kind = isUnknown(s, h) ? 'unknown' : i ? 'rain' : 'dry'; }
    const last = out[out.length - 1];
    if (last && last.kind === kind && (last.intensity ?? 0) === i) last.to = L + 1;
    else out.push(kind === 'rain' ? { from: L, to: L + 1, kind, intensity: i as 1 | 2 | 3 } : { from: L, to: L + 1, kind });
  }
  return out;
}

/** The day's rain column. Incomplete beats everything (no number for a day the data doesn't cover); amounts in tenths;
 *  "Dry" only when every hour of the day is forecast and none has rain. */
function dayTotal(segs: StripSeg[], rainIn: number | undefined): DayTotal {
  if (segs.some(g => g.kind === 'unknown')) return { text: 'Incomplete', kind: 'incomplete' };
  const wet = segs.some(g => g.kind === 'rain'), a = rainAmount(rainIn);
  if (wet) return { text: a ?? (rainIn === undefined ? 'Rain' : '<0.1"'), kind: 'amount' };
  // Possible hours only (cards with five-day states, Nov 30 review): a positive median under 0.05" reads "<0.1"", a zero
  // (or missing) median reads "Possible"; never "Dry" beside possible hours. Larger totals keep their formatting.
  if (segs.some(g => g.kind === 'possible')) return { text: a ?? (rainIn !== undefined && rainIn > 0 ? '<0.1"' : 'Possible'), kind: 'quiet' };
  return a ? { text: a, kind: 'quiet' } : { text: 'Dry', kind: 'dry' };
}

/** The five-day rows, or null when the card has no five-day rain data (older producers, today's live card). */
export function fiveDays(s: Scenario): FiveDayRow[] | null {
  if (!s.rainHours) return null;
  const days = stripDays(s);
  return days.map((d, k) => {
    const segs = stripSegs(s, d), row = s.days[k], total = dayTotal(segs, row?.rainIn);
    const into = k < days.length - 1 && intensityAt(s, d.end - 1) > 0 && intensityAt(s, d.end) > 0;
    const from = k > 0 && intensityAt(s, d.start - 1) > 0 && intensityAt(s, d.start) > 0;
    // possible hours but no measurable-rain hour (the shared hourly classes): the description says so, never a bare
    // "Cloudy" that reads the same as a dry day (Nov 30). Amount, strip and temperatures are unchanged.
    // calc 0.29: the words follow the periods' occurrence (rain likely at some time in them), the strip the hours'
    // average rate; a day whose periods hold measurable rain keeps the engine's "Rain at times"
    const dayHours = Array.from({ length: 24 }, (_, L) => d.start + L - d.localStart).filter(h => h >= nowAt(s));
    const occ = dayHours.map(h => periodClass(s, h));
    const possibleOnly = statesCoverStrip(s) && occ.includes('possible') && !occ.some(c => c === 'light' || c === 'moderate' || c === 'heavy');
    return {
      label: row?.label ?? d.name,
      description: possibleOnly ? CLASS_NAME.possible : (row?.description ?? '') + (into ? ' · continues overnight' : ''),
      highF: row?.highF ?? null, lowF: row?.lowF ?? null, segs, now: k === 0 ? s.startHourLocal + nowAt(s) : null,
      continuesFromPrev: from, continuesIntoNext: into, total,
      timingUncertain: statesCoverStrip(s) && rainAmount(row?.rainIn) !== null && segs.every(g => g.kind === 'dry' || g.kind === 'past'),
    };
  });
}

/** Spoken summary of one strip: "possible rain 10 AM–2 PM, light rain 2–4 PM; no forecast after 9 AM". It never says
 *  "no rain" beside a displayed amount: a day with an amount but no classified hours says its timing is uncertain. */
export function stripWords(r: FiveDayRow): string {
  if (r.timingUncertain) return 'rain timing uncertain';
  const rain = r.segs.filter(g => g.kind === 'rain' || g.kind === 'possible')
    .map(g => `${g.kind === 'possible' ? 'possible' : INTENSITY_WORDS[g.intensity!]} rain ${LOCAL(g.from)}–${LOCAL(g.to)}`);
  const gap = r.segs.find(g => g.kind === 'unknown');
  const parts = [rain.length ? rain.join(', ') : gap ? '' : r.total.kind === 'quiet' ? 'rain timing not shown' : 'no rain'];
  if (gap) parts.push(gap.from === 0 ? 'no forecast this day' : `no forecast after ${LOCAL(gap.from)}`);
  return parts.filter(Boolean).join('; ');
}

/** "Forecast only covers through Wed 8 AM." when the five-day rows run past the data. */
export function stripCoverageNote(s: Scenario): string | null {
  const end = stripEnd(s);
  for (let h = 0; h < end; h++) if (isUnknown(s, h)) return h === 0 ? 'No rain forecast available right now.' : `Rain forecast only covers through ${timeAt(s, h - 1)}.`;
  return null;
}

/* ---------- Upcoming event (two-horizon hero, v0.14) ---------- */

/** A rain event: a maximal run of wet hours. Uses the five-day strip when the card has one, else the graph. */
export interface RainEvent {
  start: number; end: number;
  /** highest gear rung over its hours inside the graph (null if none of its hours are inside the graph) */
  rung: number | null;
  /** highest strip intensity (null without five-day data) */
  intensity: number | null;
  /** last hour before it and first hour after it are forecast: its boundaries are supported */
  startKnown: boolean; endKnown: boolean;
}
export function allRainEvents(s: Scenario): RainEvent[] {
  const end = s.rainHours ? stripEnd(s) : 72;
  const wet = (h: number) => s.rainHours ? intensityAt(s, h) > 0 : sevAt(s, h) > 0;
  const out: RainEvent[] = [];
  for (let h = 0; h < end;) {
    if (!wet(h)) { h++; continue; }
    const a = h; while (h < end && wet(h)) h++;
    let rung: number | null = null, inten: number | null = null;
    for (let k = a; k < h; k++) {
      if (k < 72) rung = Math.max(rung ?? 0, sevAt(s, k));
      if (s.rainHours) inten = Math.max(inten ?? 0, intensityAt(s, k));
    }
    out.push({ start: a, end: h, rung, intensity: inten,
      startKnown: a === 0 || !isUnknown(s, a - 1), endKnown: h < end && !isUnknown(s, h) });
  }
  return out;
}

/** Index of the local day (0–4) an hour offset falls on. */
const stripDayAt = (s: Scenario, h: number) => stripDays(s).findIndex(d => d.start <= h && h < d.end);
/** A day's shown total when it is complete and this is the only rain that day (else no amount: never a share guessed). */
function dayAmount(s: Scenario, ev: RainEvent, all: RainEvent[]): number | null {
  const k = stripDayAt(s, ev.start), d = stripDays(s)[k], row = s.days[k];
  if (!d || !row || row.rainIn === undefined) return null;
  for (let h = d.start; h < d.end; h++) if (isUnknown(s, h)) return null;
  const others = all.filter(e => e !== ev && e.start < d.end && e.end > d.start);
  return others.length ? null : row.rainIn;
}
/** The primary event's amount: its own whole-run total when it ends inside the forecast, else its day's. */
function eventAmount(s: Scenario, ev: RainEvent, all: RainEvent[]): number | null {
  if (ev.endKnown && ev.end <= 72) { const x = amountOf(s, ev.start, ev.end); if (x !== undefined) return x; }
  return dayAmount(s, ev, all);
}

/** When an upcoming event begins, in day parts (its timing may shift, so no clock time): by local start hour. */
const START_WORDS = Array.from({ length: 24 }, (_, h) => h < 5 ? 'early' : h < 12 ? 'in the morning' : h < 17 ? 'in the afternoon' : h < 21 ? 'in the evening' : 'late');
export interface Upcoming {
  startHour: number; day: string; heading: string; sentence: string; reason: string; icon: Scenario['days'][number]['icon'];
  /** the event's day in the five-day rows (0 = today): the module's link target */
  dayIndex: number;
  /** 'awareness': "Keep an eye on Wednesday" (two or more days out, no different gear); 'day': "Tomorrow · Around 0.4" of rain" */
  mode: 'awareness' | 'day';
}

/**
 * The upcoming-event module (two-horizon hero). Shown only when a later rain event is distinct from the one the
 * headline is about, materially more consequential, and its timing is supported by the data:
 *   1. action first: it reaches a higher gear rung than the primary event (engine's thresholds, inside the graph);
 *   2. otherwise rain: at least twice the primary event's amount (whole-run totals), or heavier strip intensity than
 *      the primary event (moderate or more); either way with an amount worth a number in tenths (existing amounts rule).
 *      With no primary event (calm card), only a higher rung or moderate-or-heavier rain qualifies.
 * Never: on calm cards without notable rain, heat cards, events containing a Sandbags window the flood alert lists,
 * events the headline already covers, events whose start borders missing data, or amounts from incomplete days.
 * Heading: the day and its amount ("Wednesday · Around 1.1" of rain") when the amount is reliable (a complete day, and
 * the event ends inside the forecast); otherwise the rung or "Rain". Sentence: when it begins, in day parts
 * ("Beginning early"), then "continuing overnight" or "still falling where the forecast ends". No end time, ever.
 */
export function upcomingEvent(s: Scenario): Upcoming | null {
  if (s.hazard === 'heat') return null;                              // the heat headline owns the hero
  const all = allRainEvents(s);
  const aw = s.hazard === 'rain' || s.hazard === 'flood' ? actionWindow(s) : null;
  const primary = aw ? all.find(e => e.start <= aw.eventStart && aw.eventStart < e.end) ?? null : null;
  const covered = new Set((jacketPlan(s)?.events ?? []).map(e => e.start));   // windows the headline already names
  const sandbags = s.hazard === 'flood' ? criticalWindows(s) : [];           // the flood alert lists every one of these
  const later = all.filter(e => (!primary || e.start >= primary.end) && !covered.has(e.start) && e !== primary
    && !sandbags.some(w => w.startHour < e.end && e.start < w.endHour));
  const pAmt = primary ? eventAmount(s, primary, all) : null;
  const pRung = primary ? (aw?.rung ?? primary.rung ?? 0) : 0, pInt = primary?.intensity ?? 0;
  let pick: { ev: RainEvent; reason: string; amt: number | null } | null = null;
  for (const ev of later) {
    if (!ev.startKnown) continue;                                    // boundary not supported by data
    const amt = dayAmount(s, ev, all);
    const worth = amt !== null && amt >= 0.1;                        // existing rule: a number in tenths
    let reason = '';
    if (ev.rung !== null && ev.rung > pRung && ev.rung >= 2) reason = 'higher action';
    else if (primary && worth && pAmt !== null && pAmt > 0 && amt! >= 2 * pAmt) reason = 'more rain';   // whole-run totals first
    else if (ev.intensity !== null && ev.intensity >= 2 && ev.intensity > pInt && worth && (pAmt === null || amt! >= pAmt)) reason = 'heavier rain';
    if (!reason) continue;
    if (!pick || (ev.rung ?? 0) > (pick.ev.rung ?? 0) || ((ev.rung ?? 0) === (pick.ev.rung ?? 0) && (amt ?? 0) > (pick.amt ?? 0))) pick = { ev, reason, amt };
  }
  if (!pick) return null;
  const { ev, reason, amt } = pick;
  const k = stripDayAt(s, ev.start), d = stripDays(s)[k];
  const day = k === 1 ? 'Tomorrow' : fullDay[d.name];
  // the amount leads (information, not interpretation), but only when it is reliable: a complete day, and the
  // event ends inside the forecast; rain still falling where the data stops gets no total (it would be partial)
  const total = amt !== null && amt >= 0.1 && ev.endKnown ? `Around ${tenths(amt)}" of rain` : null;
  const overnight = ev.end > d.end && ev.endKnown && !isUnknown(s, d.end);
  const then = overnight ? 'continuing overnight' : !ev.endKnown ? 'still falling where the forecast ends' : null;
  // Awareness mode (DISPLAY-RULES "Upcoming weather: voice and urgency"): a meaningful event two or more days away
  // that needs no different gear. Invites attention; the facts follow. Anticipation and action modes: not built yet.
  if (k >= 2 && reason !== 'higher action') {
    // short enough for one line on a phone: the heading already says it is rain (Nov 15 2026)
    // "Around 1.1" of rain, beginning early and continuing overnight." (Nov 15 2026)
    const begin = `beginning ${START_WORDS[localHour(s, ev.start)]}`;
    const lead = total ? `${total}, ${begin}` : `Rain ${begin}`;
    const sentence = (overnight ? `${lead} and continuing overnight` : !ev.endKnown ? `${lead}, still falling where the forecast ends` : lead) + '.';
    return { startHour: ev.start, day, dayIndex: k, heading: `Keep an eye on ${day}`, sentence,
             reason, icon: s.days[k]?.icon ?? 'rain', mode: 'awareness' };
  }
  const heading = total ?? (reason === 'higher action' ? levelLabels(s)[ev.rung!] : 'Rain');
  const parts = [`Beginning ${START_WORDS[localHour(s, ev.start)]}`];
  if (reason === 'higher action' && total) parts.unshift(levelLabels(s)[ev.rung!]);
  if (then) parts.push(then);
  const sentence = cap(parts.map((x, i) => i ? x.charAt(0).toLowerCase() + x.slice(1) : x).join(', ')) + '.';
  return { startHour: ev.start, day, dayIndex: k, heading, sentence, reason, icon: s.days[k]?.icon ?? 'rain', mode: 'day' };
}

/* ---------- Storm events and voice (v0.19) ---------- */

/**
 * A storm is one rain event (a maximal run of rain hours: only forecast-dry hours separate storms). Inside it:
 *   onset      when the rain starts;
 *   heavy      the period of concern: first to last hour at Rain boots or higher, never split inside;
 *   peaks      the intensity peaks: top-rung (Sandbags) hours, where a lower hour between two of them does not split
 *              them unless the gap is longer than PEAK_GAP_H (the far-range data comes in 3-hour blocks, so a single
 *              borderline hour is resolution, not a break);
 *   prepareBy  the preparation deadline: PREPARE_LEAD_H before the heavy period, never before the onset.
 * Every rain time on the card (hero, action line, graph callouts) comes from one of these, so they cannot disagree.
 */
export const PEAK_GAP_H = 2;
export interface Storm {
  start: number; end: number; rung: number; sure: boolean;
  heavy: { start: number; end: number } | null;
  peaks: { startHour: number; endHour: number; sure: boolean; label: string }[];
  prepareBy: number;
  /** Highest per-hour probability of a heavy hour / of the flood level, over the storm (null: no evidence). Per-hour and
   *  floored where radar leads: a decision input only, never shown as a count of runs (heavyRunsLine does that). */
  pHeavy: number | null; pFlood: number | null;
  /** Official NWS flood products overlapping the storm. Shown in the NWS module; never an input to the voice (#51). */
  official: { event: string; startHour: number; endHour: number }[];
}

export function storms(s: Scenario): Storm[] {
  const crit = criticalWindows(s), ev = s.evidence;
  const maxOver = (xs: (number | null)[] | undefined, a: number, b: number) => {
    if (!xs) return null; let m: number | null = null;
    for (let h = a; h < b; h++) { const v = xs[h]; if (v !== null && v !== undefined) m = Math.max(m ?? 0, v); }
    return m;
  };
  if (s.hazard !== 'rain' && s.hazard !== 'flood') return [];
  return rainEvents(s).map(e => {
    const peaks: Storm['peaks'] = [];
    for (const w of crit.filter(w => w.startHour < e.end && e.start < w.endHour)) {
      const last = peaks[peaks.length - 1];
      if (last && w.startHour - last.endHour <= PEAK_GAP_H) { last.endHour = w.endHour; last.sure = last.sure && w.sure; }
      else peaks.push({ startHour: w.startHour, endHour: w.endHour, sure: w.sure, label: '' });
    }
    for (const p of peaks) p.label = windowLabel(s, p);
    // the heavy period: the run of Rain boots-or-higher hours (gaps up to PEAK_GAP_H bridged) around the first peak,
    // or the first such run when the storm has no peak. Later heavy rounds of a long storm are not folded into it.
    const runs: { start: number; end: number }[] = [];
    for (let h = e.start; h < e.end; h++) if (sevAt(s, h) >= 2) {
      const last = runs[runs.length - 1];
      if (last && h - last.end <= PEAK_GAP_H) last.end = h + 1; else runs.push({ start: h, end: h + 1 });
    }
    const heavy = (peaks.length ? runs.find(r => r.start <= peaks[0].startHour && peaks[0].startHour < r.end) : runs[0]) ?? null;
    return { start: e.start, end: e.end, rung: e.rung, sure: e.sure, heavy, peaks,
             prepareBy: Math.max(e.start, (heavy?.start ?? e.start) - PREPARE_LEAD_H),
             pHeavy: maxOver(ev?.pHeavy, e.start, e.end), pFlood: maxOver(ev?.pFlood, e.start, e.end),
             official: (ev?.official ?? []).filter(o => o.startHour < e.end && e.start < o.endHour) };
  });
}

/* ---------- Heavy rounds (Dec 26 2026) ----------
 * One comparison behind every "heaviest": the hero, Street flood risk, Next rain and the timeline note read it, so none
 * of them can call the first heavy window the heaviest without looking at the others. Presentation only: it reads what
 * the engine already produced and adds no forecast threshold.
 */
/** How far past now a round of another storm still matters to what is said now (the Today window's length). */
export const ROUNDS_H = 24;
export interface HeavyRound {
  start: number; end: number;
  /** Measures for comparing rounds, each null when the card has none. */
  gear: number; intensity: number | null; pHeavy: number | null; pBehind: number | null; amountIn: number | null;
}
/** The measures of hours [a, b). The amount is the sum of the native intervals mostly inside it (never split). */
export function heavyMeasures(s: Scenario, a: number, b: number): HeavyRound {
  const lo = Math.floor(a), top = (xs?: (number | null)[]) => {
    const v = (xs ?? []).slice(lo, Math.ceil(b)).filter((x): x is number => typeof x === 'number');
    return v.length ? Math.max(...v) : null;
  };
  const rh = (s.rainHours ?? []).filter(q => q.startHour < b && a < q.endHour).map(q => q.intensity);
  let gear = 0; for (let h = lo; h < b; h++) gear = Math.max(gear, sevAt(s, h));
  const bl = (s.rainBlocks ?? []).filter(q => Math.min(q.endHour, b) - Math.max(q.startHour, a) >= (q.endHour - q.startHour) / 2);
  return { start: a, end: b, gear, intensity: rh.length ? Math.max(...rh) : null, pHeavy: top(s.evidence?.pHeavy),
           pBehind: top(s.evidence?.pBehind), amountIn: bl.length ? bl.reduce((n, q) => n + q.in, 0) : null };
}
/** Every qualifying window in [from, to) that has not ended: hours at Rain boots or higher (the engine's rung: 20% of
 *  runs with a heavy hour, or drains falling behind) or shown as heavy. The rung comes from the runs' shares, so a round
 *  whose median is under the heavy rate still counts. A gap of up to PEAK_GAP_H hours joins two windows only when it is
 *  model resolution; an hour the radar itself shows easing is a real break. */
export function heavyRounds(s: Scenario, from: number, to: number): HeavyRound[] {
  const out: { start: number; end: number }[] = [];
  const radarLed = (h: number) => s.rainSignals?.hours.find(x => x.hour === h)?.primary === 'radar';
  for (let h = Math.max(Math.floor(from), nowAt(s)); h < to; h++) {
    if (sevAt(s, h) < 2 && hourClass(s, h) !== 'heavy') continue;
    const last = out[out.length - 1];
    const gap = last ? h - last.end : 0;
    let broken = false;
    for (let k = last?.end ?? h; k < h; k++) broken ||= radarLed(k);
    if (last && gap <= PEAK_GAP_H && !broken) last.end = h + 1; else out.push({ start: h, end: h + 1 });
  }
  return out.map(r => heavyMeasures(s, r.start, r.end));
}
const MEASURES = ['gear', 'intensity', 'pHeavy', 'pBehind', 'amountIn'] as const;
/** a is at least as high as b on every measure both have, and higher on one. */
export function beats(a: HeavyRound, b: HeavyRound): boolean {
  const d = MEASURES.filter(k => a[k] !== null && b[k] !== null).map(k => a[k]! - b[k]!);
  return d.every(x => x >= -1e-9) && d.some(x => x > 1e-9);
}
/** The round that may be called the heaviest: at least as high as every other on every measure both have (rung,
 *  intensity, chance of a heavy hour, chance of drains falling behind, amount), and higher on one. A lower median alone
 *  never settles it. null when the measures disagree or tie: then no round is called the heaviest. */
export function heaviestRound(rs: HeavyRound[]): HeavyRound | null {
  if (rs.length < 2) return rs[0] ?? null;
  return rs.find(a => rs.every(b => b === a || beats(a, b))) ?? null;
}
/** A storm's rounds with those of any other storm in the next ROUNDS_H hours: `own` is the one its heavy period starts
 *  with, `others` the rest, `later` those after it, `heaviest` whether `own` may be called the heaviest. */
export function stormRounds(s: Scenario, st: Storm) {
  const from = Math.min(st.start, st.heavy?.start ?? st.start);
  const all = heavyRounds(s, from, Math.max(st.end, nowAt(s) + ROUNDS_H));
  const at = st.heavy?.start ?? st.start;
  const own = all.find(r => r.start <= at && at < r.end) ?? all[0] ?? null;
  const later = all.filter(r => own && r.start >= own.end), best = heaviestRound(all);
  return { all, own, later, others: all.filter(r => r !== own), best, heaviest: own !== null && best === own };
}
/** "another heavy round this afternoon", "another round, possibly heavy, this afternoon", "2 more rounds, possibly
 *  heavy, from this afternoon to tonight". "possibly" below LIKELY_P of runs, as everywhere on the card. */
export function moreRounds(rs: HeavyRound[], when: (r: HeavyRound) => string): string {
  const sure = rs.every(r => (r.pHeavy ?? 0) >= LIKELY_P), a = when(rs[0]), b = when(rs[rs.length - 1]);
  if (rs.length === 1) return sure ? `another heavy round ${a}` : `another round, possibly heavy, ${a}`;
  return `${rs.length} more ${sure ? 'heavy rounds' : 'rounds, possibly heavy,'} ${a === b ? a : `from ${a} to ${b}`}`;
}

/** Top-rung peaks over the whole graph: every storm's merged Sandbags windows (one per burst). */
export function peakWindows(s: Scenario) { return storms(s).flatMap(st => st.peaks); }

/** The storm the flood hero is about: the first with a top-rung peak. */
/**
 * The storm the hero leads with (v0.22): the most consequential, not the current or earliest. Only storms with a
 * top-rung peak are candidates; ranked, in order:
 *   1. immediate danger: action voice (a validated, likely local flood level) and already under way
 *      or past its time to prepare: it takes over at once (a current event that becomes dangerous is never held back);
 *   2. voice: action > anticipation > awareness, but a transient burst (heavy rain shorter than TRANSIENT_H, not
 *      action) ranks below every storm: a passing radar spike never displaces a storm, and never thrashes the headline;
 *   3. accumulation in AMOUNT_STEP steps (similar storms tie): the storm's own total, else its heavy day's total;
 *   4. duration: hours of heavy rain;
 *   5. the earlier storm.
 * Uses only what the card already derives (voice, heavy period, amounts); no new thresholds on the forecast.
 * null when no storm qualifies to lead: then the card speaks as on an ordinary rain day.
 */
export const TRANSIENT_H = 2, AMOUNT_STEP = 0.5;
export function stormRank(s: Scenario, st: Storm): number[] {
  const v = stormVoice(s, st), heavyH = st.heavy ? st.heavy.end - st.heavy.start : 0;
  const transient = v !== 'action' && heavyH < TRANSIENT_H;
  const immediate = v === 'action' && (isNowAt(s, st.start) || st.prepareBy <= nowAt(s)) ? 1 : 0;
  return [immediate, transient ? 0 : { awareness: 1, anticipation: 2, action: 3 }[v], Math.floor(stormAmount(s, st) / AMOUNT_STEP), heavyH];
}
/** A storm's rain for ranking: its own whole-run total when it ends inside the forecast, else its heavy day's total. */
function stormAmount(s: Scenario, st: Storm): number {
  const own = openEnd(s, st.end) ? undefined : amountOf(s, st.start, st.end);
  return own ?? s.days[dayIndexAt(s, (st.heavy ?? st).start)]?.rainIn ?? 0;
}
const cmpRank = (a: number[], b: number[]) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return b[i] - a[i]; return 0; };
function rankedFloodStorms(s: Scenario) {
  const c = storms(s).filter(st => st.peaks.length).map(st => ({ st, r: stormRank(s, st) }));
  return c.sort((a, b) => cmpRank(a.r, b.r) || a.st.start - b.st.start);
}
export function floodStorm(s: Scenario): Storm | null {
  const c = rankedFloodStorms(s);
  if (!c.length) return null;
  return c[0].r[1] === 0 && c[0].r[0] === 0 ? null : c[0].st;     // a lone transient burst never leads
}
/**
 * The storm Street flood risk speaks about (#51 follow-up, Dec 1 2026). Eligibility for the property panel is separate
 * from eligibility for the storm hero: the same ranked storms with top-rung hours and a heavy period (the panel's
 * existing criteria, no new threshold), but the hero's two-hour minimum does not apply. When a storm leads the hero it
 * is this same storm, so the two always agree; a lone transient burst gets no hero (the card reads as a rain day) and
 * still gets its conditional guidance here.
 */
export function propertyStorm(s: Scenario): Storm | null {
  return rankedFloodStorms(s).find(x => x.st.heavy)?.st ?? null;
}
/** Later storms that could lead in their own right (not transient bursts): named once in the detail, "Another round …",
 *  so a significant storm keeps its place when something more urgent or a similar earlier storm leads. */
function similarLater(s: Scenario, lead: Storm): Storm[] {
  return storms(s).filter(st => st.peaks.length && st.start >= lead.end && (stormRank(s, st)[1] > 0 || stormRank(s, st)[0] > 0));
}
/** The card read as an ordinary rain day: no storm leads as a flood (a passing burst only). Graph unaffected. */
export function asRainDay(s: Scenario): Scenario {
  const c = structuredClone(s) as Scenario;
  c.hazard = 'rain';
  if (c.timeline) c.timeline.intervals = c.timeline.intervals.map(p => ({ ...p, severity: Math.min(p.severity, 2) as 0 | 1 | 2 | 3 }));
  delete c.alert;
  return c;
}

/** The evidence line for heavy rain (v0.28): an actual count of model-ensemble runs, for one hour (the hour where the
 *  most runs reach 0.20"), never a probability shown as a share of runs. Per hour, not over the whole storm: a run
 *  counted at 7 AM and one at 9 AM are different runs-hours. null without counts (older cards: no line). */
export function heavyRunsLine(s: Scenario, a: number, b: number): string | null {
  const hr = s.evidence?.heavyRuns;
  if (!hr) return null;
  let best: [number, number] | null = null;
  for (let h = a; h < b; h++) { const x = hr[h]; if (x && (!best || x[0] > best[0])) best = x; }
  if (!best || !best[1]) return null;
  const n = `${best[1]} ensemble model runs`;
  const base = best[0] === 0 ? `none of ${n} in any hour` : `${best[0]} of ${n} in the most likely hour`;
  // radar leads the first hours with its own estimate, a different measurement: say so rather than let the count
  // read as radar's chance (v0.28)
  const radarLed = (s.rainSignals?.hours ?? []).some(x => x.hour >= a && x.hour < b && x.primary === 'radar');
  return radarLed ? `${base}; the radar estimate for the next hours is separate and not counted here` : base;
}

/** Share of model runs at or above which an outcome is called likely (provisional). */
export const LIKELY_P = 0.5;
export type Voice = 'awareness' | 'anticipation' | 'action';
/**
 * How strongly the card speaks about a storm's property consequence (v0.19; #51, Dec 1 2026). No clock threshold:
 * urgency follows consequence, confidence and whether the local risk is validated; preparation time decides only the
 * tense and which deadline is named.
 *   action        the local flood level is validated at this address and likely (>= LIKELY_P of runs): the only
 *                 state that gives an address-specific instruction ("Protect your driveway", Sandbags);
 *   anticipation  heavy rain is likely (>= LIKELY_P of runs have a heavy hour), the local consequence unvalidated;
 *   awareness     otherwise: heavy rain possible, flooding possible. Also without evidence (it is never assumed).
 * Official alert authority, forecast rain severity and validated local risk are independent signals (#51): an NWS
 * flood product is shown in its own module, with its own urgency, and never stands in for local validation, so it
 * does not change the voice. Model frequency alone never orders action while the flood levels are unvalidated.
 */
export function stormVoice(s: Scenario, st: Storm): Voice {
  if (s.evidence?.floodValidated && (st.pFlood ?? 0) >= LIKELY_P) return 'action';
  if ((st.pHeavy ?? 0) >= LIKELY_P) return 'anticipation';
  return 'awareness';
}

/** Coarse "when" for timing that is still evolving: "early Wednesday", "Wednesday morning", "this afternoon", "tonight".
 *  `head` folds the small hours into the morning ("Keep an eye on Wednesday morning"). */
function roughWhen(s: Scenario, h: number, head = false): string {
  const L = localHour(s, h), d = relDay(s, h);
  const part = L < 5 ? (head ? 'morning' : 'early') : L < 12 ? 'morning' : L < 17 ? 'afternoon' : L < 21 ? 'evening' : 'night';
  if (d === 'today') return part === 'early' ? 'early this morning' : part === 'night' ? 'tonight' : `this ${part}`;
  const day = d === 'tomorrow' ? 'tomorrow' : fullDay[d];
  return part === 'early' ? `early ${day}` : `${day} ${part}`;
}

/* ---------- Flood potential (v0.19; live Nov 16 2026, thresholds provisional) ---------- */

/**
 * The state between "nothing" and Sandbags: an emerging flood concern, not a recommendation. Proposed trigger, all
 * three on the storm's peak window (none is a single heavy hour, and runs are never counted as independent votes):
 *   agreement   at least POTENTIAL_SYSTEMS model systems each put 10% of their own runs at the flood level in the window;
 *   sustained   at least POTENTIAL_HOURS hours of the window have 10% of all runs at the flood level;
 *   size        the typical run (half of all runs) reaches the drains-falling-behind level at some hour of the window:
 *               the expected storm, not only its wet tail, is near local flood levels.
 * Agreement and size are counted per run over the whole window (engine: evidence.potential), because runs reach a
 * level at different hours; hour-by-hour shares understate it.
 * Never in a storm that already has action voice (Sandbags proper), never without the evidence fields, and never
 * escalated by the clock: only a validated local level turns it into Sandbags (an official product does not; #51).
 */
export const POTENTIAL_SYSTEMS = 2, POTENTIAL_HOURS = 2, FLOOD_FLOOR = 0.1;
export interface FloodPotential {
  startHour: number; endHour: number; label: string;
  checks: { agreement: { systems: number; of: number; ok: boolean }; sustained: { hours: number; ok: boolean };
            size: { pBehind: number; ok: boolean } };
  on: boolean;
}
export function floodPotentials(s: Scenario): FloodPotential[] {
  const ev = s.evidence;
  if (s.hazard !== 'flood' || !ev?.pFlood || !ev.potential) return [];
  return storms(s).filter(st => stormVoice(s, st) !== 'action').flatMap(st => st.peaks.flatMap(p => {
    const w = ev.potential!.find(x => x.startHour === p.startHour && x.endHour === p.endHour);
    if (!w) return [];                                      // engine and card disagree on the window: say nothing
    let hrs = 0;
    for (let h = p.startHour; h < p.endHour; h++) if ((ev.pFlood![h] ?? 0) >= FLOOD_FLOOR) hrs++;
    const sys = w.systems, beh = w.pBehindAny;
    const checks = { agreement: { systems: sys, of: ev.systems ?? 0, ok: sys >= POTENTIAL_SYSTEMS },
                     sustained: { hours: hrs, ok: hrs >= POTENTIAL_HOURS }, size: { pBehind: beh, ok: beh >= LIKELY_P } };
    return { startHour: p.startHour, endHour: p.endHour, label: p.label, checks,
             on: checks.agreement.ok && checks.sustained.ok && checks.size.ok };
  }));
}


/** Preparation for unvalidated local flood potential (#51): conditional on the reader's own property, never an
 *  instruction for this address and never a claim that it will flood or that sandbags are needed. */
export const IF_PRONE = 'If your property is prone to flooding, consider preparing flood barriers';
export interface FloodHero { voice: Voice; headline: string; detail: string; action: string; note: string; storm: Storm }
/**
 * The hero for a storm reaching the top rung (flood days). Three different times, never interchanged:
 * the rain onset and the heavy period (detail), the intensity peak (action line and graph callout), and the
 * preparation deadline (action voice: the headline; anticipation: the note). Awareness gives day parts only.
 */
export function floodHero(s: Scenario): FloodHero | null {
  const st = floodStorm(s);
  if (!st || !st.heavy || !s.alert) return null;
  const h = floodHeroFor(s, st);
  const more = similarLater(s, st)[0];
  if (more && h) h.detail = `${h.detail} Another round ${roughWhen(s, (more.heavy ?? more).start)}.`;
  return h;
}

/* ---------- Storm narrative (v0.25) ----------
 * The flood hero tells one story: what's coming → when it matters most → how serious it could be. Four slots
 * (headline, timing, accumulation with its window, impact), each filled only when supported, at the precision its
 * evidence supports, and composed into sentences; a slot that isn't supported is left out, never padded.
 *   Timing precision (TimingLevel): 'coarse' when the storm's timing is approximate (day parts: "overnight",
 *   "Wednesday morning"); 'about' when the timing is marked more certain ("from about 3 AM"); 'near' when it is
 *   more certain and within NEAR_H hours ("around 3 AM", "3–10 AM"). Being within radar range is never enough.
 *   Uncertainty lives in the words ("expected", "around", "could", "possible"); no "Timing is approximate" suffix.
 *   Accumulation: the storm's own total when the storm ends inside the forecast ("through the storm"); else the
 *   heavy day's total when that day is complete ("Wednesday"); else a partial total from the storm's start, only when
 *   meaningful and named by its endpoint ("by Thursday midday"); else nothing. A partial total is never the storm's.
 *   Impact: the consequence of the rain, attached to it ("with localized flooding possible").
 */
export const NEAR_H = 3, PARTIAL_MIN_IN = 0.3;
type TimingLevel = 'coarse' | 'about' | 'near';
function timingLevel(s: Scenario, st: Storm): TimingLevel {
  if (!st.sure) return 'coarse';
  return (st.heavy ?? st).start - nowAt(s) <= NEAR_H ? 'near' : 'about';
}
/** Day phrase for a coarse time: "Wednesday morning", "early Wednesday", "tonight" (roughWhen), headline form folds
 *  the small hours into the morning. */
const dayPart = (s: Scenario, h: number, head = false) => roughWhen(s, h, head);
/** "by Thursday midday", "by this evening": the endpoint of a partial accumulation window. */
function byWhen(s: Scenario, h: number): string {
  const L = localHour(s, h), d = relDay(s, h);
  const part = L < 5 ? 'early' : L < 11 ? 'morning' : L < 14 ? 'midday' : L < 17 ? 'afternoon' : L < 21 ? 'evening' : 'night';
  if (d === 'today') return part === 'night' ? 'by tonight' : part === 'early' ? 'by early this morning' : `by ${part === 'midday' ? 'midday' : `this ${part}`}`;
  const day = d === 'tomorrow' ? 'tomorrow' : fullDay[d];
  return part === 'early' ? `by early ${day}` : `by ${day} ${part}`;
}
/** The accumulation slot: amount and its named window, or null. */
export function stormAccumulation(s: Scenario, st: Storm): { inches: number; window: string } | null {
  const heavy = st.heavy ?? st;
  const own = openEnd(s, st.end) ? undefined : amountOf(s, st.start, st.end);
  if (own !== undefined && own >= 0.1) return { inches: own, window: 'through the storm' };
  const di = dayIndexAt(s, heavy.start), row = s.days[di];
  if (row?.rainIn !== undefined && row.rainIn >= 0.1) {           // rainIn is absent when the day is partial
    const d = relDay(s, heavy.start);
    return { inches: row.rainIn, window: d === 'today' ? 'today' : d === 'tomorrow' ? 'tomorrow' : fullDay[d] };
  }
  const part = s.rainTotals?.filter(x => x.startHour === st.start).sort((x, y) => y.endHour - x.endHour)[0];
  if (part && part.medianIn >= PARTIAL_MIN_IN) return { inches: part.medianIn, window: byWhen(s, part.endHour) };
  return null;
}

/** Prose times: "1 AM", "1 AM tomorrow", "4 AM Wednesday"; the day is left out when it is today or the same day as
 *  `ref` (a time already named in the same sentence). */
function dayWord(s: Scenario, h: number) { const d = relDay(s, h); return d === 'today' || d === 'tomorrow' ? d : fullDay[d]; }
function daySuffix(s: Scenario, h: number, ref?: number) {
  const i = dayIndexAt(s, h);
  return i === 0 || (ref !== undefined && dayIndexAt(s, ref) === i) ? '' : ` ${dayWord(s, h)}`;
}
const atProse = (s: Scenario, h: number, ref?: number) => `${clock(s, h)}${daySuffix(s, h, ref)}`;
const spanProse = (s: Scenario, a: number, b: number, ref?: number) => `${span(s, a, b)}${daySuffix(s, a, ref)}`;

function floodHeroFor(s: Scenario, st: Storm): FloodHero | null {
  if (!st.heavy || !s.alert) return null;
  const voice = stormVoice(s, st), peak = st.peaks[0], heavy = st.heavy;
  const likely = (st.pHeavy ?? 0) >= LIKELY_P, lvl = timingLevel(s, st);
  const heavyNow = isNowAt(s, heavy.start), onsetNow = isNowAt(s, st.start);
  const head = dayPart(s, heavy.start, true);                       // "Wednesday morning"

  // timing slot: arrival (only when it differs from the heavy period) and when it matters most
  const sameBucket = heavy.start - st.start < 2;                      // arrival is its own fact only when it leads
  const arrival = onsetNow ? 'Rain has started' : sameBucket ? null
    : lvl === 'coarse' ? `Rain arrives ${localHour(s, st.start) < 5 && relDay(s, st.start) === relDay(s, heavy.start) ? 'overnight' : dayPart(s, st.start)}`
    : `Rain arrives ${lvl === 'near' ? 'around' : 'about'} ${atProse(s, st.start)}`;
  const ref = arrival && !onsetNow ? st.start : undefined;          // the arrival already named the day
  // "heaviest" only when this round was compared with every other one still to come (Dec 26)
  const rounds = stormRounds(s, st), most = rounds.heaviest ? 'heaviest' : 'heavy';
  const other = rounds.others.length && !rounds.heaviest ? `, with ${moreRounds(rounds.others, r => dayPart(s, r.start, true))}` : '';
  const nowWord = rounds.heaviest ? 'is at its heaviest now' : 'is heavy now';
  const heaviest = (heavyNow ? (lvl === 'coarse' || openEnd(s, heavy.end) || other ? nowWord : `${nowWord}, until about ${atProse(s, heavy.end)}`)
    : lvl === 'coarse' ? `is expected to be ${most} ${head}`
    : lvl === 'about' || openEnd(s, heavy.end) || dayIndexAt(s, heavy.start) !== dayIndexAt(s, heavy.end - 1) ? `is expected to be ${most} from ${lvl === 'near' ? 'around' : 'about'} ${atProse(s, heavy.start, ref)}`
    : `is expected to be ${most} ${spanProse(s, heavy.start, heavy.end, ref)}`) + other;

  // accumulation and impact slots
  const acc = stormAccumulation(s, st);
  const impact = voice === 'action' ? 'localized flooding likely' : 'localized flooding possible';
  const verb = voice === 'action' ? 'is expected' : 'could fall';
  const amountLine = acc ? `Around ${tenths(acc.inches)}" ${verb} ${acc.window}, with ${impact}.`
    : `Localized flooding is ${impact.endsWith('likely') ? 'likely' : 'possible'}.`;

  // the preparation deadline, at the same precision
  const prepBy = st.prepareBy <= nowAt(s) ? null
    : lvl === 'coarse' ? (!onsetNow && st.prepareBy - st.start < 2 ? 'before the rain arrives' : `before ${dayPart(s, st.prepareBy)}`)
    : `before ${lvl === 'about' ? 'about ' : ''}${atProse(s, st.prepareBy)}`;
  const peakWhen = lvl === 'coarse' ? cap(dayPart(s, peak.startHour, true)) : windowShort(s, peak.startHour, peak.endHour);

  if (voice === 'awareness') {
    const headline = heavyNow ? 'Heavy rain possible now' : `Keep an eye on ${head}`;
    const first = heavyNow ? 'Heavy bursts of rain are possible now.'
      : arrival ? `${arrival}, with heavy bursts possible.` : 'Heavy bursts of rain are possible.';
    return { voice, storm: st, headline, detail: `${first} ${amountLine}`, action: 'Potential drainage flooding',
             note: [`${IF_PRONE} before the storm.`, s.alert.context].filter(Boolean).join(' ') };
  }
  const story = arrival ? `${arrival} and ${heaviest}.` : `Rain ${heaviest}.`;
  if (voice === 'anticipation') {
    const headline = heavyNow ? 'Heavy rain now' : `Heavy rain ${likely ? 'likely' : 'possible'} ${head}`;
    return { voice, storm: st, headline, detail: `${story} ${amountLine}`,
             action: `Potential drainage flooding · ${peakWhen}`,
             note: [`${IF_PRONE} ${prepBy ?? 'now'}.`, s.alert.context].filter(Boolean).join(' ') };
  }
  const headline = prepBy ? `Protect your driveway ${prepBy}` : 'Protect your driveway now';
  const worst = st.peaks.length > 1 && lvl !== 'coarse'
    ? ` Worst ${joinAnd(st.peaks.map(p => `${p.sure ? '' : 'about '}${spanProse(s, p.startHour, p.endHour)}`
        + (dayIndexAt(s, p.startHour) === 0 && new Set(st.peaks.map(q => dayIndexAt(s, q.startHour))).size > 1 ? ' today' : '')))}.` : '';
  return { voice, storm: st, headline, detail: [story + worst, amountLine].filter(Boolean).join(' '),
           action: `Sandbags · ${peakWhen}`, note: s.alert.action };
}

/* ---------- Clock-aware card (v0.18) ---------- */

/** Most hours a card is aged on the device. Past this the "Late" bar says the forecast is old. */
export const AGE_MAX_H = 6;

/**
 * The card as of now on this device, `elapsedH` whole hours after its first hour. Forecast data never moves or
 * changes: hours already past are cleared (no rain, no gear claimed for them), "now" moves forward, and an event's
 * total is dropped once part of it has fallen (it would count rain that is no longer coming). Never across local
 * midnight (the day rows would need relabelling); the next update, at most 15 minutes away, brings a new card.
 */
export function ageCard(s: Scenario, elapsedH: number): Scenario {
  const k = Math.max(0, Math.min(Math.floor(elapsedH), AGE_MAX_H, 23 - s.startHourLocal, s.hourly.length - 12));
  if (!k) return s;
  const c = structuredClone(s) as Scenario;
  c.nowOffset = k;
  const clip = <T extends { startHour: number; endHour: number }>(xs: T[]) =>
    xs.filter(x => x.endHour > k).map(x => ({ ...x, startHour: Math.max(x.startHour, k) }));
  if (c.timeline) c.timeline = { ...c.timeline, intervals: clip(c.timeline.intervals) };
  if (c.rainHours) c.rainHours = clip(c.rainHours);
  if (c.unknownHours) c.unknownHours = clip(c.unknownHours);
  if (c.rainTotals) c.rainTotals = c.rainTotals.filter(x => x.startHour >= k);
  // a rain amount whose interval is partly past still describes the whole interval; keep it, marked partial (v0.26)
  if (c.rainBlocks) c.rainBlocks = c.rainBlocks.filter(b => b.endHour > k).map(b => b.startHour < k
    ? { ...b, startHour: k, partial: true, blockStartHour: b.blockStartHour ?? b.startHour, blockEndHour: b.blockEndHour ?? b.endHour } : b);
  // a storm that already had property guidance keeps it through its later rounds (propertyFlood, Dec 26)
  const guided = s.hazard === 'flood' ? propertyStorm(s) : null;
  if (guided && guided.start < k && guided.end > k) c.guidedStormEnd = guided.end;
  c.hourly = c.hourly.filter((h, i) => (h.hour ?? i) >= k);
  const nowHour = c.hourly[0];
  if (nowHour) c.current = { ...c.current, temperatureF: nowHour.temperatureF, icon: nowHour.icon, condition: ICON_WORDS[resolveIcon(nowHour.icon)] ?? c.current.condition };
  return c;
}

/** Whole hours since the card's first hour began, from its generation time and this device's clock. */
export function elapsedHours(s: Scenario, nowMs: number): number {
  if (!s.provenance.generated) return 0;
  const g = new Date(s.provenance.generated).getTime(), hour0 = Math.floor(g / 3.6e6) * 3.6e6;
  return Math.max(0, Math.floor((nowMs - hour0) / 3.6e6));
}

/* ---------- Event-first hero (v0.26 review) ----------
 * The hero is organised around the consequential event (a flood-rung storm, or extreme heat), not calendar days:
 * eyebrow (the days it spans), headline, one dominant figure (the storm's rain over its exact forecast window, or
 * the highest temperature), then when it starts, ends and peaks. A flood storm adds a separate advisory: what could
 * happen, why Rainwatch is concerned (inspectable), and what to do. Storm selection, voice, timing precision and the
 * accumulation rules are the storm narrative's (v0.25); nothing here changes a forecast value.
 *   Figure: the rain stretch's own total (rainTotals, the median of the runs' totals over the stretch's catchment)
 *   when one stretch makes the storm, labelled with the exact hours it covers ("through Thu 4 PM"); "the whole storm"
 *   only when the storm ends inside the forecast. Otherwise the v0.25 accumulation (complete day or partial window).
 *   Peak rate: only the engine's supported range (peakRate); otherwise the heaviest period, without a number.
 */
export interface Advisory {
  /** The one preparation line beside the shield ("Prepare flood barriers before the rain arrives"); `risk` when it is a
   *  driveway call (a validated local level only, #51). The caveat and evidence sit under it, small. */
  action: string; risk: boolean; caveat?: string;
  evidence: { label: string; value: string }[];
}
export interface EventHero {
  kind: 'storm' | 'heat';
  /** "Next up" before the event, "Now" once it has started. */
  label: 'Next up' | 'Now';
  /** The event's day, spelled out: "Wednesday, Nov 18" (its heaviest or hottest day); "Today" when that is today. */
  day: string;
  /** The section label: "Upcoming storm · Wed–Thu", "Storm underway · Today–Thu", "Upcoming heat · Fri–Sat"; the
   *  span runs from the event's first day to its last, "Wed onward" when it outlasts the forecast. */
  section: string;
  /** The event and its consequence, once ("Heavy rain, with possible localized flooding"). */
  headline: string;
  /** The amount (or highest temperature), shown bold at the start of the sentence: 'About 2.7"'. */
  amount?: string;
  /** Amount, onset and heaviest, at the storm's timing precision; starts with `amount` when there is one. */
  sentence: string;
  /** "late Tuesday night through Thursday midday"; how the end is unknown when the storm outlasts the forecast. */
  duration: string;
  advisory?: Advisory;
}

/** A day part with the day named ("Wednesday morning", "Thursday midday"); today says "late tonight" / "this morning"
 *  unless `named` (the duration line names every day: "late Tuesday night"). `end`: the small hours stay with their day. */
function partNamed(s: Scenario, h: number, end = false, named = false, fold = false): string {
  const L0 = localHour(s, h), L = fold && L0 < 5 ? 5 : L0, dayOf = (x: number) => fullDay[clockAt(s.startDay, s.startHourLocal, x).day];
  if (L < 5 && !end && (dayIndexAt(s, h) > 0 || named)) {   // the small hours belong to the night before
    return !named && dayIndexAt(s, h) === 1 ? 'late tonight' : `late ${dayOf(h - L - 1)} night`;
  }
  const part = L < 5 ? 'early' : L < 11 ? 'morning' : L < 14 ? 'midday' : L < 17 ? 'afternoon' : L < 21 ? 'evening' : 'night';
  if (dayIndexAt(s, h) === 0 && !named) return part === 'night' ? 'tonight' : part === 'midday' ? 'midday today' : part === 'early' ? 'early this morning' : `this ${part}`;
  return part === 'early' ? `early ${dayOf(h)}` : `${dayOf(h)} ${part}`;
}
/** "Wednesday, Nov 18" for hour h (weekday alone when the card has no date); "Today" for today. */
export function dayLabel(s: Scenario, h: number): string {
  const i = dayIndexAt(s, h);
  if (i === 0) return 'Today';
  const name = fullDay[clockAt(s.startDay, s.startHourLocal, h).day];
  if (!s.startDate) return name;
  const d = new Date(`${s.startDate}T12:00:00Z`); d.setUTCDate(d.getUTCDate() + i);
  return `${name}, ${d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' })}`;
}
/** "Wed–Thu", "Today–Thu", "Wed", "Wed onward": the days an event spans. */
function daySpan(s: Scenario, a: number, b: number, open: boolean): string {
  const sh = (h: number) => dayIndexAt(s, h) === 0 ? 'Today' : clockAt(s.startDay, s.startHourLocal, h).day;
  const x = sh(a), y = sh(Math.max(a, b - 1));
  return open ? `${x} onward` : x === y ? x : `${x}–${y}`;
}
/** A precise time with its day named: "1 AM Wednesday", "11 AM today". */
const atNamed = (s: Scenario, h: number) => `${clock(s, h)} ${dayIndexAt(s, h) === 0 ? 'today' : fullDay[clockAt(s.startDay, s.startHourLocal, h).day]}`;

/** Where the storm's rain really stops: past the graph's 72 hours the five-day rain hours say (gaps under 3 h join). */
function stormEnd(s: Scenario, st: Storm): { end: number; open: boolean } {
  let end = st.end;
  if (end >= 72 && s.rainHours?.length) {
    for (const r of [...s.rainHours].sort((x, y) => x.startHour - y.startHour)) if (r.startHour <= end + 2 && r.endHour > end) end = r.endHour;
    const last = stripEnd(s);                                // the daily rows end at the end of the last local day
    return { end, open: end >= last || isUnknown(s, end) };
  }
  return { end, open: openEnd(s, end) };
}
/** A window edge in words: "Thu 4 PM", or "the end of Thursday" / "the start of Wednesday" at local midnight. */
function edgeAt(s: Scenario, h: number, isEnd: boolean): string {
  if (localHour(s, h) !== 0) return timeAt(s, h);
  const d = isEnd ? h - 1 : h, w = relDay(s, d);
  return `the ${isEnd ? 'end' : 'start'} of ${w === 'today' || w === 'tomorrow' ? w : fullDay[w]}`;
}
/** The total for the storm, when one rain stretch makes it, with the hours it covers. */
export function stormFigure(s: Scenario, st: Storm): { inches: number; label: string } | null {
  const inside = (s.rainTotals ?? []).filter(t => t.startHour < st.end && st.start < t.endHour);
  const { open, end } = stormEnd(s, st);
  if (inside.length === 1) {
    const t = inside[0], to = t.toHour ?? t.endHour;
    // "the whole storm" only when the storm ends inside the forecast AND the total's hours reach that end
    const whole = !open && t.startHour <= st.start && t.endHour >= st.end && to >= end;
    return { inches: t.medianIn, label: whole ? `the whole storm, through ${edgeAt(s, to, true)}` : `forecast through ${edgeAt(s, to, true)}` };
  }
  const acc = stormAccumulation(s, st);
  return acc ? { inches: acc.inches, label: acc.window === 'through the storm' ? 'the whole storm' : acc.window.startsWith('by ') ? `forecast ${acc.window}` : `forecast ${acc.window}` } : null;
}
function prepByFor(s: Scenario, st: Storm, lvl: TimingLevel): string | null {
  if (st.prepareBy <= nowAt(s)) return null;
  if (lvl === 'coarse') return !isNowAt(s, st.start) && st.prepareBy - st.start < 2 ? 'before the rain arrives' : `before ${roughWhen(s, st.prepareBy)}`;
  return `before ${lvl === 'about' ? 'about ' : ''}${atProse(s, st.prepareBy)}`;
}

/** The property preparation line for a storm, its caveat and evidence (the shield line; #51). Shared by the storm hero
 *  and Street flood risk, so the two say the same thing. null without a flood site's alert or a heavy period. */
export function stormAdvisory(s: Scenario, st: Storm): Advisory | null {
  if (!s.alert || !st.heavy) return null;
  const voice = stormVoice(s, st), lvl = timingLevel(s, st), heavy = st.heavy, ev = s.evidence;
  const onsetNow = isNowAt(s, st.start), heavyNow = isNowAt(s, heavy.start);
  const pr = s.peakRate && s.peakRate.hour >= heavy.start - 1 && s.peakRate.hour < heavy.end + 1 ? s.peakRate : undefined;
  // the shield line: preparation only (the consequence is in the headline); caveat and evidence small, under it
  const pot = floodPotentials(s).find(p => p.startHour < heavy.end && heavy.start < p.endHour);
  const evidence: Advisory['evidence'] = [];
  const hr = heavyRunsLine(s, st.start, st.end);
  if (hr) evidence.push({ label: 'Heavy hour (0.20"+)', value: hr });
  const rw = st.peaks[0] ? [st.peaks[0].startHour, st.peaks[0].endHour] : [heavy.start, heavy.end];
  evidence.push({ label: 'Risk window', value: `${lvl === 'coarse' ? 'about ' : ''}${windowShort(s, rw[0], rw[1])}` });
  const rounds = stormRounds(s, st), later = rounds.later;
  if (later.length) evidence.push({ label: later.length > 1 ? 'Later rounds' : 'Later round',
    value: later.map(r => `about ${windowShort(s, r.start, r.end)}`).join(', ') });
  if (pot) {
    evidence.push({ label: 'Model agreement', value: `${pot.checks.agreement.systems} of ${pot.checks.agreement.of} model systems put 10%+ of their runs at the flood level` });
    evidence.push({ label: 'Sustained', value: `${pot.checks.sustained.hours} hour${pot.checks.sustained.hours === 1 ? '' : 's'} with 10%+ of runs at the flood level` });
  }
  if (pr) evidence.push({ label: 'Peak hourly rate', value: `${fmtIn(pr.lo).slice(0, -1)}–${fmtIn(pr.hi)} an hour, from ${pr.systems.join(' and ')} (genuinely hourly models that agree)` });
  else evidence.push({ label: 'Peak hourly rate', value: 'not shown: needs two genuinely hourly models that agree, within 48 hours' });
  evidence.push({ label: 'Local flood level', value: ev?.floodValidated ? 'validated at this address' : 'not yet validated at this address' });
  const prep = prepByFor(s, st, lvl);
  // time-aware: within 3 h of the rain (or once it has started) the step is now, ahead of the heaviest rain
  const soon = onsetNow || st.start - nowAt(s) <= 3 || !prep;
  // named while heavy rain falls (keep barriers up), and before the storm when no round can be called the heaviest;
  // preparing for a storm whose heaviest round is known already covers the lesser ones (listed in the evidence)
  const more = later.length && (heavyNow || !rounds.heaviest) ? moreRounds(later, r => partNamed(s, r.start, false, false, true)) : null;
  const ahead = `ahead of the ${rounds.heaviest ? 'heaviest' : 'heavy'} rain ${partNamed(s, heavy.start, false, false, true)}${more ? `, with ${more}` : ''}`;
  // an address-specific instruction only for validated local risk (action voice); otherwise conditional on the reader's
  // own property (#51), whatever official product is in force (that is shown in the NWS module, on its own terms)
  // while a later round is coming, the advice lasts until it has passed, however the two compare (Dec 26)
  const falling = `${rounds.heaviest ? 'the heaviest' : 'heavy'} rain is falling now`;
  const why = more ? `${falling}, with ${more}` : falling;
  const action = heavyNow ? (voice === 'action' ? `Keep your driveway protected${more ? ' until the later rain has passed' : ''}; ${why}.`
      : `If your flood barriers are up, keep them in place${more ? ' until the later rain has passed' : ''}; ${why}.`)
    : soon ? (voice === 'action' ? `Protect your driveway now, ${ahead}.` : `${IF_PRONE} now, ${ahead}.`)
    : voice === 'action' ? `Protect your driveway ${prep}${more ? `, with ${more}` : ''}.` : `${IF_PRONE} ${prep}${more ? `, with ${more}` : ''}.`;
  return { action, risk: voice === 'action', caveat: ev?.floodValidated ? undefined : s.alert.context, evidence };
}

export function eventHero(s: Scenario): EventHero | null {
  if (s.hazard === 'heat') return heatEvent(s);
  if (s.hazard !== 'flood' || !s.alert) return null;
  const st = floodStorm(s);
  if (!st?.heavy) return null;
  const voice = stormVoice(s, st), lvl = timingLevel(s, st), heavy = st.heavy;
  const onsetNow = isNowAt(s, st.start), heavyNow = isNowAt(s, heavy.start);
  const { end, open } = stormEnd(s, st);
  // weather only (PR B, Today First): the flood consequence lives in the Property flooding row, never in the headline
  const headline = `${voice === 'awareness' ? 'Rain with heavy bursts' : 'Heavy rain'} ${heavyNow ? 'now' : partNamed(s, heavy.start, false, false, true)}`;

  // amount (the storm's own total over its exact hours, else the v0.25 day or partial window), onset, heaviest
  const fig = stormFigure(s, st);
  const amount = fig ? `About ${tenths(fig.inches)}"` : undefined;
  const win = fig?.label.replace(/^forecast /, '') ?? '';
  const scope = !fig ? '' : fig.label.startsWith('the whole storm') ? ' of rain'
    : win === 'tomorrow' ? ` of rain on ${fullDay[clockAt(s.startDay, s.startHourLocal, heavy.start).day]}` : ` of rain ${win}`;
  // once the rain has started, the figure is what is still forecast to fall (storm-to-date gauge totals are not added)
  const scopeNow = onsetNow ? scope.replace(/^ of rain/, ' more rain') : scope;
  const starting = onsetNow ? 'falling now' : lvl === 'coarse' ? `starting ${partNamed(s, st.start)}`
    : `starting ${lvl === 'near' ? 'around' : 'about'} ${atNamed(s, st.start)}`;
  const pr = s.peakRate && s.peakRate.hour >= heavy.start - 1 && s.peakRate.hour < heavy.end + 1 ? s.peakRate : undefined;
  // one hour per independent model family; a span when they differ (Nov 18: ICON 8 AM, HRRR/NBM 10 AM)
  const prWhen = pr ? (pr.hourEnd !== undefined && pr.hourEnd > pr.hour ? `between ${clock(s, pr.hour)} and ${clock(s, pr.hourEnd)}` : `around ${clock(s, pr.hour)}`) : '';
  const rate = pr ? `, up to about ${pr.lo === pr.hi ? fmtIn(pr.lo) : `${fmtIn(pr.lo).slice(0, -1)}–${fmtIn(pr.hi)}`} an hour ${prWhen}` : '';
  const when = heavyNow ? 'now' : lvl === 'coarse' ? partNamed(s, heavy.start, false, false, true)
    : lvl === 'near' && dayIndexAt(s, heavy.start) === dayIndexAt(s, heavy.end - 1) && !openEnd(s, heavy.end) ? `${span(s, heavy.start, heavy.end)}${dayIndexAt(s, heavy.start) ? ` ${fullDay[clockAt(s.startDay, s.startHourLocal, heavy.start).day]}` : ''}`
    : `from ${lvl === 'near' ? 'around' : 'about'} ${atNamed(s, heavy.start)}`;
  const rounds = stormRounds(s, st), others = heavyNow ? rounds.later : rounds.others;
  const more = others.length && (heavyNow || !rounds.heaviest) ? moreRounds(others, r => partNamed(s, r.start, false, false, true)) : null;
  const heaviest = `${voice === 'awareness' ? `with heavy bursts possible ${when}` : `${rounds.heaviest ? 'heaviest' : 'heavy'} ${when}`}`;
  const lead = amount ? `${amount}${scopeNow}, ` : 'Rain ';
  // heavy rain now (Nov 19): say it plainly, then when it eases, only when the forecast supports a time (not coarse
  // timing, not past the forecast's end); the amount follows as its own sentence. Same storm, same hours as before.
  // coarse timing supports a part of day only ("this afternoon"), never a clock time
  const ease = openEnd(s, heavy.end) ? '' : lvl === 'coarse' ? ` Expected to ease ${partNamed(s, heavy.end)}.`
    : ` Expected to ease after ${lvl === 'near' ? 'around' : 'about'} ${atNamed(s, heavy.end)}.`;
  const sentence = heavyNow && voice !== 'awareness'
    // no easing time while another round is coming: it eases between rounds, not for good (Dec 26)
    ? `${rounds.heaviest ? 'Heaviest' : 'Heavy'} rain is underway${rate}${more ? `, with ${more}` : ''}.${more ? '' : ease}${amount ? ` ${amount}${scopeNow}.` : ''}`
    : `${lead}${starting} and ${heaviest}${rate}${more ? `, with ${more}` : ''}.`;
  const from = onsetNow ? 'now' : lvl === 'coarse' ? partNamed(s, st.start, false, true) : `about ${atNamed(s, st.start)}`;
  const duration = open ? `${from} into ${partNamed(s, end - 1, true, true)}, past where the forecast ends; end not known yet`
    : `${from} through ${lvl === 'coarse' ? partNamed(s, end - 1, true, true) : `about ${atNamed(s, end)}`}`;

  const advisory = stormAdvisory(s, st)!;
  return { kind: 'storm', label: onsetNow ? 'Now' : 'Next up', day: dayLabel(s, heavy.start),
           section: `${onsetNow ? 'Storm underway' : 'Upcoming storm'} · ${daySpan(s, st.start, end, open)}`, headline, amount, sentence, duration, advisory };
}
const fmtIn = (x: number) => `${x.toFixed(2).replace(/^0/, '')}"`;

function heatEvent(s: Scenario): EventHero | null {
  const wins = criticalWindows(s), iv = s.timeline?.intervals ?? [];
  if (!wins.length || !s.alert || !iv.length) return null;
  const a = Math.min(...iv.map(p => p.startHour)), b = Math.max(...iv.map(p => p.endHour));
  const hot = s.hourly.filter((h, i) => { const at = h.hour ?? i; return at >= a && at < b && h.temperatureF !== null; });
  const max = Math.max(...s.days.map(d => d.highF ?? -99), ...hot.map(h => h.temperatureF!));
  const lows = s.days.map(d => d.lowF).filter((v): v is number => v !== null), lo = lows.length ? Math.max(...lows) : 0;
  const amount = `Highs near ${max}°`;
  const sentence = `${amount}, hottest ${windowList(wins)}.` + (lo >= 70 ? ` Lows near ${lo}° may offer little relief overnight.` : '');
  const from = isNowAt(s, a) ? 'now' : partNamed(s, a, false, true);
  const duration = openEnd(s, b) ? `${from} into ${partNamed(s, 71, true, true)}, past where this outlook ends` : `${from} through ${partNamed(s, b - 1, true, true)}`;
  return { kind: 'heat', label: isNowAt(s, a) ? 'Now' : 'Next up', day: dayLabel(s, wins[0].startHour),
           section: `${isNowAt(s, a) ? 'Heat underway' : 'Upcoming heat'} · ${daySpan(s, a, b, openEnd(s, b))}`, headline: 'Dangerous heat', amount, sentence, duration,
           advisory: { action: s.alert.action, risk: false, evidence: [] } };
}

/* ---------- Rain amounts in the hourly row (v0.26 review) ----------
 * Each hour shows the amount of the interval it belongs to, at that interval's resolution: an hourly amount under its
 * hour; a 3- or 6-hour amount once, under the middle of a bracket spanning its hours. "Trace" under 0.01", nothing for a
 * forecast-dry interval, "—" for hours with no forecast. The interval with the highest rate is marked. */
export interface HourAmount { text: string | null; kind: 'amount' | 'trace' | 'dry' | 'missing'; pos: 'solo' | 'start' | 'mid' | 'end'; res: number; top: boolean; partial: boolean }
export const fmtAmount = (x: number) => x >= 1 ? `${x.toFixed(2)}"` : `${x.toFixed(2).replace(/^0/, '')}"`;
export function hourAmounts(s: Scenario): Map<number, HourAmount> | null {
  if (!s.rainBlocks) return null;
  const out = new Map<number, HourAmount>();
  const wet = s.rainBlocks.filter(b => b.in >= 0.01);
  const rate = (b: NonNullable<Scenario['rainBlocks']>[number]) => b.in / ((b.blockEndHour ?? b.endHour) - (b.blockStartHour ?? b.startHour));
  const top = wet.length ? wet.reduce((x, y) => rate(y) > rate(x) ? y : x) : null;
  for (const [i, h] of s.hourly.entries()) {
    const at = h.hour ?? i, b = s.rainBlocks.find(x => x.startHour <= at && at < x.endHour);
    if (!b || isUnknown(s, at)) { out.set(at, { text: '—', kind: 'missing', pos: 'solo', res: 1, top: false, partial: false }); continue; }
    // a cut block is drawn as part of its whole block: brackets by the whole block, the amount under the middle of what shows
    const fs = b.blockStartHour ?? b.startHour, fe = b.blockEndHour ?? b.endHour;
    const len = fe - fs, idx = at - fs, vis = b.endHour - b.startHour, mid = b.startHour - fs + Math.floor((vis - 1) / 2);
    const kind = b.in === 0 ? 'dry' : b.in < 0.01 ? 'trace' : 'amount';
    const pos = len === 1 ? 'solo' : idx === 0 ? 'start' : idx === len - 1 ? 'end' : 'mid';
    out.set(at, { text: kind === 'dry' || idx !== mid ? null : kind === 'trace' ? 'Trace' : fmtAmount(b.in), kind, pos, res: b.res,
                  top: b === top && b.in >= 0.1, partial: Boolean(b.partial) });
  }
  return out;
}
/** How the hourly amounts relate to the hero's total over the same hours (shown in the row's explanation). */
export function amountsVsTotal(s: Scenario): { blocksIn: number; totalIn: number; from: string; to: string; exact: boolean } | null {
  const st = s.hazard === 'flood' ? floodStorm(s) : null;
  const t = st && (s.rainTotals ?? []).filter(x => x.startHour < st.end && st.start < x.endHour);
  if (!t || t.length !== 1 || !s.rainBlocks) return null;
  const from = t[0].fromHour ?? t[0].startHour, to = t[0].toHour ?? t[0].endHour;
  const inside = s.rainBlocks.filter(b => b.startHour >= from && b.endHour <= to);
  const covered = inside.reduce((n, b) => n + b.endHour - b.startHour, 0);
  return { blocksIn: inside.reduce((n, b) => n + b.in, 0), totalIn: t[0].medianIn, from: edgeAt(s, from, false), to: edgeAt(s, to, true), exact: covered === to - from };
}

/** Internals the Today view composes from (PR B); exported so it reads the same derivations, never its own. */
export { clock as clockOf, dayIndexAt, localHour, partNamed, fullDay };
