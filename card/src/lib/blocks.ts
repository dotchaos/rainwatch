/**
 * The card's blocks (final architecture, DISPLAY-RULES "Card architecture", Dec 28): Now, Going outside, Today and
 * Next event, composed from the existing derivations only. Presentation: no forecasting mechanism, classification
 * or threshold of its own. Each block says something the others don't.
 */
import type { Scenario } from '../types';
import { coarseAt, eventHero, floodStorm, intensityAt, nowAt, propertyStorm, rainClass, sevAt, type PeriodClass } from './derive';
import { clockOf, dayIndexAt, fullDay, localHour } from './derive';
import { amountText, betweenText, dryWindows, nextRain, partPhrase, partWindow, rangeText, todayTotal, WET, type NextRain, type Period } from './nextrain';
import { goingOutside, nearDisagreement, propertyFlood } from './today';
import { radarNowLine, type RadarNow } from './radarnow';

const cap = (x: string) => x ? x[0].toUpperCase() + x.slice(1) : x;
const deg = (x: number | null | undefined) => x === null || x === undefined ? null : `${Math.round(x)}°`;
const SHORT_DAY: Record<string, string> = { Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday', Sat: 'Saturday', Sun: 'Sunday' };

/* ---------------- Now ---------------- */
export interface NowBlock {
  temp: string | null; icon: string; condition: string;
  /** "Radar 9:40 AM: light rain at your block; heavy rain about 8 km south" (observation, with its frame time). */
  observed: string | null;
  /** "Heavy rain likely here before 10 AM" (radar nowcast, hourly-resolved, bounded). Always shown as a forecast. */
  prediction: string | null;
  /** The engine's radar/model comparison for the next hours, when it matters. */
  disagree: string | null;
}

// the observed band, by the engine's existing scales (rainwatch/now.py): 15 dBZ echo line; Marshall-Palmer rate
// against the card's light/moderate break (0.10"/h) and the heavy hour (0.20"/h)
const ECHO_DBZ = 15, LIGHT_MAX = 0.10, HEAVY_IN = 0.20;
export function dbzBand(dbz: number | null | undefined): 'none' | 'light' | 'moderate' | 'heavy' | null {
  if (dbz === null || dbz === undefined || Number.isNaN(dbz)) return null;
  if (dbz < ECHO_DBZ) return 'none';
  const r = Math.pow(Math.pow(10, Math.min(dbz, 55) / 10) / 200, 1 / 1.6) / 25.4;
  return r >= HEAVY_IN ? 'heavy' : r >= LIGHT_MAX ? 'moderate' : 'light';
}

/** The observation from the card's own radar reading (full run) when no fresher now.json is available. */
function cardRadar(s: Scenario): RadarNow | null {
  const r = s.rainSignals?.radar;
  if (!r || !r.frameTime) return null;
  const band = dbzBand(r.dbz ?? (r.rainingNow === false ? 0 : null));
  return band ? { generated: r.frameTime, frameTime: r.frameTime, fresh: true, block: { dbz: r.dbz ?? null, band }, nearby: null, nearKm: 25 } : null;
}

/** An immediate development from the radar nowcast: only hourly-resolved (radar) hours, the current and the next,
 *  bounded by their own clock edges. Onset, strengthening to heavy, or easing to lighter rain (never to dry). */
export function radarPrediction(s: Scenario): string | null {
  const h0 = nowAt(s), radarHour = (h: number) => (s.rainBlocks ?? []).some(b => b.src === 'radar' && b.startHour <= h && h < b.endHour);
  if (!s.rainBlocks || !radarHour(h0)) return null;
  const c0 = rainClass(s, h0), next = radarHour(h0 + 1) ? rainClass(s, h0 + 1) : null;
  const R = { dry: 0, possible: 1, light: 2, moderate: 3, heavy: 4, unknown: -1 } as Record<PeriodClass, number>;
  if (next === null) return null;
  const by = `before ${clockOf(s, h0 + 2)}`;
  if (next === 'heavy' && c0 !== 'heavy') return `Heavy rain likely here ${by}`;
  if (WET.includes(next) && !WET.includes(c0)) return `Rain likely here ${by}`;
  if (c0 === 'heavy' && WET.includes(next) && R[next] < R[c0]) return `Rain likely to ease to ${next} ${by}`;
  return null;
}

export function nowBlock(s: Scenario, rn: RadarNow | null | undefined, nowMs: number): NowBlock {
  const obs = radarNowLine(s, rn ?? null, nowMs) ?? radarNowLine(s, cardRadar(s), nowMs || Date.parse(s.provenance?.generated ?? ''));
  return { temp: deg(s.current.temperatureF), icon: s.current.icon, condition: s.current.condition,
           observed: obs, prediction: radarPrediction(s), disagree: nearDisagreement(s) };
}

/* ---------------- Going outside ---------------- */
export interface Precaution { kind: 'gear' | 'gear-later' | 'wait'; text: string }

/** A conditional precaution for the six-hour planning window (existing gear rungs and thresholds). null: nothing useful
 *  to take or do, and the block is left off. Heavy rain now or in the next radar hour: consider waiting. */
export function precaution(s: Scenario): Precaution | null {
  if (s.hazard === 'heat') return null;                       // heat is carried by Next event and official alerts
  const g = goingOutside(s), h0 = nowAt(s);
  if (g.level === 'heat' || g.level === 0) return null;
  const heavyAt = (h: number) => rainClass(s, h) === 'heavy' && (h === h0 || !coarseAt(s, h));
  if (heavyAt(h0) || heavyAt(h0 + 1)) return { kind: 'wait', text: 'Consider waiting' };
  const nowLevel = g.now ? g.now.level : g.level;
  if (nowLevel >= 1) return { kind: 'gear', text: 'Take rain gear' };
  // needed later inside the six hours: when it starts, at the source's precision
  let h = h0 + 1; while (h < h0 + 6 && sevAt(s, h) < 1 && !WET.includes(rainClass(s, h))) h++;
  const when = h >= h0 + 6 ? 'later' : coarseAt(s, h) ? partPhrase(s, h, h + 1) : `past ${clockOf(s, h)}`;
  return { kind: 'gear-later', text: `Take rain gear if out ${when}` };
}

/* ---------------- Today ---------------- */
export interface TodayBlock { text: string[]; temps: string | null; amount: string | null; n: NextRain | null; a: number; b: number }

const endOfToday = (s: Scenario) => 24 - s.startHourLocal + (dayIndexAt(s, nowAt(s))) * 24;
type Run = { kind: 'wet' | 'possible' | 'dry'; start: number; end: number; ps: Period[] };
function runs(ps: Period[]): Run[] {
  const out: Run[] = [];
  for (const p of ps) {
    const k = WET.includes(p.cls) ? 'wet' : p.cls === 'possible' ? 'possible' : 'dry';
    const last = out[out.length - 1];
    if (last && last.kind === k && last.end === p.start) { last.end = p.end; last.ps.push(p); }
    else out.push({ kind: k, start: p.start, end: p.end, ps: [p] });
  }
  return out;
}
/** Where rain ends, at the source's precision: "around 10 AM" when its last hour is hourly-resolved, else the part
 *  of day of the model period it ends in ("this afternoon"). */
const edge = (s: Scenario, h: number, ref: number) => coarseAt(s, Math.max(Math.ceil(h) - 1, 0))
  ? partPhrase(s, Math.max(h - 1, ref), h, ref) : `around ${clockOf(s, Math.ceil(h))}`;
/** The model period holding hour h (a partial block at its full span), or null for an hourly-resolved hour. */
function block(s: Scenario, h: number): [number, number] | null {
  if (!coarseAt(s, Math.floor(h))) return null;
  const b = (s.rainBlocks ?? []).find(x => x.res > 1 && (x.blockStartHour ?? x.startHour) <= h && h < (x.blockEndHour ?? x.endHour));
  return b ? [b.blockStartHour ?? b.startHour, b.blockEndHour ?? b.endHour] : null;
}
/** A window for rain starting at h, never earlier than `notBefore` (the end of the rain before it: the Dec 28
 *  10:10 AM defect): "between 11 AM and 1 PM" inside a model period, "from 11 AM" from an hourly one. */
function startWindow(s: Scenario, h: number, notBefore: number, ref: number): string {
  const bl = block(s, h);
  if (bl) {
    // an hourly-resolved hour just before (radar) moves the earliest start to h itself
    const radarBefore = (s.rainBlocks ?? []).some(q => q.src === 'radar' && q.startHour <= h - 1 && h - 1 < q.endHour);
    const x = Math.max(bl[0], notBefore, radarBefore ? h : bl[0]), y = bl[1];
    return y - x <= 1 ? `around ${clockOf(s, x)}` : betweenText(s, x, y, ref);
  }
  return `from ${clockOf(s, h)}`;
}
const RANK: Partial<Record<PeriodClass, number>> = { possible: 1, light: 2, moderate: 3, heavy: 4 };
const sky = (desc: string) => /sun|clear/i.test(desc) ? `${desc} and dry` : /dry/i.test(desc) ? desc : `${desc}, dry`;

export function todayBlock(s: Scenario, nowMs?: number): TodayBlock {
  const d = s.days.find(x => x.label === 'Today') ?? null, n = nextRain(s, nowMs);
  const hi = d?.highF ?? s.current.highF ?? null, lo = d?.lowF ?? s.current.lowF ?? null;
  const temps = hi !== null || lo !== null ? `High ${deg(hi) ?? '—'}, low ${deg(lo) ?? '—'}.` : null;
  const a = n?.from ?? nowAt(s), b = endOfToday(s);
  const tt = todayTotal(s);
  if (!n) return { text: [d?.description ? `${d.description}.` : 'Rain timing for today isn’t available.'], temps, amount: tt !== null && tt >= 0.01 ? `${amountText(tt)} today.` : null, n, a, b };
  const ps = n.periods.filter(p => p.start < b && p.end > a).map(p => ({ ...p, start: Math.max(p.start, a), end: Math.min(p.end, b) }));
  const rs = runs(ps), wet = rs.filter(r => r.kind === 'wet');
  // the day's amount on rain days only: a dry day never shows "About 0.01″ today"
  const amount = tt !== null && (wet.length || rs.some(r => r.kind === 'possible')) ? `${amountText(tt)} today.` : null;
  if (!wet.length && !rs.some(r => r.kind === 'possible')) return { text: [`${sky(d?.description ?? 'Dry')}.`], temps, amount: null, n, a, b };
  const clauses: string[] = [];
  let i = 0;
  if (!wet.length) clauses.push(`Mostly dry, with rain possible ${partPhrase(s, rs.find(r => r.kind === 'possible')!.start, rs.find(r => r.kind === 'possible')!.end, a)}`);
  let named: Period | null = null;                     // a heavier round already named with its window
  for (const r of wet) {
    const now = r.start <= a + 1e-9, toEnd = r.end >= b - 1e-9, coarse = coarseAt(s, Math.floor(r.start));
    if (i === 0 && now) clauses.push(toEnd ? 'Rain through the rest of the day' : `Rain easing ${edge(s, r.end, a)}`);
    else {
      const prevEnd = i === 0 ? a : wet[i - 1].end;
      // a model period is one forecast: its strongest shading names the round ("moderate rain … between 10 AM and 1 PM")
      const bl = block(s, r.start), inFirst = r.ps.filter(p => bl ? p.start < bl[1] : p === r.ps[0]);
      const first = inFirst.reduce((x, p) => RANK[p.cls]! > RANK[x.cls]! ? p : x, r.ps[0]);
      const lead = RANK[first.cls]! >= 3 ? `${first.cls} rain` : 'rain';
      if (RANK[first.cls]! >= 3) named = first;
      // a heavier start that then eases within the same round is said, so the round is not read as heavy throughout
      const after = RANK[first.cls]! >= 3 ? r.ps.find(p => p.start > first.start && RANK[p.cls]! < RANK[first.cls]!) : undefined;
      // possible rain right before the first round, from now: its own clause ("Rain possible before 10 AM")
      const pre = i === 0 ? rs.find(x => x.kind === 'possible' && x.start <= a + 1e-9 && x.end === r.start) : undefined;
      if (pre) clauses.push(`Rain possible before ${clockOf(s, r.start)}`);
      const win = startWindow(s, r.start, prevEnd, a);
      if (i === 0) {
        const dryBefore = rs.filter(x => x.end <= r.start).every(x => x.kind === 'dry');
        clauses.push(dryBefore && r.start - a >= 2 && !coarse ? `Dry until about ${clockOf(s, r.start)}, then ${lead} developing`
          : `${pre ? `then ${lead}` : cap(lead)} ${coarse ? 'developing' : ''} ${win}`.replace(/\s+/g, ' '));
      } else clauses.push(`${lead} returning ${win}`);
      if (after) clauses.push(`lighter ${coarseAt(s, Math.floor(after.start)) ? partPhrase(s, after.start, after.end, a) : `from ${clockOf(s, after.start)}`}`);
      clauses.push(toEnd ? 'continuing at times into tonight' : `easing ${edge(s, r.end, a)}`);
    }
    i++;
  }
  // possible rain after the last measurable rain today: a few showers, never dry
  const lastWet = wet[wet.length - 1], tailPossible = lastWet ? rs.filter(r => r.kind === 'possible' && r.start >= lastWet.end) : [];
  if (tailPossible.length) clauses.push(`a few showers possible ${partPhrase(s, tailPossible[0].start, tailPossible[tailPossible.length - 1].end, a)}`);
  const text = [`${cap(clauses.join(', '))}.`];
  // the heaviest period today and its intensity (moderate or heavy), unless a round was already named with it:
  // radar hours by the clock, a model period by its own span, never a slice of it
  const R = { moderate: 3, heavy: 4 } as Record<string, number>;
  const top = ps.filter(p => R[p.cls]).sort((x, y) => R[y.cls] - R[x.cls] || x.start - y.start)[0];
  if (top && !(named && named.cls === top.cls)) {
    // the whole run of that class from its first period, not just the first period
    let k = ps.indexOf(top), endH = top.end;
    while (k + 1 < ps.length && ps[k + 1].cls === top.cls && ps[k + 1].start === ps[k].end) endH = ps[++k].end;
    const last = block(s, endH - 1), bl = block(s, top.start), x = bl ? Math.max(bl[0], a) : top.start, y = last ? last[1] : endH;
    const w = rangeText(s, x, y, a);
    text.push(top.start <= a + 1e-9 ? `Heaviest now (${top.cls}), easing ${edge(s, endH, a)}.`
      : `Heaviest ${bl ? 'around ' : ''}${w[0].toLowerCase() + w.slice(1)} (${top.cls}).`);
  }
  // dry breaks: a whole engine-dry stretch of 2+ hours between rain today, else the uncertainty when periods are long
  const gap = rs.find((r, k) => r.kind === 'dry' && k > 0 && k < rs.length - 1 && r.end - r.start >= 2);
  if (gap) text.push(`Mostly dry ${partPhrase(s, gap.start, gap.end, a)}.`);
  // the uncertainty is worth saying while rain goes on (into tonight, or in more than one round), not when it ends
  else if (wet.length > 1 || (wet.length && wet[wet.length - 1].end >= b - 1e-9)) { const dw = dryWindows(s, n); if (dw.line?.startsWith('Timing')) text.push(dw.line); }
  return { text, temps, amount, n, a, b };
}

/* ---------------- Next event ---------------- */
export interface NextEvent { kind: 'storm' | 'heat' | 'wind' | 'rain' | 'dry'; title: string; lines: string[]; start: number }

const dayOf = (s: Scenario, h: number) => fullDay[((): string => {
  const names = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], i = names.indexOf(s.startDay);
  return names[(i + Math.floor((s.startHourLocal + h) / 24)) % 7];
})()];
const dayStart = (s: Scenario, i: number) => i * 24 - s.startHourLocal;
/** A day's rain by the established classifications: measurable rain in some hour (the shared class), else, past the
 *  hourly states, the daily row's amount and words. Possible rain alone is not wet. */
