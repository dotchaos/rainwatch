/** Default selection (Nov 19): an interval is selected automatically only when the engine classifies a rain event
 *  (hazard 'rain' or 'flood'). With hazard 'none' nothing is selected and no detail card shows until the reader picks. */
import { describe, expect, it } from 'vitest';
import { createElement } from 'react';
import { renderToString } from 'react-dom/server';
import { WeatherCard } from '../components/WeatherCard';
import type { Scenario } from '../types';
import { liveThu, liveThuLight, stormWed, stormWedNight } from './cases';
import { absHour, defaultSelection, eligibleBars, initialSelection, intervalDetail, rainEventExpected, rainEventHours, resolveSelection, todayTimeline } from './today';

const html = (s: Scenario, selected?: number) => renderToString(createElement(WeatherCard, { scenario: s, selected }))
  .replace(/<!-- -->/g, '').replace(/&quot;/g, '"').replace(/&#x27;/g, "'");
const radios = (h: string) => [...h.matchAll(/role="radio" aria-checked="(true|false)" tabindex="(-?\d)"[^>]*data-from="(\d+)"/g)]
  .map(m => ({ checked: m[1] === 'true', tab: +m[2], from: +m[3] }));

describe('light rain only (archived Thu 8:29 AM card: "Only a slight chance of showers")', () => {
  const s = liveThuLight(), t = todayTimeline(s)!, h = html(s);
  it('the engine classifies no rain event', () => {
    expect(s.hazard).toBe('none');
    expect(s.insight?.headline).toBe('Only a slight chance of showers');
    expect(rainEventExpected(s)).toBe(false);
  });
  it('nothing is selected and no detail card is shown', () => {
    expect(resolveSelection(s, t, null)).toBeNull();
    expect(h).not.toContain('interval-card');
    expect(radios(h).some(r => r.checked)).toBe(false);
  });
});

describe('rain event: the default belongs to the event', () => {
  const overlaps = (b: { start: number; end: number }, ev: { start: number; end: number }[]) => ev.some(e => b.start < e.end && e.start < b.end);
  it('event hours are the engine\'s own (timeline intervals, same stretches as rainTotals)', () => {
    const s = liveThu();
    expect(rainEventHours(s)).toEqual([{ start: 2, end: 3 }]);
    expect(s.rainTotals!.map(x => [x.startHour, x.endHour])).toEqual([[2, 3]]);
    expect(rainEventHours(liveThuLight())).toEqual([]);
  });
  for (const [name, mk] of [['Tue 11:35 AM (flood)', stormWed], ['Wed 12:51 AM (flood, overlap)', stormWedNight]] as const) {
  }
  it('a heavier interval outside the event never wins the default', () => {
    // same storm, but the engine's event is only 1–4 AM Wed (.07"): the .75" 7–10 AM interval is outside it
    const s = stormWed(); s.timeline = { ...s.timeline!, intervals: [{ startHour: 14, endHour: 17, severity: 1, confidence: 'unknown' }] };
    const t = todayTimeline(s)!, sel = defaultSelection(s, t)!;
    expect([sel.start, sel.end, sel.in]).toEqual([14, 17, 0.072]);
    expect(initialSelection(t)!.start).toBe(20);
  });
});

describe('radar overlap', () => {
  it('with a rain event, the shortened model interval is never the default', () => {
    for (const s of [stormWedNight(), liveThu()]) {
      const t = todayTimeline(s)!, over = t.bars.find(b => b.coversFrom !== null)!, sel = resolveSelection(s, t, null)!;
      expect(over).toBeDefined();
      expect(sel).not.toBe(over);
      expect(eligibleBars(t)).not.toContain(over);
    }
  });
  it('without a rain event, an overlap card selects nothing, and the overlap interval stays non-selectable', () => {
    const s = { ...liveThu(), hazard: 'none' } as Scenario, t = todayTimeline(s)!, over = t.bars.find(b => b.coversFrom !== null)!;
    expect(resolveSelection(s, t, null)).toBeNull();
    const h = html(s);
    expect(h).not.toContain('interval-card');
    expect(radios(h).map(x => x.from)).not.toContain(over.start);
    expect(resolveSelection(s, t, absHour(s, over.start))).toBeNull();     // choosing it is not possible either
  });
});

describe('manual selection', () => {
  const s = liveThuLight(), t = todayTimeline(s)!, pick = eligibleBars(t).find(b => b.kind === 'rain')!;
  it('on a rain-event card, a manual choice still wins over the default', () => {
    const r = stormWed(), rt = todayTimeline(r)!, other = eligibleBars(rt).find(b => b !== initialSelection(rt))!;
    expect(resolveSelection(r, rt, absHour(r, other.start))).toBe(other);
  });
});
