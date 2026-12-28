import { createContext, useContext, useEffect, useRef, useState } from 'react';
import type React from 'react';
import { MapPin, Radar, ShieldAlert, Footprints, Sun, ChevronDown, Umbrella, Shirt, Droplets, TriangleAlert, Info } from 'lucide-react';
import type { Scenario } from '../types';
import { isUnknown, showTimeline } from '../lib/rules';
import { edgeNote, eventHero, fiveDays, heroNowNext, hourLabel, hourlyIcon, type EventHero, rainAmount, stripCoverageNote, stripWords, type FiveDayRow } from '../lib/derive';
import { WeatherIcon } from './WeatherIcon';
import { NextRain } from './NextRain';
import { isStale, type Burst } from '../lib/nextrain';
import { radarNowLine, type RadarNow } from '../lib/radarnow';
import type { GraphStyle, PotentialStyle } from './Timeline';
import { hourlyGrid, alertSummary, coastalFloodActive, firstVisibleTile, hourlyDayHeading, clockRange, dayClock, dayCoverage, dayInStormTotal, stormTotalWindow, nearDisagreement, officialAlerts, goingOutside, periodNote, propertyFlood } from '../lib/today';

/**
 * The integrated card (v0.12). One composition for every scenario:
 * 1 Now & next · 2 3-day gear forecast (graph, when useful) · 3 Hourly forecast · 4 Next 5 days.
 * Every word and window comes from src/lib/derive.ts; components never hard-code scenario wording.
 */
const deg = (v: number | null) => v === null ? '—' : `${v}°`;

/** Identity, then location and when the forecast was updated (local time). */
function Header({ s }: { s: Scenario }) {
  const time = s.observedAt.split('·').pop()!.trim();
  return <header className="masthead">
    <div className="brand"><strong>Rainwatch</strong><span>Weather when it matters</span></div>
    <div className="location"><span><MapPin size={16} /><strong>{s.location}</strong></span><small className="updated">Updated {time}</small></div>
  </header>;
}

/** Current conditions' one-tap live radar (step 1, Dec 27): the animated loop centred on this place, in a new tab.
 *  An observation tool, not a forecast: it sits with what is happening now and says nothing about later. */
function LiveRadar({ s }: { s: Scenario }) {
  const u = s.current.radarUrl, obs = useContext(RadarNowContext), line = radarNowLine(s, obs.rn, obs.nowMs);
  if (!u && !line) return null;
  return <>
    {line && <p className="now-radar-obs" role="status">{line}</p>}
    {u && <a className="now-radar" href={u} target="_blank" rel="noopener noreferrer"
      aria-label="Live radar loop around this location (opens the National Weather Service radar)"><Radar size={15} aria-hidden />Live radar</a>}
  </>;
}

/** The latest now.json (live card only; fixtures and labs have none) and the device clock it is judged by. */
export const RadarNowContext = createContext<{ rn: RadarNow | null; nowMs: number }>({ rn: null, nowMs: 0 });

/** 1. Now & next: current conditions, then the headline, its detail and one actionable line. */
/** 1a. Event-first hero (v0.26): "Next up" / "Now", the event, its amount and timing in one sentence, its duration,
 *  then one shield line of preparation with the caveat and an evidence link under it. */
function EventHeroView({ s, e }: { s: Scenario; e: EventHero }) {
  const c = s.current, tw = e.kind === 'storm' ? stormTotalWindow(s) : null;
  const rest = e.amount && e.sentence.startsWith(e.amount) ? e.sentence.slice(e.amount.length) : null;
  return <section className="now-next event-hero" id="today-h" aria-label="Current conditions and forecast">
    <div className="now"><WeatherIcon name={c.icon} size={34} /><span className="now-temp">{deg(c.temperatureF)}</span><span className="now-cond">{c.condition} now</span>
      {(c.highF !== null || c.lowF !== null) && <span className="now-hilo" aria-label={`Today's high ${deg(c.highF)}, low ${deg(c.lowF)}`}>{deg(c.highF)} / {deg(c.lowF)}</span>}</div>
    <LiveRadar s={s} />
    <hr className="hero-divider" />
    <div className="event-label">{e.section}</div>
    <p className="headline">{e.headline}</p>
    <p className="headline-detail event-sentence">{rest !== null ? <><strong>{e.amount}</strong>{rest}</> : e.sentence}</p>
    <p className="event-duration"><span>Duration:</span> {e.duration}</p>
    {tw && <p className="event-duration total-window"><span>Storm total:</span> {dayClock(s, tw.from)} – {dayClock(s, tw.to)}</p>}
  </section>;
}

