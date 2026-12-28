/**
 * Card architecture (DISPLAY-RULES "Card architecture", Dec 28): the nine product-level acceptance scenarios, and the
 * rules that replace the retired hero, Next rain section and clothing ladder.
 */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import { archCases, type ArchCase } from './arch-cases';
import { alertsUrgent, floodUrgent, nextEvent, nowBlock, precaution, precautions, todayBlock } from './blocks';
import { validateScenario } from './rules';
import { propertyFlood } from './today';
import { scenarios } from '../data/scenarios';

const html = (c: ArchCase) => renderToString(createElement(WeatherCard, { scenario: c.s, nowMs: c.nowMs, radarNow: c.radarNow } as never));
const text = (h: string) => h.replace(/<[^>]+>/g, '\n').replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, '&');
const pos = (h: string, x: string) => h.indexOf(x);
const cases = archCases();
const C = (n: number) => cases.find(c => c.n === n)!;
const T = (n: number) => { const t = todayBlock(C(n).s, C(n).nowMs); return [...t.text, t.temps, t.amount].filter(Boolean).join(' '); };

describe('blocks: presence and order in every scenario', () => {
  for (const c of cases) it(`${c.n} · ${c.title}`, () => {
    expect(validateScenario(c.s)).toEqual([]);
    const h = html(c);
    // the four persistent blocks, in order
    const at = ['aria-label="Now"', 'id="today-block-h"', 'Hourly forecast', 'Looking ahead'].map(x => pos(h, x));
    expect(at.every(x => x >= 0)).toBe(true);
    expect([...at].sort((x, y) => x - y)).toEqual(at);
    // conditional blocks: present exactly when their derivation says so, in their default or urgent place
    expect(h.includes('id="outside-h"')).toBe(precautions(c.s, c.radarNow, c.nowMs).length > 0);
    expect(h.includes('id="next-event-h"')).toBe(nextEvent(c.s, c.nowMs) !== null);
    if (h.includes('id="outside-h"')) expect(pos(h, 'id="outside-h"')).toBeLessThan(pos(h, 'id="today-block-h"'));
    if (h.includes('id="next-event-h"')) expect(pos(h, 'id="next-event-h"')).toBeGreaterThan(pos(h, 'id="today-block-h"'));
    if (h.includes('nws-alerts')) expect(pos(h, 'nws-alerts') < pos(h, 'aria-label="Now"')).toBe(alertsUrgent(c.s));
    if (h.includes('id="flood-h"')) expect(pos(h, 'id="flood-h"') < pos(h, 'id="today-block-h"')).toBe(floodUrgent(c.s));
    // retired presentation is gone
    for (const x of ['Usual clothes', 'Rain jacket', 'Rain boots', 'No rain gear needed', 'id="nr-h"', 'Storm total:', 'class="headline"'])
      expect(h).not.toContain(x);
  });
});

