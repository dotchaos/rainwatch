import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { Scenario } from '../types';
import { scenarios } from '../data/scenarios';
import { cardText } from './cardtext';
import { heroNowNext, nowNext, ordinaryRainHero } from './derive';

describe('card text for the archive', () => {
  it('matches what the card renders, with gear per graph hour', () => {
    const live = JSON.parse(readFileSync(new URL('../../../tests/golden/live.json', import.meta.url), 'utf8')) as Scenario;
    const t = cardText(live);
    // the archive records what the hero shows: nothing on an ordinary rain day (Nov 30); the gear line is kept
    expect(t.headline).toBe(heroNowNext(live)?.headline ?? null);
    if (ordinaryRainHero(live)) expect(t.headline).toBeNull();
    expect(t.action).toBe(nowNext(live)!.action!.text);
    expect(t.gear).toHaveLength(72);
    for (const iv of live.timeline!.intervals) expect(t.gear[iv.startHour]).toBeGreaterThanOrEqual(iv.severity);
  });
  it('records the blocks as rendered (signal audit, Dec 29)', () => {
    const s = JSON.parse(readFileSync(new URL('../../../tests/golden/signal-audit/2026-12-29T1709.json', import.meta.url), 'utf8')) as Scenario;
    const t = cardText(s);
    expect(t.goingOutside).toEqual(['Take rain gear']);
    expect(t.today).toMatch(/^Rain now, heaviest around 4–7 PM \(heavy\), possibly up to about \.20–\.30" an hour around 6 PM/);
    expect(t.nextEvent).toBeNull();
  });
  it('works for every scenario fixture', () => {
    for (const s of scenarios) expect(cardText(s).gear).toHaveLength(72);
  });
});