export function NowAndNext({ s }: { s: Scenario }) {
  const e = eventHero(s);
  if (e) return <EventHeroView s={s} e={e} />;
  // ordinary rain and calm days have no hero headline, and the upcoming-event panel is gone (Nov 30): the persistent
  // modules answer those questions; exceptional heat and flood keep their hero
  const n = heroNowNext(s);
  return <section className="now-next" id="today-h" aria-label="Current conditions and forecast">
    <div className="now"><WeatherIcon name={s.current.icon} size={34} /><span className="now-temp">{deg(s.current.temperatureF)}</span><span className="now-cond">{s.current.condition} now</span></div>
    <LiveRadar s={s} />
    {n && <><hr className="hero-divider" /><p className="headline">{n.headline}</p>{n.detail && <p className="headline-detail">{n.detail}</p>}</>}
  </section>;
}


/** Official alerts from the National Weather Service, apart from Rainwatch's own signals: a panel that names the
 *  issuer first. Flood products are here too (#51): their urgency is the product's own (warnings and watches keep the
 *  stronger treatment), independent of Rainwatch's local flood signal in Street flood risk. */
function OfficialAlerts({ s }: { s: Scenario }) {
  const al = officialAlerts(s), sum = alertSummary(al);
  if (!sum) return null;
  // warnings (and watches) keep a stronger treatment, and a warning starts open: it is never folded into a quiet summary
  const strong = sum.top === 'warning' || sum.top === 'watch', Icon = strong ? TriangleAlert : Info;
  return <details className={`nws-alerts nws-${sum.top}`}>
    <summary aria-label={`National Weather Service: ${sum.label}: ${sum.names}`}>
      <Icon size={20} aria-hidden /><span className="nws-sum"><strong>{sum.label}</strong><span>{sum.names}</span></span>
      <ChevronDown className="nws-chev" size={18} aria-hidden /></summary>
    <div className="nws-body">
      <p className="nws-issuer">National Weather Service</p>
      <ul>{al.map((a, i) => <li key={i}><strong>{a.event}</strong><span>{a.when}</span>
        {a.url && <a href={a.url} target="_blank" rel="noopener noreferrer">Official alert</a>}</li>)}</ul>
    </div>
  </details>;
}

/** The engine's next-hours radar/model comparison in plain words, only when it matters for a near-term decision. */
function NearDisagreement({ s }: { s: Scenario }) {
  const t = nearDisagreement(s);
  return t ? <p className="near-disagree" role="note"><strong>Radar and models differ.</strong> {t}</p> : null;
}

const OUTSIDE_ICON = { 0: Shirt, 1: Umbrella, 2: Footprints, heat: Sun } as const;
/** Going outside: one clothing call for the next six hours, with when it starts if it is not needed now (Nov 30). A
 *  recommendation, not a visualization: the hourly forecast is where the hours are explored. */
function GoingOutside({ s }: { s: Scenario }) {
  const g = goingOutside(s), Icon = OUTSIDE_ICON[g.level];
  return <section className="todo todo-outside" aria-labelledby="outside-h">
    <h2 className="section-title" id="outside-h">Going outside</h2>
    {g.now && (() => { const NowIcon = OUTSIDE_ICON[g.now.level]; return <div className="todo-row todo-now"><NowIcon size={20} aria-hidden />
      <span className="todo-text"><strong>{g.now.label}</strong><span>Now</span></span></div>; })()}
    {g.then && <div className="todo-row todo-now"><Umbrella size={20} aria-hidden />
      <span className="todo-text"><strong>{g.then.label}</strong><span>{g.then.detail}</span></span></div>}
    <div className="todo-row"><Icon size={20} aria-hidden /><span className="todo-text"><strong>{g.label}</strong>{g.detail && <span>{g.detail}</span>}</span></div>
  </section>;
}

/** Flood risk (property flooding): prominent, and placed before Going outside, when there is a signal; nothing when
 *  there is none (Nov 22). The model signal is never shown as a calibrated chance of flooding. */
