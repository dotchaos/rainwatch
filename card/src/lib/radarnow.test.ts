import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { RadarNowContext, WeatherCard } from '../components/WeatherCard';
import { radarNowLine, type RadarNow } from './radarnow';
import { DEC28_9AM, DEC28_9AM_NOW } from './nextrain-cases';

const s = DEC28_9AM();                                   // generated 17:00Z, local 9 AM (PST)
const rn = (x: Partial<RadarNow>): RadarNow => ({ generated: '2026-12-28T17:41:00Z', frameTime: '2026-12-28T17:40:00Z',
  fresh: true, block: { dbz: 22, band: 'light' }, nearby: null, nearKm: 25, ...x });
const T = Date.parse('2026-12-28T17:43:00Z');

describe('observed radar now (five-minute cycle)', () => {
  it('names the frame time in local time and the band at the block', () => {
    expect(radarNowLine(s, rn({}), T)).toBe('Radar 9:40 AM: light rain around your block');
  });
  it('adds stronger rain nearby with distance and direction', () => {
    expect(radarNowLine(s, rn({ nearby: { band: 'heavy', km: 8, dir: 'south' } }), T))
      .toBe('Radar 9:40 AM: light rain around your block; heavy rain about 8 km south');
  });
  it('never says dry or over: no echo reads as no rain showing', () => {
    const l = radarNowLine(s, rn({ block: { dbz: null, band: 'none' }, nearby: { band: 'light', km: 12, dir: 'west' } }), T)!;
    expect(l).toBe('Radar 9:40 AM: no rain showing around your block; light rain about 12 km west');
    expect(l).not.toMatch(/\b(dry|over|clear|ended|stopped)\b/i);
  });
  it('is hidden when the frame is more than 20 minutes old, missing, or the block is outside it', () => {
    expect(radarNowLine(s, rn({}), Date.parse('2026-12-28T18:01:00Z'))).toBeNull();
    expect(radarNowLine(s, rn({ frameTime: null }), T)).toBeNull();
    expect(radarNowLine(s, rn({ block: null }), T)).toBeNull();
    expect(radarNowLine(s, null, T)).toBeNull();
  });
  it('sits in Current conditions with Live radar; the forecast sections are unchanged', () => {
    const plain = renderToString(createElement(WeatherCard, { scenario: s, nowMs: DEC28_9AM_NOW } as never));
    const html = renderToString(createElement(RadarNowContext.Provider, { value: { rn: rn({}), nowMs: T } },
      createElement(WeatherCard, { scenario: s, nowMs: DEC28_9AM_NOW } as never)));
    // the Now block (card architecture, Dec 28): observation above Live radar
    const cur = html.slice(html.indexOf('aria-label="Now"'), html.indexOf('Live radar') + 20);
    expect(cur).toContain('Radar 9:40 AM: light rain around your block');
    // one reading of now (Dec 28 review): the observation also sets the condition and Today's opening; the rest of
    // the card is the forecast, unchanged
    expect(html.slice(html.indexOf('id="next-event-h"'))).toBe(plain.slice(plain.indexOf('id="next-event-h"')));
  });
});
