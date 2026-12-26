import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import type { Scenario } from '../types';
import { validatedLocal } from './cases';
import { ageCard, beats, eventHero, floodHero, heaviestRound, heavyRounds, stormRounds, floodStorm, type HeavyRound } from './derive';
import { headline, nextRain } from './nextrain';
import { heaviestNote, officialAlerts, propertyFlood, todayTimeline } from './today';

/** Dec 26 2026, 9:02 AM, rebuilt from the archived inputs (tools/dec26_fixture.py): radar 0.33" now and 0.02" at 10,
 *  then the models' round at 11 AM–1 PM (median 0.19"/h, 47% of runs heavy, drains falling behind in 42%). The page
 *  said "Heaviest rain: until 10 AM" and "the heaviest rain is falling now". */
const dec26 = () => JSON.parse(readFileSync(new URL('../../scenarios/peaks/dec26-0902.json', import.meta.url), 'utf8')) as Scenario;
const html = (s: Scenario) => renderToString(createElement(WeatherCard, { scenario: s, detailsHref: 'details/' })).replace(/<!-- -->/g, '');
const next = (s: Scenario) => headline(s, nextRain(s)!)!;
/** The same card with the later round's figures changed. */
const later = (s: Scenario, f: { pHeavy: number; pBehind: number; in: number; intensity: 1 | 2 | 3 }) => {
  for (const h of [2, 3]) { s.evidence!.pHeavy[h] = f.pHeavy; s.evidence!.pBehind![h] = f.pBehind; }
  s.rainHours = [s.rainHours![0], s.rainHours![1], { startHour: 2, endHour: 4, intensity: f.intensity }, ...s.rainHours!.filter(r => r.startHour >= 4)];
  s.rainBlocks!.find(b => b.startHour === 2)!.in = f.in;
  return s;
};

describe('Dec 26 2026, 9:02 AM', () => {
  it('finds both rounds; neither measure set wins, so neither is the heaviest', () => {
    const s = dec26(), r = stormRounds(s, floodStorm(s)!);
    expect(r.all.map(x => [x.start, x.end])).toEqual([[0, 1], [2, 4]]);
    expect(r.all[0].pHeavy).toBeGreaterThan(r.all[1].pHeavy!);          // the burst: likelier to be a heavy hour
    expect(r.all[1].pBehind).toBeGreaterThan(r.all[0].pBehind!);       // the later round: more rain, drains likelier behind
    expect(r.all[1].amountIn).toBeGreaterThan(r.all[0].amountIn!);
    expect(r.best).toBeNull();
  });
  it('no part of the card calls the burst the heaviest, and each names the later round', () => {
    const s = dec26();
    expect(next(s)).toMatchObject({ text: 'Rain continuing', summary: 'Ending by 4 PM',
      heaviest: 'Heavy rain: until 10 AM, then another round, possibly heavy, between 11 AM and 1 PM' });
    expect(eventHero(s)).toMatchObject({ headline: 'Heavy rain now',
      sentence: 'Heavy rain is underway, with another round, possibly heavy, midday today. About 1.0" more rain.' });
    expect(floodHero(s)!.detail).toMatch(/^Rain has started and is heavy now, with another round, possibly heavy, /);
    expect(heaviestNote(s, todayTimeline(s)!)).toBe('Heavy rain possible now until about 10 AM, and about 11 AM–1 PM.');
    expect(html(s).replace(/<[^>]*>/g, ' ')).not.toMatch(/heaviest/i);       // text, not class names
  });
  it('barrier advice lasts through the later round, and stays conditional and unvalidated', () => {
    const s = dec26(), f = propertyFlood(s)!;
    expect(f).toMatchObject({ state: 'potential', source: expect.stringMatching(/not an official warning/), caveat: "Local driveway risk isn't validated yet.",
      action: 'If your flood barriers are up, keep them in place until the later rain has passed; heavy rain is falling now, with another round, possibly heavy, midday today.' });
    expect(f.evidence).toContainEqual({ label: 'Later round', value: 'about 11 AM–1 PM' });
    expect(f.action).not.toMatch(/sandbag|protect your driveway|will flood/i);
  });
  it('in the lull at 10 AM the advice stays until the later round has passed, then goes', () => {
    const at10 = propertyFlood(ageCard(dec26(), 1))!;
    expect(at10).toMatchObject({ state: 'potential', caveat: "Local driveway risk isn't validated yet.",
      action: 'If your flood barriers are up, keep them in place until the later rain has passed; the forecast has another round, possibly heavy, midday today.' });
    expect(propertyFlood(ageCard(dec26(), 2))!.state).toBe('potential');        // 11 AM: the round itself
    expect(propertyFlood(ageCard(dec26(), 4))!.state).toBe('none');             // 1 PM: passed
  });
  it('the Flood Advisory ends at 12:30 PM, not noon', () => {
    expect(officialAlerts(dec26()).find(a => a.event === 'Flood Advisory')!.when).toBe('Until 12:30 PM');
  });
});

