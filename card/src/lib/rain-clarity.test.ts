/**
 * Rain clarity (Dec 28): one precipitation classification across the modules; Next rain names the next meaningful
 * rainfall period, its heaviest rain and today's total, and says the multi-day pattern separately; dry windows answer
 * today first; Going outside shows what is needed now; the hourly row shows intensity. Regression: the Dec 28 7:14 AM
 * archived forecast (the 6:58 AM card's) and the existing Next rain cases.
 */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import type { Scenario } from '../types';
import { WeatherCard } from '../components/WeatherCard';
import { scenarios } from '../data/scenarios';
import { fiveDays, hourDepiction, hourlyIcon, periodClass, rainClass } from './derive';
import { dryStatement, dryWindows, headline, nextRain } from './nextrain';
import { A, B, D, DEC28, DEC28_9AM, DEC28_9AM_NOW, DEC28_NOW, S } from './nextrain-cases';
import { goingOutside } from './today';

const ICON = { dry: null, possible: 'possible-rain', light: 'light-rain', moderate: 'moderate-rain', heavy: 'heavy-rain', unknown: 'unknown' } as const;
const STRIP = { dry: 'dry', possible: 'possible', light: 'rain', moderate: 'rain', heavy: 'rain', unknown: 'unknown' } as const;
const ALL = (): [string, Scenario][] => [['dec28', DEC28()], ['A', A()], ['B', B()], ['D', D()], ['S', S()],
  ...scenarios.map(x => [x.id, structuredClone(x) as Scenario] as [string, Scenario])];

describe('Dec 28, 7:14 AM: a prolonged wet pattern', () => {
  const s = DEC28(), n = nextRain(s, DEC28_NOW)!, h = headline(s, n)!;
  it('Next rain: today\u2019s rain at times, its window and amount, the heaviest window, possible rain before it', () => {
    expect(h.text).toBe('Rain at times today');
    expect(h.summary).toBe('Between 10 AM and 10 PM · About 0.6″');                   // model edges: a window, not an onset
    expect(h.heaviest).toBe('Heaviest around 11 AM–1 PM (moderate).');
    expect(h.onset).toBe('Rain possible before 10 AM.');
    expect(h.today).toBeNull();                                                          // the same figure: shown once
  });
  it('the multi-day pattern is said separately, never one window from Monday to Friday', () => {
    expect(h.continues).toBe('Rain at times through Friday.');
    expect(`${h.text} ${h.summary}`).not.toMatch(/Fri/);
  });
  it('dry windows: no nearby dry stretch, so the uncertainty is said; Saturday is not substituted; the reason is evidence', () => {
    expect(dryWindows(s, n)).toEqual({ line: 'Timing of dry breaks today is uncertain.',
      evidence: 'Today’s forecast comes in 3- to 6-hour periods, so a dry break inside a period can’t be placed.' });
  });
  it('Going outside: usual clothes now, then a rain jacket in the model period that brings the rain', () => {
    expect(goingOutside(s)).toEqual({ level: 1, label: 'Rain jacket', detail: 'Sometime between 10 AM and 1 PM',
                                      now: { level: 0, label: 'Usual clothes' } });
  });
  it('hourly icons show intensity: possible, light, moderate, light', () => {
    expect([0, 1, 2, 3, 4, 5, 6].map(h => hourlyIcon(s, h, 'overcast')))
      .toEqual(['possible-rain', 'possible-rain', 'possible-rain', 'light-rain', 'moderate-rain', 'moderate-rain', 'light-rain']);
  });
  it('Saturday is never "Possible rain" and "Dry" at once', () => {
    const sat = fiveDays(s)!.find(r => r.label === 'Saturday')!;
    expect(sat.description).toBe('Possible rain');
    expect(sat.total.kind).not.toBe('dry');
    expect(sat.segs.some(g => g.kind === 'possible')).toBe(true);
  });
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('the rendered card says it, in this order', () => {
    const html = renderToString(createElement(WeatherCard, { scenario: s, nowMs: DEC28_NOW } as never)).replace(/<[^>]+>/g, '\n');
    const order = ['Usual clothes', 'Rain jacket', 'Rain at times today', 'Between 10 AM and 10 PM', 'About 0.6″',
      'Heaviest around 11 AM–1 PM (moderate).', 'Rain possible before 10 AM.', 'Rain at times through Friday.',
      'Timing of dry breaks today is uncertain.', 'Forecast evidence', 'Today’s forecast comes in 3- to 6-hour periods'];
    expect(html).not.toMatch(/Dry from Saturday|Today’s total/);
    let at = -1;
    for (const t of order) { const k = html.indexOf(t, at + 1); expect(k, t).toBeGreaterThan(at); at = k; }
  });
});

