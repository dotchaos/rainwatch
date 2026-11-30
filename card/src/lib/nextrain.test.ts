/** Next rain (final implementation specification, Nov 29): period derivation and rendering, fixtures A–F. */
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import type { Scenario } from '../types';
import { goingOutside, stormTotalWindow } from './today';
import { validateScenario } from './rules';
import { stormWed, stormWedNight } from './cases';
import { floodStorm } from './derive';
import nov18 from '../../scenarios/near-term/nov18_storm_0014.json';
import nov17 from '../../scenarios/near-term/nov17_dry_1100.json';
import { S, A, A_BURST, A_NOW, B, C, C_NOW, D, E, F } from './nextrain-cases';
import { scenarios } from '../data/scenarios';
import { liveThu } from './cases';
import { ageCard, elapsedHours } from './derive';
import { amountText, shownAmount, CLASS_NAME, axis, isStale, dryStatement, dryStretch, fitTicks, headline, hourClass, nextRain, periodAmount, periodKey, rangeText, resolvePeriod, type NextRain } from './nextrain';

const html = (s: Scenario, extra: Record<string, unknown> = {}) =>
  renderToString(createElement(WeatherCard, { scenario: s, ...extra })).replace(/<!-- -->/g, '');
const section = (h: string) => h.slice(h.indexOf('<section class="nr"'), h.indexOf('</details></section>', h.indexOf('<section class="nr"')));
const byId = (id: string) => structuredClone(scenarios.find(s => s.id === id)!) as Scenario;
const shape = (s: Scenario, n: NextRain) => n.periods.map(p => `${p.cls} ${rangeText(s, p.start, p.end, n.from)}`);

