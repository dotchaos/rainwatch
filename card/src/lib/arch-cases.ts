/**
 * The nine product-level acceptance scenarios (DISPLAY-RULES "Card architecture", Dec 28). Illustrative forecasts,
 * built in the live card's own format (hourly states, model periods, radar hours, daily rows), plus two real cards:
 * the Dec 28 9:00 AM live card (scenario 6) and the extreme storm fixture with its heavy rain moved to now (8).
 */
import type { Scenario } from '../types';
import type { RadarNow } from './radarnow';
import { scenarios } from '../data/scenarios';
import { withOfficial } from './cases';
import { DEC28_9AM, DEC28_9AM_NOW } from './nextrain-cases';

type Cls = 'possible' | 'light' | 'moderate' | 'heavy';
interface Seg { from: number; to: number; cls: Cls }
interface Spec {
  id: string; title: string; temp: number; cond: string; icon: Scenario['current']['icon'];
  /** Today first: description, high, low, rain (inches). Eight days. */
  days: [string, number, number, number | null][];
  /** Hours (from now) the radar resolves; the model's 3-hour periods (6-hour after 48 h) follow. */
  radarHours?: number;
  segs?: Seg[];
  recentDays?: Scenario['recentDays'];
}
const NAMES = ['Today', 'Tomorrow', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday', 'Monday'];
const RATE: Record<Cls, number> = { possible: 0.004, light: 0.04, moderate: 0.14, heavy: 0.32 };
const SEV: Record<Cls, 0 | 1 | 2> = { possible: 0, light: 1, moderate: 1, heavy: 2 };
const INTENSITY: Record<Cls, 0 | 1 | 2 | 3> = { possible: 0, light: 1, moderate: 2, heavy: 3 };
const RANK: Record<Cls, number> = { possible: 1, light: 2, moderate: 3, heavy: 4 };
const SH = 9, GEN = '2026-12-28T17:00:00Z';                 // Monday Dec 28, 9 AM PST
export const ARCH_NOW = Date.parse(GEN) + 5 * 60000;

function sky(desc: string, local: number): Scenario['current']['icon'] {
  const night = local < 7 || local >= 17;
  if (/heat|hot|sun|clear/i.test(desc)) return night ? 'clear-night' : 'clear-day';
  if (/partly|breaks/i.test(desc)) return night ? 'partly-night' : 'partly-day';
  return 'overcast';
}

export function build(sp: Spec): Scenario {
  const end = 8 * 24 - SH, segs = sp.segs ?? [], radarH = sp.radarHours ?? 0;
  const at = (h: number) => segs.filter(x => x.from <= h && h < x.to).reduce<Cls | null>((m, x) => !m || RANK[x.cls] > RANK[m] ? x.cls : m, null);
  // model periods, aligned to the local clock: 3 hours to 48 h, then 6 hours
  const blocks: { a: number; b: number; res: 3 | 6 }[] = [];
  // like the live feed: 3-hour periods at 1, 4, 7 … local, then 6-hour periods at 4 AM, 10 AM, 4 PM, 10 PM
  for (let L = 1; L - SH < end; ) {
    const res = L - SH >= 48 && L % 6 === 4 ? 6 : (blocks.at(-1)?.res === 6 ? 6 : 3), a = L - SH, b = a + res;
    if (b > radarH) blocks.push({ a, b, res });
    L += res;
  }
  const intervals: NonNullable<Scenario['rainSignals']>['intervals'] = [], hours: NonNullable<Scenario['rainSignals']>['hours'] = [];
  const rainBlocks: NonNullable<Scenario['rainBlocks']> = [];
  for (let h = 0; h < radarH; h++) {
    const c = at(h);
    hours.push({ hour: h, state: c && c !== 'possible' ? 'measurable' : c ? 'possible' : 'dry', reasons: ['radar'], primary: 'radar',
                 signals: { radar: { pMeasurable: c && c !== 'possible' ? 0.8 : c ? 0.3 : 0.02, medianIn: c ? RATE[c] : 0 } }, unavailable: [] });
    rainBlocks.push({ startHour: h, endHour: h + 1, in: c ? RATE[c] : 0, res: 1, src: 'radar' });
  }
  blocks.forEach((bl, k) => {
    let top: Cls | null = null, sum = 0;
    // the model's part of the period only
    for (let h = Math.max(bl.a, radarH); h < bl.b; h++) { const c = at(h); if (c) { sum += RATE[c]; if (!top || RANK[c] > RANK[top]) top = c; } }
    const occ = top && top !== 'possible' ? 'measurable' : top ? 'possible' : 'dry';
    const avg = sum / bl.res >= 0.01 ? 'measurable' : top ? 'possible' : 'dry';
    intervals.push({ startHour: bl.a, endHour: bl.b, hours: bl.res, members: 122, configuredMembers: 122, models: { ECMWF: 51, GFS: 31, ICON: 40 },
                     reducedCoverage: false, steps: {}, pMeasurable: occ === 'measurable' ? 0.85 : occ === 'possible' ? 0.35 : 0.05 });
    for (let h = Math.max(bl.a, radarH); h < Math.min(bl.b, end); h++)
      hours.push({ hour: h, state: avg, ...(occ !== avg ? { occurrence: occ } : {}), reasons: ['ensemble'], primary: 'ens', signals: { ensemble: { interval: k } }, unavailable: [] } as never);
    const st = Math.max(bl.a, radarH, 0);
    if (st < Math.min(bl.b, end)) rainBlocks.push({ startHour: st, endHour: Math.min(bl.b, end), in: Number(sum.toFixed(3)), res: bl.res, src: 'model',
      ...(st > bl.a ? { partial: true, blockStartHour: bl.a, blockEndHour: bl.b } : {}) });
  });
  const merge = <T extends { startHour: number; endHour: number }>(xs: T[], same: (x: T, y: T) => boolean) =>
    xs.reduce<T[]>((o, x) => { const l = o[o.length - 1]; if (l && l.endHour === x.startHour && same(l, x)) l.endHour = x.endHour; else o.push({ ...x }); return o; }, []);
  const hrs = Array.from({ length: end }, (_, h) => h);
  const rainHours = merge(hrs.filter(h => at(h) && INTENSITY[at(h)!] > 0).map(h => ({ startHour: h, endHour: h + 1, intensity: INTENSITY[at(h)!] as 1 | 2 | 3 })), (x, y) => x.intensity === y.intensity);
  const timeline = merge(hrs.filter(h => h < 72 && at(h) && SEV[at(h)!] > 0).map(h => ({ startHour: h, endHour: h + 1, severity: SEV[at(h)!], confidence: 'unknown' as const, pattern: 'intermittent' as const })), (x, y) => x.severity === y.severity);
  const day = (h: number) => Math.floor((SH + h) / 24);
  const hourly = hrs.map(h => {
    const [desc, hi, lo] = sp.days[day(h)], L = (SH + h) % 24, c = at(h);
    const t = Math.round(lo + (hi - lo) * Math.max(0, Math.sin(Math.PI * (L - 6) / 12)));
    return { hour: h, temperatureF: h === 0 ? sp.temp : t, icon: c === 'heavy' ? 'heavy-rain' as const : c && c !== 'possible' ? 'rain' as const : sky(desc, L) };
  });
  const s = {
    id: sp.id, title: sp.title, season: 'December', location: '18th & Shotwell', observedAt: 'Monday · 9 AM', startDay: 'Mon', startHourLocal: SH,
    startDate: '2026-12-28', hazard: segs.length ? 'rain' : 'none',
    current: { temperatureF: sp.temp, condition: sp.cond, icon: sp.icon, highF: sp.days[0][1], lowF: sp.days[0][2],
               radarUrl: 'https://radar.weather.gov/' },
    hourly, days: sp.days.map(([description, highF, lowF, rainIn], i) => ({ label: NAMES[i], description, icon: (rainIn ?? 0) >= 0.01 ? 'rain' as const : sky(description, 12), highF, lowF, ...(rainIn !== null ? { rainIn } : {}) })),
    ...(segs.length ? { timeline: { title: 'Rain outlook', intervals: timeline } } : {}), rainHours, rainBlocks, stripDays: 8, nextRainDays: 8,
    rainSignals: { measurableIn: 0.01, dryP: 0.2, wetP: 0.5, dryUntilHour: null, intervals, hours,
      radar: { rainingNow: radarH ? Boolean(at(0) && at(0) !== 'possible') : null, dbz: radarH ? (at(0) === 'heavy' ? 45 : at(0) === 'moderate' ? 32 : at(0) === 'light' ? 24 : 5) : null,
               frameTime: radarH ? '2026-12-28T16:55:00Z' : null, minDbz: 15, horizonHours: 2 } },
    ...(sp.recentDays ? { recentDays: sp.recentDays } : {}),
    provenance: { type: 'illustrative' as const, note: 'Illustrative scenario only', generated: GEN },
  };
  return s as unknown as Scenario;
}

const week = (d: [string, number, number, number | null][]) => d;
export interface ArchCase { n: number; id: string; title: string; s: Scenario; nowMs: number; radarNow?: RadarNow }
const rn = (block: RadarNow['block'], nearby: RadarNow['nearby'] = null): RadarNow =>
  ({ generated: '2026-12-28T17:01:00Z', frameTime: '2026-12-28T17:00:00Z', fresh: true, block, nearby, nearKm: 25 });

export function archCases(): ArchCase[] {
  const dryWeek = build({ id: 'dry-week', title: 'Completely dry week', temp: 62, cond: 'Sunny', icon: 'clear-day',
    days: week([['Sunny', 65, 48, 0], ['Sunny', 66, 49, 0], ['Mostly sunny', 64, 48, 0], ['Sunny', 63, 47, 0], ['Partly cloudy', 62, 48, 0], ['Sunny', 64, 49, 0], ['Sunny', 65, 50, 0], ['Sunny', 66, 50, 0]]) });

  const heat = build({ id: 'heat-ahead', title: 'Heatwave approaching', temp: 72, cond: 'Sunny', icon: 'clear-day',
    days: week([['Sunny', 84, 58, 0], ['Very hot', 96, 70, 0], ['Extreme heat', 98, 71, 0], ['Hot', 90, 66, 0], ['Sunny', 84, 60, 0], ['Sunny', 80, 58, 0], ['Sunny', 78, 56, 0], ['Sunny', 77, 55, 0]]) });
  // the heat event as the engine marks it: hottest afternoons Tuesday–Wednesday at the top rung (the 72-hour
  // timeline), with its alert
  heat.hazard = 'heat';
  heat.alert = { actionTitle: 'Avoid the hottest hours', action: 'Plan outdoor activity for mornings, keep your home cool, and arrange access to air conditioning if needed.' } as never;
  heat.timeline = { title: 'Heat outlook', intervals: [1, 2].map(d => ({ startHour: d * 24 - SH + 12, endHour: d * 24 - SH + 18, severity: 3 as const, confidence: 'unknown' as const, pattern: 'intermittent' as const })) } as never;

  const lastStorm = build({ id: 'last-storm-day', title: 'Last day of a stormy week', temp: 54, cond: 'Light rain', icon: 'rain', radarHours: 2,
    segs: [{ from: 0, to: 2, cls: 'light' }, { from: 2, to: 7, cls: 'possible' }],
    recentDays: [{ label: 'Saturday', wet: true }, { label: 'Sunday', wet: true }],
    days: week([['Rain easing', 58, 46, 0.2], ['Sunny', 60, 45, 0], ['Sunny', 61, 46, 0], ['Mostly sunny', 62, 47, 0], ['Sunny', 61, 47, 0], ['Partly cloudy', 60, 48, 0], ['Sunny', 61, 48, 0], ['Sunny', 62, 49, 0]]) });

  const showers = build({ id: 'intermittent', title: 'Intermittent showers today', temp: 55, cond: 'Cloudy', icon: 'overcast', radarHours: 2,
    segs: [{ from: 1, to: 4, cls: 'possible' }, { from: 4, to: 7, cls: 'light' }, { from: 7, to: 10, cls: 'possible' }, { from: 10, to: 13, cls: 'light' }],
    days: week([['Rain at times', 60, 50, 0.3], ['Partly cloudy', 61, 49, 0], ['Cloudy', 60, 50, 0], ['Partly cloudy', 62, 50, 0], ['Sunny', 63, 49, 0], ['Sunny', 62, 48, 0], ['Partly cloudy', 61, 49, 0], ['Sunny', 62, 49, 0]]) });

  const thursday = build({ id: 'dry-then-rain', title: 'Dry today, ordinary rain in three days', temp: 60, cond: 'Partly cloudy', icon: 'partly-day',
    segs: [{ from: 3 * 24 - SH + 12, to: 3 * 24 - SH + 22, cls: 'light' }],
    days: week([['Partly cloudy', 63, 49, 0], ['Partly cloudy', 62, 48, 0], ['Cloudy', 61, 50, 0], ['Rain', 58, 52, 0.4], ['Partly cloudy', 60, 50, 0], ['Sunny', 62, 49, 0], ['Sunny', 63, 49, 0], ['Sunny', 63, 50, 0]]) });

  const intense = build({ id: 'intense-approaching', title: 'Intense rain approaching within 30 minutes', temp: 56, cond: 'Cloudy', icon: 'overcast', radarHours: 2,
    segs: [{ from: 0, to: 1, cls: 'possible' }, { from: 1, to: 2, cls: 'heavy' }, { from: 2, to: 3, cls: 'moderate' }, { from: 3, to: 9, cls: 'light' }],
    days: week([['Heavy rain at times', 58, 50, 0.8], ['Partly cloudy', 60, 49, 0], ['Sunny', 62, 48, 0], ['Sunny', 63, 49, 0], ['Partly cloudy', 61, 50, 0], ['Cloudy', 60, 51, 0], ['Partly cloudy', 61, 50, 0], ['Sunny', 62, 49, 0]]) });

  const course = build({ id: 'course-change', title: 'Approaching storm changes course', temp: 56, cond: 'Light rain', icon: 'rain', radarHours: 2,
    segs: [{ from: 0, to: 2, cls: 'light' }, { from: 2, to: 7, cls: 'possible' }],
    days: week([['Showers easing', 58, 50, 0.3], ['Cloudy', 59, 50, 0], ['Partly cloudy', 60, 49, 0], ['Sunny', 61, 48, 0], ['Sunny', 62, 49, 0], ['Partly cloudy', 61, 50, 0], ['Sunny', 62, 50, 0], ['Sunny', 62, 49, 0]]) });

  // 8: the extreme storm fixture, rebuilt as a card made at 4 PM (its heaviest rain then underway): every hour-indexed
  // field moves seven hours earlier and the clock moves with it, so header, hourly forecast and radar agree
  const severe = structuredClone(scenarios.find(x => x.id === 'storm')!) as Scenario;
  const by = 7, mv = <T extends { startHour: number; endHour: number }>(xs?: T[]) =>
    xs?.map(x => ({ ...x, startHour: Math.max(0, x.startHour - by), endHour: x.endHour - by })).filter(x => x.endHour > 0);
  severe.timeline!.intervals = mv(severe.timeline!.intervals)!;
  // the graph's 72 hours end seven hours sooner: rain hours past it are forecast hours not in this card
  const graphEnd = 72 - by;
  severe.rainHours = mv(severe.rainHours)!.filter(r => r.startHour < graphEnd).map(r => ({ ...r, endHour: Math.min(r.endHour, graphEnd) }));
  severe.unknownHours = [{ startHour: graphEnd, endHour: 72 }];
  severe.hourly = severe.hourly.slice(by).map((h, i) => ({ ...h, hour: i }));
  severe.evidence!.pHeavy = severe.evidence!.pHeavy.slice(by); severe.evidence!.pFlood = severe.evidence!.pFlood?.slice(by);
  severe.days = severe.days.map((d, i) => i === 0 ? { ...d, rainIn: 1.4 } : d);
  Object.assign(severe, { startHourLocal: 16, observedAt: 'Thursday · 4 PM', title: 'Extreme storm (illustrative), as of 4 PM' });
  severe.provenance = { type: 'illustrative', note: 'Illustrative scenario only', generated: '2026-11-19T00:00:00Z' };
  withOfficial(severe, 'Flood Advisory', 0, 6);
  Object.assign(severe.evidence!.alerts!.at(-1)!, { onsetText: '1 PM', endsText: '10 PM', severity: 'Moderate' });
  severe.current = { ...severe.current, condition: 'Heavy rain', icon: 'heavy-rain' };
  const SEVERE_NOW = Date.parse('2026-11-19T00:05:00Z');

  // 6: the Dec 28 9 AM card with the official products the live card carried (its rebuild has no NWS input)
  const stormTomorrow = DEC28_9AM();
  for (const [ev, a, b, on, en] of [['Flood Watch', 28, 72, '1 PM Tue', '4 AM Sat'], ['High Wind Watch', 28, 55, '1 PM Tue', '4 PM Wed']] as const) {
    withOfficial(stormTomorrow, ev, a, b);
    Object.assign(stormTomorrow.evidence!.alerts!.at(-1)!, { onsetText: on, endsText: en, severity: 'Severe' });
  }
  return [
    { n: 1, id: 'dry-week', title: 'Completely dry week', s: dryWeek, nowMs: ARCH_NOW },
    { n: 2, id: 'heat-ahead', title: 'Heatwave approaching', s: heat, nowMs: ARCH_NOW },
    { n: 3, id: 'last-storm-day', title: 'Last day of a stormy week', s: lastStorm, nowMs: ARCH_NOW, radarNow: rn({ dbz: 24, band: 'light' }) },
    { n: 4, id: 'intermittent', title: 'Intermittent showers today', s: showers, nowMs: ARCH_NOW, radarNow: rn({ dbz: 8, band: 'none' }, { band: 'light', km: 14, dir: 'west' }) },
    { n: 5, id: 'dry-then-rain', title: 'Dry today, ordinary rain in three days', s: thursday, nowMs: ARCH_NOW },
    { n: 6, id: 'storm-tomorrow', title: 'Rain today, significant storm tomorrow (reconstructed: the Dec 28 9 AM forecast rebuilt from archived runs; hourly temperatures are placeholders)', s: stormTomorrow, nowMs: DEC28_9AM_NOW, radarNow: { ...rn({ dbz: 24, band: 'light' }), frameTime: '2026-12-28T17:00:00Z' } },
    { n: 7, id: 'intense-approaching', title: 'Intense rain approaching within 30 minutes', s: intense, nowMs: ARCH_NOW, radarNow: rn({ dbz: 9, band: 'none' }, { band: 'heavy', km: 10, dir: 'west' }) },
    { n: 8, id: 'severe-underway', title: 'Severe storm underway with elevated flood potential (illustrative fixture, re-timed to 4 PM)', s: severe, nowMs: SEVERE_NOW,
      radarNow: { generated: '2026-11-19T00:01:00Z', frameTime: '2026-11-19T00:00:00Z', fresh: true, block: { dbz: 44, band: 'heavy' }, nearby: null, nearKm: 25 } },
    { n: 9, id: 'course-change', title: 'Approaching storm changes course', s: course, nowMs: ARCH_NOW, radarNow: rn({ dbz: 22, band: 'light' }, { band: 'heavy', km: 18, dir: 'south' }) },
  ];
}
