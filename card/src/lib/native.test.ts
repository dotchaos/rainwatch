/**
 * Native-resolution correction (Nov 30): interval figures stay with their intervals, model periods are worded as
 * windows, Going outside reads the six-hour window evidence, and the five persistent modules agree. Fixtures are cards
 * rebuilt from archived runs with the corrected engine (tools/native_replay.py; tests/golden/native).
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { Scenario } from '../types';
import { ageCard, coarseAt, fiveDays, hourClass, hourlyIcon, intervalAt, sevAt } from './derive';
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
  it('accessible descriptions name the period, not the hour', () => {
    expect(periodNote(NOV30, 8)).toBe('rain possible at some time 7–10 PM');
    expect(periodNote(NOV30, 3)).toBeNull();                                  // dry
    expect(periodNote(NOV30, 0)).toBeNull();                                  // a radar hour is hourly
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
    expect(goingOutside(TOUCH)).toEqual({ level: 1, label: 'Rain jacket', detail: 'Timing uncertain' });
  });
  it('an hour later the interval is inside the window and the timing is the usual one', () => {
    const a = ageCard(TOUCH, 1), p = a.protection!.find(x => x.fromHour === 1)!;
    expect(p.rainJacket).toBe('inside');
    expect(goingOutside(a).label).toBe('Rain jacket');
    expect(goingOutside(a).detail).toMatch(/^From \d+ (AM|PM) today$/);
  });
  it('several intervals together, none alone: Rain jacket with uncertain timing', () => {
    const p = UNION.protection![0];
    expect(p.rainJacket).toBe('inside');
    expect(goingOutside(UNION)).toEqual({ level: 1, label: 'Rain jacket', detail: 'Timing uncertain' });
  });
  it('no end time from the end of a model period', () => {
    expect(goingOutside(RADAR).detail).toBe('From 9 AM today');                // was "9–10 AM today"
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
    expect(h.text).toBe('Light rain this afternoon to tomorrow afternoon');
    expect(h.summary).toBe('Between 1 PM and 4 PM Mon · About 0.3″');
  });
});

describe('the five persistent modules agree', () => {
  it('hourly icons, Next rain, Looking ahead and Going outside read the same classes', () => {
    for (const s of ALL) {
      for (let h = 0; h < 72; h++) {
        const c = hourClass(s, h), icon = hourlyIcon(s, h, 'overcast');
        expect(icon).toBe(c === 'dry' ? 'overcast' : c === 'possible' ? 'possible-rain' : c === 'heavy' ? 'heavy-rain' : c === 'unknown' ? 'unknown' : 'rain');
        // a measurable hour is the first gear rung; a model hour's class is its whole interval's
        if (c === 'light' || c === 'moderate' || c === 'heavy') expect(sevAt(s, h)).toBeGreaterThanOrEqual(1);
        const iv = intervalAt(s, h);
        if (iv && coarseAt(s, h)) for (let k = Math.max(iv.startHour, 0); k < Math.min(iv.endHour, 72); k++)
          if (s.rainSignals!.hours[k].primary === 'ens') expect(hourClass(s, k) === 'dry').toBe(c === 'dry');
      }
      const n = nextRain(s)!, hl = headline(s, n);
      if (hl) for (let h = Math.ceil(hl.start); h < hl.end; h++) expect(hourClass(s, h)).not.toBe('dry');
      const days = fiveDays(s)!;
      expect(days.length).toBe(5);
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

describe('live forecast, Mon Nov 30 6:42 PM (tools/native_live_check.py)', () => {
  const LIVE = card('live_20261201T0242Z');
  it('a radar-led hour whose state comes from a model period takes the period’s wording', () => {
    expect(coarseAt(LIVE, 1)).toBe(true);                                     // 7 PM: radar dry, 7–10 PM period possible
    expect(headline(LIVE, nextRain(LIVE)!)!.text).toBe('Possible rain between 7 and 10 PM · Light rain between 10 PM and 4 AM');
  });
  it('Going outside: only the partly overlapping 10 PM–1 AM period reaches the threshold', () => {
    const p = LIVE.protection![0];
    expect([p.pInside, p.pTouching, p.rainJacket]).toEqual([0.459, 0.713, 'touching']);
    expect(goingOutside(LIVE)).toEqual({ level: 1, label: 'Rain jacket', detail: 'Timing uncertain' });
  });
});
