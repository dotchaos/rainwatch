/**
 * Seven-day coverage: Looking ahead and Next rain run through the seventh local day (`stripDays: 7`); the hourly
 * forecast (72 h), Going outside (6 h) and hazard horizons do not change. Fixtures: tests/test_seven_day.py builders.
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { Scenario } from '../types';
import { fiveDays, stripDayCount, stripEnd } from './derive';
import { validateScenario } from './rules';
import { coverageEnd, dryStatement, headline, nextRain } from './nextrain';
import { goingOutside } from './today';

const card = (f: string) => JSON.parse(readFileSync(new URL(`../../../tests/golden/seven/${f}.json`, import.meta.url), 'utf8')) as Scenario;
const RAIN7 = card('rain_day7'), REDUCED = card('reduced_coverage'), INCOMPLETE = card('incomplete_final_day'), DRY = card('dry_week');
const ALL = [RAIN7, REDUCED, INCOMPLETE, DRY];

describe('seven local days', () => {
  it('cards carry stripDays 7 and pass the card rules', () => {
    for (const s of ALL) { expect(stripDayCount(s)).toBe(7); expect(validateScenario(s)).toEqual([]); }
  });
  it('Looking ahead: seven day rows through Sunday (Today hidden on the card, as before)', () => {
    const rows = fiveDays(RAIN7)!;
    expect(rows.map(r => r.label)).toEqual(['Today', 'Tomorrow', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']);
    expect(rows[6].total.text).toBe('~0.3"');
    expect(rows[6].description).toMatch(/^Rain/);
  });
  it('Next rain reaches the seventh day, worded as parts of a day', () => {
    expect(coverageEnd(RAIN7)).toBe(stripEnd(RAIN7));
    const h = headline(RAIN7, nextRain(RAIN7)!)!;
    expect(h.text).toBe('Light rain Sunday morning');
    expect(h.summary).toBe('About 0.3″');
  });
  it('a dry week reads "Dry through Sunday", at the normal end of coverage', () => {
    const n = nextRain(DRY)!;
    expect(dryStatement(DRY, n)).toEqual({ text: 'Dry through Sunday', note: null });
  });
  it('an incomplete final day is never dry: the statement stops where the forecast does', () => {
    const d = dryStatement(INCOMPLETE, nextRain(INCOMPLETE)!);
    expect(d.text).toBe('Dry through Sun 9 PM');                    // the last forecast hour (existing wording)
    expect(d.note).toBe('Forecast data is missing after that.');
    expect(fiveDays(INCOMPLETE)![6].total.text).not.toMatch(/Dry/);
  });
  it('reduced coverage is recorded on the day, and the day keeps its forecast', () => {
    const sun = REDUCED.days[6];
    expect(sun.coverage).toEqual({ models: ['GFS'], runs: 3, configuredModels: 2, reducedCoverage: true });
    expect(sun.rainIn).toBe(0.3);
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
