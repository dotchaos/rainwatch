/**
 * What the card says, as data, for the forecast archive (data/cards): the words the app renders and the gear rung per
 * hour of the graph. The same derivations as the card (derive.ts); nothing here is rendered or decided anew.
 */
import type { Scenario } from '../types';
import { heroNowNext, nowNext, storms } from './derive';
import { nextEvent, precautions, todayBlock } from './blocks';

export const GEAR_NAMES = ['none', 'Rain jacket', 'Rain boots', 'Sandbags'];

export function cardText(s: Scenario) {
  // headline and detail as shown (none on an ordinary rain day, Nov 30); the gear line keeps nowNext's for the scorecard
  const n = nowNext(s), hero = heroNowNext(s);
  const gear: number[] = Array(72).fill(0);
  // the blocks as rendered at the card's generation time (signal audit, Dec 29: the archive had kept only the retired
  // hero's headline, so what the card said in Going outside, Today and Next event was not recorded)
  const at = Date.parse(s.provenance?.generated ?? '');
  const t = todayBlock(s, at, null), e = nextEvent(s, at);
  for (const iv of s.timeline?.intervals ?? [])
    for (let h = Math.max(0, iv.startHour); h < Math.min(72, iv.endHour); h++) gear[h] = Math.max(gear[h], iv.severity);
  return {
    generated: s.provenance?.generated ?? null,
    hazard: s.hazard,
    headline: hero?.headline ?? null,
    detail: hero?.detail ?? null,
    action: n?.action?.text ?? null,          // the gear line with its window, e.g. "Rain boots · 6–9 PM"
    note: n?.note ?? null,
    upcoming: null,                           // the upcoming-event panel was removed (Nov 30); key kept for the archive
    goingOutside: precautions(s, null, at).map(p => p.text),
    today: [...t.text, t.amount].filter(Boolean).join(' ') || null,
    nextEvent: e ? [e.title, ...e.lines].join(' ') : null,
    gear,                                     // per graph hour; hour 0 = the hour the card was generated
    storms: storms(s).map(st => ({ start: st.start, end: st.end, rung: st.rung, heavy: st.heavy,
                                   peaks: st.peaks.map(p => [p.startHour, p.endHour]) })),
  };
}