describe('the nine scenarios', () => {
  it('1 · dry week: quiet and compact; no Going outside, no Next event', () => {
    const h = html(C(1));
    expect(h).not.toContain('id="outside-h"'); expect(h).not.toContain('id="next-event-h"');
    expect(T(1)).toBe('Sunny and dry. High 65°, low 48°.');
  });
  it('2 · heatwave: a Next event with highs and overnight lows; Today stays ordinary', () => {
    const e = nextEvent(C(2).s, C(2).nowMs)!;
    expect(e.kind).toBe('heat'); expect(e.title).toBe('Heat Tuesday–Wednesday');
    expect(e.lines.join(' ')).toMatch(/Highs near 98°/); expect(e.lines.join(' ')).toMatch(/Lows near 71°/);
    expect(precaution(C(2).s)).toBeNull();
  });
  it('3 · last stormy day: rain easing, then dry weather returning (2+ dry days after 2+ wet)', () => {
    expect(T(3)).toBe('Rain now, easing around 11 AM, a few showers possible this afternoon. High 58°, low 46°. About 0.2″ more today.');
    const e = nextEvent(C(3).s, C(3).nowMs)!;
    expect(e.title).toBe('Dry weather returning tomorrow'); expect(e.lines[0]).toMatch(/^Mostly sunny through /);
    expect(precautions(C(3).s, C(3).radarNow, C(3).nowMs).map(p => p.text)).toEqual(['Take rain gear']);
  });
  it('4 · intermittent showers: rounds by their model periods; gear only for later; no Next event', () => {
    expect(T(4)).toMatch(/^Rain developing between 1 and 4 PM, .*rain returning between 7 and 10 PM/);
    expect(T(4)).toMatch(/Timing of dry breaks today is uncertain\./);
    expect(precaution(C(4).s)!.text).toBe('Take rain gear if out this afternoon');
    expect(nextEvent(C(4).s, C(4).nowMs)).toBeNull();
  });
  it('5 · dry today, rain Thursday: first measurable rain after dry days', () => {
    expect(T(5)).toBe('Partly cloudy, dry. High 63°, low 49°.');
    const e = nextEvent(C(5).s, C(5).nowMs)!;
    expect(e.title).toBe('Rain Thursday'); expect(e.lines[0]).toMatch(/^Likely starting Thursday .*About 0\.4″\./);
  });
  it('6 · rain today, storm tomorrow: Today covers the day, Next event the storm (Dec 28 9 AM card)', () => {
    expect(T(6)).toMatch(/^Rain now, easing around 10 AM, moderate rain returning between 11 AM and 1 PM/);
    expect(T(6)).toMatch(/About 0\.5″ more today\.$/);
    const e = nextEvent(C(6).s, C(6).nowMs)!;
    expect(e.title).toBe('Storm Tuesday–Friday'); expect(e.lines.join(' ')).toMatch(/heavy bursts possible Tuesday afternoon/);
  });
  it('7 · intense rain approaching: observed and predicted apart; consider waiting', () => {
    const n = nowBlock(C(7).s, C(7).radarNow, C(7).nowMs);
    expect(n.observed).toBe('Radar 9:00 AM: no rain showing at your block; heavy rain about 10 km west');
    expect(n.prediction).toBe('Heavy rain likely here before 11 AM');
    expect(text(html(C(7))).replace(/\u00a0/g, " ")).toMatch(/Radar forecast\s+Heavy rain likely here before 11 AM/);
    expect(precautions(C(7).s, C(7).radarNow, C(7).nowMs).map(p => p.text)).toEqual(['Take rain gear if out past 10 AM', 'Consider waiting']);
    expect(nextEvent(C(7).s, C(7).nowMs)).toBeNull();
    expect(propertyFlood(C(7).s)?.state ?? 'none').toBe('none');       // a daily amount alone is not flood risk
  });
  it('8 · severe storm underway: official advisory and flood risk lead; no Next event', () => {
    const h = html(C(8));
    expect(pos(h, 'nws-alerts')).toBeLessThan(pos(h, 'aria-label="Now"'));
    expect(pos(h, 'id="flood-h"')).toBeLessThan(pos(h, 'id="today-block-h"'));
    expect(precautions(C(8).s, C(8).radarNow, C(8).nowMs).map(p => p.text)).toEqual(['Take rain gear', 'Consider waiting']);
    expect(nextEvent(C(8).s, C(8).nowMs)).toBeNull();
    expect(T(8)).toMatch(/^Heavy rain now/);
  });
  it('9 · storm changes course: heavier rain observed to the south; easing today; no Next event', () => {
    expect(nowBlock(C(9).s, C(9).radarNow, C(9).nowMs).observed).toBe('Radar 9:00 AM: light rain at your block; heavy rain about 18 km south');
    expect(T(9)).toBe('Rain now, easing around 11 AM, a few showers possible this afternoon. High 58°, low 50°. About 0.3″ more today.');
    expect(nextEvent(C(9).s, C(9).nowMs)).toBeNull();
  });
});

describe('consistency, precision and safeguards', () => {
  it('no all-clear and no previous forecast described as observed, anywhere', () => {
    for (const c of cases) {
      const t = text(html(c));
      expect(t).not.toMatch(/\b(rain is over|all clear|no more rain|than expected)\b/i);
      expect(t).not.toMatch(/Radar [^\n]*\bdry\b/);
    }
  });
  it('the rain-return defect: a next round never starts before the current rain ends', () => {
    expect(T(6)).not.toMatch(/returning between 10 AM/);
  });
  it('Today always covers the calendar day and labels its total as today’s', () => {
    for (const c of cases) { const t = todayBlock(c.s, c.nowMs); if (t.amount) expect(t.amount).toMatch(/ more today\.$/); }
  });
  it('a dry Today shows no amount', () => {
    for (const n of [1, 5]) expect(T(n)).not.toMatch(/″/);
  });
  it('clock times only from hourly data: model-period starts read as windows or parts of day', () => {
    expect(T(4)).not.toMatch(/from \d+ (AM|PM)/);
    expect(T(6)).toMatch(/between 11 AM and 1 PM/);
  });
  it('a stale radar frame is not shown; the block keeps the card’s own condition', () => {
    const c = C(9), n = nowBlock(c.s, c.radarNow, c.nowMs + 40 * 60000);
    expect(n.observed).toBeNull(); expect(n.condition).toBe('Light rain');
  });
  it('missing data: a card without hourly rain states still has Now and Today, and says what it can', () => {
    const s = scenarios.find(x => x.id === 'incomplete')!;
    const h = renderToString(createElement(WeatherCard, { scenario: s } as never));
    expect(h).toContain('aria-label="Now"'); expect(h).toContain('id="today-block-h"');
    expect(todayBlock(s).temps).toMatch(/^High /);
  });
  it('the existing fixtures render with every persistent block', () => {
    for (const s of scenarios) {
      const h = renderToString(createElement(WeatherCard, { scenario: s } as never));
      for (const x of ['aria-label="Now"', 'id="today-block-h"', 'Looking ahead']) expect(h, s.id).toContain(x);
    }
  });
});