function FloodRisk({ s }: { s: Scenario }) {
  const f = propertyFlood(s);
  if (!f) return null;
  const coastal = coastalFloodActive(s) ? <p className="coastal-note">Coastal flood advisories cover a different hazard.</p> : null;
  // no elevated signal: the section is left off the card entirely, coastal note included (Nov 22 decision)
  if (f.state === 'none') return null;
  // a model signal reads as information (neutral panel, accent rule, droplets); only a validated local level gets the
  // shield and the warning panel (#51: an official product has its own panel, never this one)
  const Icon = f.state === 'potential' ? Droplets : ShieldAlert;
  return <section className={`todo todo-flood fstate-${f.state}`} aria-labelledby="flood-h">
    <h2 className="section-title" id="flood-h">Street flood risk</h2>
    <div className="flood-panel">
      <div className="flood-label"><Icon size={20} aria-hidden /><strong>{f.label}</strong></div>
      {f.source && <p className="flood-source">{f.source}</p>}
      {f.action && <p className="flood-action">{f.action}</p>}
      {f.caveat && <p className="flood-caveat">{f.caveat}</p>}
      {f.evidence.length > 0 && <details className="event-evidence"><summary>Why Rainwatch is flagging this</summary>
        <dl>{f.evidence.map(x => <div key={x.label}><dt>{x.label}</dt><dd>{x.value}</dd></div>)}</dl></details>}
    </div>
    {coastal}
  </section>;
}

/** 3. Hourly forecast: every hour from the current one, in a row that scrolls sideways. A flat row with percentage
 *  widths (as rendered reliably on iOS); each day's label is a zero-width marker before its first hour that pins to
 *  the row's left edge, the next day's label covering it as it arrives (v0.18.1). Without sticky support the labels
 *  simply sit above each day's first hour. */

/** The hourly row with a day heading that follows the scroll: the calendar day (forecast-local) of the first tile at
 *  least half visible. Updated on scroll (touch and programmatic), on resize, and when the forecast changes. */
