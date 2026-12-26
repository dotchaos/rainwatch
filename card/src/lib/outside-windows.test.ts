import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import type { Scenario } from '../types';
import { goingOutside, OUTSIDE_H, outsideRange } from './today';
import { sevAt } from './derive';
import { scenarios } from '../data/scenarios';

/** Going outside lists every stretch of the six hours that asks for a Rain jacket or Rain boots (Dec 26 2026). At 9:02 AM
 *  it said "Rain boots, now until 10 AM" with boots needed again from 11 AM. */
const dec26 = () => JSON.parse(readFileSync(new URL('../../scenarios/peaks/dec26-0902.json', import.meta.url), 'utf8')) as Scenario;
const lines = (s: Scenario) => (goingOutside(s).windows ?? []).map(w => `${w.label}${w.again ? ' again' : ''} · ${w.detail}`);
const text = (s: Scenario) => renderToString(createElement(WeatherCard, { scenario: s })).replace(/<!-- -->/g, '');
/** Hourly-resolved card with a rung per hour. */
const hours = (...sev: number[]) => {
  const s = structuredClone(scenarios.find(x => x.id === 'rain')!) as Scenario;
  s.hazard = 'rain'; delete s.protection; delete s.rainSignals; delete s.unknownHours;
  s.timeline!.intervals = sev.map((v, i) => ({ startHour: i, endHour: i + 1, severity: v as 0 | 1 | 2 | 3, confidence: 'unknown' as const, pattern: 'steady' as const }));
  return s;
};

describe('Going outside: every protection window in six hours', () => {
  it('Dec 26, 9:02 AM: boots, a jacket in the lull, boots again', () => {
    const s = dec26();
    expect(lines(s)).toEqual(['Rain boots · Now until 10 AM', 'Rain jacket · 10–11 AM',
      'Rain boots again · Sometime between 11 AM and 1 PM', 'Rain jacket again · Sometime after 1 PM']);
    expect(goingOutside(s)).toMatchObject({ level: 2, label: 'Rain boots', detail: 'Now until 10 AM, then again sometime between 11 AM and 1 PM' });
  });
  it('the card shows them in order, and never joins the two boots windows', () => {
    const h = text(dec26());
    const at = ['Now until 10 AM', '10–11 AM', 'Sometime between 11 AM and 1 PM', 'Sometime after 1 PM'].map(x => h.indexOf(`<span>${x}</span>`));
    expect(at.every(x => x > 0)).toBe(true);
    expect([...at].sort((a, b) => a - b)).toEqual(at);
    expect(h).not.toMatch(/Now until 1 PM/);
  });
  it('the same rung after a dry lull is a second window', () => {
    const w = goingOutside(hours(2, 0, 0, 2, 0, 0)).windows!;
    expect(w.map(x => [x.level, x.start, x.end, x.again])).toEqual([[2, 0, 1, false], [2, 3, 4, true]]);
    expect(goingOutside(hours(1, 0, 1, 0, 0, 0)).windows!.map(x => [x.level, x.start, x.end])).toEqual([[1, 0, 1], [1, 2, 3]]);
  });
  it('a step up or down is its own window; Sandbags hours read Rain boots, joined to them', () => {
    expect(goingOutside(hours(1, 2, 3, 1, 1, 1)).windows!.map(x => [x.label, x.start, x.end])).toEqual([['Rain jacket', 0, 1], ['Rain boots', 1, 3], ['Rain jacket', 3, 6]]);
  });
  it('one stretch keeps the single line, and nothing past six hours counts', () => {
    expect(goingOutside(hours(1, 1, 0, 0, 0, 0))).toEqual({ level: 1, label: 'Rain jacket', detail: expect.stringMatching(/^Now until /) });
    expect(goingOutside(hours(1, 1, 0, 0, 0, 0, 2, 2)).windows).toBeUndefined();
    expect(goingOutside(hours(0, 0, 0, 0, 0, 0, 2))).toEqual({ level: 0, label: 'Usual clothes', detail: null });
  });
  it('thresholds unchanged: windows sit inside the horizon, never overlap, only one says now, and the top is the call', () => {
    for (const s of [dec26(), ...scenarios]) {
      const g = goingOutside(s), { from, to } = outsideRange(s), w = g.windows ?? [];
      for (const [i, x] of w.entries()) {
        expect(x.start).toBeGreaterThanOrEqual(i ? w[i - 1].end : from); expect(x.end).toBeLessThanOrEqual(to);
        for (let h = x.start; h < x.end; h++) if (x.level === 2) expect(sevAt(s, h)).toBeGreaterThanOrEqual(2);
      }
      for (let h = from; h < to; h++) if (w.length && sevAt(s, h) >= 2) expect(w.some(x => x.level === 2 && x.start <= h && h < x.end)).toBe(true);
      expect(w.filter(x => /now/i.test(x.detail)).length).toBeLessThanOrEqual(1);
      if (w.length) expect(Math.max(...w.map(x => x.level))).toBe(g.level);
    }
    expect(OUTSIDE_H).toBe(6);
  });
});
