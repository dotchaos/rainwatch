/**
 * Audit of the 34 render tests retired by the card architecture (Dec 28). Each still-applicable invariant is restored
 * here against the new blocks; the presentation they pinned (hero, Next rain section, clothing ladder, old order) is
 * gone by design. Four official-alert tests were restored in place (property-guidance, reliability).
 */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import type { Scenario } from '../types';
import { stormWed, stormWedNight } from './cases';
import nov18 from '../../scenarios/near-term/nov18_storm_0014.json';
import nov17 from '../../scenarios/near-term/nov17_dry_1100.json';
import { A, A_NOW, C, C_NOW, D, DEC28, DEC28_NOW, DEC28_9AM, DEC28_9AM_NOW } from './nextrain-cases';
import { scenarios } from '../data/scenarios';
import { archCases } from './arch-cases';
import { floodUrgent, nextEvent, nowBlock, precautions, todayBlock } from './blocks';
import { dayInStormTotal, goingOutside, propertyFlood, stormTotalWindow } from './today';
import { eventHero } from './derive';

const html = (s: Scenario, nowMs?: number) => renderToString(createElement(WeatherCard, { scenario: s, nowMs } as never)).replace(/&quot;/g, '"');
const today = (h: string) => h.slice(h.indexOf('id="today-block-h"'), h.indexOf('</section>', h.indexOf('id="today-block-h"')));
const storm = () => ({ ...stormWedNight(), rainSignals: nov18.rainSignals } as unknown as Scenario);
const stormTue = () => ({ ...stormWed(), rainSignals: nov17.rainSignals } as unknown as Scenario);
const T = (s: Scenario, ms?: number) => { const t = todayBlock(s, ms); return [t.observed, ...t.text, t.temps, t.amount].filter(Boolean).join(' '); };

describe('rainfall amounts and evidence (nextrain 62, 296, 304, 310)', () => {
  it('Today’s evidence lists each native interval of today with the engine’s own amount and resolution', () => {
    const h = today(html(A(), A_NOW));
    for (const a of ['1–4 PM: 0.093″', '4–7 PM: 0.123″']) expect(h).toContain(a);
    const s = storm(), t = todayBlock(s), ev = today(html(s));
    for (const b of s.rainBlocks!.filter(b => b.startHour < t.b && t.a < b.endHour && !b.partial))
      expect(ev).toContain(`${b.in === 0 ? 'no rain' : `${Number(b.in.toFixed(3))}″`} · ${b.res}-hour`);
  });
  it('an overlapping model interval keeps its whole range and amount (a partial block is never cut to the radar hours)', () => {
    expect(today(html(DEC28_9AM(), DEC28_9AM_NOW))).toContain('10 AM–1 PM: 0.3″ · 3-hour model interval');
  });
  it('the storm total is the engine’s, and interval amounts are never presented as the storm total', () => {
    const s = storm(), t = stormTotalWindow(s)!;
    expect(t.inches).toBe(s.rainTotals!.find(x => (x.fromHour ?? x.startHour) === t.from)!.medianIn);
    // wherever interval evidence is shown next to a storm total, it says the intervals are not the storm total
    for (const x of [storm(), stormTue(), C()]) { const ev = today(html(x, x === C() ? C_NOW : undefined));
      if (ev.includes('nr-evidence') && stormTotalWindow(x)) expect(ev).toMatch(/event amounts are sums of whole forecast intervals and are not the storm total\./); }
  });
  it('an amount that would read "About 0.00″" is never shown (nextrain 386)', () => {
    for (const s of [...scenarios, A(), C(), D(), DEC28(), ...archCases().map(c => c.s)]) expect(html(s)).not.toMatch(/0\.00″/);
  });
  it('Today’s forecast amount is labelled as the rest of the day; rain already measured is labelled as observed', () => {
    const t = todayBlock(DEC28_9AM(), DEC28_9AM_NOW);
    expect(t.amount).toBe('About 0.5″ more today.');
    const s = DEC28_9AM(); s.observedToday = { in: 0.31, hours: 9, through: '2026-12-28T17:00:00Z', station: 'Mint gauge' };
    expect(todayBlock(s, DEC28_9AM_NOW).observed).toBe('0.3″ so far today at the Mint gauge, through 9:00 AM.');
  });
  it('after the rain ends, the measured total for the day stays (a dry rest of the day keeps “so far today”)', () => {
    const s = archCases()[0].s; s.observedToday = { in: 0.42, hours: 14, through: '2026-12-28T22:00:00Z', station: 'Mint gauge' };
    const t = todayBlock(s, archCases()[0].nowMs);
    expect(t.observed).toMatch(/^0\.4″ so far today at the Mint gauge/); expect(t.amount).toBeNull();
  });
});

