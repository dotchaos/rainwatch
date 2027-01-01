/** Option B acceptance gate (docs/spec-rainfall-timeline.md), on archived forecasts:
 *  stormWed = live forecast Tue Nov 17 11:35 AM; stormWedNight = live forecast Wed Nov 18 12:51 AM (radar/model overlap). */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import type { Scenario } from '../types';
import { stormWed, stormWedNight } from './cases';
import { tenths } from './derive';
import { eligibleBars, hourlyGrid, initialSelection, intervalDetail, stormTotalWindow, todayTimeline } from './today';

const html = (s: Scenario, selected?: number) => renderToString(createElement(WeatherCard, { scenario: s, selected })).replace(/<!-- -->/g, '').replace(/&quot;/g, '"').replace(/&#x27;/g, "'");
const bars = (h: string) => [...h.matchAll(/class="today-bar[^"]*"[^>]*?data-from="(\d+)" data-to="(\d+)" data-res="(\d+)" data-in="([\d.]+)" style="left:([\d.]+)%;width:([\d.]+)%"/g)]
  .map(m => ({ from: +m[1], to: +m[2], res: +m[3], in: +m[4], left: +m[5], width: +m[6] }));
const CASES = [['Tue 11:35 AM', stormWed], ['Wed 12:51 AM (overlap)', stormWedNight]] as const;

describe('Option B acceptance gate', () => {
  for (const [name, mk] of CASES) {
    const s = mk(), t = todayTimeline(s)!, h = html(s), b = bars(h);
    it(`${name}: no interval drawn over another; amounts are the engine's own`, () => {
      for (let i = 1; i < b.length; i++) expect(b[i].from).toBeGreaterThanOrEqual(b[i - 1].to);
      for (const x of b) expect(s.rainBlocks!.some(k => k.endHour === x.to && k.in === x.in)).toBe(true);
    });
    it(`${name}: no invented hourly precipitation in the hourly forecast`, () => {
      const g = hourlyGrid(s);
      for (const band of g.bands) {
        const blk = s.rainBlocks!.find(k => k.startHour === band.start)!;
        expect(band.res).toBe(blk.res);
        expect(band.end).toBe(Math.min(blk.endHour, g.hours));      // a 3-hour block is one band, never split
      }
    });
    it(`${name}: legend uses the card's three intensity tiers only`, () => {
      expect(h).not.toMatch(/Very heavy/);
    });
  }
});

describe('PR #12 final refinement', () => {
  const css = require('fs').readFileSync(require('path').join(__dirname, '../styles.css'), 'utf8') as string;
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('flood guidance stays above Going outside when elevated', () => {
    for (const s of [stormWed(), stormWedNight()]) { const h = html(s); expect(h.indexOf('id="flood-h"')).toBeLessThan(h.indexOf('id="outside-h"')); }
  });
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('Going outside: the next six hours, its window clipped there (Nov 30; the gear thresholds are unchanged)', () => {
    // Wed 12 AM card: Rain gear from 5 AM, lasting past the six-hour window, so no end time is claimed
    expect(html(stormWedNight())).toContain('<strong>Rain boots</strong><span>From 5 AM today</span>');
    // Tue 11 AM card: the storm starts Wednesday, beyond the six hours
    expect(html(stormWed())).toContain('<strong>Usual clothes</strong></span>');
  });
  it('Daily forecast: relative day labels from the forecast timestamp; storm-total inclusion', () => {
    const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], SHORT = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    for (const s of [stormWed(), stormWedNight()]) {
      const h = html(s), d0 = SHORT.indexOf(s.startDay);
      for (const m of h.matchAll(/id="five-day-(\d)"[^>]*><div class="five-top"><strong>([^<]+)<\/strong>/g)) {
        const k = +m[1]; expect(m[2]).toBe(k === 0 ? 'Today' : k === 1 ? 'Tomorrow' : DAYS[(d0 + k) % 7]);
      }
      expect(h).toContain(`Included in ${tenths(stormTotalWindow(s)!.inches)}" storm total`);
    }
  });
});

describe('PR #12 design review corrections', () => {
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('the storm-total window uses weekday and clock time', () => {
    expect(html(stormWed())).toContain('Storm total:</span> Wed 12 AM – Fri 12 AM</p>');
  });
});

describe('regression checklist', () => {
  it('the overlapping 1–4 AM model tile shows its full 3-hour amount (not a share for the hours after radar)', () => {
    const s = stormWedNight(), blk = s.rainBlocks!.find(b => b.blockStartHour !== undefined && b.blockStartHour < b.startHour)!;
    const band = hourlyGrid(s).bands.find(g => g.shortened)!;
    expect(band).toMatchObject({ start: blk.startHour, end: blk.endHour, wholeStart: 1, wholeEnd: 4, res: 3, amount: '.04"' });
    expect(blk.in).toBeCloseTo(0.036, 6);                         // the engine's whole-interval amount, unchanged
  });
});
