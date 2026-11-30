import { Fragment, useEffect, useRef, useState } from 'react';
import type { Scenario } from '../types';
import { amountsVsTotal, tenths } from '../lib/derive';
import { INTENSITY_LEGEND } from '../lib/today';
import {
  axis, amountText, shownAmount, BURST_TEXT, burstHeading, CLASS_NAME, dryStatement, dryStretch, headline, nextRain, periodKey,
  clockAtFrac, rangeText, resolvePeriod, fitTicks, type Burst, type NativeInterval, type Period,
} from '../lib/nextrain';

/**
 * Next rain (final implementation specification, Nov 29): heading, headline, summary, one continuous bar from the
 * actual current time over the existing horizon, the fixture-only burst annotation, the selected period's details
 * (only after the reader picks one), a useful dry stretch, and the forecast evidence. All values come from
 * lib/nextrain.ts, which reads the engine's own states, intensities, gear rungs and native intervals.
 */
const SRC_WORD: Record<NativeInterval['src'], string> = { radar: 'radar', model: 'model', nws: 'National Weather Service' };
const intervalLine = (s: Scenario, x: NativeInterval, ref: number) =>
  `${rangeText(s, x.start, x.end, ref)}: ${x.in === 0 ? 'no rain' : `${Number(x.in.toFixed(3))}″`} · ${x.res === 1 ? '1-hour' : `${x.res}-hour`} ${SRC_WORD[x.src]} interval`;
/** "Dry stretch overnight · 10 PM–4 AM": each part after a " · " is kept on one line. */
// the separator stays outside the unbreakable span, so a long line can wrap before " · " instead of overflowing
const nowrapRange = (x: string) => x.split(' · ').map((part, i) => <Fragment key={i}>{i ? ' · ' : ''}<span className="nr-nw">{part}</span></Fragment>);
// Dry is the bar's base colour and is left out of the key (design decision, Nov 29: it is what lets the key fit 320px)
const LEGEND_ORDER: Period['cls'][] = ['possible', 'light', 'moderate', 'heavy', 'unknown'];
/** Compact key labels (Nov 29); the full class names stay as each entry's accessible name. */
const LEGEND_SHORT: Partial<Record<Period['cls'], string>> = { possible: 'Poss.', light: 'Light', moderate: 'Mod.', heavy: 'Heavy', unknown: 'No data' };
const pct = (p: number) => `${Math.round(p * 100)}%`;
const RANGE: Partial<Record<Period['cls'], string>> = {
  light: INTENSITY_LEGEND[0].range, moderate: INTENSITY_LEGEND[1].range, heavy: INTENSITY_LEGEND[2].range,
};

function periodLabel(s: Scenario, p: Period, ref: number) {
  const shown = shownAmount(p.amountIn);
  const a = shown !== null ? `, ${amountText(shown).toLowerCase().replace('″', ' inches')}` : '';
  return `${rangeText(s, p.start, p.end, ref)}, ${CLASS_NAME[p.cls].toLowerCase()}${a}`;
}

function Details({ s, p, from: ref, onClose }: { s: Scenario; p: Period; from: number; onClose: () => void }) {
  const wet = p.cls !== 'dry' && p.cls !== 'unknown';
  return <div className="nr-panel" role="region" aria-label={`Details, ${rangeText(s, p.start, p.end, ref)}`} aria-live="polite">
    <div className="nr-panel-top">
      <strong>{rangeText(s, p.start, p.end, ref)}</strong>
      <button type="button" className="nr-close" onClick={onClose}>Close</button>
    </div>
    <p className="nr-panel-state">{CLASS_NAME[p.cls]}{RANGE[p.cls] ? ` · ${RANGE[p.cls]}` : ''}</p>
    {p.cls === 'unknown' ? <p>No forecast data for these hours. They are not known to be dry.</p> : <>
      {wet || p.cls === 'possible'
        ? p.amountIn === null ? <p>No amount for exactly these hours: the forecast intervals don’t line up with them.</p>
          : shownAmount(p.amountIn) !== null ? <p>{amountText(p.amountIn)}</p> : null
        : null}
      {p.hourly.some(h => h.p !== null) && <div className="nr-hourly">
        <span>Chance of measurable rain, each hour</span>
        <ul>{p.hourly.map(h => <li key={h.hour}>{clockAtFrac(s, h.hour)} {h.p === null ? '—' : pct(h.p)}</li>)}</ul>
      </div>}
      {p.intervals.length > 0 && <div className="nr-native">
        <span>Forecast intervals</span>
        <ul>{p.intervals.map(x => <li key={x.start}>{intervalLine(s, x, ref)}</li>)}</ul>
      </div>}
    </>}
  </div>;
}

