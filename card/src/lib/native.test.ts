/**
 * Native-resolution correction (Nov 30): interval figures stay with their intervals, model periods are worded as
 * windows, Going outside reads the six-hour window evidence, and the five persistent modules agree. Fixtures are cards
 * rebuilt from archived runs with the corrected engine (tools/native_replay.py; tests/golden/native).
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { Scenario } from '../types';
import { ageCard, coarseAt, fiveDays, hourClass, hourDepiction, hourlyIcon, intervalAt, periodClass, sevAt } from './derive';
import { dryStretch, headline, nextRain } from './nextrain';
import { goingOutside, periodNote } from './today';

const card = (f: string) => JSON.parse(readFileSync(new URL(`../../../tests/golden/native/${f}.json`, import.meta.url), 'utf8')) as Scenario;
const NOV30 = card('replay_2026-11-30T2008Z'), TOUCH = card('replay_2026-11-24T2307Z'), LONG = card('replay_2026-11-29T1111Z');
const FAR = card('replay_2026-11-22T2201Z'), UNION = card('replay_2026-11-30T0604Z'), RADAR = card('replay_2026-11-30T1504Z');
const ALL = [NOV30, TOUCH, LONG, FAR, UNION, RADAR];

describe('interval figures belong to intervals', () => {
  it('no hour carries an ensemble probability of its own', () => {
    for (const s of ALL) for (const h of s.rainSignals!.hours) {
      const e = h.signals.ensemble as Record<string, unknown> | undefined;
      if (e) expect(Object.keys(e)).toEqual(['interval']);
    }
  });
  it('hours point to the interval that covers them, with its own bounds and coverage', () => {
    for (const s of ALL) for (const h of s.rainSignals!.hours) {
      const iv = intervalAt(s, h.hour);
      if (!iv) continue;
      expect(iv.startHour <= h.hour && h.hour < iv.endHour).toBe(true);
      expect(iv.endHour - iv.startHour).toBe(iv.hours);
      expect(iv.members).toBeGreaterThan(0);
    }
  });
  it('Next rain keeps interval chances apart from hourly ones', () => {
    const n = nextRain(NOV30)!, p = n.periods.find(x => x.cls === 'possible')!;
    expect(p.hourly.every(x => x.p === null)).toBe(true);                    // model hours: no hourly chance
    expect(p.chances.map(c => [c.start, c.end])).toEqual([[7, 10], [10, 13], [13, 16]]);
    expect(p.chances.map(c => c.p)).toEqual([0.303, 0.451, 0.361]);
  });
  it('accessible descriptions name the period, its average, and its occurrence', () => {
    expect(periodNote(NOV30, 8)).toBe('forecast average for 7–10 PM; rain possible at some time in that period');
    expect(periodNote(NOV30, 3)).toBe('forecast average for 1–4 PM');                // a dry model period
    expect(periodNote(NOV30, 0)).toBeNull();                                          // a radar hour is hourly
  });
});

describe('two statistics, one evidence base (calc 0.29)', () => {
  it('one classification (Dec 28): hourly icons, Next rain and daily words all follow occurrence', () => {
    // 7–10 PM: rain possible at some time (occurrence 0.30), not on average. Before Dec 28 the icon stayed dry while
    // Next rain named possible rain; now every module reads the period's class (rainClass)
    expect(hourClass(NOV30, 8)).toBe('dry');
    expect(periodClass(NOV30, 8)).toBe('possible');
    expect(hourlyIcon(NOV30, 8, 'overcast')).toBe('possible-rain');
    // occurrence is never below the average: wherever the hour has rain, its period has at least as much
    const rank = { unknown: -1, dry: 0, possible: 1, light: 2, moderate: 3, heavy: 4 } as const;
    for (const s of ALL) for (let h = 0; h < 72; h++)
      if (hourClass(s, h) !== 'unknown') expect(rank[periodClass(s, h)]).toBeGreaterThanOrEqual(Math.min(rank[hourClass(s, h)], 2));
  });
  it('intervals carry both classes, and the hour state is the average one', () => {
    for (const s of ALL) for (const h of s.rainSignals!.hours) {
      const iv = intervalAt(s, h.hour);
      if (!iv || h.primary !== 'ens') continue;
      expect(h.state).toBe(iv.averageClass);
      expect(h.occurrence).toBe(iv.occurrenceClass);
    }
  });
  it('pHeavy says what it is, and heavyRuns counts the same statistic', () => {
    const e = NOV30.evidence!;
    const k = e.heavyBasis!.findIndex(b => b === 'interval average');
    expect(k).toBeGreaterThanOrEqual(0);
    const [n0, n] = e.heavyRuns![k]!;
    expect(n0 / n).toBeCloseTo(e.pHeavy[k] ?? 0, 2);
  });
});

describe('Nov 30 12:08 PM runs, corrected', () => {
  it('Next rain is a window, and the dry stretch claims no onset far ahead', () => {
    const n = nextRain(NOV30)!, h = headline(NOV30, n)!;
    expect(h.text).toBe('Possible rain overnight');
    expect(h.summary).toBe('Between 7 PM and 4 AM · About 0.01″');
    expect(dryStretch(NOV30, n)).toBe('Dry from 4 AM tomorrow through Wednesday night');
  });
  it('Going outside: Usual clothes (no interval in the six hours reaches the threshold)', () => {
    const p = NOV30.protection![0];
    expect([p.pInside, p.pTouching, p.rainJacket]).toEqual([0.082, 0.246, null]);
    expect(goingOutside(NOV30)).toEqual({ level: 0, label: 'Usual clothes', detail: null });
  });
});

describe('Going outside: the six-hour window', () => {
  it('only a partly overlapping interval reaches the threshold: Rain jacket, timing uncertain, no onset', () => {
    const p = TOUCH.protection![0];
    expect(p.rainJacket).toBe('touching');
    expect(p.pInside).toBeLessThan(0.5); expect(p.pTouching).toBeGreaterThanOrEqual(0.5);
    expect(goingOutside(TOUCH)).toEqual({ level: 1, label: 'Rain jacket', detail: 'Timing uncertain', now: { level: 0, label: 'Usual clothes' } });
  });
  it('an hour later the period is inside the window: a window, never an onset from its boundary', () => {
    const a = ageCard(TOUCH, 1), p = a.protection!.find(x => x.fromHour === 1)!;
    expect(p.rainJacket).toBe('inside');
    expect(goingOutside(a)).toEqual({ level: 1, label: 'Rain jacket', detail: 'Sometime between 7 and 10 PM', now: { level: 0, label: 'Usual clothes' } });
  });
  it('several intervals together, none alone: Rain jacket with uncertain timing', () => {
    const p = UNION.protection![0];
    expect(p.rainJacket).toBe('inside');
    expect(goingOutside(UNION)).toEqual({ level: 1, label: 'Rain jacket', detail: 'Timing uncertain', now: { level: 0, label: 'Usual clothes' } });
  });
  it('a period that starts now: "Sometime before", no end time from its boundary', () => {
    expect(goingOutside(RADAR).detail).toBe('Sometime before 10 AM');
  });
  it('the decision horizon stays six hours', () => {
    for (const s of ALL) for (const p of s.protection ?? []) expect(p.toHour - p.fromHour).toBeLessThanOrEqual(6);
  });
});

describe('wording far ahead and for long windows', () => {
  it('a possible occurrence window far ahead is not an onset', () => {
    const h = headline(FAR, nextRain(FAR)!)!;
    expect(h.text).toBe('Possible rain, then light rain Tuesday afternoon to early Wednesday');
    expect(h.text).not.toMatch(/\bfrom\b/);
  });
  it('a long model window is named by where it starts and ends', () => {
    const h = headline(LONG, nextRain(LONG)!)!;
    // Dec 28: the event ends with its steady rain (1–7 PM); the occurrence-only rain after it is said separately,
    // never folded into one window from this afternoon to tomorrow afternoon
    expect(h.text).toBe('Light rain at times this afternoon');                       // model periods: at times (Dec 28 review)
    expect(h.summary).toBe('Between 1 and 7 PM · About 0.2″');
    expect(h.continues).toBe('Rain at times through tomorrow afternoon.');
  });
});

describe('the five persistent modules agree', () => {
  it('hourly icons, strips, Next rain, Looking ahead and Going outside agree: one classification (Dec 28)', () => {
    const ICON = { dry: 'overcast', possible: 'possible-rain', light: 'light-rain', moderate: 'moderate-rain', heavy: 'heavy-rain', unknown: 'unknown' } as const;
    for (const s of ALL) {
      for (let h = 0; h < 72; h++) {
        const c = hourClass(s, h), icon = hourlyIcon(s, h, 'overcast');
        expect(icon).toBe(ICON[hourDepiction(s, h)]);                 // drawn from the period's class (Dec 28 convention)
        // protection stays a separate decision: the hour's average rain is the gear rung's, as before
        if (c === 'light' || c === 'moderate' || c === 'heavy') expect(sevAt(s, h)).toBeGreaterThanOrEqual(1);
        // every model hour of one interval reads the same, by either statistic
        const iv = intervalAt(s, h);
        if (iv && s.rainSignals!.hours[h].primary === 'ens') for (let k = Math.max(iv.startHour, 0); k < Math.min(iv.endHour, 72); k++)
          if (s.rainSignals!.hours[k].primary === 'ens') { expect(hourClass(s, k)).toBe(c); expect(periodClass(s, k)).toBe(periodClass(s, h)); }
      }
      const n = nextRain(s)!, hl = headline(s, n);
      if (hl) for (let h = Math.ceil(hl.start); h < hl.end; h++) expect(periodClass(s, h)).not.toBe('dry');
      const days = fiveDays(s)!;
      expect(days.length).toBe(5);
      for (const d of days) if (d.description.startsWith('Rain')) expect(d.segs.some(g => g.kind !== 'dry' && g.kind !== 'past') || d.description.includes('at times')).toBe(true);
      const g = goingOutside(s);
      if (g.level === 2) expect(Math.max(...[0, 1, 2, 3, 4, 5].map(h => sevAt(s, h)))).toBeGreaterThanOrEqual(2);
    }
  });
  it('daily amounts are unchanged by the correction', () => {
    for (const k of ['2026-11-30T2008Z', '2026-11-24T2307Z', '2026-11-29T1111Z']) {
      const b = card(`before_${k}`), a = card(`replay_${k}`);
      expect(a.days.map(d => d.rainIn)).toEqual(b.days.map(d => d.rainIn));
    }
  });
});

describe('rain under way in a model period', () => {
  it('ends "by" the end of the period, never "until" it', () => {
    const s = structuredClone(NOV30);
    s.rainSignals!.hours[0] = { ...s.rainSignals!.hours[0], state: 'possible', primary: 'ens', signals: { ensemble: { interval: 0 } } };
    const h = headline(s, nextRain(s)!)!;
    expect(h.text).toBe('Possible rain ending by 1 PM');
  });
});

describe('live forecast, Mon Nov 30 8:01 PM (tools/native_live_check.py)', () => {
  const LIVE = card('live_20261201T0401Z');
  it('Next rain: rain likely at some time in the 10 PM–4 AM periods, worded as a window', () => {
    const h = headline(LIVE, nextRain(LIVE)!)!;
    expect([h.text, h.summary]).toEqual(['Light rain at times overnight', 'Between 10 PM and 4 AM · About 0.03″']);
  });
  it('the two statistics still differ underneath (average possible, occurrence likely); the icons show occurrence (Dec 28)', () => {
    expect([2, 3, 4].map(h => hourClass(LIVE, h))).toEqual(['possible', 'possible', 'possible']);
    expect([2, 3, 4].map(h => periodClass(LIVE, h))).toEqual(['light', 'light', 'light']);
  });
  it('Going outside: Rain jacket from a period inside the window, with more past its end: a bound, not an onset', () => {
    expect(LIVE.protection![0].rainJacket).toBe('inside');
    expect(goingOutside(LIVE)).toEqual({ level: 1, label: 'Rain jacket', detail: 'Sometime after 10 PM', now: { level: 0, label: 'Usual clothes' } });
  });
});

describe('targeted heat and flood fixtures (tests/test_native.py builders)', () => {
  const HEAT = card('synthetic_heat_occurrence'), FLOOD = card('synthetic_flood_occurrence');
  it('heat: occurrence-only rain neither displaces heat guidance nor makes a gear hour', () => {
    expect(HEAT.hazard).toBe('heat');
    // no hour reaches measurable on average (the gear's statistic); on heat cards the timeline carries heat levels
    expect(Array.from({ length: 72 }, (_, h) => hourClass(HEAT, h)).some(c => c === 'light' || c === 'moderate' || c === 'heavy')).toBe(false);
    expect(Array.from({ length: 72 }, (_, h) => periodClass(HEAT, h))).toContain('light');   // rain likely at some time
    expect(goingOutside(HEAT).level).toBe(0);                         // heat 1 without an alert: usual clothes, as before
    expect(nextRain(HEAT)).toBeNull();                                // Next rain stays off on heat cards, as before
  });
  it('flood: the storm rungs and timeline follow the average rate; occurrence-only rain after it is not a rung', () => {
    expect([7, 8, 9].map(h => sevAt(FLOOD, h))).toEqual([0, 0, 0]);
    expect([7, 8, 9].map(h => periodClass(FLOOD, h))).toEqual(['light', 'light', 'light']);
    expect(sevAt(FLOOD, 5)).toBeGreaterThanOrEqual(2);
    expect(FLOOD.evidence!.heavyBasis![5]).toBe('interval average');
  });
});
