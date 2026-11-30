/** Architecture check-in corrections (Nov 30): the hero is for exceptional weather only, Next rain is the single
 *  chronological readout, dry wording never covers possible or missing hours, and Looking ahead names possible-only
 *  days. Validated on the Nov 30 cards and the existing fixtures. */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import { scenarios } from '../data/scenarios';
import type { Scenario } from '../types';
import { validateScenario } from './rules';
import { ageCard, deriveInsight, eventHero, fiveDays, heroNowNext, hourClass, nowNext, ordinaryRainHero, stripDays } from './derive';
import { headline, nextRain } from './nextrain';
import { B, D } from './nextrain-cases';
import { stormWed } from './cases';

const card = (f: string) => JSON.parse(readFileSync(new URL(`../../../tests/golden/nov30/${f}.json`, import.meta.url), 'utf8')) as Scenario;
const byId = (id: string) => structuredClone(scenarios.find(s => s.id === id)!) as Scenario;
const html = (s: Scenario) => renderToString(createElement(WeatherCard, { scenario: s })).replace(/<!-- -->/g, '');
const hero = (h: string) => h.slice(h.indexOf('id="today-h"'), h.indexOf('</section>', h.indexOf('id="today-h"')));
const DRY = /Dry after that|Dry before and after|Dry until then|Dry in between|Then dry |Dry for the next 3 days|Dry through/;
type St = 'measurable' | 'possible' | 'dry' | 'unknown';
const setStates = (s: Scenario, f: (h: number, st: string) => St) => { for (const x of s.rainSignals!.hours) x.state = f(x.hour, x.state); return s; };

/* ---------- The Nov 30 problem cards ---------- */

describe('Nov 30 12:38 PM card (hero featured Thursday; Next rain showed tonight)', () => {
  const s = card('live_20261130T2038Z');
  it('passes the fixture rules', () => expect(validateScenario(s)).toEqual([]));
  it('no hero headline: an ordinary rain day (first gear rung Thursday)', () => {
    expect(s.hazard).toBe('rain');
    expect(ordinaryRainHero(s)).toBe(true);
    expect(heroNowNext(s)).toBeNull();
    const h = hero(html(s));
    expect(h).toContain('Cloudy now');
    expect(h).not.toContain('class="headline"');
    expect(h).not.toContain('Thu from about 10 AM');
  });
  it('Next rain leads with possible rain tonight, not Thursday', () => {
    const n = nextRain(s)!, h = headline(s, n)!;
    expect(h.text).toBe('Possible rain tonight');
    expect(h.summary).toBe('10 PM–1 AM · About 0.01″');
  });
  it('"Dry after that" is gone, at every age the page can show (it came from rain running to the 72-hour edge)', () => {
    for (const e of [0, 0.5, 1, 2]) expect(nowNext(ageCard(s, e))?.detail ?? '', `elapsed ${e}`).not.toMatch(DRY);
    expect(html(s)).not.toMatch(/Dry after that|Dry before and after/);
  });
  it('Looking ahead: Tomorrow and Friday read "Possible rain", Wednesday stays as forecast dry, Thursday unchanged', () => {
    const rows = Object.fromEntries(fiveDays(s)!.map(r => [r.label, r]));
    expect(rows.Tomorrow.description).toBe('Possible rain');
    expect(rows.Friday.description).toBe('Possible rain');
    expect(rows.Wednesday.description).toBe(s.days[2].description);
    expect(rows.Wednesday.total.text).toBe('Dry');
    expect(rows.Thursday.description).toBe(s.days[3].description);
    // amounts and strips unchanged
    expect([rows.Tomorrow.total.text, rows.Thursday.total.text, rows.Friday.total.text]).toEqual(['<0.1"', '~0.3"', '<0.1"']);
  });
});

describe('Nov 30 7:49 AM and 8:04 AM cards (calm hazard, possible rain now)', () => {
  for (const f of ['live_20261130T1549Z', 'live_20261130T1604Z']) {
    const s = card(f);
    it(`${f}: rules pass; calm insight unchanged; no dry claim beside possible hours`, () => {
      expect(validateScenario(s)).toEqual([]);
      expect(s.hazard).toBe('none');
      expect(heroNowNext(s)).toEqual(nowNext(s));
      expect(heroNowNext(s)!.headline).toBe('Only a slight chance of showers');
      expect(headline(s, nextRain(s)!)!.text).toMatch(/^Possible rain (continuing|until 10 AM)$/);
      const rows = fiveDays(s)!;
      for (const r of rows) if (r.segs.some(g => g.kind === 'possible') && !r.segs.some(g => g.kind === 'rain'))
        expect(r.description, r.label).toBe('Possible rain');
    });
  }
});

/* ---------- 1. Hero: suppressed for ordinary rain, kept for heat, flood and alerts ---------- */

describe('hero by hazard', () => {
  it('ordinary rain fixtures: no hero headline; nowNext itself is unchanged (Going outside, archive gear line)', () => {
    for (const id of ['rain', 'rain-soon', 'upcoming', 'incomplete']) {
      const s = byId(id);
      expect(ordinaryRainHero(s), id).toBe(true);
      expect(heroNowNext(s), id).toBeNull();
      expect(nowNext(s), id).not.toBeNull();
      expect(hero(html(s)), id).not.toContain('class="headline"');
    }
  });
  it('heat with an alert keeps its hero', () => {
    const s = byId('heat');
    expect(ordinaryRainHero(s)).toBe(false);
    expect(eventHero(s) ?? heroNowNext(s)).not.toBeNull();
    expect(hero(html(s))).toContain('class="headline"');
  });
  it('flood storms keep their hero', () => {
    for (const s of [byId('storm'), byId('storm-ahead'), stormWed()]) {
      expect(ordinaryRainHero(s), s.id).toBe(false);
      expect(hero(html(s)), s.id).toContain('class="headline"');
    }
  });
  it('calm cards keep the engine insight', () => {
    const s = byId('october');
    expect(heroNowNext(s)).toEqual(nowNext(s));
  });
  it('official alerts are unchanged (rendered outside the hero, before it)', () => {
    for (const s of scenarios) {
      const h = html(s), a = h.indexOf('class="nws-alerts'), t = h.indexOf('id="today-h"');
      if (a >= 0) expect(a, s.id).toBeLessThan(t);
    }
  });
});