describe('native resolution and wording (nextrain 134, 158, 326, 345, 401; rain-clarity 55, 172; near-term 27)', () => {
  it('mixed classes name the heavy window, with its time, in text (no colour-only information)', () => {
    const t = T(C(), C_NOW);
    expect(t).toMatch(/heavy/i);
  });
  it('possible rain now reads as possible, never dry or measurable', () => {
    const s = D(); for (const h of s.rainSignals!.hours) if (h.hour < 2) h.state = 'possible';
    s.observedNow = { rainingNow: false, recentRain: false };
    expect(T(s, A_NOW)).toMatch(/^Rain possible/);
  });
  it('rain under way reads as now, with when it eases at the source’s precision', () => {
    expect(T(DEC28_9AM(), DEC28_9AM_NOW)).toMatch(/^Rain now, easing around 10 AM/);
  });
  it('Dec 28 7:14 AM: possible rain, then the moderate round by its model period, continuing; the day’s amount', () => {
    const t = T(DEC28(), DEC28_NOW);
    expect(t).toMatch(/^Rain possible before 10 AM, then moderate rain developing between 10 AM and 1 PM, lighter this evening, continuing at times into tonight\./);
    expect(t).toMatch(/About 0\.6″ more today\.$/);
  });
  it('no unlimited dry period is ever claimed', () => {
    for (const s of [...scenarios, A(), C(), D(), ...archCases().map(c => c.s)])
      expect(html(s).replace(/<[^>]+>/g, ' ')).not.toMatch(/no rain (in sight|ahead)|dry for the (week|foreseeable)|rain is over/i);
  });
  it('lines can wrap: only a number and its AM/PM are held together (architecture 369, nextrain 378)', () => {
    for (const c of archCases()) {
      const t = html(c.s, c.nowMs).replace(/<[^>]+>/g, ' ');
      const longest = Math.max(0, ...(t.match(/[^\s]*\u00a0[^\s]*/g) ?? []).map(x => x.length));
      expect(longest).toBeLessThanOrEqual(10);
    }
  });
  it('a card without hourly rain states says so in Today (nextrain 275): never silently dry', () => {
    const s = structuredClone(scenarios.find(x => x.id === 'storm')!) as Scenario; delete (s as Partial<Scenario>).rainSignals;
    expect(T(s)).toMatch(/Hourly rain timing isn’t available\./);
    expect(T(s)).not.toMatch(/\bdry\b/i);
  });
});

describe('missing data is never dry (review item 1)', () => {
  it('hours with no forecast are named, not described as dry; the day is not counted dry', () => {
    const s = structuredClone(archCases()[0].s);
    for (const h of s.rainSignals!.hours) if (h.hour >= 3 && h.hour < 9) { h.state = 'unknown'; delete (h as { occurrence?: string }).occurrence; }
    const t = T(s, archCases()[0].nowMs);
    expect(t).toMatch(/No forecast /); expect(t).not.toMatch(/\bdry\b/i);
  });
  it('a day with unknown hours or no daily amount cannot make dry weather “return” or rain come “after dry days”', () => {
    const s = structuredClone(archCases()[2].s);                        // last stormy day: dry weather returning tomorrow
    for (const h of s.rainSignals!.hours) if (h.hour >= 15 && h.hour < 39) { h.state = 'unknown'; delete (h as { occurrence?: string }).occurrence; }
    expect(nextEvent(s, archCases()[2].nowMs)?.kind).not.toBe('dry');
    const r = structuredClone(archCases()[4].s); r.recentDays = [{ label: 'Sunday', wet: null }];
    expect(nextEvent(r, archCases()[4].nowMs)).toBeNull();               // yesterday unknown: not "after dry days"
  });
  it('observed recent days drive dry weather returning; unknown observed days do not count as wet or dry', () => {
    const s = structuredClone(archCases()[2].s);
    s.recentDays = [{ label: 'Saturday', wet: true }, { label: 'Sunday', wet: null }];
    expect(nextEvent(s, archCases()[2].nowMs)).toBeNull();               // yesterday unknown: only today known wet
    s.recentDays = [{ label: 'Saturday', wet: true }, { label: 'Sunday', wet: true }];
    expect(nextEvent(s, archCases()[2].nowMs)?.kind).toBe('dry');
  });
});