describe('A. Nov 29 11:44 AM', () => {
  const s = A(), n = nextRain(s, A_NOW)!;
  it('periods follow the saved hourly states', () => {
    expect(shape(s, n)).toEqual([
      'dry 11:44 AM–1 PM', 'light 1–7 PM', 'possible 7–10 PM', 'dry 10 PM–4 AM', 'possible 4–10 AM Mon', 'dry 10–11:44 AM Mon']);
  });
  it('one continuous light band 1–7 PM: no boundary at 4 PM (the 3-hour model edge)', () => {
    const light = n.periods.filter(p => p.cls === 'light');
    expect(light).toHaveLength(1);
    expect([light[0].start, light[0].end]).toEqual([2, 8]);
    expect(n.periods.some(p => p.start === 5 || p.end === 5)).toBe(false);
  });
  it('the bar begins at the actual current time and spans the existing 24-hour horizon', () => {
    expect(n.from).toBeCloseTo(44.8 / 60, 3);
    expect(n.to - n.from).toBe(24);
    expect(n.periods[0].start).toBe(n.from);
    expect(n.periods[n.periods.length - 1].end).toBe(n.to);
    for (let i = 1; i < n.periods.length; i++) expect(n.periods[i].start).toBe(n.periods[i - 1].end);   // continuous
  });
  it('headline, summary and amount: 0.093 + 0.123 = 0.216 → about 0.2″', () => {
    expect(headline(s, n)).toMatchObject({ text: 'Light rain this afternoon', summary: '1–7 PM · About 0.2″' });
    expect(n.periods[1].amountIn).toBeCloseTo(0.216, 6);
  });
  it('dry stretch: overnight, 10 PM–4 AM', () => {
    expect(dryStretch(s, n)).toBe('Dry stretch overnight · 10 PM–4 AM');
  });
  it('Going outside is unchanged: Umbrella or jacket, 1–7 PM', () => {
    expect(goingOutside(s)).toEqual({ level: 1, label: 'Umbrella or jacket', detail: '1–7 PM today' });
  });
  it('axis: one baseline, regular 6-hour local ticks, day names on their own row', () => {
    const ax = axis(s, n);
    expect(ax.ticks.map(t => t.text)).toEqual(['Noon', '6 PM', '12 AM', '6 AM']);
    // noon is 15 minutes after now: left out rather than colliding with "Now" (never staggered)
    expect(ax.days.map(d => d.text)).toEqual(['Today', 'Tomorrow']);
    for (const w of [320, 390, 430]) expect(fitTicks(ax.ticks, 24, w).map(t => t.text)).toEqual(['6 PM', '12 AM', '6 AM']);
  });
  it('renders: no selection, no trace stripes, no source seam, no amounts on the bar, all amounts in evidence', () => {
    const h = section(html(s, { nowMs: A_NOW }));
    expect(h).toContain('<p class="nr-headline">Light rain this afternoon</p>');
    expect(h).toContain('<p class="nr-summary"><span class="nr-nw">1–7 PM</span> · <span class="nr-nw">About 0.2″</span></p>');
    expect(h).not.toContain('nr-panel');
    expect(h).not.toContain('aria-pressed="true"');
    expect(h).not.toMatch(/bar-trace|src-split|Radar · hourly|Models · 3-hour/);
    expect((h.match(/class="nr-seg /g) ?? []).length).toBe(6);
    for (const a of ['1–4 PM: 0.093″', '4–7 PM: 0.123″', '7–10 PM: 0.024″', '10 PM–1 AM: 0.009″', '1–4 AM Mon: 0.013″']) expect(h).toContain(a);
    expect(h.replace(/<[^>]+>/g, '')).toContain('Dry stretch overnight · 10 PM–4 AM');
    expect(h).not.toContain('nr-burst');
  });
  it('render order: heading, headline, summary, bar, details, dry stretch, evidence; then the hourly forecast', () => {
    const h = html(s, { nowMs: A_NOW, burst: A_BURST, selected: 3 });
    const at = (x: string) => { const i = h.indexOf(x); expect(i, x).toBeGreaterThan(-1); return i; };
    const order = ['id="outside-h"', 'id="nr-h"', 'nr-headline', 'nr-summary', 'nr-plot', 'nr-burst-note', 'nr-panel', 'nr-drystretch', 'nr-evidence', 'Hourly forecast'].map(at);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
  });
  it('hourly row: no 3-hour bands and no fixed radar/model note', () => {
    const h = html(s, { nowMs: A_NOW });
    expect(h).not.toContain('hband-rain');
    expect(h).not.toContain('Forecast amounts cover 3-hour periods');
    expect(h).not.toContain('h total');
  });
  it('the fixture still passes the card rules', () => expect(validateScenario(s)).toEqual([]));
});

describe('A with the uncertain-burst annotation (fixture only)', () => {
  const s = A();
  it('dashed overlay 4–5 PM, label above, text below; the band stays light and nothing else changes', () => {
    const plain = html(s, { nowMs: A_NOW }), h = html(s, { nowMs: A_NOW, burst: A_BURST });
    expect(h).toContain('class="nr-burst" aria-hidden="true" data-from="5" data-to="6"');
    expect(h).toContain('Possible burst');
    expect(h).toContain('<strong>Potential heavy rain around 4 PM</strong><p>One model predicts a heavy burst. Other models predict substantially less rain.</p>');
    const strip = (x: string) => x.replace(/<span class="nr-burst-label"[^>]*>[^<]*<\/span>/, '').replace(/<span class="nr-burst"[^>]*><\/span>/, '')
      .replace(/<div class="nr-burst-note">.*?<\/div>/, '');
    expect(strip(h)).toBe(plain);              // gear, flood risk, alerts, headline and the light band are unchanged
  });
  it('is never activated by live data: the card without the prop has no burst', () => {
    expect(html(s)).not.toContain('nr-burst');
  });
});

describe('selection (section 8)', () => {
  const s = A(), n = nextRain(s, A_NOW)!;
  it('a chosen period opens the panel with exact hours, class, amount, hourly chance and native intervals', () => {
    const h = section(html(s, { nowMs: A_NOW, selected: 3 }));
    expect(h).toContain('aria-pressed="true"');
    expect(h).toContain('class="nr-outline"');
    expect(h).toContain('<strong>1–7 PM</strong>');
    expect(h).toContain('Light rain · under 0.10&quot;/h');
    expect(h).toContain('About 0.2″');
    expect(h).toContain('Chance of measurable rain, each hour');
    expect(h).toContain('1 PM 74%');
    expect(h).toContain('1–4 PM: 0.093″ · 3-hour model interval');
    expect(h).toContain('>Close</button>');
  });
  it('is kept across a refresh by absolute time, and dismissed when its period has passed', () => {
    const key = periodKey(s, n.periods[1]);
    const later = F(90), m = nextRain(later.s, later.nowMs)!;
    expect(resolvePeriod(later.s, m, key)).toMatchObject({ cls: 'light', end: 8 });
    const gone = F(8 * 60), g = nextRain(gone.s, gone.nowMs)!;
    expect(resolvePeriod(gone.s, g, key)?.cls).not.toBe('light');
  });
});

describe('B. intermittent (synthetic)', () => {
  const s = B(), n = nextRain(s, A_NOW)!;
  it('wet periods stay separate across dry breaks; the moderate, Rain boots hour is its own period', () => {
    expect(shape(s, n)).toEqual(['dry 11:44 AM–1 PM', 'light 1–3 PM', 'dry 3–5 PM', 'light 5–6 PM', 'moderate 6–7 PM', 'light 7–8 PM',
      'possible 8–10 PM', 'dry 10 PM–2 AM', 'light 2–4 AM Mon', 'dry 4–11:44 AM Mon']);
  });
  it('amounts only where whole intervals fit the period; otherwise omitted', () => {
    const [, l1, , l2, m] = n.periods;
    expect(l1.amountIn).toBeNull();          // 1–3 PM sits inside the 1–4 PM block
    expect(l2.amountIn).toBeNull();
    expect(m.amountIn).toBeNull();
    expect(headline(s, n)).toMatchObject({ text: 'Light rain this afternoon', summary: '1–3 PM' });
    expect(dryStretch(s, n)).toBe('Dry stretch this afternoon · 3–5 PM');
  });
});

describe('C. Nov 24-type, reconstructed from the saved hourly forecast', () => {
  const s = C(), n = nextRain(s, C_NOW)!;
  it('states, gear and amounts come from the saved hours; current flood validation (Rain boots, not driveway)', () => {
    expect(s.provenance.note).toMatch(/^Reconstructed from the saved 11:08 PM forecast/);
    expect(s.rainSignals!.hours.slice(0, 6).map(h => h.state)).toEqual(['measurable', 'measurable', 'measurable', 'measurable', 'measurable', 'dry']);
    expect(s.timeline!.intervals.map(i => [i.startHour, i.endHour, i.severity])).toEqual([[0, 2, 2], [2, 5, 1]]);
    expect(s.rainBlocks!.map(b => [b.startHour, b.in, b.src])).toEqual([[0, 0.67, 'radar'], [1, 0.49, 'radar']]);   // no model amounts invented
    expect(s.hourly.every(h => h.temperatureF === null)).toBe(true);                                         // not saved: not shown
  });
  it('the two heavy radar hours stay separate periods (native interval boundary), then light rain to 4 AM', () => {
    expect(shape(s, n)).toEqual(['heavy 11:08 PM–midnight', 'heavy Midnight–1 AM Wed', 'light 1–4 AM Wed', 'dry 4 AM–11:08 PM Wed']);
    expect(n.periods[0].amountIn).toBeNull();                // the 11 PM hour began before now (11:08): never a partial amount
    expect(n.periods[1].amountIn).toBeCloseTo(0.49);
  });
  it('headline: mixed classes say "Rain" with the whole window; the heavy window is its own line', () => {
    expect(headline(s, n)).toMatchObject({ text: 'Rain continuing', summary: 'Until 4 AM', heaviest: 'Heaviest rain: until 1 AM' });
    const h = section(html(s, { nowMs: C_NOW }));
    expect(h).toContain('<p class="nr-heaviest">Heaviest rain: until 1 AM</p>');
    expect(h).toContain('nr-seg nr-heavy nr-split');           // the second heavy hour is drawn apart from the first
    expect(h).toContain('11 PM–midnight: 0.67″ · 1-hour radar interval');
    expect(h).toContain('Midnight–1 AM Wed: 0.49″ · 1-hour radar interval');
    expect(h).not.toMatch(/3-hour/);
  });
  it('Flood risk keeps its place: urgent above Going outside; otherwise between Next rain and the hourly forecast', () => {
    const src = readFileSync(new URL('../components/WeatherCard.tsx', import.meta.url), 'utf8');
    const body = src.slice(src.indexOf('export function WeatherCard'));
    const order = ['{urgent && <FloodRisk', '<GoingOutside', '<NextRain', '{!urgent && <FloodRisk', '<Hourly s={s} />'].map(x => body.lastIndexOf(x));
    expect(order.every(x => x > 0)).toBe(true);
    expect([...order].sort((x, y) => x - y)).toEqual(order);
    const h = html(byId('storm'));                                          // urgent flood: above Going outside, as before
    expect(h.indexOf('todo-flood')).toBeGreaterThan(0);
    expect(h.indexOf('todo-flood')).toBeLessThan(h.indexOf('id="outside-h"'));
  });
});

describe('D. dry day', () => {
  const s = D(), n = nextRain(s, A_NOW)!;
  it('no timeline; a dry statement with its duration; hourly row and evidence stay', () => {
    expect(n.dryDay).toBe(true);
    expect(dryStatement(s, n)).toBe('Dry for the next 24 hours');
    const h = html(s, { nowMs: A_NOW });
    expect(h).not.toContain('nr-plot');
    expect(h).toContain('<p class="nr-headline">Dry for the next 24 hours</p>');
    expect(h).toContain('nr-evidence');
    expect(h).toContain('Hourly forecast');
  });
});

describe('E. missing data is never dry', () => {
  const s = E(), n = nextRain(s, A_NOW)!;
  it('unknown hours are their own hatched period, explained, and break dry and possible periods', () => {
    expect(hourClass(s, 11)).toBe('unknown');
    expect(shape(s, n)).toEqual(['dry 11:44 AM–1 PM', 'light 1–7 PM', 'possible 7–9 PM', 'unknown 9 PM–1 AM', 'dry 1–4 AM Mon',
      'possible 4–10 AM Mon', 'dry 10–11:44 AM Mon']);
    expect(n.dryDay).toBe(false);
    const h = section(html(s, { nowMs: A_NOW }));
    expect(h).toContain('data-cls="unknown"');
    expect(h).toContain('Hatched: no forecast data for those hours. They are not known to be dry.');
    expect(dryStretch(s, n)).toBe('Dry stretch overnight · 1–4 AM Mon');
  });
  it('a card whose only non-dry hours are missing is not a dry day', () => {
    const d = D(); d.rainSignals!.hours[5].state = 'unknown';
    const m = nextRain(d, A_NOW)!;
    expect(m.dryDay).toBe(false);
    expect(dryStatement(d, m)).toBe('Dry until 4 PM');
  });
});

describe('F. aging and refresh', () => {
  it('no elapsed hours are shown as upcoming; the bar starts at the device time', () => {
    for (const min of [0, 16, 75, 136, 300]) {
      const { s, nowMs } = F(min), n = nextRain(s, nowMs)!;
      expect(n.from).toBeCloseTo((44.8 + min) / 60, 3);
      expect(n.periods[0].start).toBe(n.from);
      expect(Math.floor(n.from)).toBe(s.nowOffset ?? 0);      // one effective time: the card's aged hour
    }
  });
  it('2:20 PM: Going outside and Next rain read the same time; no partial amount is manufactured', () => {
    const { s, nowMs } = F(156), n = nextRain(s, nowMs)!;
    expect(goingOutside(s)).toMatchObject({ label: 'Umbrella or jacket', detail: 'Now until 7 PM' });
    expect(headline(s, n)).toMatchObject({ text: 'Light rain until 7 PM', summary: '' });     // no observation of rain now
    expect(n.periods[0].amountIn).toBeNull();
    expect(isStale(s, nowMs)).toBe(false);
  });
  it('past the age limit or across midnight: an explicit stale state, no current advice', () => {
    for (const min of [6 * 60 + 30, 12 * 60 + 46]) {          // 6:14 PM (past the 6-hour limit), 12:30 AM Mon (midnight)
      const { s, nowMs } = F(min);
      expect(isStale(s, nowMs), `${min}`).toBe(true);
      const h = html(s, { nowMs });
      expect(h).toContain('Forecast out of date');
      for (const x of ['id="outside-h"', 'id="nr-h"', 'class="next-hours"', 'Umbrella or jacket', 'todo-flood', 'class="now-next"'])
        expect(h, x).not.toContain(x);
    }
  });
  it('the stale card still shows official NWS products, flood products included', () => {
    const s = C(), nowMs = C_NOW + 7 * 3.6e6;
    const h = html(ageCard(s, elapsedHours(s, nowMs)), { nowMs });
    expect(h).toContain('Forecast out of date');
    expect(h).toContain('Flood Advisory');
  });
});

describe('period amounts (section 7)', () => {
  const xs = [{ start: 0, end: 1, in: 0.67, src: 'radar' as const, res: 1 }, { start: 1, end: 2, in: 0.49, src: 'radar' as const, res: 1 },
              { start: 0, end: 3, in: 0.5, src: 'model' as const, res: 3 }, { start: 3, end: 6, in: 0.2, src: 'model' as const, res: 3 }];
  it('never sums overlapping intervals, never splits a 3-hour amount, never bridges a gap', () => {
    expect(periodAmount(xs, 0, 2)).toBeNull();           // the 0–3 model block overlaps the radar hours
    expect(periodAmount(xs, 3, 6)).toBeCloseTo(0.2);
    expect(periodAmount(xs, 3, 5)).toBeNull();
    expect(periodAmount(xs.filter(x => x.src === 'radar'), 0, 2)).toBeCloseTo(1.16);
    expect(periodAmount(xs.filter(x => x.start !== 1 && x.res === 1), 0, 2)).toBeNull();   // gap
  });
  it('sums successive radar hours and model blocks that exactly tile the period (review decision)', () => {
    const seq = [{ start: 0, end: 1, in: 0.3, src: 'radar' as const, res: 1 }, { start: 1, end: 2, in: 0.2, src: 'radar' as const, res: 1 },
                 { start: 2, end: 5, in: 0.15, src: 'model' as const, res: 3 }];
    expect(periodAmount(seq, 0, 5)).toBeCloseTo(0.65);
    expect(periodAmount(seq, 0, 4)).toBeNull();
  });
});

describe('flood storm (Nov 18 12:51 AM card with its engine states)', () => {
  const s = { ...stormWedNight(), rainSignals: nov18.rainSignals } as unknown as Scenario, n = nextRain(s)!;
  it('never merges across the heavy period, a gear change or a native boundary of moderate or heavy rain', () => {
    const hv = floodStorm(s)!.heavy!;
    for (const e of [hv.start, hv.end]) expect(n.periods.some(p => p.start === e), `edge ${e}`).toBe(true);
    expect(shape(s, n)).toEqual(['dry Midnight–1 AM', 'possible 1–2 AM', 'light 2–5 AM', 'light 5–7 AM', 'heavy 7–10 AM', 'heavy 10–11 AM',
      'moderate 11 AM–1 PM', 'light 1–4 PM', 'possible 4–7 PM', 'light 7 PM–midnight']);
    expect(n.periods.map(p => p.gear)).toEqual([0, 0, 1, 3, 3, 3, 2, 1, 1, 1]);
  });
  it('the event is never described by its maximum intensity: "Rain" over 1 AM–4 PM, heaviest rain 7–11 AM apart', () => {
    // the possible hour at 1 AM runs straight into the measurable rain: the event's onset (Nov 30), so it starts at 1 AM
    expect(headline(s, n)).toMatchObject({ text: 'Rain this morning', summary: '1 AM–4 PM', heaviest: 'Heaviest rain: 7–11 AM' });
  });
});

describe('headline semantics', () => {
  it('one class throughout: that class and its whole window (uniform light, uniform heavy)', () => {
    const s = A(), n = nextRain(s, A_NOW)!;
    expect(headline(s, n)?.text).toBe('Light rain this afternoon');
    const h = A(); for (const x of h.rainHours!) x.intensity = 3;
    const m = nextRain(h, A_NOW)!;
    expect(headline(h, m)).toMatchObject({ text: 'Heavy rain this afternoon', summary: '1–7 PM · About 0.2″', heaviest: null });
  });
  it('mixed classes without heavy rain: "Rain", no heaviest line (rain fixture)', () => {
    const s = byId('rain'), n = nextRain(s)!;
    expect(headline(s, n)).toMatchObject({ text: 'Rain until 2 PM', summary: '', heaviest: null });
  });
  it('two disjoint heavy windows in one event: the first is named, both stay on the bar', () => {
    const s = byId('rain-soon'); s.rainHours = [{ startHour: 2, endHour: 4, intensity: 3 }, { startHour: 4, endHour: 6, intensity: 1 }, { startHour: 6, endHour: 8, intensity: 3 }, { startHour: 8, endHour: 10, intensity: 1 }];
    const n = nextRain(s)!;
    expect(headline(s, n)).toMatchObject({ text: 'Rain this evening', heaviest: 'Heaviest rain: 4–6 PM' });
    // both heavy windows stay on the bar (the second is two periods: the gear rung changes at 9 PM)
    expect(n.periods.filter(p => p.cls === 'heavy').map(p => rangeText(s, p.start, p.end, n.from))).toEqual(['4–6 PM', '8–9 PM', '9–10 PM']);
  });
});

describe('legend and unavailable state', () => {
  it('a one-row key under the day labels lists only the classes on the bar: compact labels, full accessible names', () => {
    const h = section(html(A(), { nowMs: A_NOW }));
    const key = h.slice(h.indexOf('<ul class="nr-legend"'), h.indexOf('</ul>', h.indexOf('<ul class="nr-legend"')));
    // compact visible labels; the full class names stay as accessible names
    expect([...key.matchAll(/<span aria-hidden="true">([^<]*)<\/span>/g)].map(m => m[1])).toEqual(['Poss.', 'Light']);          // Dry, the base colour, is not keyed
    expect([...key.matchAll(/<span class="sr-only">([^<]*)<\/span>/g)].map(m => m[1])).toEqual(['Possible rain', 'Light rain']);
    expect(h.indexOf('nr-legend')).toBeGreaterThan(h.indexOf('nr-days'));
    const e = section(html(E(), { nowMs: A_NOW }));
    expect(e).toContain('<span aria-hidden="true">No data</span>');
    expect(e).toContain('<span class="sr-only">No forecast data</span>');
  });
  it('every keyed class gives Poss., Light, Mod., Heavy, No data in order; No data is never dropped', () => {
    const s = B(); s.rainHours!.push({ startHour: 15, endHour: 16, intensity: 3 });
    for (const h of s.rainSignals!.hours) if (h.hour >= 18 && h.hour < 20) h.state = 'unknown';
    s.unknownHours = [{ startHour: 18, endHour: 20 }];
    const h = section(html(s, { nowMs: A_NOW }));
    const key = h.slice(h.indexOf('<ul class="nr-legend"'), h.indexOf('</ul>', h.indexOf('<ul class="nr-legend"')));
    expect([...key.matchAll(/<span aria-hidden="true">([^<]*)<\/span>/g)].map(m => m[1])).toEqual(['Poss.', 'Light', 'Mod.', 'Heavy', 'No data']);
    expect([...key.matchAll(/<span class="sr-only">([^<]*)<\/span>/g)].map(m => m[1]))
      .toEqual(['Possible rain', 'Light rain', 'Moderate rain', 'Heavy rain', 'No forecast data']);
    expect([...key.matchAll(/<i class="nr-sw nr-([a-z]+)"/g)].map(m => m[1])).toEqual(['possible', 'light', 'moderate', 'heavy', 'unknown']);
  });
  it('a card without hourly rain states says the rain forecast is unavailable (never silently omitted)', () => {
    const h = html(liveThu());
    expect(h).toContain('<p class="nr-headline">Rain forecast unavailable</p>');
    expect(h).not.toContain('nr-plot');
  });
  it('maintained illustrative fixtures carry explicit hourly states and draw Next rain', () => {
    for (const s of scenarios.filter(x => x.hazard !== 'heat')) {
      expect(s.rainSignals, s.id).toBeDefined();
      expect(html(s), s.id).not.toContain('Rain forecast unavailable');
    }
    expect(html(byId('heat'))).not.toContain('id="nr-h"');         // heat cards have no Next rain section, as before
  });
});

/* Invariants reinstated from the 33 superseded timeline tests (audit, docs/next-rain-final/README.md). */
describe('reinstated invariants (audit of the superseded timeline tests)', () => {
  const storm = () => ({ ...stormWedNight(), rainSignals: nov18.rainSignals } as unknown as Scenario);
  const stormTue = () => ({ ...stormWed(), rainSignals: nov17.rainSignals } as unknown as Scenario);
  const segs = (h: string) => [...h.matchAll(/class="nr-seg ([^"]*)"[^>]*data-from="([\d.]+)" data-to="([\d.]+)"[^>]*style="left:([\d.e-]+)%;width:([\d.e-]+)%"/g)]
    .map(m => ({ cls: m[1], from: +m[2], to: +m[3], left: +m[4], width: +m[5] }));
  it('linear time axis: left and width proportional to time, contiguous, never drawn over each other', () => {
    for (const [s, ms] of [[A(), A_NOW], [C(), C_NOW], [storm(), undefined]] as const) {
      const n = nextRain(s, ms)!, b = segs(section(html(s, { nowMs: ms }))), span = n.to - n.from;
      expect(b.length, s.id).toBe(n.periods.length);
      for (const x of b) {
        expect(Math.abs(x.left - ((x.from - n.from) / span) * 100)).toBeLessThan(0.01);
        expect(Math.abs(x.width - ((x.to - x.from) / span) * 100)).toBeLessThan(0.01);
      }
      for (let i = 1; i < b.length; i++) expect(Math.abs(b[i].left - (b[i - 1].left + b[i - 1].width))).toBeLessThan(0.01);
      expect(Math.abs(b[b.length - 1].left + b[b.length - 1].width - 100)).toBeLessThan(0.01);
    }
  });
  it('amounts are the engine\'s own: every native interval appears with its original amount; the storm total is unchanged', () => {
    const s = storm(), h = section(html(s)).replace(/&quot;/g, '"');
    for (const b of s.rainBlocks!.filter(b => b.startHour < 24)) expect(h).toContain(`${b.in === 0 ? 'no rain' : `${Number(b.in.toFixed(3))}″`} · ${b.res}-hour`);
    const t = stormTotalWindow(s)!;
    expect(t.inches).toBe(s.rainTotals!.find(x => (x.fromHour ?? x.startHour) === t.from)!.medianIn);
  });
  it('an overlapping model interval keeps its whole range and amount and is never added to the radar hours', () => {
    const s = storm(), n = nextRain(s)!, h = section(html(s));
    expect(h).toContain('1–4 AM: 0.036″ · 3-hour model interval');            // its whole interval, as the engine gave it
    for (const p of n.periods.filter(p => p.start < 4 && p.end > 1)) expect(p.amountIn).toBeNull();
  });
  it('the interval amounts are never presented as the storm total', () => {
    const s = stormTue(), h = section(html(s)).replace(/&quot;/g, '"');
    expect(h).toMatch(/The storm total above is 2\.7″ from .*period amounts are sums of whole forecast intervals and are not the storm total\./);
  });
  it('selection is an outline only: the period keeps its fill; the selection and burst outlines differ', () => {
    const h = section(html(A(), { nowMs: A_NOW, selected: 3, burst: A_BURST }));
    expect(h).toMatch(/class="nr-seg nr-light sel" aria-pressed="true"/);
    expect(h.match(/class="nr-outline"/g)).toHaveLength(1);
    const css = readFileSync(new URL('../styles.css', import.meta.url), 'utf8');
    expect(css).toMatch(/\.nr-outline\{[^}]*border:2px solid/);
    expect(css).toMatch(/\.nr-burst\{[^}]*linear-gradient\(90deg,var\(--nr-burst\) 50%,transparent 50%\) top\/6px 2px/);   // 3/3 dashes, 2px
  });
  it('every period is an interactive, labelled button reachable by Tab (no roving tabindex), none pressed by default', () => {
    for (const [s, ms] of [[A(), A_NOW], [storm(), undefined]] as const) {
      const h = section(html(s, { nowMs: ms })), n = nextRain(s, ms)!;
      const b = [...h.matchAll(/<button type="button" class="nr-seg[^>]*>/g)].map(m => m[0]);
      expect(b).toHaveLength(n.periods.length);
      for (const x of b) { expect(x).toMatch(/aria-label="[^"]+"/); expect(x).not.toContain('tabindex'); expect(x).toContain('aria-pressed="false"'); }
    }
  });
  it('any period can be chosen, including dry periods and periods outside the rain event', () => {
    const h = section(html(A(), { nowMs: A_NOW, selected: 12 }));        // 11 PM: the overnight dry stretch
    expect(h).toContain('<strong>10 PM–4 AM</strong>');
    expect(h).toContain('<p class="nr-panel-state">Dry</p>');
  });
  it('the hourly row never carries rain amounts in its hour cells', () => {
    for (const [s, ms] of [[A(), A_NOW], [storm(), undefined], [C(), C_NOW]] as const) {
      const h = html(s, { nowMs: ms }), i = h.indexOf('hgrid-cells');
      const cells = h.slice(i, h.indexOf('</section>', i));
      expect(cells).not.toMatch(/>[\d.]+"<|>[\d.]+″<|Trace|h total/);
    }
  });
});

describe('rain spanning the current time (wording correction, Nov 29)', () => {
  const summaryOf = (h: string) => /<p class="nr-summary">/.test(h);
  it('possible rain now: "Possible rain until 1 PM", one line, no repeated end time', () => {
    const s = D(); for (const h of s.rainSignals!.hours) if (h.hour < 2) h.state = 'possible';   // like the 7:33 PM live card
    s.observedNow = { rainingNow: false, recentRain: false };
    const n = nextRain(s, A_NOW)!;
    expect(headline(s, n)).toMatchObject({ text: 'Possible rain until 1 PM', summary: '', heaviest: null });
    const h = section(html(s, { nowMs: A_NOW }));
    expect(h).toContain('<p class="nr-headline">Possible rain until 1 PM</p>');
    expect(summaryOf(h)).toBe(false);
    expect(h).not.toContain('continuing');
  });
  it('forecast rain now without an observation of rain (radar unavailable or dry): "until", never "continuing"', () => {
    for (const obs of [undefined, { rainingNow: null, recentRain: null }, { rainingNow: false, recentRain: true }]) {
      const { s, nowMs } = F(156); s.observedNow = obs;
      const n = nextRain(s, nowMs)!;
      expect(headline(s, n)?.text, JSON.stringify(obs)).toBe('Light rain until 7 PM');
      expect(summaryOf(section(html(s, { nowMs }))), JSON.stringify(obs)).toBe(false);
    }
  });
  it('observed rain now: "Light rain continuing · Until 7 PM"; mixed observed rain keeps its heaviest line (Nov 24)', () => {
    const { s, nowMs } = F(156); s.observedNow = { rainingNow: true, recentRain: true };
    const n = nextRain(s, nowMs)!;
    expect(headline(s, n)).toMatchObject({ text: 'Light rain continuing', summary: 'Until 7 PM' });
    expect(section(html(s, { nowMs }))).toContain('<p class="nr-headline">Light rain continuing</p><p class="nr-summary">');
    const c = C();
    expect(c.observedNow?.rainingNow).toBe(true);
    expect(headline(c, nextRain(c, C_NOW)!)).toMatchObject({ text: 'Rain continuing', summary: 'Until 4 AM', heaviest: 'Heaviest rain: until 1 AM' });
  });
  it('a later rain event is unchanged: "Light rain this afternoon · 1–7 PM · About 0.2″"', () => {
    const s = A(), n = nextRain(s, A_NOW)!;
    expect(headline(s, n)).toMatchObject({ text: 'Light rain this afternoon', summary: '1–7 PM · About 0.2″' });
  });
});

describe('precipitation palette (Nov 30)', () => {
  const css = readFileSync(new URL('../styles.css', import.meta.url), 'utf8');
  it('one palette, exact values, shared by Next rain and Looking ahead', () => {
    expect(css).toContain(':root{--rain-dry:#e3e6e9;--rain-possible:#a9c7da;--rain-light:#729fbe;--rain-moderate:#3d739f;--rain-heavy:#153d65}');
    expect(css).toContain('.nr{--nr-dry:var(--rain-dry);--nr-possible:var(--rain-possible);--nr-light:var(--rain-light);--nr-moderate:var(--rain-moderate);--nr-heavy:var(--rain-heavy);');
    expect(css).toContain('.five-days,.today-rain{--dry:var(--rain-dry);--i1:var(--rain-light);--i2:var(--rain-moderate);--i3:var(--rain-heavy);');
    // the previous rain colours are gone (#245d96 survives only as the evidence link's text colour)
    expect(css.match(/#(?:dce8f2|a7c5df|5f9bcf|a9cbe7|e3e7ea)\b/gi)).toBeNull();
    expect(css.match(/#245d96/gi)).toHaveLength(1);
  });
  it('missing-data hatching and the two-tone focus ring are kept', () => {
    expect(css).toMatch(/\.nr-unknown,\.nr-unknown-sw\{background:#f4f5f6 repeating-linear-gradient\(45deg/);
    expect(css).toContain('.nr-seg:focus-visible{outline:2px solid #1f2b33;outline-offset:-2px;box-shadow:inset 0 0 0 4px #fff;');
  });
});

describe('review corrections before merging the palette (Nov 30)', () => {
  it('a long dry-stretch line can wrap: the " · " separator sits outside the unbreakable spans', () => {
    const s = D(); for (const h of s.rainSignals!.hours) if (h.hour < 2 || (h.hour >= 17 && h.hour < 23)) h.state = 'possible';
    const h = section(html(s, { nowMs: A_NOW }));
    const line = h.match(/<p class="nr-drystretch">.*?<\/p>/)![0];
    expect(line).toBe('<p class="nr-drystretch"><span class="nr-nw">Dry stretch this evening</span> · <span class="nr-nw">1 PM–4 AM Mon</span></p>');
    expect(line).not.toMatch(/class="nr-nw">\s*·/);              // never a separator inside an unbreakable span
  });
  it('an amount that would read "About 0.00″" is not shown anywhere; the period stays possible rain', () => {
    const s = D(); for (const h of s.rainSignals!.hours) if (h.hour >= 17 && h.hour < 23) h.state = 'possible';
    s.rainBlocks = s.rainBlocks!.map(b => b.startHour === 17 ? { ...b, in: 0.003 } : b);
    const n = nextRain(s, A_NOW)!, p = n.periods.find(q => q.cls === 'possible')!;
    expect(p.amountIn).toBeCloseTo(0.003);                     // the data is kept
    expect(shownAmount(p.amountIn)).toBeNull();
    expect(headline(s, n)).toMatchObject({ text: 'Possible rain tomorrow morning', summary: '4–10 AM Mon' });
    const h = section(html(s, { nowMs: A_NOW, selected: 18 })).replace(/&quot;/g, '"');
    expect(h).not.toMatch(/about 0\.00|about 0 inches/i);
    expect(h).toContain('4–7 AM Mon: 0.003″ · 3-hour model interval');   // the original interval amount stays in evidence
    expect(h).toContain('aria-label="4–10 AM Mon, possible rain"');
    expect(h).toContain('<p class="nr-panel-state">Possible rain</p>');
    expect(h).not.toContain('No amount for exactly these hours');     // the amount is supported; it is just zero
    expect(shownAmount(0.005)).toBe(0.005);
    expect(amountText(0.005)).toBe('About 0.01″');
  });
  it('class and time window are available as text for every segment, without colour', () => {
    const cases: [Scenario, number | undefined][] = [[A(), A_NOW], [B(), A_NOW], [C(), C_NOW], [E(), A_NOW], [S(), undefined]];
    for (const [s, ms] of cases) {
      const n = nextRain(s, ms)!, h = section(html(s, { nowMs: ms }));
      const names = [...h.matchAll(/<button type="button" class="nr-seg[^"]*"[^>]*aria-label="([^"]+)"/g)].map(m => m[1]);
      expect(names, s.id).toEqual(n.periods.map(p => {
        const shown = shownAmount(p.amountIn);
        return `${rangeText(s, p.start, p.end, n.from)}, ${(p.cls === 'unknown' ? 'Unknown' : CLASS_NAME[p.cls]).toLowerCase()}${shown !== null ? `, ${amountText(shown).toLowerCase().replace('″', ' inches')}` : ''}`;
      }));
      // the same windows and classes are reachable as buttons in Forecast evidence, and the key names each class in text
      expect([...h.matchAll(/<button type="button" class="nr-link"[^>]*>([^<]+)<\/button>/g)].map(m => m[1])).toEqual(names);
      for (const c of new Set(n.periods.map(p => p.cls).filter(c => c !== 'dry')))
        expect(h, `${s.id} ${c}`).toContain(`<span class="sr-only">${c === 'unknown' ? 'No forecast data' : CLASS_NAME[c]}</span>`);
    }
  });
});