export function dayState(s: Scenario, i: number): 'wet' | 'dry' | 'possible' | 'unknown' {
  const hs = s.rainSignals?.hours, a = Math.max(dayStart(s, i), 0), b = dayStart(s, i + 1);
  if (hs && hs.some(x => x.hour >= a && x.hour < b)) {
    let pos = false;
    for (let h = a; h < b; h++) { const c = rainClass(s, h); if (WET.includes(c)) return 'wet'; if (c === 'possible') pos = true; }
    return pos ? 'possible' : 'dry';
  }
  const d = s.days[i];
  if (!d) return 'unknown';
  if (/possible/i.test(d.description)) return 'possible';
  return (d.rainIn ?? 0) >= 0.01 ? 'wet' : 'dry';
}
const recentStates = (s: Scenario): ('wet' | 'dry')[] => (s.recentDays ?? []).map(d => d.wet ? 'wet' : 'dry');

function stormOrHeat(s: Scenario): NextEvent | null {
  const e = eventHero(s);
  if (!e || e.label !== 'Next up') return null;
  const span = e.section.split('·')[1]?.trim() ?? '';
  const [x, y] = span.replace(' onward', '').split('–');
  const st = e.kind === 'storm' ? floodStorm(s) : null;
  const tonight = st && dayIndexAt(s, st.start) === dayIndexAt(s, nowAt(s)) && localHour(s, st.start) >= 17;
  const from = tonight ? 'tonight' : x === 'Today' ? 'today' : SHORT_DAY[x] ?? x;
  const to = y ? (SHORT_DAY[y] ?? y) : null;
  const when = span.endsWith('onward') ? `from ${from}` : to ? (tonight ? `tonight through ${to}` : `${from}–${to}`) : from;
  if (e.kind === 'heat') {
    const lows = s.days.slice(1).map(d => d.lowF).filter((v): v is number => v !== null);
    const lo = lows.length ? Math.max(...lows) : null;
    const lines = [e.sentence.includes('Lows') || lo === null ? e.sentence : `${e.sentence} Overnight lows near ${lo}°.`];
    return { kind: 'heat', title: `Heat ${when}`, lines, start: 0 };
  }
  // the end, at the storm's own timing precision ("Ending Friday afternoon"); an open end keeps its full wording
  const thru = e.duration.split(' through ')[1];
  return { kind: 'storm', title: `Storm ${when}`, lines: [e.sentence, thru && !/forecast/.test(e.duration) ? `Ending ${thru}.` : `${cap(e.duration)}.`], start: st?.start ?? 0 };
}

