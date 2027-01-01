/** Looking ahead from the engine's hourly rain states (Nov 30): one classification for Next rain and Looking ahead. */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import type { Scenario } from '../types';
import { fiveDays, hourClass, rainAmount, statesCoverStrip, stripDays, stripWords, type FiveDayRow } from './derive';
import { nextRain } from './nextrain';
import { validateScenario } from './rules';
import { scenarios } from '../data/scenarios';
import after301 from '../../scenarios/lookahead/nov30-0301.json';
import before301 from '../../scenarios/lookahead/nov30-0301-before.json';
import history from '../../scenarios/lookahead/history.json';

const card = () => structuredClone(after301) as unknown as Scenario;
const NOW = Date.parse('2026-11-30T11:01:59Z');
const html = (s: Scenario) => renderToString(createElement(WeatherCard, { scenario: s, nowMs: NOW })).replace(/<!-- -->/g, '');
const five = (h: string) => h.slice(h.indexOf('class="five-days"'), h.indexOf('</ol>', h.indexOf('class="five-days"')) + 5);
const kinds = (r: FiveDayRow) => r.segs.map(g => `${g.kind}${g.intensity ? g.intensity : ''} ${g.from}–${g.to}`);
type Hist = { id: string; startDay: string; startHourLocal: number; k: number; label: string; rainIn: number; rainHours: Scenario['rainHours']; states: string[] };

describe('the 3:01 AM card (Nov 30) with five-day hourly states', () => {
  const s = card(), rows = fiveDays(s)!;
  it('covers every Looking ahead hour, passes the card rules', () => {
    expect(statesCoverStrip(s)).toBe(true);
    expect(statesCoverStrip(structuredClone(before301) as unknown as Scenario)).toBe(false);   // the published 72-hour card
    expect(validateScenario(s)).toEqual([]);
  });
  it('Thursday: Possible 10 AM–midnight; Friday: Possible midnight–4 PM; Tomorrow and Wednesday dry', () => {
    expect(kinds(rows[3])).toEqual(['dry 0–10', 'possible 10–24']);
    expect(kinds(rows[4])).toEqual(['possible 0–16', 'dry 16–24']);
    expect(kinds(rows[1])).toEqual(['dry 0–24']);
    expect(kinds(rows[2])).toEqual(['dry 0–24']);
    expect(stripWords(rows[3])).toBe('possible rain 10 AM–midnight');
    expect(stripWords(rows[4])).toBe('possible rain midnight–4 PM');
  });
  it('daily amounts are unchanged from the published card', () => {
    const b = fiveDays(structuredClone(before301) as unknown as Scenario)!;
    expect(rows.map(r => [r.label, r.total.text, r.total.kind])).toEqual(b.map(r => [r.label, r.total.text, r.total.kind]));
    // Today: the card carries no measured rain for today, so the full day is Incomplete (Dec 31)
    expect(rows.map(r => r.total.text)).toEqual(['Incomplete', 'Dry', 'Dry', '~0.1"', '~0.2"']);
  });
  it('renders the possible segments in the shared palette class, the compact key with Poss. only, and the words', () => {
    const h = five(html(s));
    expect(h).toContain('aria-label="Thursday: possible rain 10 AM–midnight"');
    expect(h).toContain('aria-label="Friday: possible rain midnight–4 PM"');
    expect((h.match(/class="seg seg-possible"/g) ?? []).length).toBe(3);   // Today's row is shown again (Dec 31)
    const full = html(s), key = full.slice(full.indexOf('<ul class="nr-legend strip-key"'), full.indexOf('</ul>', full.indexOf('<ul class="nr-legend strip-key"')));
    expect([...key.matchAll(/<span aria-hidden="true">([^<]*)<\/span>/g)].map(m => m[1])).toEqual(['Earlier', 'Poss.']);
    expect(key).toContain('<span class="sr-only">Possible rain</span>');
    expect(full).not.toContain('Rain timing uncertain');
  });
  it('Next rain and Looking ahead classify every overlapping hour the same way', () => {
    const n = nextRain(s, NOW)!, days = stripDays(s);
    for (let h = Math.ceil(n.from); h < Math.floor(n.to); h++) {
      const p = n.periods.find(q => q.start <= h && h < q.end)!;
      const k = days.findIndex(d => d.start <= h && h < d.end), L = h - days[k].start + days[k].localStart;
      const g = rows[k].segs.find(x => x.from <= L && L < x.to)!;
      const strip = g.kind === 'rain' ? ['light', 'moderate', 'heavy'][g.intensity! - 1] : g.kind;
      expect(strip, `hour ${h}`).toBe(p.cls);
      expect(hourClass(s, h)).toBe(p.cls);
    }
  });
});