export function NextRain({ s, nowMs, burst, selected }: { s: Scenario; nowMs?: number; burst?: Burst; selected?: number }) {
  const n = nextRain(s, nowMs);
  const plot = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  // selection is kept as an absolute time across refreshes; nothing is selected until the reader picks a period
  const [key, setKey] = useState<number | null>(() => {
    if (!n || selected === undefined) return null;
    const p = n.periods.find(q => Math.floor(q.start) <= selected && selected < q.end);
    return p ? periodKey(s, p) : null;
  });
  useEffect(() => {
    const el = plot.current; if (!el || typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(([e]) => setWidth(e.contentRect.width)); ro.observe(el);
    return () => ro.disconnect();
  }, []);
  if (!n) return s.hazard === 'heat' ? null : <section className="nr" aria-labelledby="nr-h">
    <h2 className="section-title" id="nr-h">Next rain</h2>
    <p className="nr-headline">Rain forecast unavailable</p>
    <p className="nr-summary">This forecast doesn’t include the hourly rain states the timeline is drawn from.</p>
  </section>;
  const span = n.to - n.from, x = (h: number) => `${((h - n.from) / span) * 100}%`, w = (a: number, b: number) => `${((b - a) / span) * 100}%`;
  const sel = resolvePeriod(s, n, key);
  const toggle = (p: Period) => setKey(sel === p ? null : periodKey(s, p));
  const hl = headline(s, n), dry = dryStretch(s, n), rec = amountsVsTotal(s);
  const ax = axis(s, n), ticks = fitTicks(ax.ticks, span, width || undefined);
  const hasUnknown = n.periods.some(p => p.cls === 'unknown');
  const intervals = n.periods.flatMap(p => p.intervals).filter((v, i, a) => a.findIndex(q => q.start === v.start && q.src === v.src) === i);
  const showBurst = burst && burst.end > n.from && burst.start < n.to;
  const evidence = <details className="nr-evidence"><summary>Forecast evidence</summary>
    <p>Periods on the bar:</p>
    <ul className="nr-periods">{n.periods.map(p => <li key={p.start}>
      <button type="button" className="nr-link" aria-pressed={sel === p} onClick={() => toggle(p)}>{periodLabel(s, p, n.from)}</button></li>)}</ul>
    {intervals.length > 0 && <><p>Forecast amounts, at the resolution each source reports. Each amount is for its own interval:</p>
      <ul className="nr-intervals">{intervals.map(v => <li key={`${v.src}-${v.start}`}>{intervalLine(s, v, n.from)}</li>)}</ul></>}
    <p>Intensity: {INTENSITY_LEGEND.map(l => `${l.name} ${l.range}`).join(' · ')}. Possible rain: the forecast can’t rule out measurable rain that hour.</p>
    {rec && <p>The storm total above is {tenths(rec.totalIn)}″ from {rec.from} through {rec.to}; period amounts are sums of whole forecast intervals and are not the storm total.</p>}
  </details>;

  return <section className="nr" aria-labelledby="nr-h">
    <h2 className="section-title" id="nr-h">Next rain</h2>
    {n.dryDay ? <p className="nr-headline">{dryStatement(s, n)}</p> : <>
      {hl ? <><p className="nr-headline">{hl.text}</p>{hl.summary && <p className="nr-summary">{nowrapRange(hl.summary)}</p>}
        {hl.heaviest && <p className="nr-heaviest">{hl.heaviest}</p>}</>
        : <p className="nr-headline">{dryStatement(s, n)}</p>}
      <div className="nr-chart">
        {showBurst && <span className="nr-burst-label" aria-hidden style={{ left: x(Math.max(burst.start, n.from)) }}>Possible burst</span>}
        <div className="nr-plot" ref={plot} role="group" aria-label={`Rain over the next ${span.toFixed(0)} hours`}
          onKeyDown={e => { if (e.key === 'Escape' && sel) { e.preventDefault(); setKey(null); } }}>
          <div className="nr-bar">{n.periods.map((p, i) =>
            <button type="button" key={p.start} className={`nr-seg nr-${p.cls}${i > 0 && n.periods[i - 1].cls === p.cls ? ' nr-split' : ''}${sel === p ? ' sel' : ''}`} aria-pressed={sel === p}
              data-from={p.start} data-to={p.end} data-cls={p.cls} aria-label={periodLabel(s, p, n.from)}
              style={{ left: x(p.start), width: w(p.start, p.end) }} onClick={() => toggle(p)} />)}</div>
          {sel && <span className="nr-outline" aria-hidden style={{ left: x(sel.start), width: w(sel.start, sel.end) }} />}
          {showBurst && <span className="nr-burst" aria-hidden data-from={burst.start} data-to={burst.end}
            style={{ left: x(Math.max(burst.start, n.from)), width: w(Math.max(burst.start, n.from), Math.min(burst.end, n.to)) }} />}
        </div>
        <div className="nr-axis" aria-hidden>
          <span className="nr-now">Now</span>
          {ticks.map(t => <span key={t.at} className="nr-tick" style={{ left: x(t.at) }}>{t.text}</span>)}
        </div>
        <div className="nr-days" aria-hidden>{ax.days.filter(d => d.to - d.from >= 3).map(d =>
          <span key={d.from} style={{ left: x((d.from + d.to) / 2) }}>{d.text}</span>)}</div>
        <ul className="nr-legend" aria-label="Key">{LEGEND_ORDER.filter(c => n.periods.some(p => p.cls === c)).map(c =>
          <li key={c}><i className={`nr-sw nr-${c}`} aria-hidden /><span aria-hidden="true">{LEGEND_SHORT[c]}</span>
            <span className="sr-only">{c === 'unknown' ? 'No forecast data' : CLASS_NAME[c]}</span></li>)}</ul>
      </div>
      {hasUnknown && <p className="nr-unknown-note">Hatched: no forecast data for those hours. They are not known to be dry.</p>}
      {showBurst && <div className="nr-burst-note"><strong>{burstHeading(s, burst)}</strong><p>{BURST_TEXT}</p></div>}
      {sel && <Details s={s} p={sel} from={n.from} onClose={() => setKey(null)} />}
      {dry && <p className="nr-drystretch">{nowrapRange(dry)}</p>}
    </>}
    {evidence}
  </section>;
}