function HourlyRow({ s, children, grid = false }: { s: Scenario; children: React.ReactNode; grid?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  const [day, setDay] = useState(() => hourlyDayHeading(s, 0));
  useEffect(() => {
    const el = ref.current; if (!el) return;
    const update = () => {
      const tiles = [...el.querySelectorAll<HTMLElement>('.hcell[data-from], .hour[data-from]')];
      const i = firstVisibleTile(tiles.map(n => ({ left: n.offsetLeft - el.offsetLeft, width: n.offsetWidth })), el.scrollLeft);
      const at = tiles[i] ? Number(tiles[i].dataset.from) : 0;
      setDay(hourlyDayHeading(s, at));
    };
    update();
    el.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(update) : null; ro?.observe(el);
    return () => { el.removeEventListener('scroll', update); window.removeEventListener('resize', update); ro?.disconnect(); };
  }, [s]);
  return <>
    <p className="hourly-day" aria-live="polite">{day}</p>
    <div className="hours-fade"><div className="hours-scroll" role={grid ? undefined : 'list'} aria-label={grid ? undefined : 'Hourly forecast'} ref={ref}>{children}</div></div>
  </>;
}

function Hourly({ s }: { s: Scenario }) {
  if (s.rainBlocks) return <HourlyGrid s={s} />;
  const items: React.ReactNode[] = [];
  s.hourly.forEach((h, i) => {
    const at = h.hour ?? i, l = hourLabel(s, at), icon = isUnknown(s, at) ? 'unknown' : hourlyIcon(s, at, h.icon);
    if (i === 0 || l.day) items.push(<em className="hour-pin" aria-hidden key={`pin-${at}`}>{i === 0 ? 'Today' : l.day}</em>);
    items.push(<div className={`hour${l.day && i > 0 ? ' hour-midnight' : ''}`} role="listitem" key={at} aria-label={`${l.day ? `${l.day} ` : ''}${l.text}`}>
      <span>{l.text}</span><WeatherIcon name={icon} size={24} label /><strong>{deg(h.temperatureF)}</strong></div>);
  });
  return <section className="next-hours"><div className="section-heading"><strong>Hourly forecast</strong><span>Local time</span></div>
    <div className="hours-fade"><div className="hours-scroll" role="list" aria-label="Hourly forecast">{items}</div></div></section>;
}

/** Hourly forecast on a continuous hourly scale (presentation refinement, Nov 19): equal-width hour cells with each
 *  hour's own condition and temperature; underneath, one rain band per actual source interval, so a 3-hour model total
 *  visibly belongs to its whole period (one amount, "3h total", faint hour guides) and is never repeated per hour. */
function HourlyGrid({ s }: { s: Scenario }) {
  const g = hourlyGrid(s), W = 'var(--hcell)';
  const at = (h: number) => `calc(${h} * ${W})`, pos = (h: number) => at(h - g.from);   // placed from the row's first hour (now)
  return <section className="next-hours"><div className="section-heading"><strong>Hourly forecast</strong><span>Local time</span></div>
    <HourlyRow s={s} grid>
      <div className="hgrid" style={{ width: at(g.hours - g.from) }}>
        <div className="hgrid-cells" role="list" aria-label="Hourly forecast">{g.cells.map(c =>
          <div key={c.at} className={`hcell${c.day ? ' hcell-midnight' : ''}`} role="listitem" data-from={c.at} data-to={c.at + 1}
            aria-label={`${c.day ? `${c.day} ` : ''}${c.text}, ${c.unknown ? 'no forecast' : deg(c.temp)}${periodNote(s, c.at) ? `, ${periodNote(s, c.at)}` : ''}`}>
            <span className="hcell-time">{c.text}</span>
            <WeatherIcon name={c.icon} size={22} label /><strong>{c.unknown ? '—' : deg(c.temp)}</strong>
          </div>)}</div>
        {g.noData.length > 0 && <div className="hgrid-bands" role="list" aria-label="Hours without forecast data">
          {g.noData.map(n => <div key={`nd-${n.start}`} role="listitem" aria-label={`${clockRange(s, n.start, n.end)}: no data`}
            className="hband hband-nodata" data-from={n.start} data-to={n.end} style={{ left: pos(n.start), width: at(n.end - n.start) }}>
            <small>No data</small></div>)}</div>}
      </div>
    </HourlyRow>
  </section>;
}

/** A day's rain amount, only when it is rain worth a number (see DISPLAY-RULES.md, Rain amounts). */
const dayAmount = (d: Scenario['days'][number]) => {
  const a = rainAmount(d.rainIn); if (!a) return null;
  return (d.rainIn ?? 0) >= 0.1 || /rain|shower|storm|drizzle/i.test(d.description) ? a : null;
};

const pct = (L: number) => `${(L / 24) * 100}%`;

/** One day's strip: local midnight to midnight on the shared axis (a continuous track; the axis above is the reference). Rain shows how hard it typically falls
 *  (light, moderate, heavy), not the gear rung; dry is one flat neutral; no forecast is hatched; today before now is empty. */
const STRIP_KEY: Record<'possible' | 'light' | 'moderate' | 'heavy' | 'unknown', [string, string]> = {
  possible: ['Poss.', 'Possible rain'], light: ['Light', 'Light rain'], moderate: ['Mod.', 'Moderate rain'], heavy: ['Heavy', 'Heavy rain'],
  unknown: ['No data', 'No forecast data'],
};

function Strip({ r }: { r: FiveDayRow }) {
  // a measurable day total with no classified hour: no strip at all, never a dry one (Nov 30)
  if (r.timingUncertain) return <p className="strip-uncertain" aria-label={`${r.label}: rain timing uncertain`}>Rain timing uncertain</p>;
  return <div className="strip-wrap">
    <div className="strip" role="img" aria-label={`${r.label}: ${stripWords(r)}`}>
      {r.segs.map(g => <span key={g.from} className={`seg seg-${g.kind}${g.intensity ? ` i${g.intensity}` : ''}`}
        data-from={g.from} data-to={g.to} style={{ left: pct(g.from), width: pct(g.to - g.from) }} />)}
    </div>
    {r.now !== null && <i className="now-mark" data-at={r.now} style={{ left: pct(r.now) }} />}
    {r.continuesFromPrev && <b className="cont cont-in" aria-hidden />}
    {r.continuesIntoNext && <b className="cont cont-out" aria-hidden />}
  </div>;
}

/** Five compact day rows on one shared axis (lab, v0.13): rain amount leads, Dry stays quiet. */
function FiveDays({ s, rows }: { s: Scenario; rows: FiveDayRow[] }) {
  const shown = rows.filter((r, k) => !(k === 0 && r.label === 'Today')), note = stripCoverageNote(s);
  // the compact key (as Next rain's): only the classes on the shown strips, Dry omitted; full names for screen readers
  const has = (kind: string, i?: number) => shown.some(r => !r.timingUncertain && r.segs.some(g => g.kind === kind && (i === undefined || g.intensity === i)));
  const key = ([['possible', has('possible')], ['light', has('rain', 1)], ['moderate', has('rain', 2)], ['heavy', has('rain', 3)], ['unknown', has('unknown')]] as const)
    .filter(([, on]) => on).map(([c]) => c);
  return <div className="five-days">
    <ol className="five-rows">{rows.map((r, k) => k === 0 && r.label === 'Today' ? null : <li className={`five-row${k === 1 ? ' five-row-next' : ''}`} key={r.label} id={`five-day-${k}`} tabIndex={-1}>
      <div className="five-top"><strong>{r.label}</strong><span className={`total total-${r.total.kind}`}>{r.total.text}</span></div>
      {r.total.kind === 'amount' && dayInStormTotal(s, k) && <p className="in-storm-total">{dayInStormTotal(s, k)}</p>}
      {r.total.kind === 'incomplete' && dayCoverage(s, k) && <p className="in-storm-total coverage">{dayCoverage(s, k)}</p>}
      <div className="five-sub"><span className="five-desc">{r.description}</span><span className="five-temps">{deg(r.highF)} / {deg(r.lowF)}</span></div>
      <Strip r={r} />
    </li>)}</ol>
    {key.length > 0 && <ul className="nr-legend strip-key" aria-label="Key">{key.map(c =>
      <li key={c}><i className={`nr-sw ${c === 'unknown' ? 'nr-unknown-sw' : `nr-${c}`}`} aria-hidden />
        <span aria-hidden="true">{STRIP_KEY[c][0]}</span><span className="sr-only">{STRIP_KEY[c][1]}</span></li>)}</ul>}
    {note && <p className="edge-note">{note}</p>}
  </div>;
}

/** 4. More information: daily rows with totals, then details and sources. */
function MoreInformation({ s, detailsHref, linksOnly = false }: { s: Scenario; detailsHref?: string; linksOnly?: boolean }) {
  const five = fiveDays(s);
  const footer = <footer>{detailsHref && <nav className="more-links"><a className="more-link" href={detailsHref}>Forecast evidence →</a><a className="more-link quiet" href={`${detailsHref}#about`}>About this forecast</a></nav>}
      <span>{s.provenance.type === 'live' ? s.provenance.note : 'Illustrative scenario only · Not a live forecast or official warning.'}</span></footer>;
  if (linksOnly) return <section className="more-info">{footer}</section>;
  return <section className="more-info">
    <h2 className="section-title">Looking ahead</h2>
    {five ? <FiveDays s={s} rows={five} /> : <div className="days">{s.days.map(d => <div className="day" key={d.label}>
      <div><strong>{d.label}</strong><span className="day-desc">{d.description}{dayAmount(d) && ` · ${dayAmount(d)}`}</span></div>
      <span className="day-temps">{deg(d.highF)} / {deg(d.lowF)}</span>
    </div>)}</div>}
    {!five && showTimeline(s) && edgeNote(s) && <p className="edge-note">{edgeNote(s)}</p>}
    {footer}
  </section>;
}

export function WeatherCard({ scenario: s, detailsHref, selected, nowMs, burst }: { scenario: Scenario; detailsHref?: string;
  /** Going out chart styles (labs only): the chart left Going outside on Nov 30, so these no longer change the card. */
  potential?: PotentialStyle; graph?: GraphStyle; selected?: number;
  /** The device clock (live card); fixtures and tests default to the card's generation time. */
  nowMs?: number;
  /** Fixture-only uncertain-burst annotation (spec section 9); never derived from live data. */
  burst?: Burst }) {
  const flood = propertyFlood(s), urgent = flood && flood.state !== 'none';
  // one effective time for every section: past the hours ageCard can advance a card to (its age limit, local midnight),
  // nothing time-sensitive is shown as current; official NWS products (with their own times) and the links stay
  if (isStale(s, nowMs)) return <article className="weather-card">
    <Header s={s} />
    <OfficialAlerts s={s} />
    <section className="stale-card" role="status">
      <h2 className="section-title">Forecast out of date</h2>
      <p>This forecast was made {s.observedAt.split('·').pop()!.trim()} and is too old to show as current. Going outside, Next rain, flood risk and the hourly forecast are hidden until a newer forecast loads.</p>
    </section>
    <MoreInformation s={s} detailsHref={detailsHref} linksOnly />
  </article>;
  return <article className="weather-card">
    <Header s={s} />
    <OfficialAlerts s={s} />
    <NowAndNext s={s} />
    <NearDisagreement s={s} />
    {urgent && <FloodRisk s={s} />}
    <GoingOutside s={s} />
    <NextRain s={s} nowMs={nowMs} burst={burst} selected={selected} />
    {!urgent && <FloodRisk s={s} />}
    <Hourly s={s} />
    <MoreInformation s={s} detailsHref={detailsHref} />
  </article>;
}