describe('the 15 verifiable historical rows (Nov 17–30): no longer an amount over an all-dry strip', () => {
  const rowsH = (history as unknown as { rows: Hist[] }).rows;
  it('there are 15', () => expect(rowsH).toHaveLength(15));
  for (const r of rowsH) it(`${r.id} ${r.label} (${r.rainIn}")`, () => {
    const s = card();
    s.startDay = r.startDay; s.startHourLocal = r.startHourLocal; s.nowOffset = 0;
    s.provenance = { ...s.provenance, generated: undefined };
    s.rainHours = r.rainHours; delete s.unknownHours;
    s.days = s.days.map((d, k) => ({ ...d, label: k === r.k ? r.label : d.label, rainIn: k === r.k ? r.rainIn : 0 }));
    s.rainSignals = { ...s.rainSignals!, hours: r.states.map((st, hour) => ({ hour, state: st as 'dry', reasons: [], primary: 'ens', signals: {}, unavailable: [] })) };
    const row = fiveDays(s)![r.k];
    expect(row.segs.some(g => g.kind === 'possible')).toBe(true);
    expect(row.segs.some(g => g.kind === 'rain')).toBe(false);                    // never upgraded past the engine's states
    expect(row.timingUncertain).toBe(false);
    expect(row.total.text).toBe(rainAmount(r.rainIn));                           // the amount is the day total, unchanged
    expect(stripWords(row)).not.toMatch(/no rain|dry/);
  });
});

describe('synthetic cases on the 3:01 AM card', () => {
  const at = (s: Scenario, k: number) => { const d = stripDays(s)[k]; return (L: number) => d.start + L - d.localStart; };
  const setState = (s: Scenario, hs: number[], state: string) => { for (const h of hs) s.rainSignals!.hours[h].state = state as 'dry'; };
  it('a genuinely dry day: dry strip, "Dry", "no rain"', () => {
    const r = fiveDays(card())![2];
    expect([kinds(r), r.total.text, stripWords(r)]).toEqual([['dry 0–24'], 'Dry', 'no rain']);
  });
  it('a mixed-intensity day: possible, light, moderate, heavy as the engine classifies them', () => {
    const s = card(), h = at(s, 3);
    setState(s, [h(6), h(7), h(8), h(9), h(10), h(11)], 'measurable');
    s.rainHours = [{ startHour: h(6), endHour: h(8), intensity: 1 }, { startHour: h(8), endHour: h(10), intensity: 2 }, { startHour: h(10), endHour: h(11), intensity: 3 }];
    const r = fiveDays(s)![3];
    expect(kinds(r)).toEqual(['dry 0–6', 'rain1 6–8', 'rain2 8–10', 'rain3 10–11', 'rain1 11–12', 'possible 12–24']);
    expect(stripWords(r)).toBe('light rain 6 AM–8 AM, moderate rain 8 AM–10 AM, heavy rain 10 AM–11 AM, light rain 11 AM–noon, possible rain noon–midnight');
    const key = html(s).match(/<ul class="nr-legend strip-key"[\s\S]*?<\/ul>/)![0];
    expect([...key.matchAll(/<span aria-hidden="true">([^<]*)<\/span>/g)].map(m => m[1])).toEqual(['Earlier', 'Poss.', 'Light', 'Mod.', 'Heavy']);
  });
  it('incomplete coverage keeps the missing-data treatment: hatched, "Incomplete", never dry', () => {
    const s = card(), h = at(s, 4);
    setState(s, Array.from({ length: 8 }, (_, i) => h(16 + i)), 'unknown');
    s.unknownHours = [{ startHour: h(16), endHour: h(24) }];
    const r = fiveDays(s)![4];
    expect(kinds(r)).toEqual(['possible 0–16', 'unknown 16–24']);
    expect(r.total.text).toBe('Incomplete');
    expect(r.timingUncertain).toBe(false);
    expect(html(s)).toContain('<span aria-hidden="true">No data</span><span class="sr-only">No forecast data</span>');
  });
  it('unresolved timing: a covered day with an amount and no possible-or-wetter hour says "Rain timing uncertain"', () => {
    const s = card(), h = at(s, 4);
    setState(s, Array.from({ length: 24 }, (_, i) => h(i)), 'dry');
    const r = fiveDays(s)![4];
    expect(r.total.text).toBe('~0.2"');                                        // the amount stays
    expect(r.timingUncertain).toBe(true);
    expect(stripWords(r)).toBe('rain timing uncertain');
    const f = five(html(s));
    expect(f).toContain('<p class="strip-uncertain" aria-label="Friday: rain timing uncertain">Rain timing uncertain</p>');
    expect(f.slice(f.indexOf('id="five-day-4"'))).not.toMatch(/class="strip"|>Dry<|no rain/);
  });
});

