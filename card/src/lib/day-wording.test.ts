/**
 * Next rain day wording (Dec 1 2026): a window within one calendar day names the day once.
 *   "Light rain early Thursday to Thursday evening" → "Light rain Thursday, early morning to evening"
 * One part of a day stays concise ("Thursday morning"); a window across days keeps both days ("Thursday evening to
 * Friday morning"); near-term clock times, possible vs measurable wording, event selection and amounts are unchanged.
 * Golden cards: tests/golden/wording, built with the tests/test_native.py builders (Mon Nov 30 12:38 PM card; every
 * member of all three models wet over the stated UTC native steps).
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { Scenario } from '../types';
import { headline, nextRain, partWindow } from './nextrain';

const card = (f: string) => JSON.parse(readFileSync(new URL(`../../../tests/golden/wording/${f}.json`, import.meta.url), 'utf8')) as Scenario;
/** A card base only: the local start, as partWindow needs it (offsets are hours from the card's first hour). */
const at = (startDay: string, startHourLocal: number) => ({ startDay, startHourLocal } as Scenario);
const TUE_5PM = at('Tue', 17), TUE_5AM = at('Tue', 5);       // the Dec 1 production card; an early-morning card

describe('Next rain names a day once', () => {
  it('the production case: rain from Thursday\'s early hours to Thursday evening', () => {
    // Thu 1 AM = +32 h, Thu 10 PM = +53 h from Tue 5 PM
    expect(partWindow(TUE_5PM, 32, 53)).toBe('Thursday, early morning to evening');
  });
  it('any same-day window, any day, any parts', () => {
    expect(partWindow(TUE_5PM, 37, 53)).toBe('Thursday, morning to evening');               // Thu 6 AM–10 PM
    expect(partWindow(TUE_5PM, 43, 55)).toBe('Thursday, afternoon to night');               // Thu noon–midnight
    expect(partWindow(TUE_5PM, 80, 101)).toBe('Saturday, early morning to evening');       // Sat 1 AM–10 PM
    expect(partWindow(TUE_5PM, 13, 28)).toBe('tomorrow, morning to evening');              // Wed 6 AM–9 PM
    expect(partWindow(TUE_5AM, 1, 17)).toBe('today, morning to evening');                  // Tue 6 AM–10 PM
  });
  it('one part of a day stays concise', () => {
    expect(partWindow(TUE_5PM, 37, 43)).toBe('Thursday morning');
    expect(partWindow(TUE_5PM, 13, 19)).toBe('tomorrow morning');
    const h = headline(card('thursday_morning'), nextRain(card('thursday_morning'))!)!;
    expect(h.text).toBe('Light rain Thursday morning');
  });
  it('a short window keeps its main part (unchanged)', () => {
    expect(partWindow(TUE_5PM, 40, 46)).toBe('Thursday morning');                          // Thu 9 AM–3 PM: 3 h each, tie to the earlier
  });
  it('across days, both days stay', () => {
    expect(partWindow(TUE_5PM, 49, 65)).toBe('Thursday evening to Friday morning');        // Thu 6 PM–Fri 10 AM
    expect(partWindow(TUE_5PM, 49, 59)).toBe('Thursday evening to early Friday');          // Thu 6 PM–Fri 4 AM
    expect(partWindow(TUE_5PM, 2, 28)).toBe('this evening to tomorrow evening');         // Tue 7 PM–Wed 9 PM
    const h = headline(card('thursday_to_friday'), nextRain(card('thursday_to_friday'))!)!;
    expect(h.text).toBe('Light rain Thursday afternoon to Friday morning');
  });
  it('"tonight" and "overnight" already name their night and are kept', () => {
    expect(partWindow(TUE_5AM, 7, 18)).toBe('this afternoon to tonight');                  // Tue noon–11 PM
    expect(partWindow(TUE_5PM, 8, 28)).toBe('overnight to tomorrow evening');              // Wed 1 AM–9 PM
  });
  it('on a card: the same-day event reads "Thursday, morning to evening"; amount and window unchanged', () => {
    const s = card('thursday_same_day'), n = nextRain(s)!, h = headline(s, n)!;
    expect(h.text).toBe('Light rain Thursday, morning to evening');
    expect(h.summary).toBe('About 0.2″');
    expect([h.start, h.end]).toEqual([70, 82]);                                            // Thu 10 AM–10 PM, as before
    expect(h.cls).toBe('light');
  });
});
