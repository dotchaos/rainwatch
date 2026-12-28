/**
 * Step 1 (Dec 27): Current conditions open a live radar loop centred on the place, in a new tab. The link belongs to
 * the observed "now" row only, appears in both hero variants, and is absent when the card carries no radarUrl.
 */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import { scenarios } from '../data/scenarios';
import type { Scenario } from '../types';

const URL = 'https://radar.weather.gov/?settings=v1_e30=';
const html = (s: Scenario) => renderToString(createElement(WeatherCard, { scenario: s }));
const nowSection = (h: string) => h.slice(h.indexOf('id="today-h"'), h.indexOf('</section>', h.indexOf('id="today-h"')));

describe('live radar link in Current conditions', () => {
  it('every scenario with a radarUrl shows one link, inside Current conditions, opening a new tab', () => {
    for (const base of scenarios) {
      const s = structuredClone(base) as Scenario;
      s.current.radarUrl = URL;
      const h = html(s), sec = nowSection(h);
      expect(h.split('class="now-radar"').length - 1, s.id).toBe(1);
      expect(sec, s.id).toContain('class="now-radar"');
      expect(sec).toContain(`href="${URL}"`);
      expect(sec).toMatch(/target="_blank" rel="noopener noreferrer"/);
    }
  });
  it('no radarUrl, no link', () => {
    for (const base of scenarios) expect(html(structuredClone(base) as Scenario)).not.toContain('now-radar');
  });
});
