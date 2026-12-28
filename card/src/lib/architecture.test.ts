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
import { ageCard, deriveInsight, eventHero, fiveDays, heroNowNext, hourClass, hourlyIcon, nowNext, ordinaryRainHero, sevAt, stripDays } from './derive';
import { goingOutside, hourlyGrid, OUTSIDE_H } from './today';
import { dryStatement, dryStretch } from './nextrain';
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
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('no hero headline: an ordinary rain day (first gear rung Thursday)', () => {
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
    it(`${f}: rules pass; no calm headline; Next rain leads with the possible rain; no dry claim beside possible hours`, () => {
      expect(validateScenario(s)).toEqual([]);
      expect(s.hazard).toBe('none');
      expect(heroNowNext(s)).toBeNull();
      expect(hero(html(s))).not.toContain('class="headline"');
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
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('heat with an alert keeps its hero', () => {
    const s = byId('heat');
    expect(ordinaryRainHero(s)).toBe(false);
    expect(eventHero(s) ?? heroNowNext(s)).not.toBeNull();
    expect(hero(html(s))).toContain('class="headline"');
  });
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('flood storms keep their hero', () => {
    for (const s of [byId('storm'), byId('storm-ahead'), stormWed()]) {
      expect(ordinaryRainHero(s), s.id).toBe(false);
      expect(hero(html(s)), s.id).toContain('class="headline"');
    }
  });
  it('calm cards have no hero headline (Nov 30); the engine insight is kept as data', () => {
    const s = byId('october');
    expect(heroNowNext(s)).toBeNull();
    expect(nowNext(s)).not.toBeNull();
    expect(hero(html(s))).not.toContain('class="headline"');
  });
  it('heat without an alert keeps "Best outdoor window" (heat-specific guidance)', () => {
    const s = byId('heat'); delete s.alert;
    const n = heroNowNext(s);
    if (n) expect(n.headline).toMatch(/^Best outdoor window/);
  });
  it('the upcoming-event panel is never rendered', () => {
    for (const s of scenarios) expect(html(s), s.id).not.toContain('class="upcoming');
  });
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('official alerts are unchanged (rendered outside the hero, before it)', () => {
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
  it('possible hours running straight into measurable rain: one event, the onset in its own words (Nov 30)', () => {
    const s = setStates(B(), h => h >= 1 && h < 3 ? 'possible' : h >= 3 && h < 6 ? 'measurable' : 'dry');
    s.rainHours = [];
    const n = nextRain(s)!, h = headline(s, n)!;
    expect(h.text).toMatch(/^Possible rain from (\d+ (AM|PM)|noon|midnight) · Light rain /);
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


/* ---------- Validation for the module responsibilities and horizons (Nov 30) ---------- */

describe('Going outside: the next six hours', () => {
  const base = () => setStates(B(), () => 'dry');
  const rungs = (s: Scenario, from: number, to: number, sev: 0 | 1 | 2) => {
    s.timeline!.intervals = [{ startHour: from, endHour: to, severity: sev, confidence: 'unknown', pattern: 'steady' }];
    return s;
  };
  it('gear needed now and ending in the window: "Now until …"', () => {
    const g = goingOutside(rungs(base(), 0, 3, 1));
    expect(g).toMatchObject({ level: 1, label: 'Rain jacket' });
    expect(g.detail).toMatch(/^Now until /);
  });
  it('gear needed later in the window: when it starts', () => {
    const g = goingOutside(rungs(base(), 4, 12, 2));
    expect(g).toMatchObject({ level: 2, label: 'Rain boots' });
    expect(g.detail).toMatch(/^From .* today$/);
  });
  it('gear only beyond six hours: usual clothes, no timing', () => {
    expect(goingOutside(rungs(base(), OUTSIDE_H + 1, 20, 2))).toEqual({ level: 0, label: 'Usual clothes', detail: null });
  });
  it('the thresholds are the gear rungs themselves (unchanged): the level is the window\'s highest rung', () => {
    const s = rungs(base(), 2, 4, 1); s.timeline!.intervals.push({ startHour: 4, endHour: 5, severity: 2, confidence: 'unknown', pattern: 'steady' });
    expect(goingOutside(s).level).toBe(Math.min(2, Math.max(...[0, 1, 2, 3, 4, 5].map(h => sevAt(s, h)))));
  });
});

describe('possible precipitation agrees across hourly icons, Next rain and Looking ahead', () => {
  for (const f of ['live_20261130T2038Z', 'live_20261130T1549Z']) it(f, () => {
    const s = card(f), g = hourlyGrid(s);
    expect(g.hours - g.from).toBeLessThanOrEqual(72);
    for (const c of g.cells) {
      const cls = hourClass(s, c.at);
      if (cls === 'possible') expect(c.icon, `${f} hour ${c.at}`).toBe('possible-rain');
      if (cls === 'dry') expect(['rain', 'heavy-rain', 'possible-rain', 'drizzle']).not.toContain(c.icon);
      if (cls === 'light' || cls === 'moderate') expect(c.icon).toBe('rain');
      if (cls === 'unknown') expect(c.icon).toBe('unknown');
    }
    const h = headline(s, nextRain(s)!)!;
    if (h.cls === 'possible') for (let k = Math.ceil(h.start); k < h.end; k++) expect(hourClass(s, k)).toBe('possible');
    expect(html(s)).toContain('aria-label="Possible rain"');           // the icon's accessible label
  });
  it('the icon follows the class, not the gear rung', () => {
    const s = card('live_20261130T2038Z');
    expect(hourlyIcon(s, 10, 'heavy-rain')).toBe('possible-rain');       // a Rain boots rung on a possible hour
    expect(hourlyIcon(s, 10, 'overcast')).toBe('possible-rain');
  });
});

describe('the hourly forecast covers 72 hours', () => {
  it('Nov 30 12:38 PM card: 72 hourly cells from now (the card carries more)', () => {
    const s = card('live_20261130T2038Z'), g = hourlyGrid(s);
    expect(s.hourly.length).toBeGreaterThan(72);
    expect(g.cells.length).toBeGreaterThanOrEqual(70);
    expect(g.cells.length).toBeLessThanOrEqual(72);
  });
});

describe('distant ordinary rain activates no exceptional presentation', () => {
  it('Nov 30 12:38 PM card: Thursday rain shows only in Next rain (when first), the hourly forecast and Looking ahead', () => {
    const s = card('live_20261130T2038Z'), h = html(s);
    expect(hero(h)).not.toMatch(/class="headline"|class="upcoming"|event-label/);
    expect(goingOutside(s).label).toBe('Usual clothes');
  });
});

describe('no event within the available coverage', () => {
  it('says how far the forecast is dry and where it stops', () => {
    const s = setStates(B(), () => 'dry'); s.rainHours = [];
    const n = nextRain(s)!;
    expect(headline(s, n)).toBeNull();
    const d = dryStatement(s, n);
    expect(d.text).toMatch(/^Dry through \w{3} /);
    expect(d.note).toBe('No forecast after that yet.');
  });
});

describe('timing precision follows lead time (the upcoming-event rule)', () => {
  it('an event two or more local days ahead: day parts only, no clock or end time', () => {
    const s = setStates(B(), h => h >= 60 && h < 64 ? 'measurable' : 'dry'); s.rainHours = [];
    const h = headline(s, nextRain(s)!)!;
    expect(h.text).toMatch(/^Light rain from ((Tuesday|Wednesday) (morning|afternoon|evening|night)|early (Tuesday|Wednesday))$/);
    expect(`${h.text} ${h.summary}`).not.toMatch(/\d+ ?(AM|PM)|noon|midnight|–/i);
  });
  it('possible onset two days out: both parts in day parts', () => {
    const s = setStates(B(), h => h >= 58 && h < 60 ? 'possible' : h >= 60 && h < 64 ? 'measurable' : 'dry'); s.rainHours = [];
    const h = headline(s, nextRain(s)!)!;
    expect(h.text).toMatch(/^Possible rain .+ · Light rain .+$/);
    expect(h.text).not.toMatch(/\d+ ?(AM|PM)|–/);
  });
  it('today or tomorrow: clock ranges, as before', () => {
    const s = setStates(B(), h => h >= 30 && h < 33 ? 'measurable' : 'dry'); s.rainHours = [];
    expect(headline(s, nextRain(s)!)!.summary).toMatch(/\d+ ?(AM|PM)?–\d+ (AM|PM)/);
  });
});

describe('incomplete data: Next rain never claims dry past the data', () => {
  it('incomplete fixture', () => {
    const s = byId('incomplete'), n = nextRain(s)!, h = headline(s, n);
    const words = h ? `${h.text} ${h.summary}` : `${dryStatement(s, n).text} ${dryStatement(s, n).note}`;
    expect(words).not.toMatch(/Dry for the next|Dry after that/);
    if (!h) expect(dryStatement(s, n).note).toMatch(/No forecast after that yet\.|Forecast data is missing after that\./);
  });
});

describe('dry stretch: any supported length, lead-time wording (Nov 30)', () => {
  it('Nov 30 12:38 PM: the dry spell after tonight\'s possible rain, clock time only where near', () => {
    const s = card('live_20261130T2038Z');
    expect(dryStretch(s, nextRain(s)!)).toBe('Dry from 1 AM tomorrow until Thursday morning');
  });
  it('never across possible rain or missing data, never into a gap or the end of the coverage', () => {
    const s = setStates(B(), h => h < 2 ? 'measurable' : h < 30 ? 'dry' : h < 32 ? 'unknown' : 'dry'); s.rainHours = [];
    expect(dryStretch(s, nextRain(s)!)).toBeNull();                       // ends in a gap; then runs to the end
    const p = setStates(B(), h => h < 2 ? 'measurable' : h === 10 ? 'possible' : h < 40 ? 'dry' : h < 42 ? 'measurable' : 'dry'); p.rainHours = [];
    expect(dryStretch(p, nextRain(p)!)).toMatch(/^Dry stretch .* · /);   // 2 AM–… ends at the possible hour
  });
});

describe('far events are named from their start (Nov 30)', () => {
  it('incomplete fixture: rain starting Tuesday evening is not called "early Wednesday"', () => {
    const s = byId('incomplete'), h = headline(s, nextRain(s)!)!;
    expect(h.text).toBe('Rain from Tuesday evening');
  });
  it('older cards whose hourly states stop before their daily rows: only the hourly forecast is said to end', () => {
    const s = byId('october'), n = nextRain(s)!;
    expect(headline(s, n)).toBeNull();
    expect(dryStatement(s, n).note).toBe('The hourly rain forecast ends there.');
  });
});

describe('normal forecast coverage versus incomplete coverage (Nov 30)', () => {
  it('reaching the normal horizon: "Dry through Friday", no coverage warning', () => {
    const s = setStates(card('live_20261130T2038Z'), () => 'dry'); s.rainHours = [];
    const n = nextRain(s)!;
    expect(headline(s, n)).toBeNull();
    expect(dryStatement(s, n)).toEqual({ text: 'Dry through Friday', note: null });
    expect(html(s)).not.toMatch(/No forecast after that yet|forecast ends/);
  });
  it('a shortened forecast or a gap keeps its warning', () => {
    const s = setStates(card('live_20261130T2038Z'), h => h < 50 ? 'dry' : 'unknown'); s.rainHours = [];
    expect(dryStatement(s, nextRain(s)!).note).toBe('Forecast data is missing after that.');
  });
});

describe('Going outside uses the protection ladder\'s own names', () => {
  it('Rain jacket and Rain boots, never a generic "Rain gear"', () => {
    for (const s of [...scenarios, card('live_20261130T2038Z'), card('live_20261130T1549Z')]) {
      const g = goingOutside(s);
      expect(['Usual clothes', 'Rain jacket', 'Rain boots', 'Limit time outside in the heat'], s.id).toContain(g.label);
    }
  });
});

describe('long Next rain lines can wrap at 320 px', () => {
  // retired by the card architecture (DISPLAY-RULES, Dec 28): superseded presentation; see card-architecture.test.ts
  it.skip('a dry-stretch sentence without " · " is not one unbreakable span', () => {
    const h = html(card('live_20261130T2038Z'));
    expect(h).toContain('<p class="nr-drystretch">Dry from 1 AM tomorrow until Thursday morning</p>');
  });
});

describe('onset wording mid-sentence', () => {
  // since the native-resolution correction (Nov 30) the model hours are pooled over 3-hour intervals and worded as a
  // window ("between noon and 10 PM"); the clock word is still lower-case mid-sentence
  it('live Nov 14 card: "Possible rain now · Rain between noon and 10 PM" (lower-case clock word)', () => {
    const s = JSON.parse(readFileSync(new URL('../../../tests/golden/live.json', import.meta.url), 'utf8')) as Scenario;
    expect(headline(s, nextRain(s)!)!.text).toBe('Possible rain now · Rain between noon and 10 PM');
  });
});