describe('one classification across the modules', () => {
  it('hourly icons and strips draw the period class (hourDepiction); Next rain periods and daily words read rainClass', () => {
    for (const [id, s] of ALL()) {
      if (!s.rainSignals) continue;
      for (let h = 0; h < Math.min(72, s.hourly.length); h++) {
        const c = hourDepiction(s, h), want = ICON[c];
        if (want) expect(hourlyIcon(s, h, 'overcast'), `${id} hour ${h}`).toBe(want);
      }
      const n = nextRain(s);
      for (const p of n?.periods ?? []) for (let h = Math.ceil(p.start); h < p.end; h++) expect(periodClass(s, h), id).toBe(p.cls);
      const rows = fiveDays(s);
      if (rows && s.rainSignals.hours.length >= 24 * 5) rows.forEach(r => {
        if (r.segs.every(g => g.kind !== 'past' && g.kind !== 'unknown')) for (const g of r.segs) expect(['dry', 'possible', 'rain']).toContain(g.kind);
      });
    }
  });
  it('the Looking ahead strips follow the same class hour by hour (Dec 28 fixture)', () => {
    const s = DEC28(), rows = fiveDays(s)!;
    rows.slice(1).forEach((r, k) => {
      const start = 24 * (k + 1) - s.startHourLocal;
      for (const g of r.segs) for (let L = g.from; L < g.to; L++) expect(g.kind, `${r.label} ${L}`).toBe(STRIP[hourDepiction(s, start + L)]);
    });
  });
  it('no daily row is contradictory: "Dry" only beside dry hours and dry words; possible words never beside "Dry"', () => {
    for (const [id, s] of ALL()) for (const r of fiveDays(s) ?? []) {
      if (r.total.kind === 'dry') {
        expect(r.segs.every(g => g.kind === 'dry' || g.kind === 'past'), `${id} ${r.label}`).toBe(true);
        expect(r.description, `${id} ${r.label}`).not.toMatch(/rain|drizzle|showers/i);
      }
      if (/^Possible rain/.test(r.description)) expect(r.total.kind, `${id} ${r.label}`).not.toBe('dry');
    }
  });
  it('protection stays a separate decision: Going outside is unchanged by the classification', () => {
    // a possible-rain hour (occurrence) does not by itself raise the clothing call
    expect(goingOutside(D())).toEqual({ level: 0, label: 'Usual clothes', detail: null });
  });
});

describe('hours inside model periods: a presentation convention, not hourly resolution', () => {
  const s = DEC28();
  it('rain at some time in a period with a sub-measurable average is drawn possible in each hour, never as rain', () => {
    // Mon 10 PM–4 AM (0.05″, 108 of 122 runs) and Tue 4–10 AM (0.02″, 90 of 122): rain at some time, not each hour
    for (let h = 15; h < 27; h++) {
      expect(rainClass(s, h), `hour ${h}`).toBe('light');                     // the period's class: rain at times
      expect(hourDepiction(s, h), `hour ${h}`).toBe('possible');
      expect(hourlyIcon(s, h, 'overcast')).toBe('possible-rain');
    }
  });
  it('a measurable average is drawn at its intensity: 10 AM–10 PM keeps light and moderate', () => {
    expect([3, 4, 5, 6, 9, 12].map(h => hourlyIcon(s, h, 'overcast')))
      .toEqual(['light-rain', 'moderate-rain', 'moderate-rain', 'light-rain', 'light-rain', 'light-rain']);
  });
  it('Next rain and the daily words keep the period class; the evidence keeps likelihood and average intensity', () => {
    expect(headline(s, nextRain(s, DEC28_NOW)!)!.continues).toBe('Rain at times through Friday.');
    expect(fiveDays(s)![1].description).toMatch(/^Rain/);
    const html = renderToString(createElement(WeatherCard, { scenario: s, nowMs: DEC28_NOW } as never)).replace(/<[^>]+>/g, '\n');
    expect(html).toContain('10 PM–4 AM: 0.051″ · 6-hour model interval · below measurable on average');
    expect(html).toContain('10 PM–4 AM: 108 of 122 forecast runs');
    expect(html).toContain('Neither means rain in every hour.');
  });
});

