/** Next rain (final implementation specification, Nov 29): period derivation and rendering, fixtures A–F. */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import type { Scenario } from '../types';
import { goingOutside } from './today';
import { validateScenario } from './rules';
import { stormWedNight } from './cases';
import { floodStorm } from './derive';
import nov18 from '../../scenarios/near-term/nov18_storm_0014.json';
import { A, A_BURST, A_NOW, B, C, C_NOW, D, E, F } from './nextrain-cases';
import { axis, dryStatement, dryStretch, fitTicks, headline, hourClass, nextRain, periodAmount, periodKey, rangeText, resolvePeriod, type NextRain } from './nextrain';

const html = (s: Scenario, extra: Record<string, unknown> = {}) =>
  renderToString(createElement(WeatherCard, { scenario: s, ...extra })).replace(/<!-- -->/g, '');
const section = (h: string) => h.slice(h.indexOf('<section class="nr"'), h.indexOf('</details></section>', h.indexOf('<section class="nr"')));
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
    expect(h.replace(/<[^>]+>/g, '|')).toContain('|1–7 PM|| · About 0.2″|');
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

describe('C. Nov 24-type, reconstructed', () => {
  const s = C(), n = nextRain(s, C_NOW)!;
  it('radar hours keep their amounts; no 3-hour totals are invented; current flood validation (Rain boots, not driveway)', () => {
    expect(s.provenance.note).toMatch(/^Reconstructed/);
    expect(s.timeline!.intervals.map(i => i.severity)).toEqual([2]);
    expect(n.periods[0]).toMatchObject({ cls: 'heavy', gear: 2, end: 2 });
    expect(n.periods[0].intervals.map(x => [x.in, x.res, x.src])).toEqual([[0.67, 1, 'radar'], [0.49, 1, 'radar']]);
    expect(n.periods[0].amountIn).toBeNull();                 // the 11 PM hour began before now (11:08): never a partial amount
    expect(headline(s, n)).toMatchObject({ text: 'Heavy rain now', summary: 'Now–1 AM' });
    const h = section(html(s, { nowMs: C_NOW }));
    expect(h).toContain('11 PM–midnight: 0.67″ · 1-hour radar interval');
    expect(h).toContain('Midnight–1 AM Wed: 0.49″ · 1-hour radar interval');
    expect(h).not.toMatch(/3-hour/);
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
    }
  });
  it('2:20 PM: rain now, the summary starts at now and no partial amount is manufactured', () => {
    const { s, nowMs } = F(156), n = nextRain(s, nowMs)!;
    expect(headline(s, n)).toMatchObject({ text: 'Light rain now', summary: 'Now–7 PM' });
    expect(n.periods[0].amountIn).toBeNull();
  });
  it('across local midnight (12:30 AM Mon): day names follow the device date, ticks stay on local 6-hour marks', () => {
    const { s, nowMs } = F(12 * 60 + 46), n = nextRain(s, nowMs)!;
    expect(rangeText(s, n.from, n.from + 1, n.from)).toBe('12:30–1:30 AM');
    const ax = axis(s, n);
    expect(ax.days[0].text).toBe('Today');                     // Monday is today once the clock passes midnight
    expect(shape(s, n)).toEqual(['dry 12:30–4 AM', 'possible 4–10 AM', 'dry 10 AM–12:30 AM']);
    expect(ax.ticks.map(t => t.text)).toEqual(['6 AM', 'Noon', '6 PM', '12 AM']);
    expect(shape(s, n)[0]).toBe('dry 12:30–4 AM');
  });
});

describe('period amounts (section 7)', () => {
  const xs = [{ start: 0, end: 1, in: 0.67, src: 'radar' as const, res: 1 }, { start: 1, end: 2, in: 0.49, src: 'radar' as const, res: 1 },
              { start: 0, end: 3, in: 0.5, src: 'model' as const, res: 3 }, { start: 3, end: 6, in: 0.2, src: 'model' as const, res: 3 }];
  it('never sums overlapping radar and model intervals, never splits a 3-hour amount', () => {
    expect(periodAmount(xs, 0, 2)).toBeNull();           // the 0–3 model block overlaps
    expect(periodAmount(xs, 3, 6)).toBeCloseTo(0.2);
    expect(periodAmount(xs, 3, 5)).toBeNull();
    expect(periodAmount(xs.filter(x => x.src === 'radar'), 0, 2)).toBeCloseTo(1.16);
  });
});

describe('flood storm (Nov 18 12:51 AM card with its engine states)', () => {
  const s = { ...stormWedNight(), rainSignals: nov18.rainSignals } as unknown as Scenario, n = nextRain(s)!;
  it('never merges across the heavy period or a gear change; amounts only where whole intervals fit', () => {
    const hv = floodStorm(s)!.heavy!;
    for (const e of [hv.start, hv.end]) expect(n.periods.some(p => p.start === e), `edge ${e}`).toBe(true);
    expect(shape(s, n)).toEqual(['dry Midnight–1 AM', 'possible 1–2 AM', 'light 2–5 AM', 'light 5–7 AM', 'heavy 7–11 AM',
      'moderate 11 AM–1 PM', 'light 1–4 PM', 'possible 4–7 PM', 'light 7 PM–midnight']);
    expect(n.periods.map(p => p.gear)).toEqual([0, 0, 1, 3, 3, 2, 1, 1, 1]);
  });
});
