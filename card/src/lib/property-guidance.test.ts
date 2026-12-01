/**
 * #51 (Dec 1 2026): property protection guidance. Official alert authority, forecast rain severity and validated local
 * property risk are independent signals; an official flood product never substitutes for local validation.
 *   · An address-specific instruction ("Protect your driveway", Sandbags) only for a validated, likely local level.
 *   · Unvalidated local potential: conditional preparation, never a claim that the property floods or needs sandbags.
 *   · NWS products: their own module, source, times and urgency (warning/watch styling), flood products included,
 *     with or without a model flood signal; never turned into a driveway instruction or the red local action state.
 *   · Hero and Street flood risk say the same thing; the panel does not repeat the NWS module.
 * The eight acceptance cases of the issue, on the Storm ahead fixture (live forecast, Mon Nov 16 8 AM) and others.
 */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { scenarios } from '../data/scenarios';
import type { Scenario } from '../types';
import { WeatherCard } from '../components/WeatherCard';
import { validateScenario } from './rules';
import { ageCard, eventHero, sandbagsCallouts, stormVoice, floodStorm, chartBlocks } from './derive';
import { officialAlerts, propertyFlood } from './today';
import { likelyHeavy, validatedLocal, withOfficial } from './cases';

const byId = (id: string) => structuredClone(scenarios.find(s => s.id === id)!) as Scenario;
const html = (s: Scenario) => renderToString(createElement(WeatherCard, { scenario: s }));
const IF_PRONE = /^If your property is prone to flooding, consider preparing flood barriers /;
/** The NWS module's HTML, and the rest of the card after it. */
const parts = (h: string) => { const i = h.indexOf('id="today-h"'); return { nws: h.slice(0, i), rest: h.slice(i) }; };
/** No contradictory guidance anywhere on the card: never a definitive driveway instruction next to the unvalidated
 *  caveat, never Sandbags without a validated level. */
function noContradiction(s: Scenario) {
  const h = html(s);
  if (!s.evidence?.floodValidated) {
    expect(h).not.toMatch(/Protect your driveway|Keep your driveway protected|Sandbags/);
    expect(h).not.toContain('fstate-validated');
  }
  expect(validateScenario(s)).toEqual([]);
  return h;
}
/** A card with no rain evidence, as the engine sends a calm or heat card with alerts (#51). */
function calmWith(id: string, alerts: NonNullable<NonNullable<Scenario['evidence']>['alerts']>) {
  const s = byId(id);
  s.evidence = { pHeavy: [], floodValidated: false, alerts,
                 official: alerts.filter(a => a.flood).map(({ event, startHour, endHour }) => ({ event, startHour, endHour })) };
  return s;
}