describe('regression shapes', () => {
  it('intermittent rain: a dry stretch today is today\u2019s answer', () => {
    const s = B(), n = nextRain(s)!;
    expect(headline(s, n)).toMatchObject({ text: 'Light rain this afternoon', continues: null });
    expect(dryWindows(s, n)).toEqual({ line: 'Dry stretch this afternoon · 3–5 PM', evidence: null });
  });
  it('a dry day: no event, no total, usual clothes', () => {
    const s = D(), n = nextRain(s)!;
    expect(headline(s, n)).toBeNull();
    expect(dryStatement(s, n).text).toMatch(/^Dry through/);
  });
  it('possible-only rain: named as possible, no heaviest, no continuation, no total when none is forecast', () => {
    const s = A();
    for (const h of s.rainSignals!.hours) { h.state = h.hour >= 2 && h.hour < 8 ? 'possible' : 'dry'; delete (h as { occurrence?: string }).occurrence; }
    s.rainHours = []; s.days[0].rainIn = 0;
    const hl = headline(s, nextRain(s)!)!;
    expect(hl.text).toMatch(/^Possible rain/);
    expect([hl.heaviest, hl.continues, hl.today]).toEqual([null, null, null]);
  });
  it('mixed intensities: heavy keeps its established line; moderate at most is named as moderate', () => {
    expect(headline(S(), nextRain(S())!)!.heaviest).toBe('Heaviest rain: 7–11 AM');
    const rain = scenarios.find(x => x.id === 'rain')! as Scenario;
    expect(headline(rain, nextRain(rain)!)!.heaviest).toBe('Heaviest around 11 AM–1 PM (moderate).');
  });
  it('one uniform class: no heaviest line; an event within today keeps its own amount beside today\u2019s', () => {
    const s = A(), h = headline(s, nextRain(s)!)!;
    expect(h).toMatchObject({ text: 'Light rain this afternoon', summary: '1–7 PM · About 0.2″', heaviest: null, today: 'Today’s total: about 0.3″' });
  });
  it('Going outside lists the change before the call: usual clothes now, a jacket from 2 AM, boots from 5 AM (Nov 18)', () => {
    expect(goingOutside(S())).toMatchObject({ label: 'Rain boots', detail: 'From 5 AM today', now: { label: 'Usual clothes' },
                                              then: { label: 'Rain jacket', detail: 'From 2 AM today' } });
  });
});

describe('Dec 28, 9:00 AM live card: rain resuming after a short gap', () => {
  const s = DEC28_9AM(), n = nextRain(s, DEC28_9AM_NOW), h = headline(s, n)!;
  it('keeps the observed rain as the event and reports the rain that resumes', () => {
    expect(h.text).toBe('Light rain continuing');
    expect(h.summary).toBe('Until 10 AM');
    expect(h.resumes).toBe('Moderate rain returns between 10 AM and 1 PM.');
    expect(h.continues).toBe('Rain at times through Friday, with heavier periods.');
    expect(h.through).toBeGreaterThan(90);
  });
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('reads in order: current rain and its easing, the next round, today’s total, the pattern through Friday', () => {
    const html = renderToString(createElement(WeatherCard, { scenario: s, nowMs: DEC28_9AM_NOW } as never)).replace(/&#x27;|&#39;/g, "'");
    const at = (x: string) => { const k = html.indexOf(x); expect(k, x).toBeGreaterThan(-1); return k; };
    const order = ['Light rain continuing', 'Until 10 AM', 'Moderate rain returns between 10\u00a0AM and 1\u00a0PM.',
                   'Today’s total: about 0.5″', 'Rain at times through Friday, with heavier periods.'].map(at);
    expect([...order].sort((x, y) => x - y)).toEqual(order);
  });
  it('names the model periods, not the radar hour, in the dry-break note', () => {
    expect(dryWindows(s, n).evidence).toBe('Today’s forecast comes in 3- to 6-hour periods, so a dry break inside a period can’t be placed.');
  });
});
