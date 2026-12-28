/**
 * Next rain acceptance fixtures (spec section 13). A and C are saved cards; B, D and E are synthetic edits of A's
 * engine fields, labelled as such; F ages A on a simulated device clock. Only the engine's own fields are edited
 * (hourly states, intensities, gear rungs, native intervals); nothing here is a new weather rule.
 */
import type { Scenario } from '../types';
import nov29 from '../../scenarios/nextrain/nov29-1144.json';
import nov24 from '../../scenarios/nextrain/nov24-reconstructed.json';
import dec28 from '../../scenarios/nextrain/dec28-0714.json';
import dec28am from '../../scenarios/nextrain/dec28-0900.json';
import { ageCard, elapsedHours } from './derive';
import { stormWedNight } from './cases';
import nov18 from '../../scenarios/near-term/nov18_storm_0014.json';
import type { Burst } from './nextrain';

type State = 'measurable' | 'possible' | 'dry' | 'unknown';
export const A = () => structuredClone(nov29) as unknown as Scenario;
/** Section 9: the uncertain-burst annotation, fixture only (4–5 PM on the Nov 29 card). */
export const A_BURST: Burst = { start: 5, end: 6 };
/** Generated 19:44:48Z = 11:44 AM PST. */
export const A_NOW = Date.parse('2026-11-29T19:44:48Z');

function synthetic(s: Scenario, id: string, title: string) {
  s.id = id; s.title = title;
  s.provenance = { type: 'illustrative', note: `Synthetic test fixture derived from the Nov 29 11:44 AM card: ${title}.`, generated: s.provenance.generated };
  return s;
}
function setStates(s: Scenario, states: Record<number, State>) {
  for (const h of s.rainSignals!.hours) if (states[h.hour]) h.state = states[h.hour];
}
const range = (a: number, b: number, v: State) => Object.fromEntries([...Array(b - a).keys()].map(i => [a + i, v])) as Record<number, State>;

/** B. Intermittent: three wet periods with dry breaks, a moderate hour, gear following the engine's rule shape. */
export function B(): Scenario {
  const s = synthetic(A(), 'nextrain-intermittent', 'intermittent rain with dry breaks');
  setStates(s, { ...range(0, 24, 'dry'), ...range(2, 4, 'measurable'), ...range(4, 6, 'dry'), ...range(6, 9, 'measurable'),
                 ...range(9, 11, 'possible'), ...range(11, 15, 'dry'), ...range(15, 17, 'measurable') });
  s.rainHours = [{ startHour: 2, endHour: 4, intensity: 1 }, { startHour: 6, endHour: 7, intensity: 1 },
                 { startHour: 7, endHour: 8, intensity: 2 }, { startHour: 8, endHour: 9, intensity: 1 }, { startHour: 15, endHour: 17, intensity: 1 }];
  s.timeline!.intervals = [
    { startHour: 2, endHour: 4, severity: 1, confidence: 'unknown', pattern: 'intermittent' },
    { startHour: 6, endHour: 7, severity: 1, confidence: 'unknown', pattern: 'intermittent' },
    { startHour: 7, endHour: 8, severity: 2, confidence: 'unknown', pattern: 'intermittent' },
    { startHour: 8, endHour: 9, severity: 1, confidence: 'unknown', pattern: 'intermittent' },
    { startHour: 15, endHour: 17, severity: 1, confidence: 'unknown', pattern: 'intermittent' },
  ];
  s.rainBlocks = [
    { startHour: 0, endHour: 1, in: 0, res: 1, src: 'radar' }, { startHour: 1, endHour: 2, in: 0, res: 1, src: 'radar' },
    { startHour: 2, endHour: 5, in: 0.06, res: 3, src: 'model' }, { startHour: 5, endHour: 8, in: 0.14, res: 3, src: 'model' },
    { startHour: 8, endHour: 11, in: 0.03, res: 3, src: 'model' }, { startHour: 11, endHour: 14, in: 0, res: 3, src: 'model' },
    { startHour: 14, endHour: 17, in: 0.05, res: 3, src: 'model' }, { startHour: 17, endHour: 20, in: 0, res: 3, src: 'model' },
    { startHour: 20, endHour: 23, in: 0, res: 3, src: 'model' }, { startHour: 23, endHour: 26, in: 0, res: 3, src: 'model' },
  ];
  delete s.rainTotals;
  return s;
}

/** C. Nov 24-type, reconstructed (see the fixture's provenance note). */
export const C = () => structuredClone(nov24) as unknown as Scenario;
export const C_NOW = Date.parse('2026-11-25T07:08:15Z');

/** D. Dry day: every hour dry, no gear, no rain amounts. */
export function D(): Scenario {
  const s = synthetic(A(), 'nextrain-dry', 'dry day');
  setStates(s, range(0, 72, 'dry'));
  s.hazard = 'none'; s.timeline!.intervals = []; s.rainHours = []; delete s.rainTotals;
  s.rainBlocks = s.rainBlocks!.map(b => ({ ...b, in: 0 }));
  s.rainSignals!.dryUntilHour = null;
  return s;
}

/** E. Missing data: hours 9 PM–1 AM have no forecast (state unknown, unknownHours), next to dry and possible hours. */
export function E(): Scenario {
  const s = synthetic(A(), 'nextrain-missing', 'missing data overnight');
  setStates(s, range(10, 14, 'unknown'));
  s.unknownHours = [{ startHour: 10, endHour: 14 }];
  return s;
}

/** F. Aging: A on a device clock `minutes` after its generation time, aged as the live card is (ageCard). */
export function F(minutes: number): { s: Scenario; nowMs: number } {
  const nowMs = A_NOW + minutes * 6e4, s0 = A();
  return { s: ageCard(s0, elapsedHours(s0, nowMs)), nowMs };
}

/** S. Storm review case: the archived Nov 18 12:51 AM card with the engine's hourly states exported for 12:14 AM
 *  (scenarios/near-term, the pairing near-term.test.ts already uses). Labelled; not a historical card as published. */
export const S = () => ({ ...stormWedNight(), rainSignals: nov18.rainSignals } as unknown as Scenario);

/** Dec 28 regression (prolonged wet pattern): the 7:14 AM PST forecast rebuilt from the archive, the nearest record to
 *  the 6:58 AM card it reproduces (see its provenance note). */
export const DEC28 = () => structuredClone(dec28) as unknown as Scenario;
export const DEC28_NOW = Date.parse('2026-12-28T15:14:00Z');
/** The 9:00 AM Dec 28 live card (rebuilt from the archived runs, with the live radar observation): observed light rain
 *  until 10 AM, an hour the nowcast leaves near zero, then model rain from 11 AM through Friday. */
export const DEC28_9AM = () => structuredClone(dec28am) as unknown as Scenario;
export const DEC28_9AM_NOW = Date.parse('2026-12-28T17:05:00Z');