/* ---------- 2. Next rain: the earliest event leads ---------- */

describe('Next rain: earlier possible rain is never displaced by later measurable rain', () => {
  it('separate possible rain first, measurable later: the possible event leads', () => {
    const s = setStates(B(), h => h >= 1 && h < 3 ? 'possible' : h >= 6 && h < 9 ? 'measurable' : 'dry');
    s.rainHours = [];
    const h = headline(s, nextRain(s)!)!;
    expect(h.cls).toBe('possible');
    expect(h.start).toBeLessThan(3);
  });
  it('possible hours running straight into measurable rain are its onset: one event, named by the mixed rule', () => {
    const s = setStates(B(), h => h >= 1 && h < 3 ? 'possible' : h >= 3 && h < 6 ? 'measurable' : 'dry');
    s.rainHours = [];
    const n = nextRain(s)!, h = headline(s, n)!;
    expect(h.text.startsWith('Rain ')).toBe(true);
    expect(h.end).toBeGreaterThanOrEqual(6);
    expect(h.start).toBeLessThan(3);
  });
  it('measurable first: unchanged (a later possible tail is not part of the event)', () => {
    const s = setStates(B(), h => h >= 1 && h < 3 ? 'measurable' : h >= 3 && h < 5 ? 'possible' : 'dry');
    s.rainHours = [];
    const h = headline(s, nextRain(s)!)!;
    expect(h.cls).toBe('light');
    expect(h.end).toBeLessThanOrEqual(3 + 1e-9);
  });
});

/* ---------- 3. Dry wording ---------- */

describe('dry wording never covers possible or missing hours', () => {
  it('rain running to the end of the 72 hours gets no "after" sentence', () => {
    const s = byId('rain-soon');
    s.timeline!.intervals = [{ startHour: 60, endHour: 72, severity: 1, confidence: 'unknown', pattern: 'steady' }];
    s.rainHours = [{ startHour: 60, endHour: 72, intensity: 1 }]; delete s.rainTotals;
    setStates(s, h => h >= 60 && h < 72 ? 'measurable' : 'dry');
    expect(deriveInsight(s)!.detail).not.toMatch(/Dry after that|Dry before and after/);
  });
  it('calm card with partial coverage: "Dry through …" only when every known hour is dry', () => {
    const s = byId('october');
    const k = 30;
    setStates(s, h => h >= k ? 'unknown' : 'dry');
    s.unknownHours = [{ startHour: k, endHour: 72 }];
    expect(deriveInsight(s)!.headline).toMatch(/^Dry through /);
    setStates(s, h => h >= k ? 'unknown' : h === 5 ? 'possible' : 'dry');
    s.insight = { headline: 'Only a slight chance of showers through Fri 2 PM', detail: '' };
    expect(deriveInsight(s)!.headline).not.toMatch(DRY);
  });
  it('a dry day stays dry (every hour dry), and the incomplete fixture never says dry past its data', () => {
    expect(headline(D(), nextRain(D())!)).toBeNull();
    const s = byId('incomplete');
    for (const x of [deriveInsight(s), nowNext(s)]) if (x) expect(`${x.headline} ${x.detail}`).not.toMatch(/Dry after that|Dry for the next 3 days/);
  });
});

/* ---------- 4. Looking ahead descriptions ---------- */

describe('Looking ahead: possible-only days read "Possible rain"; everything else unchanged', () => {
  it('a day with possible hours and no measurable hour; a measurable day and a dry day keep their descriptions', () => {
    const s = card('live_20261130T2038Z'), rows = fiveDays(s)!, days = stripDays(s);
    rows.forEach((r, k) => {
      const cls = Array.from({ length: days[k].end - days[k].start }, (_, i) => hourClass(s, days[k].start + i));
      const possibleOnly = cls.includes('possible') && !cls.some(c => c === 'light' || c === 'moderate' || c === 'heavy');
      expect(r.description, r.label).toBe(possibleOnly ? 'Possible rain' : s.days[k].description);
    });
  });
  it('cards without five-day states keep the producer description', () => {
    for (const s of scenarios) {
      const rows = fiveDays(s); if (!rows) continue;
      const full = s.rainSignals && s.rainSignals.hours.length >= 24 * 5 - s.startHourLocal;
      if (!full) rows.forEach((r, k) => expect(r.description.replace(' · continues overnight', ''), `${s.id} ${r.label}`).toBe(s.days[k]?.description ?? ''));
    }
  });
});

/* ---------- Every fixture still renders and passes its rules ---------- */

describe('fixtures: dry, intermittent, heavy rain, heat, flood, incomplete', () => {
  for (const s of scenarios) it(`${s.id}: rules pass and the card renders`, () => {
    expect(validateScenario(s)).toEqual([]);
    expect(() => html(s)).not.toThrow();
  });
  // the Next rain synthetic cases change hourly states only (not full fixtures): they must still render
  for (const s of [B(), D()]) it(`${s.id}: renders`, () => expect(() => html(s)).not.toThrow());
});