function wind(s: Scenario): NextEvent | null {
  const a = (s.evidence?.alerts ?? []).find(x => /wind/i.test(x.event) && x.startHour > nowAt(s) + 0.5);
  if (!a) return null;
  return { kind: 'wind', title: `Strong wind ${a.onsetText ? `from ${a.onsetText}` : dayOf(s, a.startHour)}`,
           lines: [`${a.event} (National Weather Service)${a.onsetText && a.endsText ? `, ${a.onsetText} to ${a.endsText}` : ''}.`], start: a.startHour };
}

function rainAfterDry(s: Scenario, n: NextRain | null): NextEvent | null {
  if (!n || recentStates(s).slice(-1)[0] === 'wet') return null;
  const t = dayIndexAt(s, nowAt(s));
  if (dayState(s, t) !== 'dry') return null;
  for (let i = t + 1; i < s.days.length; i++) {
    const st = dayState(s, i);
    if (st === 'wet') {
      const p = n.periods.find(q => WET.includes(q.cls) && q.start >= dayStart(s, i));
      // the model period the rain starts in, by its parts of day ("Thursday morning to afternoon"), never its first hour
      const bl = p ? block(s, p.start) : null;
      const from = p ? (bl ? partWindow(s, bl[0], bl[1], n.from) : `${clockOf(s, p.start)} ${dayOf(s, p.start)}`) : null;
      const amt = (s.days[i]?.rainIn ?? 0) >= 0.005 ? ` ${amountText(s.days[i].rainIn!)}.` : '';
      // the event's own peak, from the shared classes over its run of measurable rain
      let k = p ? n.periods.indexOf(p) : -1, top: PeriodClass = 'light';
      while (k >= 0 && k < n.periods.length && WET.includes(n.periods[k].cls)) { if (RANK[n.periods[k].cls]! > RANK[top]!) top = n.periods[k].cls; k++; }
      const name = i === t + 1 ? 'tomorrow' : dayOf(s, dayStart(s, i));
      return { kind: 'rain', title: `${top === 'heavy' ? 'Heavy rain' : 'Rain'} ${name}`,
               lines: [`${from ? `${bl ? 'Likely starting' : 'Likely from'} ${from}` : 'Likely during the day'}${top === 'moderate' ? ', moderate at its heaviest' : top === 'heavy' ? ', heavy at times' : ''}.${amt}`], start: dayStart(s, i) };
    }
    if (st !== 'dry') return null;                           // possible or unknown days: not a clear dry run
  }
  return null;
}

