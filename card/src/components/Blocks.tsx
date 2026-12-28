import { Radar, Umbrella, Hourglass } from 'lucide-react';
import type { Scenario } from '../types';
import { WeatherIcon } from './WeatherIcon';
import { RainEvidence } from './NextRain';
import { nextEvent, nowBlock, precautions, todayBlock } from '../lib/blocks';
import { dryWindows } from '../lib/nextrain';
import type { RadarNow } from '../lib/radarnow';

/** Now (final architecture): one statement of the temperature and conditions, the radar observation with its time,
 *  and an immediate radar forecast when the nowcast supports one, set apart as a forecast. */
export function NowView({ s, rn, nowMs }: { s: Scenario; rn?: RadarNow | null; nowMs: number }) {
  const b = nowBlock(s, rn, nowMs), u = s.current.radarUrl;
  return <section className="now-next blk-now" id="today-h" aria-label="Now">
    <div className="now"><WeatherIcon name={b.icon} size={34} />{b.temp && <span className="now-temp">{b.temp}</span>}<span className="now-cond">{b.condition}</span></div>
    {b.observed && <p className="now-radar-obs">{b.observed}</p>}
    {b.prediction && <p className="now-predict"><span className="tag">Radar forecast</span>{nb(b.prediction)}</p>}
    {b.disagree && <p className="near-disagree" role="note"><strong>Radar and models differ.</strong> {b.disagree}</p>}
    {u && <a className="now-radar" href={u} target="_blank" rel="noopener noreferrer"
      aria-label="Live radar loop around this location (opens the National Weather Service radar)"><Radar size={15} aria-hidden />Live radar</a>}
  </section>;
}

/** Going outside: a conditional precaution; nothing at all when there is no useful one. */
export function PrecautionView({ s, rn, nowMs }: { s: Scenario; rn?: RadarNow | null; nowMs?: number }) {
  const ps = precautions(s, rn, nowMs);
  if (!ps.length) return null;
  return <section className="todo todo-outside" aria-labelledby="outside-h">
    <h2 className="section-title" id="outside-h">Going outside</h2>
    {ps.map(p => { const Icon = p.kind === 'wait' ? Hourglass : Umbrella;
      return <div className="todo-row" key={p.kind}><Icon size={20} aria-hidden /><span className="todo-text"><strong>{nb(p.text)}</strong></span></div>; })}
  </section>;
}

/** Clock times stay on one line ("1\u00a0PM"). */
const nb = (x: string) => x.replace(/(\d) (AM|PM)/g, '$1\u00a0$2');
/** Today: the shape of the whole calendar day, its temperatures and its rain; the forecast evidence collapsed. */
export function TodayView({ s, nowMs, rn }: { s: Scenario; nowMs?: number; rn?: RadarNow | null }) {
  const t = todayBlock(s, nowMs, rn);
  const dry = t.n ? dryWindows(s, t.n) : null;
  return <section className="nr blk-today" aria-labelledby="today-block-h">
    <h2 className="section-title" id="today-block-h">Today</h2>
    {t.observed && <p className="today-observed">{nb(t.observed)}</p>}
    {t.text.map((x, i) => <p key={i} className={i === 0 ? 'today-pattern' : 'today-detail'}>{nb(x)}</p>)}
    {(t.temps || t.amount) && <p className="today-facts">{[t.temps, t.amount].filter(Boolean).join(' ')}</p>}
    {t.n && <RainEvidence s={s} n={t.n} a={t.a} b={t.b} dryEvidence={dry?.evidence ?? null} />}
  </section>;
}

/** Next event: a meaningful change from the prevailing pattern; nothing when there is none. */
export function NextEventView({ s, nowMs }: { s: Scenario; nowMs?: number }) {
  const e = nextEvent(s, nowMs);
  if (!e) return null;
  return <section className={`nr blk-next blk-next-${e.kind}`} aria-labelledby="next-event-h">
    <h2 className="section-title" id="next-event-h">Next event</h2>
    <p className="nr-headline">{e.title}</p>
    {e.lines.map((x, i) => <p key={i} className="nr-summary">{nb(x)}</p>)}
  </section>;
}