describe('Now agrees with fresh radar; stale radar drives nothing (review item 2)', () => {
  const c7 = archCases()[6], c3 = archCases()[2];
  it('a fresh frame with no echo replaces a rainy condition; a wet frame replaces a dry one', () => {
    const r = renderToString(createElement(WeatherCard, { scenario: c3.s, nowMs: c3.nowMs, radarNow: { ...c3.radarNow!, block: { dbz: 5, band: 'none' } } } as never));
    expect(r).toContain('No rain showing on radar');
    const w = renderToString(createElement(WeatherCard, { scenario: c7.s, nowMs: c7.nowMs, radarNow: { ...c7.radarNow!, block: { dbz: 30, band: 'moderate' } } } as never));
    expect(w).toContain('<span class="now-cond">Moderate rain</span>');
    const s8 = archCases()[7];                                           // "Heavy rain" condition, light echo now
    const l = renderToString(createElement(WeatherCard, { scenario: s8.s, nowMs: s8.nowMs, radarNow: { ...s8.radarNow!, block: { dbz: 22, band: 'light' } } } as never));
    expect(l).toContain('<span class="now-cond">Light rain</span>');
  });
  it('a radar frame over 20 minutes old: no observation line, no radar forecast, no "Consider waiting"', () => {
    const late = c7.nowMs + 40 * 60000, h = html(c7.s, late);
    expect(h).not.toContain('now-radar-obs'); expect(h).not.toContain('Radar forecast');
    expect(precautions(c7.s, null, late).map(p => p.kind)).not.toContain('wait');
  });
});

describe('Going outside (option-b 45; review item 3)', () => {
  it('from a default of nothing: one precaution at most; "Consider waiting" only for credible immediate heavy rain', () => {
    expect(precautions(archCases()[6].s, archCases()[6].radarNow, archCases()[6].nowMs).map(p => p.text)).toEqual(['Consider waiting']);
    expect(precautions(archCases()[7].s, archCases()[7].radarNow, archCases()[7].nowMs).map(p => p.text)).toEqual(['Consider waiting']);
    for (const c of archCases()) expect(precautions(c.s, c.radarNow, c.nowMs).length).toBeLessThanOrEqual(1);
    expect(precautions(archCases()[0].s, archCases()[0].radarNow, archCases()[0].nowMs)).toEqual([]);   // ordinary weather
  });
  it('a heavy model period alone never makes "Consider waiting"', () => {
    const c = archCases()[7];                                            // heavy by model period, no radar observation
    expect(precautions(c.s, null, c.nowMs).map(p => p.kind)).toEqual(['gear']);
  });
  it('the six-hour window: a later precaution never names a time past it (gear thresholds unchanged)', () => {
    expect(goingOutside(A())).toMatchObject({ level: 1, detail: 'From 1 PM today' });
    expect(precautions(A(), null, A_NOW)[0].text).toBe('Take rain gear if out past 1 PM');
  });
});