function dryReturning(s: Scenario): NextEvent | null {
  const t = dayIndexAt(s, nowAt(s));
  const states = [...recentStates(s), ...s.days.map((_, i) => i < t ? 'unknown' : dayState(s, i))];
  const off = recentStates(s).length;
  for (let j = t + 1; j + 1 < s.days.length; j++) {
    const k = off + j;
    if (states[k] === 'dry' && states[k + 1] === 'dry' && states[k - 1] === 'wet' && states[k - 2] === 'wet') {
      let e = j; while (e + 1 < s.days.length && dayState(s, e + 1) === 'dry') e++;
      const ds = s.days.slice(j, e + 1), sunny = ds.filter(d => /sun|clear/i.test(d.description)).length * 3 >= ds.length * 2;
      // a weekday that is also today's reads "next Monday"
      const name = (i: number) => i === t + 1 ? 'tomorrow' : `${i - t >= 7 ? 'next ' : ''}${dayOf(s, dayStart(s, i))}`;
      return { kind: 'dry', title: `Dry weather returning ${name(j)}`,
               lines: [`${sunny ? 'Mostly sunny' : 'Mostly dry'} through ${name(e)}.`], start: dayStart(s, j) };
    }
  }
  return null;
}

/** The earliest meaningful change from the prevailing pattern, or null (the block is left off). */
export function nextEvent(s: Scenario, nowMs?: number): NextEvent | null {
  const n = nextRain(s, nowMs);
  const cands = [stormOrHeat(s), wind(s), rainAfterDry(s, n), dryReturning(s)].filter((x): x is NextEvent => x !== null);
  // a wind product during a storm that Next event already names belongs with the storm's official alerts
  const storm = cands.find(c => c.kind === 'storm');
  const list = storm ? cands.filter(c => c.kind !== 'wind') : cands;
  return list.sort((x, y) => x.start - y.start)[0] ?? null;
}

/* ---------------- Placement ---------------- */
/** Official alerts lead when they call for action now: a warning, or a flood product in effect now. */
export function alertsUrgent(s: Scenario): boolean {
  const h = nowAt(s);
  return (s.evidence?.alerts ?? []).some(a => (/Warning$/.test(a.event) && a.startHour <= h + 6) || (a.flood && a.startHour <= h + 0.5 && (a.open || a.endHour > h)));
}
/** Street flood risk follows Now when its storm is within the six-hour planning boundary or underway. */
export function floodUrgent(s: Scenario): boolean {
  const f = propertyFlood(s), st = propertyStorm(s) ?? floodStorm(s);   // the storm the flood panel itself reads
  return Boolean(f && f.state !== 'none' && st && st.start - nowAt(s) <= 6);
}
export { intensityAt };