describe('#51 acceptance cases', () => {
  it('1 · heavy rain without an official alert, local risk unvalidated: conditional preparation, no instruction', () => {
    const s = likelyHeavy(), e = eventHero(s)!, f = propertyFlood(s)!;
    expect(stormVoice(s, floodStorm(s)!)).toBe('anticipation');
    expect(e.headline).toBe('Heavy rain Wednesday morning');
    expect(e.advisory!).toMatchObject({ risk: false, caveat: "Local driveway risk isn't validated yet." });
    expect(e.advisory!.action).toMatch(IF_PRONE);
    expect(f).toMatchObject({ state: 'potential', label: 'Potential localized flooding', action: e.advisory!.action });
    const h = noContradiction(s);
    expect(h).not.toContain('nws-alerts');
    expect(h).toContain('fstate-potential');
  });

  it('2 · Flood Advisory overlapping an unvalidated model flood signal: the advisory in the NWS module, guidance unchanged', () => {
    const plain = likelyHeavy(), s = withOfficial(likelyHeavy(), 'Flood Advisory', 38, 60);
    expect(eventHero(s)).toEqual(eventHero(plain));
    expect(propertyFlood(s)).toEqual(propertyFlood(plain));
    expect(officialAlerts(s).map(a => [a.event, a.kind])).toEqual([['Flood Advisory', 'advisory']]);
    const h = noContradiction(s), p = parts(h);
    expect(p.nws).toContain('nws-alerts nws-advisory');
    expect(p.nws).toContain('National Weather Service');
    expect(p.rest).not.toContain('Flood Advisory');                       // not repeated in Street flood risk
    expect(sandbagsCallouts(s)).toEqual([]);
  });

  it('3 · Flood Watch for a future storm: shown as a watch, from its onset; no local action state', () => {
    const s = withOfficial(byId('storm-ahead'), 'Flood Watch', 38, 60);
    const [w] = officialAlerts(s);
    expect(w).toMatchObject({ event: 'Flood Watch', kind: 'watch', now: false });
    expect(w.when).toMatch(/^From /);
    expect(eventHero(s)).toEqual(eventHero(byId('storm-ahead')));
    expect(propertyFlood(s)!.state).toBe('potential');
    expect(Math.max(...chartBlocks(s).map(b => b.level))).toBe(2);
    const h = noContradiction(s);
    expect(parts(h).nws).toContain('nws-alerts nws-watch');
  });

  it('4 · Flood Warning and Flash Flood Warning without a model flood signal: prominent, nothing local', () => {
    for (const event of ['Flood Warning', 'Flash Flood Warning']) {
      for (const s of [calmWith('october', [{ event, startHour: 0, endHour: 6, flood: true }]),
                       withOfficial(byId('rain'), event, 0, 6)]) {
        expect(officialAlerts(s).map(a => [a.event, a.kind, a.now])).toEqual([[event, 'warning', true]]);
        expect(propertyFlood(s)?.state ?? 'none').toBe('none');
        const h = noContradiction(s), p = parts(h);
        expect(p.nws).toContain('nws-alerts nws-warning');                 // warning treatment, first on the card
        expect(p.nws).toContain(`National Weather Service: 1 weather warning: ${event[0]}${event.slice(1).toLowerCase()}`);
        expect(h).not.toContain('id="flood-h"');
      }
    }
  });

  it('5 · urgent official warning overlapping an unvalidated model flood signal: warning stays urgent, local guidance conditional', () => {
    const s = withOfficial(byId('storm'), 'Flash Flood Warning', 0, 12), plain = byId('storm');
    // the Extreme storm fixture already carries a Flood Watch; the warning comes first in the module
    expect(officialAlerts(s).map(a => [a.event, a.kind])).toEqual([['Flood Watch', 'watch'], ['Flash Flood Warning', 'warning']]);
    expect(eventHero(s)).toEqual(eventHero(plain));
    expect(propertyFlood(s)).toMatchObject({ state: 'potential', caveat: expect.stringMatching(/not yet validated/) });
    expect(propertyFlood(s)!.action).toMatch(IF_PRONE);
    const h = noContradiction(s), p = parts(h);
    expect(p.nws).toContain('nws-alerts nws-warning');
    expect(p.nws).toMatch(/1 warning · 1 watch: Flash flood warning · Flood watch/);
    expect(sandbagsCallouts(s)).toEqual([]);
  });

  it('6 · validated local risk meeting the action criteria: the driveway instruction, Sandbags, no caveat', () => {
    const s = validatedLocal(likelyHeavy()), e = eventHero(s)!;
    expect(stormVoice(s, floodStorm(s)!)).toBe('action');
    expect(e.advisory).toMatchObject({ action: 'Protect your driveway before the rain arrives.', risk: true });
    expect(e.advisory!.caveat).toBeUndefined();
    expect(propertyFlood(s)).toMatchObject({ state: 'validated', label: 'Localized flooding likely at this address',
                                             action: e.advisory!.action, caveat: null });
    expect(sandbagsCallouts(s).map(p => p.label)).toEqual(['Wed 4–8 AM']);
    const h = noContradiction(s);
    expect(h).toContain('fstate-validated');
    expect(h).not.toMatch(/isn.t validated|not yet validated at this address/);
    // validated but only plausible (below the action share): conditional, like any unvalidated signal
    const weak = validatedLocal(likelyHeavy()); weak.evidence!.pFlood = weak.evidence!.pFlood!.map(p => p && Math.min(p, 0.3));
    expect(eventHero(weak)!.advisory!.action).toMatch(IF_PRONE);
    expect(propertyFlood(weak)!.state).toBe('potential');
    // an official product beside a validated level changes nothing local
    expect(eventHero(withOfficial(validatedLocal(likelyHeavy()), 'Flood Watch', 38, 60))).toEqual(e);
  });

  it('7 · coastal flood advisory without a local drainage signal: the NWS module only', () => {
    for (const s of [calmWith('october', [{ event: 'Coastal Flood Advisory', startHour: 0, endHour: 9, flood: false }]),
                     withOfficial(byId('rain'), 'Coastal Flood Advisory', 0, 9)]) {
      expect(officialAlerts(s).map(a => [a.event, a.kind])).toEqual([['Coastal Flood Advisory', 'advisory']]);
      expect(s.evidence!.official ?? []).toEqual([]);                    // not a drainage flood product
      const h = noContradiction(s);
      expect(parts(h).nws).toContain('nws-alerts nws-advisory');
      expect(h).not.toContain('id="flood-h"');
    }
  });

  it('8 · official alert expires while heavy rain continues: the local guidance does not change', () => {
    const plain = byId('storm'), s = withOfficial(byId('storm'), 'Flash Flood Warning', 0, 3);
    expect(officialAlerts(s).some(a => a.event === 'Flash Flood Warning')).toBe(true);
    const aged = ageCard(s, 4);                                          // 1 PM: the warning ended at noon
    expect(officialAlerts(aged).some(a => a.event === 'Flash Flood Warning')).toBe(false);
    expect(eventHero(aged)).toEqual(eventHero(ageCard(plain, 4)));
    expect(propertyFlood(aged)).toEqual(propertyFlood(ageCard(plain, 4)));
    expect(stormVoice(aged, floodStorm(aged)!)).toBe(stormVoice(s, floodStorm(s)!));   // no step down at expiry
    expect(eventHero(aged)!.headline).toMatch(/^Heavy rain/);              // the forecast heavy rain is still said
    noContradiction(aged);
  });
});

describe('#51: the panel and the hero agree on every fixture and lab case', () => {
  it('Street flood risk carries the hero\'s own preparation line and caveat, and never an official state', () => {
    for (const s of [...scenarios, likelyHeavy(), validatedLocal(likelyHeavy()), withOfficial(likelyHeavy(), 'Flood Warning', 38, 60)]) {
      const e = eventHero(s), f = propertyFlood(s);
      if (!f || f.state === 'none' || e?.kind !== 'storm') continue;
      expect(f.action, s.id).toBe(e.advisory!.action);
      expect(f.caveat ?? undefined, s.id).toBe(e.advisory!.caveat);
      expect(['potential', 'validated']).toContain(f.state);
      expect(f.state === 'validated', s.id).toBe(e.advisory!.risk);
    }
  });
});
