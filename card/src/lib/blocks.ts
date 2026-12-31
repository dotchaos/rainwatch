/**
 * The card's blocks (final architecture, DISPLAY-RULES "Card architecture", Dec 28): Now, Going outside, Today and
 * Next event, composed from the existing derivations only. Presentation: no forecasting mechanism, classification
 * or threshold of its own. Each block says something the others don't.
 */
import type { Scenario } from '../types';
import { burstRate, coarseAt, credibleBurst, eventHero, floodStorm, stormFigure, intensityAt, nowAt, propertyStorm, rainClass, sevAt, type PeriodClass } from './derive';
import { clockOf, dayIndexAt, fullDay, localHour } from './derive';
import { amountText, betweenText, dryWindows, nextRain, partPhrase, partWindow, rangeText, todayTotal, WET, type NextRain, type Period } from './nextrain';
import { goingOutside, propertyFlood } from './today';
import { clock, radarNowLine, type RadarNow } from './radarnow';

const cap = (x: string) => x ? x[0].toUpperCase() + x.slice(1) : x;
const deg = (x: number | null | undefined) => x === null || x === undefined ? null : `${Math.round(x)}°`;
const SHORT_DAY: Record<string, string> = { Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday', Sat: 'Saturday', Sun: 'Sunday' };

/* ---------------- Now ---------------- */
export interface NowBlock {
  temp: string | null; icon: string; condition: string;
  /** "Radar 9:40 AM: light rain around your block; heavy rain about 8 km south" (observation, with its frame time). */
  observed: string | null;
  /** "Heavy rain likely here before 10 AM" (radar nowcast, hourly-resolved, bounded). Always shown as a forecast. */
  prediction: string | null;
  /** The engine's radar/model comparison for the next hours, when it matters. */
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


/** The card's own radar frame is fresh on this clock (the engine's RADAR_FRESH_MIN): only then may its nowcast
 *  hours drive immediate statements or advice. An aged card's radar hours are stale. */
export function cardRadarFresh(s: Scenario, nowMs?: number): boolean {
  const f = s.rainSignals?.radar?.frameTime, ms = nowMs ?? Date.parse(s.provenance?.generated ?? '');
  return Boolean(f) && Number.isFinite(ms) && (nowAt(s) === 0) && (ms - Date.parse(f!)) / 60000 <= 20;
}
/** A fresh now.json newer than the card's own radar frame: the radar has moved on since the last full run, so the
 *  card's current-hour radar forecast no longer speaks for now (a band can have passed or changed course). */
export function newerObservation(s: Scenario, rn: RadarNow | null | undefined, nowMs: number): RadarNow | null {
  const fr = freshRadar(s, rn, nowMs), card = s.rainSignals?.radar?.frameTime;
  return fr && (!card || Date.parse(fr.frameTime!) > Date.parse(card)) ? fr : null;
}
/** The freshest radar observation at the block: now.json when fresh, else the card's own frame when fresh. */
export function freshRadar(_s: Scenario, rn: RadarNow | null | undefined, nowMs: number): RadarNow | null {
  const ok = (x: RadarNow | null | undefined) => x && x.frameTime && x.block && (nowMs - Date.parse(x.frameTime)) / 60000 <= 20 ? x : null;
  // only now.json says what is over the block (rainwatch/now.py reads the point); the card's own radar value is the
  // strongest pixel of a wider window, so it is never reported as "at your block" (Dec 28 review)
  return ok(rn);
}

/** An immediate development from the radar nowcast: only hourly-resolved (radar) hours, the current and the next,
 *  bounded by their own clock edges, from a fresh frame. Onset, strengthening to heavy, or easing to lighter rain
 *  (never to dry). */
export function radarPrediction(s: Scenario, nowMs?: number, rn?: RadarNow | null): string | null {
  if (!cardRadarFresh(s, nowMs)) return null;
  // superseded by a newer observation: only a heavy band that is still there (around the block or nearby) keeps a
  // heavy forecast; anything else from the older run is dropped rather than contradict what the radar shows now
  const nw = newerObservation(s, rn, nowMs ?? Date.parse(s.provenance?.generated ?? ''));
  const stillHeavy = !nw || nw.block?.band === 'heavy' || nw.nearby?.band === 'heavy';
  if (nw && !stillHeavy) return null;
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

const RAINY = /rain|shower|drizzle|storm/i;
export function nowBlock(s: Scenario, rn: RadarNow | null | undefined, nowMs: number): NowBlock {
  const fr = freshRadar(s, rn, nowMs), obs = fr ? radarNowLine(s, fr, nowMs) : null;
  // one coherent statement: a fresh radar frame wins over the forecast's condition where the two disagree
  let condition = s.current.condition, icon: string = s.current.icon;
  const band = fr?.block?.band;
  // one reading of now: a fresh observation over the block sets the condition (Now, Going outside and Today agree)
  if (band && band !== 'none') { condition = `${cap(band)} rain`; icon = band === 'heavy' ? 'heavy-rain' : 'rain'; }
  else if (band === 'none' && RAINY.test(condition)) { condition = 'No rain showing on radar'; icon = 'overcast'; }
  return { temp: deg(s.current.temperatureF), icon, condition, observed: obs, prediction: radarPrediction(s, nowMs, rn) };
}

/* ---------------- Going outside ---------------- */
export interface Precaution { kind: 'gear' | 'gear-later' | 'wait'; text: string }

/** Going outside, from a default of nothing (Dec 28 review): ordinary weather gets no mention; otherwise one
 *  precaution. "Consider waiting" when heavy rain is over the block on a fresh observation, or a fresh radar nowcast
 *  hour (now or next) is heavy; else "Take rain gear" when the fresh observation shows rain over the block or the
 *  existing gear rung asks for it now; else "Take rain gear if out past …" when the rung asks for it later in the six
 *  hours. A model period never makes "Consider waiting"; an older forecast never suppresses what the radar shows. */
export function precautions(s: Scenario, rn?: RadarNow | null, nowMs?: number): Precaution[] {
  if (s.hazard === 'heat') return [];                        // heat is carried by Next event and official alerts
  const g = goingOutside(s), h0 = nowAt(s), ms = nowMs ?? Date.parse(s.provenance?.generated ?? '');
  if (g.level === 'heat') return [];
  const fr = freshRadar(s, rn, ms), band = fr?.block?.band;
  const radarHour = (h: number) => !coarseAt(s, h) && (s.rainBlocks ?? []).some(b => b.src === 'radar' && b.startHour <= h && h < b.endHour)
    && rainClass(s, h) === 'heavy';
  // the card's radar hours count only while no newer observation has replaced them; after one, the current hour's
  // old forecast never drives "Consider waiting" by itself: only a separate approaching threat does (the next radar
  // hour heavy and heavy echo observed nearby now)
  const nw = newerObservation(s, rn, ms);
  const radarHeavy = cardRadarFresh(s, ms) && (nw ? radarHour(h0 + 1) && nw.nearby?.band === 'heavy' : radarHour(h0) || radarHour(h0 + 1));
  if (band === 'heavy' || radarHeavy) return [{ kind: 'wait', text: 'Consider waiting' }];
  if (band && band !== 'none') return [{ kind: 'gear', text: 'Take rain gear' }];
  if (g.level === 0) return [];
  if ((g.now ? g.now.level : g.level) >= 1) return [{ kind: 'gear', text: 'Take rain gear' }];
  let h = h0 + 1; while (h < h0 + 6 && sevAt(s, h) < 1 && !WET.includes(rainClass(s, h))) h++;
  const when = h >= h0 + 6 ? 'later' : coarseAt(s, h) ? partPhrase(s, h, h + 1) : `past ${clockOf(s, h)}`;
  return [{ kind: 'gear-later', text: `Take rain gear if out ${when}` }];
}
/** The first precaution (tests and older call sites). */
export const precaution = (s: Scenario, rn?: RadarNow | null, nowMs?: number): Precaution | null => precautions(s, rn, nowMs)[0] ?? null;

/* ---------------- Today ---------------- */
export interface TodayBlock { text: string[]; temps: string | null; amount: string | null; observed: string | null; n: NextRain | null; a: number; b: number }

const endOfToday = (s: Scenario) => 24 - s.startHourLocal + (dayIndexAt(s, nowAt(s))) * 24;
type Kind = 'wet' | 'possible' | 'dry' | 'unknown';
type Run = { kind: Kind; start: number; end: number; ps: Period[] };
const kindOf = (c: PeriodClass): Kind => WET.includes(c) ? 'wet' : c === 'possible' ? 'possible' : c === 'unknown' ? 'unknown' : 'dry';
function runs(ps: Period[]): Run[] {
  const out: Run[] = [];
  for (const p of ps) {
    const k = kindOf(p.cls), last = out[out.length - 1];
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
    const radarBefore = (s.rainBlocks ?? []).some(q => q.src === 'radar' && q.startHour <= h - 1 && h - 1 < q.endHour);
    const x = Math.max(bl[0], notBefore, radarBefore ? h : bl[0]), y = bl[1];
    return y - x <= 1 ? `around ${clockOf(s, x)}` : betweenText(s, x, y, ref);
  }
  return `from ${clockOf(s, h)}`;
}
/** A window for a period at native resolution: its model period's span (never a slice), or its own hours. */
function spanText(s: Scenario, a0: number, b0: number, ref: number): string {
  const x = block(s, a0), y = block(s, b0 - 1), to = y ? y[1] : b0;
  // a model period already under way: no start time (the minute now is not the source's precision)
  if (x && x[0] <= ref) return `through about ${clockOf(s, to)}`;
  const from = x ? x[0] : a0, w = rangeText(s, from, to, ref);
  return `${x ? 'around ' : ''}${w[0].toLowerCase() + w.slice(1)}`;
}
const RANK: Partial<Record<PeriodClass, number>> = { possible: 1, light: 2, moderate: 3, heavy: 4 };
const sky = (desc: string) => /sun|clear/i.test(desc) ? `${desc} and dry` : /dry/i.test(desc) ? desc : `${desc}, dry`;
const fmtIn = (x: number) => x >= 0.05 ? `${(Math.round(x * 10 + 1e-9) / 10).toFixed(1)}″` : `${x.toFixed(2)}″`;

/**
 * Today: the calendar day in order. What the gauge measured so far (observed, labelled), then each round of rain
 * from now on: its start at native resolution, its peak where it lies, when it eases; possible rain after it;
 * dry breaks or their uncertainty; high and low; the forecast amount for the rest of the day, labelled as such.
 * Missing forecast data is never dry: the hours with no forecast are named instead.
 */
export function todayBlock(s: Scenario, nowMs?: number, rn?: RadarNow | null): TodayBlock {
  const d = s.days.find(x => x.label === 'Today') ?? null, n = nextRain(s, nowMs);
  const hi = d?.highF ?? s.current.highF ?? null, lo = d?.lowF ?? s.current.lowF ?? null;
  const temps = hi !== null || lo !== null ? `High ${deg(hi) ?? '—'}, low ${deg(lo) ?? '—'}.` : null;
  const a = n?.from ?? nowAt(s), b = endOfToday(s);
  const ob = s.observedToday, obClock = ob ? clock(s, ob.through) : null;
  const observed = ob && ob.in >= 0.01 ? `${fmtIn(ob.in)} so far today at the ${ob.station}${obClock ? `, through ${obClock}` : ''}.` : null;
  const tt = todayTotal(s);
  // the engine's Today figure is the forecast from now to midnight: "more today" once part of the day has passed
  const rest = (x: number) => `${amountText(x)} more today${ob ? '' : ''}.`;
  if (!n) {
    // a card without hourly rain states says so (never silently dry); a heat card's rain states are not read here
    const missing = !s.rainSignals?.hours?.length;
    const t = [d?.description ? `${d.description}.` : '', missing ? 'Hourly rain timing isn’t available.' : ''].filter(Boolean);
    return { text: t, temps, amount: tt !== null && tt >= 0.01 ? rest(tt) : null, observed, n, a, b };
  }
  const ps = n.periods.filter(p => p.start < b && p.end > a).map(p => ({ ...p, start: Math.max(p.start, a), end: Math.min(p.end, b) }));
  const rs = runs(ps), wet = rs.filter(r => r.kind === 'wet'), unknown = rs.filter(r => r.kind === 'unknown');
  const unknownNote = unknown.length ? `No forecast ${partPhrase(s, unknown[0].start, unknown[unknown.length - 1].end, a)}.` : null;
  // rain earlier today on an aged card (hours before now are still in it), when no gauge says what fell
  const dayStart = Math.max(0, b - 24);
  let pastWet = false; for (let h = dayStart; h < Math.floor(a); h++) if (WET.includes(rainClass(s, h))) pastWet = true;
  const amount = tt !== null && tt >= 0.01 && (wet.length || rs.some(r => r.kind === 'possible')) ? rest(tt) : null;
  // the observation over the block now, when fresh: it speaks for now even where the forecast had no rain
  const obsBand = freshRadar(s, rn, nowMs ?? Date.parse(s.provenance?.generated ?? ''))?.block?.band;
  const forecastNow = rs[0] && rs[0].start <= a + 1e-9 && rs[0].kind === 'wet';   // possible rain is not rain now
  const possibleNow = rs[0] && rs[0].start <= a + 1e-9 && rs[0].kind === 'possible';
  const unforecast = obsBand && obsBand !== 'none' && !forecastNow
    ? `${cap(obsBand)} rain now${possibleNow ? '' : ', not in the last forecast'}` : null;
  if (!wet.length && !rs.some(r => r.kind === 'possible')) {
    if (unforecast) {
      const rest = unknown.length ? 'the rest of today is incomplete in the forecast' : 'the forecast has no more rain today';
      return { text: [`${unforecast}; ${rest}.`, ...(unknownNote ? [unknownNote] : [])], temps, amount: null, observed, n, a, b };
    }
    const lead = pastWet && !observed ? 'Rain earlier today; ' : '';
    const base = unknown.length ? `${d?.description ?? 'Forecast incomplete'}.` : `${sky(d?.description ?? 'Dry')}.`;
    return { text: [lead ? `${lead}${base[0].toLowerCase()}${base.slice(1)}` : base, ...(unknownNote ? [unknownNote] : [])], temps, amount: null, observed, n, a, b };
  }
  const clauses: string[] = [];
  if (unforecast) clauses.push(unforecast);
  if (pastWet && !observed && !(wet[0] && wet[0].start <= a + 1e-9)) clauses.push('Rain earlier today');
  // possible rain later today stays: the observation replaces only the current period's possible-rain wording
  if (!wet.length) {
    const p = rs.find(r => r.kind === 'possible' && !(unforecast && r.start <= a + 1e-9));
    if (p) clauses.push(`${clauses.length ? 'rain' : 'Rain'} possible ${partPhrase(s, p.start, p.end, a)}`);
  }
  // the day's peak (moderate or heavy), said inside the round it belongs to, in order
  const tops = ps.filter(p => (RANK[p.cls] ?? 0) >= 3), topCls = tops.reduce<PeriodClass | null>((m, p) => !m || RANK[p.cls]! > RANK[m]! ? p.cls : m, null);
  const peak = topCls ? ps.find(p => p.cls === topCls)! : null;
  let peakSaid = false, burstSaid = false, i = 0;
  for (const r of wet) {
    const now = r.start <= a + 1e-9, toEnd = r.end >= b - 1e-9, coarse = coarseAt(s, Math.floor(r.start));
    const bl = block(s, r.start), inFirst = r.ps.filter(p => bl ? p.start < bl[1] : p === r.ps[0]);
    const first = inFirst.reduce((x, p) => RANK[p.cls]! > RANK[x.cls]! ? p : x, r.ps[0]);
    const lead = RANK[first.cls]! >= 3 ? `${first.cls} rain` : 'rain';
    if (peak && first.cls === peak.cls && r.ps.includes(peak)) peakSaid = true;
    // the current rain from the same fresh observation as Now: its band, or that none is showing (Dec 28 review)
    const band = freshRadar(s, rn, nowMs ?? Date.parse(s.provenance?.generated ?? ''))?.block?.band;
    if (now && band === 'none') clauses.push('No rain showing on radar now');
    else if (now) clauses.push(`${cap(band ? `${band} rain` : lead)} now`);
    else {
      const win = startWindow(s, r.start, i === 0 ? a : wet[i - 1].end, a);
      const pre = i === 0 && !unforecast ? rs.find(x => x.kind === 'possible' && x.start <= a + 1e-9 && x.end === r.start) : undefined;
      if (pre) clauses.push(`${clauses.length ? 'rain' : 'Rain'} possible before ${clockOf(s, r.start)}`);
      // rain observed now (fresh radar over the block): the next round returns, it does not develop (DISPLAY-RULES,
      // "Rain that resumes": "Moderate rain returns between 10 AM and 1 PM"; Dec 31 10:01 AM: "Light rain now, then
      // rain developing between 11 AM and 1 PM")
      if (i === 0 && obsBand && obsBand !== 'none') clauses.push(`${lead} returning ${win}`);
      else if (i === 0) {
        const dryBefore = rs.filter(x => x.end <= r.start).every(x => x.kind === 'dry');
        clauses.push(dryBefore && !clauses.length && r.start - a >= 2 && !coarse ? `Dry until about ${clockOf(s, r.start)}, then ${lead} developing`
          : `${clauses.length ? `then ${lead}` : cap(lead)}${coarse ? ' developing' : ''} ${win}`);
      } else clauses.push(`${lead} returning ${win}`);
    }
    // the peak, where it lies inside this round, when the round's start did not already name it
    if (peak && !peakSaid && r.ps.includes(peak)) { clauses.push(`heaviest ${spanText(s, peak.start, peak.end, a)} (${peak.cls})`); peakSaid = true; }
    // a credible burst inside this round (shared with Next event): a possibility from independent hourly models,
    // said apart from the sustained (period-average) wording above and never folded into it
    // (inside a window already named heavy, only its rate and time are added)
    const bu = !burstSaid ? credibleBurst(s, Math.max(r.start, a), r.end) : null;
    if (bu) {
      const named = peak && peak.cls === 'heavy' && r.ps.includes(peak) && bu.hour >= peak.start && bu.hour < peak.end;
      clauses.push(named ? `possibly ${burstRate(s, bu)}` : `${bu.heavy ? 'heavy bursts' : 'bursts'} possible, ${burstRate(s, bu)}`);
      burstSaid = true;
    }
    // a heavier start that eases within the round is said, so the round is not read as heavy throughout
    const after = RANK[first.cls]! >= 3 && !(now && band) ? r.ps.find(p => p.start > first.start && RANK[p.cls]! < RANK[first.cls]!) : undefined;
    if (after) clauses.push(`lighter ${coarseAt(s, Math.floor(after.start)) ? partPhrase(s, after.start, after.end, a) : `from ${clockOf(s, after.start)}`}`);
    clauses.push(toEnd ? 'continuing at times into tonight' : `easing ${edge(s, r.end, a)}`);
    i++;
  }
  const lastWet = wet[wet.length - 1], tail = lastWet ? rs.filter(r => r.kind === 'possible' && r.start >= lastWet.end) : [];
  if (tail.length) clauses.push(`a few showers possible ${partPhrase(s, tail[0].start, tail[tail.length - 1].end, a)}`);
  const text = [`${cap(clauses.join(', '))}.`];
  // dry breaks: a whole engine-dry stretch (never unknown) of 2+ hours between rain, else their uncertainty while
  // rain goes on (more than one round, or into tonight)
  const gap = rs.find((r, k) => r.kind === 'dry' && k > 0 && k < rs.length - 1 && r.end - r.start >= 2);
  if (gap) text.push(`Mostly dry ${partPhrase(s, gap.start, gap.end, a)}.`);
  else if (wet.length > 1 || (wet.length && wet[wet.length - 1].end >= b - 1e-9)) { const dw = dryWindows(s, n); if (dw.line?.startsWith('Timing')) text.push(dw.line); }
  if (unknownNote) text.push(unknownNote);
  return { text, temps, amount, observed, n, a, b };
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
    let pos = false, unk = false;
    for (let h = a; h < b; h++) {
      const c = hs.some(x => x.hour === h) ? rainClass(s, h) : 'unknown';
      if (WET.includes(c)) return 'wet'; if (c === 'possible') pos = true; if (c === 'unknown') unk = true;
    }
    return unk ? 'unknown' : pos ? 'possible' : 'dry';          // missing hours never make a dry day
  }
  const d = s.days[i];
  if (!d || d.rainIn === null || d.rainIn === undefined) return 'unknown';
  if (/possible/i.test(d.description)) return 'possible';
  return d.rainIn >= 0.01 ? 'wet' : 'dry';
}
const recentStates = (s: Scenario): ('wet' | 'dry' | 'unknown')[] => (s.recentDays ?? []).map(d => d.wet === true ? 'wet' : d.wet === false ? 'dry' : 'unknown');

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
  // the end, at the storm's own timing precision ("Ending Friday afternoon"); an open end keeps its full wording.
  // The total's own coverage is said when it stops short of the storm's end: never implied for the whole storm.
  const thru = e.duration.split(' through ')[1], fig = st ? stormFigure(s, st) : null;
  const partial = fig && !fig.label.startsWith('the whole storm') ? fig.label.replace(/^forecast /, '') : null;
  const endLine = thru && !/forecast/.test(e.duration) ? `Ending ${thru}` : cap(e.duration);
  return { kind: 'storm', title: `Storm ${when}`,
           lines: [e.sentence, partial ? `${endLine}; the total covers rain ${partial} only.` : `${endLine}.`], start: st?.start ?? 0 };
}

/** The end (card hour) of the wet weather underway now, or null when none is: the forecast's run of rain from now,
 *  through possible rain between rounds, up to the first dry or unknown period (the same runs Today reads). */
export function underwayUntil(n: NextRain | null): number | null {
  if (!n) return null;
  const rs = runs(n.periods.filter(p => p.end > n.from));
  if (!rs.length || rs[0].start > n.from + 1e-9 || rs[0].kind !== 'wet') return null;
  let end = rs[0].end;
  for (const r of rs.slice(1)) { if (r.kind !== 'wet' && r.kind !== 'possible') break; end = r.end; }
  return end;
}

function wind(s: Scenario): NextEvent | null {
  const a = (s.evidence?.alerts ?? []).find(x => /wind/i.test(x.event) && x.startHour > nowAt(s) + 0.5);
  if (!a) return null;
  return { kind: 'wind', title: `Strong wind ${a.onsetText ? `from ${a.onsetText}` : dayOf(s, a.startHour)}`,
           lines: [`${a.event} (National Weather Service)${a.onsetText && a.endsText ? `, ${a.onsetText} to ${a.endsText}` : ''}.`], start: a.startHour };
}

function rainAfterDry(s: Scenario, n: NextRain | null): NextEvent | null {
  if (!n || (recentStates(s).slice(-1)[0] ?? 'dry') !== 'dry') return null;       // yesterday wet or unknown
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
  const states: string[] = [...recentStates(s), ...s.days.map((_, i) => i < t ? 'unknown' : dayState(s, i))];
  if ((s.observedToday?.in ?? 0) >= 0.01) states[recentStates(s).length + t] = 'wet';      // measured rain today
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
  if (s.hazard !== 'heat' && !nextRain(s, nowMs) && !s.days.length) return null;
  const n = nextRain(s, nowMs);
  const cands = [stormOrHeat(s), wind(s), rainAfterDry(s, n), dryReturning(s)].filter((x): x is NextEvent => x !== null);
  // a wind product during a storm that Next event already names belongs with the storm's official alerts; so does one
  // that begins inside the wet weather already underway (signal audit, Dec 29: a High Wind Warning from 1 PM during
  // a storm raining since morning is the same weather, shown in Official alerts, not a next event). A wind product
  // that begins after the current wet spell ends, or with none underway, is a distinct developing hazard and stays.
  const storm = cands.find(c => c.kind === 'storm'), until = underwayUntil(n);
  const list = cands.filter(c => c.kind !== 'wind' || (!storm && !(until !== null && c.start < until)));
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
