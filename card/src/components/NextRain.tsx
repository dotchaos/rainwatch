import { Fragment } from 'react';
import type { Scenario } from '../types';
import { amountsVsTotal, tenths } from '../lib/derive';
import { INTENSITY_LEGEND } from '../lib/today';
import {
  dryStatement, dryWindows, headline, nextRain, rangeText,
  type Burst, type NativeInterval,
} from '../lib/nextrain';

/**
 * Next rain (module "Next weather event", Nov 30): a concise, chronological answer. The earliest qualifying event in
 * the whole available coverage, with its supported timing, intensity and amount, a useful dry stretch, and the forecast
 * evidence; or, with no event, how far the forecast is dry and where it stops. No bar: the hourly forecast is the
 * exploratory timeline. All values come from lib/nextrain.ts, which reads the engine's own states, intensities, gear
 * rungs and native intervals.
 */
const SRC_WORD: Record<NativeInterval['src'], string> = { radar: 'radar', model: 'model', nws: 'National Weather Service' };
/** A model period's average intensity (Dec 28 review): the period-level figure the hourly icons and strips are drawn
 *  from, kept here because the hours themselves don't carry it. */
const avgWord = (x: NativeInterval) => {
  if (x.res <= 1 || x.in === 0) return '';
  const r = x.in / x.res;
  return ` · ${r < 0.01 ? 'below measurable' : r < 0.10 ? 'light' : r < 0.20 ? 'moderate' : 'heavy'} on average`;
};
const intervalLine = (s: Scenario, x: NativeInterval, ref: number) =>
  `${rangeText(s, x.start, x.end, ref)}: ${x.in === 0 ? 'no rain' : `${Number(x.in.toFixed(3))}″`} · ${x.res === 1 ? '1-hour' : `${x.res}-hour`} ${SRC_WORD[x.src]} interval${avgWord(x)}`;
const chanceLine = (s: Scenario, c: { start: number; end: number; p: number | null; members: number; reduced: boolean }, ref: number) =>
  `${rangeText(s, c.start, c.end, ref)}: ${Math.round((c.p ?? 0) * c.members)} of ${c.members} forecast runs${c.reduced ? ' (not every model covers this period)' : ''}`;
/** "Dry stretch overnight · 10 PM–4 AM": each part after a " · " is kept on one line. */
// the separator stays outside the unbreakable span, so a long line can wrap before " · " instead of overflowing
// a sentence without a separator ("Dry from 1 AM tomorrow until Thursday morning") wraps freely
const nowrapRange = (x: string) => !x.includes(' · ') ? x
  : x.split(' · ').map((part, i) => <Fragment key={i}>{i ? ' · ' : ''}<span className="nr-nw">{part}</span></Fragment>);

export function NextRain({ s, nowMs }: { s: Scenario; nowMs?: number;
  /** Labs and older call sites: the bar (with its selection and fixture-only burst annotation) left this section on
   *  Nov 30; the hourly forecast is the exploratory timeline. Accepted and ignored. */
  burst?: Burst; selected?: number }) {
  const n = nextRain(s, nowMs);
  if (!n) return s.hazard === 'heat' ? null : <section className="nr" aria-labelledby="nr-h">
    <h2 className="section-title" id="nr-h">Next rain</h2>
    <p className="nr-headline">Rain forecast unavailable</p>
    <p className="nr-summary">This forecast doesn’t include the hourly rain states this section is built from.</p>
  </section>;
  const hl = headline(s, n), dry = hl ? dryWindows(s, n) : null;
  const none = hl ? null : dryStatement(s, n);
  return <section className="nr" aria-labelledby="nr-h">
    <h2 className="section-title" id="nr-h">Next rain</h2>
    {hl ? <><p className="nr-headline">{hl.text}</p>{hl.summary && <p className="nr-summary">{nowrapRange(hl.summary)}</p>}
        {hl.heaviest && <p className="nr-heaviest">{hl.heaviest}</p>}
        {hl.onset && <p className="nr-onset">{hl.onset}</p>}
        {hl.resumes && <p className="nr-resumes">{hl.resumes.replace(/ (AM|PM)/g, "\u00a0$1")}</p>}
        {hl.today && <p className="nr-today">{hl.today}</p>}
        {hl.continues && <p className="nr-continues">{hl.continues}</p>}
        {dry?.line && <p className={hl.continues ? 'nr-drystretch nr-after' : 'nr-drystretch'}>{nowrapRange(dry.line)}</p>}</>
      : <><p className="nr-headline">{none!.text}</p>{none!.note && <p className="nr-summary">{none!.note}</p>}</>}
    {hl && <RainEvidence s={s} n={n} a={hl.start} b={hl.through} dryEvidence={dry?.evidence ?? null} />}
  </section>;
}

/** The forecast evidence for rain between a and b (Next rain's, and Today's in the final architecture). */
export function RainEvidence({ s, n, a, b, dryEvidence }: { s: Scenario; n: NonNullable<ReturnType<typeof nextRain>>; a: number; b: number; dryEvidence: string | null }) {
  const rec = amountsVsTotal(s);
  const ev = n.periods.filter(p => p.start < b && a < p.end);
  const intervals = ev.flatMap(p => p.intervals).filter((v, i, x) => x.findIndex(q => q.start === v.start && q.src === v.src) === i);
  const chances = ev.flatMap(p => p.chances).filter((v, i, x) => x.findIndex(q => q.start === v.start) === i && v.p !== null && v.end - v.start > 1);
  if (!intervals.length && !chances.length) return null;
  return <details className="nr-evidence"><summary>Forecast evidence</summary>
      {intervals.length > 0 && <><p>Forecast amounts, at the resolution each source reports. Each amount is for its own interval:</p>
        <ul className="nr-intervals">{intervals.map(v => <li key={`${v.src}-${v.start}`}>{intervalLine(s, v, n.from)}</li>)}</ul></>}
      {chances.length > 0 && <><p>Model forecast periods: measurable rain at some time in the period, not throughout it:</p>
        <ul className="nr-intervals">{chances.map(c => <li key={`c-${c.start}`}>{chanceLine(s, c, n.from)}</li>)}</ul></>}
      {dryEvidence && <p>{dryEvidence}</p>}
      {chances.length > 0 && <p>In the hourly forecast and the day bars, a model period is drawn from these figures, not hour by hour: possible rain where rain is likely only at some time in the period, otherwise its average intensity. Neither means rain in every hour.</p>}
      <p>Intensity: {INTENSITY_LEGEND.map(l => `${l.name} ${l.range}`).join(' · ')}; over a model period, its average rate. Possible rain: the forecast can’t rule out measurable rain in that period.</p>
      {rec && <p>The storm total is {tenths(rec.totalIn)}″ from {rec.from} through {rec.to}; event amounts are sums of whole forecast intervals and are not the storm total.</p>}
    </details>;
}
