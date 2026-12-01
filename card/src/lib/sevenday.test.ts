/**
 * Seven-day coverage (PR #54): Looking ahead shows seven future local days (`stripDays` 8: today, hidden on the card,
 * and seven more); Next rain searches seven local days from today (`nextRainDays` 7). The hourly forecast (72 h),
 * Going outside (6 h) and hazard horizons do not change. Fixtures: tests/test_seven_day.py builders.
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { Scenario } from '../types';
import { fiveDays, nextRainEnd, stripDayCount, stripEnd } from './derive';
import { validateScenario } from './rules';
import { coverageEnd, dryStatement, headline, nextRain } from './nextrain';
import { goingOutside } from './today';

const card = (f: string) => JSON.parse(readFileSync(new URL(`../../../tests/golden/seven/${f}.json`, import.meta.url), 'utf8')) as Scenario;
const RAIN7 = card('rain_day7'), RAIN6 = card('rain_day6'), REDUCED = card('reduced_coverage'), INCOMPLETE = card('incomplete_final_day'), DRY = card('dry_week');
const ALL = [RAIN7, RAIN6, REDUCED, INCOMPLETE, DRY];
const FUTURE = ['Tomorrow', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday', 'Monday'];

describe('seven future days', () => {
  it('cards carry stripDays 8 and nextRainDays 7, and pass the card rules', () => {
    for (const s of ALL) { expect([stripDayCount(s), s.nextRainDays]).toEqual([8, 7]); expect(validateScenario(s)).toEqual([]); }
  });
  it('Looking ahead: seven future day rows, Tomorrow through Monday (Today stays hidden)', () => {
    const rows = fiveDays(RAIN7)!;
    expect(rows.map(r => r.label)).toEqual(['Today', ...FUTURE]);
    expect(rows[7].total.text).toBe('~0.3"');
    expect(rows[7].description).toMatch(/^Rain/);
  });
  it('Next rain searches seven local days: rain on the sixth future day is found', () => {
    expect(coverageEnd(RAIN6)).toBe(nextRainEnd(RAIN6));
    expect(nextRainEnd(RAIN6)).toBe(stripEnd(RAIN6) - 24);
    expect(headline(RAIN6, nextRain(RAIN6)!)!.text).toBe('Light rain Sunday morning');
  });
  it('rain on the seventh future day shows in Looking ahead, past Next rain’s seven-day search', () => {
    expect(dryStatement(RAIN7, nextRain(RAIN7)!)).toEqual({ text: 'Dry through Sunday', note: null });
  });
  it('a dry week reads "Dry through Sunday" at the end of the search', () => {
    expect(dryStatement(DRY, nextRain(DRY)!)).toEqual({ text: 'Dry through Sunday', note: null });
  });
  it('an incomplete final day is never dry: no amount, and its missing hours are named', () => {
    const r = fiveDays(INCOMPLETE)![7];
    expect(INCOMPLETE.days[7].description).toBe('Rain forecast incomplete');
    expect(INCOMPLETE.days[7].rainIn).toBeUndefined();
    expect(r.total.text).not.toMatch(/Dry/);
    expect(dryStatement(INCOMPLETE, nextRain(INCOMPLETE)!)).toEqual({ text: 'Dry through Sunday', note: null });
  });
  it('ECMWF past its run’s documented end: reduced coverage on the day, which keeps its forecast', () => {
    const mon = REDUCED.days[7];
    expect(mon.coverage).toEqual({ models: ['GFS', 'ICON'], runs: 5, configuredModels: 3, reducedCoverage: true });
    expect(mon.rainIn).toBe(0.3);
    expect(REDUCED.unknownHours ?? []).toEqual([]);
  });
  it('the hourly, protection and hazard horizons are unchanged', () => {
    for (const s of ALL) {
      expect(Math.max(0, ...(s.timeline?.intervals ?? []).map(x => x.endHour))).toBeLessThanOrEqual(72);
      expect(goingOutside(s).level).toBe(0);
      expect(s.hazard).toBe('none');
    }
  });
});
