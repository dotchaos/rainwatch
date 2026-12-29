/**
 * Signal audit (Dec 29): engine signals the blocks had stopped stating, the shared intensity rules, and Next event
 * eligibility. Fixtures are archived forecasts rebuilt by tools/native_replay.py (with the archived HRRR runs, so the
 * engine's peak check runs as it does live); NWS alerts are not archived, so the wind products below are added here.
 */
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import type { Scenario } from '../types';
import { credibleBurst, eventHero, intensityAt, rateClass } from './derive';
import { nextEvent, todayBlock, underwayUntil } from './blocks';
import { nextRain } from './nextrain';

const card = (f: string) => JSON.parse(readFileSync(new URL(`../../../tests/golden/signal-audit/${f}.json`, import.meta.url), 'utf8')) as Scenario;
const at = (s: Scenario) => Date.parse(s.provenance!.generated!);
const today = (s: Scenario) => todayBlock(s, at(s), null).text.join(' ');
type Alert = NonNullable<NonNullable<Scenario['evidence']>['alerts']>[number];
const wind = (startHour: number, endHour: number, onsetText: string): Alert =>
  ({ event: 'High Wind Warning', startHour, endHour, flood: false, onsetText, endsText: '4 AM Wed' });
const withAlert = (s: Scenario, a: Alert): Scenario => ({ ...s, evidence: { ...s.evidence!, alerts: [...(s.evidence?.alerts ?? []), a] } });

describe('credible bursts: the engine peak check, stated again (lost with the retired hero)', () => {
  it('Dec 29 9 AM: the families agree on .20–.30" around 6 PM; Today states it inside the heavy window, as a possibility', () => {
    const s = card('2026-12-29T1709');
    expect(credibleBurst(s, 0, 24)).toMatchObject({ lo: 0.2, hi: 0.3, hour: 9, heavy: true });
    expect(today(s)).toBe('Rain now, heaviest around 4–7 PM (heavy), possibly up to about .20–.30" an hour around 6 PM, '
      + 'continuing at times into tonight. Timing of dry breaks today is uncertain.');
  });
  it('Dec 26 5 AM: the burst ahead of the rain, between the two families\' hours', () => {
    expect(today(card('2026-12-26T1304'))).toBe('Rain developing between 7 and 10 AM, heaviest around 10 AM–1 PM (heavy), '
      + 'possibly up to about .20–.25" an hour between 11 AM and noon, easing this afternoon.');
  });
  it('a burst outside a window named heavy is its own clause: "heavy bursts possible" (moderate sustained rain)', () => {
    const s = card('2026-12-29T1709');
    const m: Scenario = { ...s, rainHours: s.rainHours!.map(r => r.intensity === 3 ? { ...r, intensity: 2 } : r) };
    expect(today(m)).toContain('heaviest around 4–7 PM (moderate), heavy bursts possible, up to about .20–.30" an hour around 6 PM');
  });
  it('a burst below the heavy rate is not called heavy; no burst, no clause', () => {
    const s = card('2026-12-29T1709');
    expect(today({ ...s, peakRate: { ...s.peakRate!, lo: 0.15, hi: 0.25 } })).toContain('possibly up to about .15–.25" an hour');
    const m: Scenario = { ...s, rainHours: s.rainHours!.map(r => r.intensity === 3 ? { ...r, intensity: 2 } : r), peakRate: { ...s.peakRate!, lo: 0.15, hi: 0.25 } };
    expect(today(m)).toContain('(moderate), bursts possible, up to about .15–.25" an hour');
    expect(today({ ...s, peakRate: undefined })).not.toMatch(/an hour|burst/);
  });
  it('a burst beyond today is not put in Today', () => {
    const s = card('2026-12-29T1709');
    expect(today({ ...s, peakRate: { ...s.peakRate!, hour: 30, hourEnd: 30 } })).not.toMatch(/an hour|burst/);
  });
  it('the storm sentence (Next event) and Today word the rate from one function', () => {
    const s = card('2026-12-28T1700'), e = eventHero(s);
    expect(e?.sentence ?? '').not.toMatch(/an hour/);            // no agreed peak on that card: none stated anywhere
  });
});

describe('sustained intensity: one rule for every block', () => {
  it('model-period hours keep the engine\'s hourly shape, not the period average (archive: Dec 26 heavy hours placed 6–13 h ahead)', () => {
    const s = card('2026-12-26T1304');
    const b = s.rainBlocks!.find(x => x.startHour <= 6 && 6 < x.endHour)!;
    expect(b.res).toBe(3);
    expect(rateClass(b.in / b.res)).toBe(2);                      // the period averages moderate…
    expect(intensityAt(s, 6)).toBe(3);                            // …and its heavy hour is kept
  });
  it('the scale: light under .10, moderate to .20, heavy from .20 (the card\'s stated legend)', () => {
    expect([0.005, 0.05, 0.1, 0.19, 0.2].map(rateClass)).toEqual([0, 1, 2, 2, 3]);
  });
});

describe('Next event: alerts about weather already underway', () => {
  it('a wind warning beginning inside the storm raining now is not a next event (it stays in Official alerts)', () => {
    const s = card('2026-12-29T1709');
    expect(underwayUntil(nextRain(s, at(s)))).toBeGreaterThan(24);
    expect(nextEvent(withAlert(s, wind(4, 20, '1 PM')), at(s))).toBeNull();
  });
  it('a wind warning with no wet weather underway is a next event, even when rain is coming first', () => {
    const s = card('2026-12-26T1304');
    expect(underwayUntil(nextRain(s, at(s)))).toBeNull();
    expect(nextEvent(withAlert(s, wind(4, 20, '9 AM')), at(s))?.title).toBe('Strong wind from 9 AM');
  });
  it('a wind warning after the current wet spell ends is a distinct hazard and stays', () => {
    const s = card('2026-12-29T1709'), n = nextRain(s, at(s))!;
    // the same card with the rain ending at 4 PM and dry after it
    const dry: Scenario = { ...s, rainSignals: { ...s.rainSignals!, hours: s.rainSignals!.hours.map(h => h.hour >= 7
      ? { ...h, state: 'dry', occurrence: 'dry' } : h) }, rainHours: s.rainHours!.filter(r => r.startHour < 7).map(r => ({ ...r, endHour: Math.min(r.endHour, 7) })) };
    const until = underwayUntil(nextRain(dry, at(dry)));
    expect(until).toBe(7);
    expect(n.periods.length).toBeGreaterThan(0);
    expect(nextEvent(withAlert(dry, wind(10, 20, '7 PM')), at(dry))?.title).toBe('Strong wind from 7 PM');
  });
});
