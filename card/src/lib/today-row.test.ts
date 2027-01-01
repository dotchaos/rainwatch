/**
 * The Today row in Daily forecast (Dec 31): shown again above Tomorrow, with the estimated full-day rainfall (measured
 * so far + forecast for the rest of the day), the forecast part of the strip with the Now marker, and elapsed hours
 * marked apart from dry ones. The narrative Today block is unchanged.
 */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import type { Scenario } from '../types';
import { DEC28_9AM, DEC28_9AM_NOW } from './nextrain-cases';
import { archCases } from './arch-cases';
import { fiveDays, stripWords } from './derive';
import { todayBlock } from './blocks';
import { scenarios } from '../data/scenarios';

const measured = (s: Scenario, inches: number, through: string) => { s.observedToday = { in: inches, hours: 9, through, station: 'Mint gauge' }; return s; };
const html = (s: Scenario, nowMs?: number) => renderToString(createElement(WeatherCard, { scenario: s, nowMs }));
const todayRow = (h: string) => h.match(/<li class="five-row five-row-today"[\s\S]*?<\/li>/)![0];

describe('Today row', () => {
  it('Dec 28 9 AM: 0.3" measured + the rest of the day = the estimated full day, in the rows\' convention', () => {
    const s = measured(DEC28_9AM(), 0.31, '2026-12-28T17:00:00Z');
    const r = fiveDays(s)![0];
    expect(r.label).toBe('Today');
    expect(s.days[0].rainIn).toBeGreaterThan(0.4);                             // the forecast part alone ("About 0.5″ more")
    expect(r.total).toEqual({ text: `~${(Math.round((0.31 + s.days[0].rainIn!) * 10) / 10).toFixed(1)}"`, kind: 'amount' });
    expect(todayBlock(s, DEC28_9AM_NOW).amount).toBe('About 0.5″ more today.');   // the narrative block is unchanged
  });

  it('shown first, above Tomorrow, under the "Daily forecast" heading, with the Now marker', () => {
    const s = measured(DEC28_9AM(), 0.31, '2026-12-28T17:00:00Z'), h = html(s, DEC28_9AM_NOW);
    expect(h).toContain('<h2 class="section-title">Daily forecast</h2>');
    expect(h).not.toContain('Looking ahead');
    expect(h.indexOf('<strong>Today</strong>')).toBeLessThan(h.indexOf('<strong>Tomorrow</strong>'));
    const row = todayRow(h);
    expect(row).toContain('class="now-mark"');
    expect(row).toMatch(/total-amount">~\d\.\d(&quot;|")/);
  });

  it('elapsed hours are drawn apart from dry hours, keyed as "Earlier", and never said to be dry', () => {
    const s = measured(archCases()[0].s, 0.42, '2026-12-28T22:00:00Z');       // dry rest of day, rain measured earlier
    const r = fiveDays(s)![0], h = html(s, archCases()[0].nowMs), row = todayRow(h);
    expect(r.segs[0].kind).toBe('past');
    expect(row).toContain('seg seg-past');
    expect(r.total).toEqual({ text: '~0.4"', kind: 'amount' });              // the measured rain, not "Dry"
    expect(r.description).toBe('Rain earlier · no more rain forecast');       // never a dry description beside it
    expect(row.replace(/<[^>]+>/g, ' ')).not.toMatch(/\bDry\b|Sunny|Clear/);
    expect(stripWords(r)).toMatch(/^earlier hours not shown; /);
    expect(h).toContain('<span aria-hidden="true">Earlier</span><span class="sr-only">Earlier today: hours already past, rain not plotted</span>');
  });

  it('without today\'s measurement the row says the full day is incomplete, never the rest of the day as the whole', () => {
    const s = DEC28_9AM(); delete s.observedToday;
    const h = html(s, DEC28_9AM_NOW), row = todayRow(h);
    expect(fiveDays(s)![0].total).toEqual({ text: 'Incomplete', kind: 'incomplete' });
    expect(row).toContain('Rain measured so far today is not available');
  });

  it('more rain forecast with uncertain timing is never "no more rain forecast" (PR #75 review)', () => {
    const s = measured(archCases()[0].s, 0.42, '2026-12-28T22:00:00Z');
    s.days[0].rainIn = 0.2;                                                  // the rest of today holds 0.2" in dry-drawn hours
    const r = fiveDays(s)![0];
    expect(r.timingUncertain).toBe(true);
    expect(r.description).not.toMatch(/no more rain/);
    expect(r.total).toEqual({ text: '~0.6"', kind: 'amount' });
    expect(todayRow(html(s, archCases()[0].nowMs))).toContain('Rain timing uncertain');
  });

  it('a missing forecast amount for the rest of the day is unknown, never zero (PR #75 review)', () => {
    const s = measured(DEC28_9AM(), 0.31, '2026-12-28T17:00:00Z'); delete s.days[0].rainIn;
    expect(fiveDays(s)![0].total).toEqual({ text: 'Incomplete', kind: 'incomplete' });
    expect(todayRow(html(s, DEC28_9AM_NOW))).toContain('Forecast rain for the rest of today is not available');
  });

  it('the illustrative scenarios carry representative gauge readings: no Today row reads Incomplete', () => {
    for (const x of scenarios) expect(fiveDays(x)![0].total.kind, x.id).not.toBe('incomplete');
    expect(fiveDays(scenarios.find(x => x.id === 'storm')!)![0].total.text).toBe('~3.0"');   // 0.85" so far + 2.1" more
  });

  it('a measurement from another day is not used', () => {
    const s = measured(DEC28_9AM(), 0.31, '2026-12-27T17:00:00Z');
    expect(fiveDays(s)![0].total.kind).toBe('incomplete');
  });
});