describe('comparing rounds', () => {
  it('a later round under the heavy median still counts, on the runs\' shares alone', () => {
    const s = later(dec26(), { pHeavy: 0.47, pBehind: 0.42, in: 0.36, intensity: 1 });    // median well under 0.20"/h
    expect(heavyRounds(s, 0, 24).map(x => [x.start, x.end])).toEqual([[0, 1], [2, 4]]);
    expect(next(s).heaviest).toMatch(/^Heavy rain: until 10 AM, then another round, possibly heavy, /);
    expect(propertyFlood(s)!.action).toMatch(/until the later rain has passed/);
  });
  it('a burst that outdoes the later round on every measure is the heaviest; the advice still covers the later round', () => {
    const s = later(dec26(), { pHeavy: 0.25, pBehind: 0.1, in: 0.2, intensity: 2 });
    expect(next(s).heaviest).toBe('Heaviest rain: until 10 AM');
    expect(eventHero(s)!.sentence).toMatch(/^Heaviest rain is underway, with another round, possibly heavy, midday today\./);
    expect(propertyFlood(s)!.action).toBe('If your flood barriers are up, keep them in place until the later rain has passed; the heaviest rain is falling now, with another round, possibly heavy, midday today.');
  });
  it('a later round that outdoes the burst is the one called heaviest', () => {
    const s = later(dec26(), { pHeavy: 0.9, pBehind: 0.6, in: 1.1, intensity: 3 });
    s.timeline!.intervals = s.timeline!.intervals.map(i => i.startHour === 2 ? { ...i, severity: 3 } : i);
    expect(next(s).heaviest).toMatch(/^Heaviest rain: 11 AM–1 PM$/i);
    expect(eventHero(s)!.sentence).not.toMatch(/^Heaviest rain is underway/);
  });
  it('validated local risk keeps its own instruction, through the later round too', () => {
    const s = validatedLocal(dec26());
    const a = propertyFlood(s)!;
    if (a.state === 'validated') expect(a.action).toMatch(/^Keep your driveway protected until the later rain has passed; /);
    else expect(a.action).toMatch(/^If your /);
  });
  it('ties and disagreements have no heaviest; missing measures are not compared', () => {
    const r = (x: Partial<HeavyRound>): HeavyRound => ({ start: 0, end: 1, gear: 2, intensity: 3, pHeavy: 0.5, pBehind: null, amountIn: null, ...x });
    expect(heaviestRound([r({}), r({ start: 4, end: 5 })])).toBeNull();
    expect(beats(r({ amountIn: 0.4 }), r({ pHeavy: 0.3 }))).toBe(true);
    expect(beats(r({ pHeavy: 0.9, amountIn: 0.2 }), r({ amountIn: 0.6 }))).toBe(false);
    expect(heaviestRound([])).toBeNull();
  });
  it('a one-hour dip inside model blocks is not a break; an hour the radar shows easing is', () => {
    const s = dec26();
    s.rainSignals!.hours[1].primary = 'ens';
    expect(heavyRounds(s, 0, 24).map(x => [x.start, x.end])).toEqual([[0, 4]]);
  });
});