describe('accessible words never contradict the displayed amount', () => {
  const all: [string, Scenario][] = [['3:01 AM', card()], ...scenarios.map(x => [x.id, x] as [string, Scenario])];
  it('a row with an amount is never described as "no rain"; a row described as dry shows "Dry"', () => {
    for (const [id, s] of all) for (const r of fiveDays(s) ?? []) {
      const words = stripWords(r);
      if (r.total.kind === 'amount' || r.total.kind === 'quiet') expect(words, `${id} ${r.label}`).not.toMatch(/no rain/);
      if (words === 'no rain') expect(r.total.text, `${id} ${r.label}`).toBe('Dry');
    }
  });
});

describe('daily amount wording with five-day states (review decision, Nov 30)', () => {
  const thursday = (rainIn: number | undefined) => {
    const s = card(); s.days[3] = { ...s.days[3], rainIn } as never;
    return fiveDays(s)![3];                                     // Thursday: Possible 10 AM–midnight, no light-or-heavier hour
  };
  it('a positive median under 0.05" with possible hours reads "<0.1""', () => {
    for (const x of [0.01, 0.03, 0.049]) expect(thursday(x).total, `${x}`).toEqual({ text: '<0.1"', kind: 'quiet' });
  });
  it('a zero (or missing) median with possible hours reads "Possible", never "Dry"', () => {
    expect(thursday(0).total).toEqual({ text: 'Possible', kind: 'quiet' });
    expect(thursday(undefined).total).toEqual({ text: 'Possible', kind: 'quiet' });
    expect(stripWords(thursday(0))).toBe('possible rain 10 AM–midnight');
  });
  it('larger totals keep their formatting', () => {
    expect(thursday(0.05).total.text).toBe('<0.1"');
    expect(thursday(0.14).total.text).toBe('~0.1"');
    expect(thursday(0.15).total.text).toBe('~0.2"');
    expect(thursday(0.62).total.text).toBe('~0.6"');
  });
  it('a genuinely dry, fully covered day reads "Dry"; incomplete coverage reads "Incomplete"', () => {
    const s = card();
    expect(fiveDays(s)![2].total).toEqual({ text: 'Dry', kind: 'dry' });
    const d = stripDays(s)[4], h = (L: number) => d.start + L - d.localStart;
    for (let L = 16; L < 24; L++) s.rainSignals!.hours[h(L)].state = 'unknown';
    s.unknownHours = [{ startHour: h(16), endHour: h(24) }];
    expect(fiveDays(s)![4].total).toEqual({ text: 'Incomplete', kind: 'incomplete' });
  });
  it('renders "Possible" and "<0.1"" in the existing quiet total style', () => {
    const s = card(); s.days[3] = { ...s.days[3], rainIn: 0 } as never; s.days[4] = { ...s.days[4], rainIn: 0.03 } as never;
    const h = five(html(s)).replace(/&quot;/g, '"');
    expect(h).toContain('<strong>Thursday</strong><span class="total total-quiet">Possible</span>');
    expect(h).toContain('<strong>Friday</strong><span class="total total-quiet">&lt;0.1"</span>');
  });
});

describe('older cards without five-day states keep their strips; words never contradict the amount', () => {
  const old = () => structuredClone(before301) as unknown as Scenario;
  it('the published 3:01 AM card: dry gear-based strips, amounts unchanged, timing "not shown" rather than "no rain"', () => {
    const rows = fiveDays(old())!;
    expect(rows.map(r => [r.label, r.total.text, kinds(r).join(','), stripWords(r)])).toEqual([
      ['Today', 'Incomplete', 'past 0–3,dry 3–24', 'earlier hours not shown; rain timing not shown'],
      ['Tomorrow', 'Dry', 'dry 0–24', 'no rain'],
      ['Wednesday', 'Dry', 'dry 0–24', 'no rain'],
      ['Thursday', '~0.1"', 'dry 0–24', 'rain timing not shown'],
      ['Friday', '~0.2"', 'dry 0–24', 'rain timing not shown'],
    ]);
    expect(rows.every(r => !r.timingUncertain && r.segs.every(g => g.kind !== 'possible'))).toBe(true);   // no timing invented
    const h = five(html(old()));
    expect(h).toContain('aria-label="Friday: rain timing not shown"');
    expect(h).not.toContain('Friday: no rain');
  });
});