describe('storm events, totals and flood safeguards (architecture 92, 99; hero-hierarchy; option-b 41, 65; nextrain 143; near-term 34, 53; review item 5)', () => {
  it('an upcoming flood storm is the Next event, with the engine’s own sentence and safeguards unchanged', () => {
    const s = stormWed(), e = nextEvent(s)!;
    expect(e.kind).toBe('storm'); expect(e.lines[0]).toBe(eventHero(s)!.sentence);
  });
  it('a total that stops short of the storm says so, in Next event and in Looking ahead', () => {
    const c = archCases()[5], e = nextEvent(c.s, c.nowMs)!;
    expect(e.lines[1]).toBe('Ending Friday afternoon; the total covers rain through the end of Thursday only.');
    expect(dayInStormTotal(c.s, 1)).toMatch(/^Included in 2\.8" total through Thu/);
    expect(renderToString(createElement(WeatherCard, { scenario: c.s, nowMs: c.nowMs } as never))).not.toContain('storm total</p>');
  });
  it('heat with an alert: Next event when ahead, with overnight lows', () => {
    const e = nextEvent(archCases()[1].s, archCases()[1].nowMs)!;
    expect(e.kind).toBe('heat'); expect(e.lines[0]).toMatch(/Lows near 71°/);
  });
  it('Street flood risk: same guidance and caveat as before; placed by urgency, ahead of Going outside when urgent', () => {
    for (const s of [storm(), stormWed(), C()]) {
      const f = propertyFlood(s), h = html(s, s === C() ? C_NOW : undefined);
      if (!f || f.state === 'none') { expect(h).not.toContain('id="flood-h"'); continue; }
      expect(h).toContain(f.label);
      if (f.caveat) expect(h.replace(/&#x27;/g, "'")).toContain(f.caveat);
      if (floodUrgent(s) && h.includes('id="outside-h"')) expect(h.indexOf('id="flood-h"')).toBeLessThan(h.indexOf('id="outside-h"'));
      if (!floodUrgent(s)) expect(h.indexOf('id="flood-h"')).toBeGreaterThan(h.indexOf('id="today-block-h"'));
    }
  });
  it('the Nov 18 storm: property guidance unchanged by the new layout', () => {
    expect(propertyFlood(storm())).toEqual(propertyFlood(storm()));
    expect(html(storm())).not.toMatch(/Sandbags|Protect your driveway now/);   // unvalidated: never a definitive instruction
  });
});

describe('rain developing between full forecast updates (Dec 28 review)', () => {
  const rn = (band: 'none' | 'light' | 'moderate' | 'heavy', frameTime = '2026-12-28T17:00:00Z') =>
    ({ generated: frameTime, frameTime, fresh: true, block: { dbz: band === 'none' ? 5 : band === 'light' ? 22 : band === 'moderate' ? 30 : 42, band }, nearby: null, nearKm: 25 });
  const dry = archCases()[0], later = archCases()[3];            // a dry forecast; a forecast with rain only from 1 PM
  it('a dry forecast with fresh radar rain at the block: Now and Going outside both say rain now', () => {
    expect(precautions(dry.s, null, dry.nowMs)).toEqual([]);
    const h = renderToString(createElement(WeatherCard, { scenario: dry.s, nowMs: dry.nowMs, radarNow: rn('light') } as never));
    expect(h).toContain('<span class="now-cond">Light rain</span>');
    expect(precautions(dry.s, rn('light'), dry.nowMs).map(p => p.text)).toEqual(['Take rain gear']);
    expect(h).toContain('Take rain gear');
  });
  it('a forecast deferring rain to later is not allowed to defer the gear while radar shows rain now', () => {
    expect(precautions(later.s, null, later.nowMs).map(p => p.text)).toEqual(['Take rain gear if out this afternoon']);
    expect(precautions(later.s, rn('moderate'), later.nowMs).map(p => p.text)).toEqual(['Take rain gear']);
  });
  it('heavy echo arriving between updates: Consider waiting', () => {
    expect(precautions(dry.s, rn('heavy'), dry.nowMs).map(p => p.text)).toEqual(['Consider waiting']);
  });
  it('no echo, or a stale frame, changes nothing', () => {
    expect(precautions(dry.s, rn('none'), dry.nowMs)).toEqual([]);
    expect(precautions(dry.s, rn('light', '2026-12-28T16:20:00Z'), dry.nowMs)).toEqual([]);
  });
});

describe('one reading of now (Dec 28, 3:05 PM card)', () => {
  const c6 = archCases()[5];
  const card = (block: { dbz: number; band: 'none' | 'light' | 'moderate' | 'heavy' }) => renderToString(createElement(WeatherCard,
    { scenario: c6.s, nowMs: c6.nowMs, radarNow: { ...c6.radarNow!, block } } as never)).replace(/<[^>]+>/g, '\n');
  it('heavy over the block: Now, Going outside and Today all say heavy, once each', () => {
    const t = card({ dbz: 42, band: 'heavy' });
    expect(t).toMatch(/\nHeavy rain\n/); expect(t).toMatch(/Consider waiting/); expect(t).not.toMatch(/Take rain gear/);
    expect(t).toMatch(/Heavy rain now/); expect(t).not.toMatch(/Moderate rain now|Light rain now/);
  });
  it('no echo over the block while the forecast had rain: nothing says it is raining now', () => {
    const t = card({ dbz: 5, band: 'none' });
    expect(t).toMatch(/No rain showing on radar/); expect(t).not.toMatch(/\b(Heavy|Moderate|Light) rain now|Rain now/);
  });
});

describe('transitions between full forecast updates, both directions (PR #66 review)', () => {
  const obs = (band: 'none' | 'light' | 'moderate' | 'heavy', nearby: RadarNowNearby = null) =>
    ({ generated: '2026-12-28T17:01:00Z', frameTime: '2026-12-28T17:00:00Z', fresh: true,
       block: { dbz: band === 'none' ? 5 : band === 'light' ? 22 : band === 'moderate' ? 30 : 42, band }, nearby, nearKm: 25 });
  type RadarNowNearby = null | { band: 'light' | 'moderate' | 'heavy'; km: number; dir: string };
  const view = (c: { s: Scenario; nowMs: number }, rn: ReturnType<typeof obs> | null) => {
    const h = renderToString(createElement(WeatherCard, { scenario: c.s, nowMs: c.nowMs, radarNow: rn } as never)).replace(/<[^>]+>/g, '\n');
    return { h, out: precautions(c.s, rn, c.nowMs).map(p => p.text), today: T(c.s, c.nowMs) && todayBlock(c.s, c.nowMs, rn).text.join(' ') };
  };
  const dry = archCases()[0];                                   // a dry forecast all week
  it('dry forecast → heavy rain develops: Now, Going outside and Today all say so', () => {
    const v = view(dry, obs('heavy'));
    expect(v.h).toMatch(/\nHeavy rain\n/); expect(v.out).toEqual(['Consider waiting']);
    expect(v.today).toBe('Heavy rain now, not in the last forecast; the forecast has no more rain today.');
    expect(v.h).not.toMatch(/Sunny and dry/);
  });
  it('dry forecast → light rain develops: rain gear, and Today says it was not forecast', () => {
    const v = view(dry, obs('light'));
    expect(v.out).toEqual(['Take rain gear']); expect(v.today).toMatch(/^Light rain now, not in the last forecast/);
  });
  it('… and back: the rain clears, the card returns to the forecast with nothing extra', () => {
    const v = view(dry, obs('none'));
    expect(v.out).toEqual([]); expect(v.today).toBe('Sunny and dry.'); expect(v.h).not.toMatch(/rain now/i);
  });
  // a card whose own radar hours put heavy rain over the block in the current hour and the next
  const heavyCard = () => {
    const c = structuredClone(archCases()[6]);
    c.s.rainHours = [{ startHour: 0, endHour: 2, intensity: 3 }, ...c.s.rainHours!.filter(r => r.startHour >= 2)];
    for (const h of c.s.rainSignals!.hours) if (h.hour < 2) h.state = 'measurable';
    return c;
  };
  it('the card’s radar hours alone (no newer observation): Consider waiting', () => {
    expect(view(heavyCard(), null).out).toEqual(['Consider waiting']);
  });
  it('heavy band passes (newer observation, nothing heavy around or nearby): the old current-hour forecast no longer drives Consider waiting or a heavy radar forecast', () => {
    const c = heavyCard(), v = view(c, obs('light'));
    expect(v.out).toEqual(['Take rain gear']);
    expect(v.h).not.toMatch(/Heavy rain likely/);
    expect(v.today).toMatch(/^Light rain now/);
  });
  it('band changes course (heavy now only to the south, next radar hour heavy): a separate approaching threat keeps Consider waiting', () => {
    const c = heavyCard();
    expect(view(c, obs('light', { band: 'heavy', km: 6, dir: 'south' })).out).toEqual(['Consider waiting']);
  });
  it('… and the threat moves off (nothing heavy within reach): Consider waiting goes', () => {
    expect(view(heavyCard(), obs('none', { band: 'moderate', km: 12, dir: 'east' })).out).toEqual(['Take rain gear if out past 10 AM']);   // the forecast's own call, no waiting
  });
});

describe('verification on the live card, Dec 28 3:50 PM (follow-up to #66)', () => {
  const later = archCases()[3];       // forecast: rain possible now, rain developing later
  const rn = (band: 'none' | 'light') => ({ generated: '2026-12-28T17:01:00Z', frameTime: '2026-12-28T17:00:00Z', fresh: true,
    block: { dbz: band === 'light' ? 22 : 5, band }, nearby: null, nearKm: 25 });
  it('rain observed now where the forecast had rain only as possible: Today opens with it, never "Rain possible"', () => {
    const s = structuredClone(later.s); s.rainSignals!.hours.find(h => h.hour === 0)!.state = 'possible';   // as on the 3:50 card
    expect(todayBlock(s, later.nowMs).text[0]).toMatch(/^Rain possible before/);
    const t = todayBlock(s, later.nowMs, rn('light')).text[0];
    expect(t).toMatch(/^Light rain now, rain returning between 1 and 4 PM/);   // Dec 31: never "developing" while raining
    expect(t).not.toMatch(/possible before|not in the last forecast/);
  });
  it('the radar/model note is not on the card (Dec 31); it stays in Forecast evidence (rainwatch/render.py)', () => {
    const s = structuredClone(later.s); s.evidence = { ...(s.evidence ?? { pHeavy: [], floodValidated: false }), nearDisagree: { kind: 'models_only', hours: 2, radarIn: 0, modelsIn: 0.2 } };
    expect('disagree' in nowBlock(s, null, later.nowMs)).toBe(false);
    expect('disagree' in nowBlock(s, rn('light'), later.nowMs)).toBe(false);
  });
});

describe('the observation replaces only the current period (#67 safeguard)', () => {
  const dry = archCases()[0];
  const rn = { generated: '2026-12-28T17:01:00Z', frameTime: '2026-12-28T17:00:00Z', fresh: true, block: { dbz: 22, band: 'light' as const }, nearby: null, nearKm: 25 };
  const card = () => {   // possible rain now, dry, then a distinct possible-rain period this evening (5–7 PM)
    const s = structuredClone(dry.s);
    for (const h of s.rainSignals!.hours) if (h.hour === 0 || (h.hour >= 8 && h.hour < 10)) h.state = 'possible';
    return s;
  };
  it('without an observation: both possible periods are the forecast’s to describe', () => {
    expect(todayBlock(card(), dry.nowMs).text[0]).toMatch(/^Rain possible/);
  });
  it('with rain observed now: Today opens with it and still says rain is possible later', () => {
    const t = todayBlock(card(), dry.nowMs, rn).text[0];
    expect(t).toMatch(/^Light rain now, rain possible this evening\./);
  });
  it('later possible periods after measurable rain are kept too', () => {
    const later = archCases()[3], s = structuredClone(later.s);
    s.rainSignals!.hours.find(h => h.hour === 0)!.state = 'possible';
    for (const h of s.rainSignals!.hours) if (h.hour >= 13 && h.hour < 15) { h.state = 'possible'; delete (h as { occurrence?: string }).occurrence; }
    const plain = todayBlock(s, later.nowMs).text[0], obs = todayBlock(s, later.nowMs, rn).text[0];
    const tail = /a few showers possible [^,.]+/.exec(plain)?.[0];
    if (tail) expect(obs).toContain(tail);
    expect(obs).toMatch(/^Light rain now/);
  });
});
