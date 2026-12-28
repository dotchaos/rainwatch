export type Severity = 0 | 1 | 2 | 3;
export type Hazard = 'none' | 'rain' | 'flood' | 'heat';
export type Confidence = 'higher' | 'shifting' | 'unknown';
import type { IconName } from './lib/icons';
export type { IconName };
/**
 * Hours with no interval are forecast dry. Hours the forecast is unsure about are never left as gaps: the
 * producer bridges them into the surrounding rain and marks that stretch `pattern: 'intermittent'`.
 * `intermittent` also marks rain the model runs show coming and going rather than steady.
 */
export interface Interval { startHour: number; endHour: number; severity: Severity; confidence: Confidence; pattern?: 'steady' | 'intermittent'; }
/** One hour of the Next hours row. `hour` is the offset from the card's start (0 = the current, partial hour);
 *  the card derives the label from it. `label` is accepted from older producers and ignored. */
export interface Hourly { hour?: number; label?: string; temperatureF: number | null; icon: IconName; }
export interface Day {
  label: string; description: string; lowF: number | null; highF: number | null; icon: IconName;
  /** Median of the model runs' own totals for the day (today: the rest of it), inches. Absent if unknown or partial. */
  rainIn?: number;
  /** Which ensembles' runs make `rainIn`: those covering the whole local day (seven-day coverage). Fewer models than
   *  configured (a run that ends inside the day, such as ECMWF's 06/18 UTC runs at 144 h) is reduced coverage, never
   *  missing or dry. */
  coverage?: { models: string[]; runs: number; configuredModels: number; reducedCoverage: boolean };
}
/** Non-timing advice only. Level, headline, summary and all times are derived from the forecast (src/lib/derive.ts). */
export interface Alert {
  actionTitle: string; action: string; context?: string;
  /** Softer, non-timing advice for when the card speaks with awareness rather than action (v0.19). */
  prepare?: string;
}
/**
 * The evidence behind the card's rain wording (v0.19), per hour of the graph (index = hour offset, null = no forecast).
 * The card uses it only to decide how strongly to speak, never to change what the forecast is.
 */
export interface Evidence {
  /** Per hour, the probability of 0.20"+ in that hour, 0–1: the share of model runs, or of radar samples where radar
   *  leads, floored at 2% there. A probability, not a count: use heavyRuns for any "of N runs" wording. */
  pHeavy: (number | null)[];
  /** What each hour's pHeavy is (calc 0.29): 'radar', 'interval average' (members whose native interval averages the
   *  heavy rate, never a peak hourly rate) or 'hourly'. heavyRuns counts the same statistic. */
  heavyBasis?: ('radar' | 'interval average' | 'hourly' | null)[];
  /** Per hour, [runs reaching 0.20", runs] in the model ensemble, counted (v0.28). The count behind pHeavy, which is a
   *  probability (radar hours floored at 2%) and is never shown as a share of runs. */
  heavyRuns?: ([number, number] | null)[];
  /** Share of model runs reaching the local flood (driveway) level, 0–1. Only with a flood site. */
  pFlood?: (number | null)[];
  /** Whether the local flood levels are validated at this address. Until they are, model odds never order action. */
  floodValidated: boolean;
  /** Share of model runs at the drains-falling-behind level (v0.19 exploration). Only with a flood site. */
  pBehind?: (number | null)[];
  /** How many model systems (ECMWF, GFS, ICON ensembles …) put at least 10% of their own runs at the flood level. */
  floodSystems?: (number | null)[];
  /** How many model systems there are. */
  systems?: number;
  /** Per Sandbags peak window (the card's peaks), counted per model run over the whole window: share of runs reaching
   *  drains-falling-behind / the flood level at any hour of it, and model systems with 10% of their runs at the level. */
  potential?: { startHour: number; endHour: number; pBehindAny: number; pFloodAny: number; systems: number }[];
  /** Official NWS flood products in force (Flood Watch, Flash Flood Warning …), as hour offsets, end exclusive. */
  official?: { event: string; startHour: number; endHour: number }[];
  /** Every active NWS alert (flood and non-flood), as issued; shown apart from Rainwatch's own signals (Nov 19). */
  /** NWS alerts. startHour/endHour are clipped to the card's hours: placement only, never shown as times. The shown
   *  times come from the alert's own record (Nov 22): onsetText / endsText (the hazard's scheduled end) / expiresText
   *  (when the message lapses), local wording made from the NWS timestamps, absent when NWS gave none. */
  alerts?: { event: string; startHour: number; endHour: number; flood: boolean; severity?: string; open?: boolean; url?: string;
             onset?: string; ends?: string; expires?: string; onsetText?: string; endsText?: string; expiresText?: string }[];
  /** Radar vs models over the next hours, when they disagree (the engine's existing 0.02"/3x comparison). */
  nearDisagree?: { kind: 'radar_only' | 'models_only' | 'amount'; hours: number; radarIn: number | null; modelsIn: number | null };
}
export interface Insight { headline: string; detail: string; }
export interface Scenario {
  id: string; title: string; season: string; location: string; observedAt: string;
  startDay: string; startHourLocal: number; hazard: Hazard;
  /** Local date of hour 0 (YYYY-MM-DD), v0.26; absent in older cards and fixtures (then events are named by weekday only). */
  startDate?: string;
  current: { temperatureF: number | null; condition: string; icon: IconName; highF: number | null; lowF: number | null;
    /** A live radar loop centred on this place (step 1, Dec 27): opened from Current conditions. Absent off-site. */
    radarUrl?: string; };
  hourly: Hourly[]; days: Day[];
  /** Calm-day note only; rain and heat insights are derived from the forecast. */
  insight?: Insight; alert?: Alert;
  timeline?: { title: string; intervals: Interval[] };
  /**
   * Stretches (hour offsets, end exclusive) with no rain forecast at all, e.g. past the end of the model data.
   * May run past hour 72 when the card has five-day rows (rainHours); the graph only reads its first 72 hours.
   * Unknown is never dry: the chart shows "No data", and no statement may call these hours dry.
   */
  unknownHours?: { startHour: number; endHour: number }[];
  /**
   * Rain amount for each rain stretch on the chart (contiguous hours with gear), end exclusive:
   * the median of the model runs' own totals over exactly those hours.
   */
  rainTotals?: { startHour: number; endHour: number; medianIn: number;
    /** v0.26: the exact hours the total covers (the stretch's catchment: its wet hours plus forecast-dry hours around
     *  them, up to halfway to the next stretch), end exclusive. The hero labels the total with them. */
    fromHour?: number; toHour?: number }[];
  /**
   * Rain amounts for the hourly row (v0.26), at the forecast's own resolution, end exclusive: `res` 1 (radar, or every
   * pooled model genuinely hourly), 3 (a 3-hour model block) or 6 (an NWS 6-hour period). `in` is the median of the
   * runs' own totals over the interval; intervals are independent and NOT scaled to add up to a stretch's total.
   * `partial`: the forecast's block runs past now or the radar. Hours with no interval have no forecast amount.
   */
  /** Engine rain states (v0.27, additive). Each hour is classified from radar and the ensemble on their own; the card
   *  reads `state` and `dryUntilHour` only and never compares probabilities itself.
   *  Coverage (Nov 30): `hours` runs from hour 0 through the end of the fifth local day (the Looking ahead horizon), with
   *  the same signal_state and thresholds for every hour, so `hours[h].hour === h`. Earlier cards stop at 72 hours.
   *  Missing data stays `unknown`, never dry. `dryUntilHour` and the calm headline still look only at the first 72 hours. */
  rainSignals?: {
    measurableIn: number; dryP: number; wetP: number;
    radar: { rainingNow: boolean | null; dbz: number | null; frameTime: string | null; minDbz: number | null; horizonHours: number };
    /** `state`: the hour, from its source's hourly statistic; for model hours (calc 0.29) the native interval's
     *  average rate (hourly icons, strips, gear). `occurrence`: the state of the period the hour lies in, from the
     *  interval's chance of measurable rain at some time in it (Next rain, daily words); present only where the
     *  ensemble's interval is a signal. A period state, never an hourly probability. */
    hours: { hour: number; state: 'measurable' | 'possible' | 'dry' | 'unknown'; occurrence?: 'measurable' | 'possible' | 'dry' | 'unknown';
             reasons: string[]; primary: string | null;
             signals: Record<string, Record<string, unknown>>; unavailable: string[] }[];
    dryUntilHour: number | null;
    /** The ensemble's common native-compatible intervals (Nov 30, rainwatch/native.py), card hour offsets, end exclusive
     *  (the first may start before hour 0). An hour's `signals.ensemble` is `{ interval: k }`, an index here: its
     *  figures belong to the whole interval and are never an hourly probability. `pMeasurable`: the share of members
     *  with measurable rain at some time in the interval (sets the class). `averageRate`: shares over the interval's
     *  average rate (intensity, the heavy test); never a peak hourly rate. Amounts are over the whole interval. Members
     *  count only when their model covers the whole interval; `reducedCoverage` is fewer models than configured, not
     *  missing data. No members: no figures (the hours are unknown). */
    intervals?: RainInterval[];
  };
  /** Rain jacket evidence for Going outside's six-hour window, one entry per starting hour (Nov 30). `pInside`: the
   *  share of members with measurable rain in at least one interval wholly inside the window; `pTouching` adds the
   *  intervals only partly inside it (at either end). `rainJacket`: 'inside' (the hourly sources or pInside reach the
   *  threshold: the usual timing), 'touching' (only pTouching does: Rain jacket with uncertain timing), or null. */
  /** Local days the daily rows cover, today included: 8 since the seven-day coverage (today, not shown on the card,
   *  and seven future days); absent on older cards (5). The hourly forecast, Going outside and hazard horizons do not
   *  change with it. */
  stripDays?: number;
  /** Next rain's search horizon in local days from today: 8, the end of the seventh future day, the same endpoint as
   *  Looking ahead; absent on older cards (the daily rows' end). */
  nextRainDays?: number;
  protection?: Protection[];
  rainBlocks?: { startHour: number; endHour: number; in: number; res: 1 | 3 | 6; partial?: boolean;
    /** Where the amount comes from (PR B): radar nowcast, the model blend, or NWS QPF. */
    src?: 'radar' | 'model' | 'nws';
    /** With `partial`: the whole block's hours (may start before hour 0 or end past the row), for drawing its bracket. */
    blockStartHour?: number; blockEndHour?: number }[];
  /** Peak hourly rate (v0.26), only when two or more genuinely hourly systems agree (rainwatch/intervals.py). */
  peakRate?: { lo: number; hi: number; hour: number; hourEnd?: number; systems: string[] };
  /**
   * Rain for the five-day rows (hour offsets, end exclusive), up to the end of the fifth local day.
   * Which hours are wet is the engine's decision: within the graph's 72 hours, exactly the hours with rain gear.
   * `intensity` is how hard the rain typically falls (median of the model runs), a separate scale from the
   * gear rungs: 1 light (under 0.10"/h), 2 moderate (0.10–0.20"/h), 3 heavy (0.20"/h or more, the config's heavy hour).
   * A Rain boots hour can be light rain (heavy is plausible, not typical); the card never converts one into the other.
   */
  rainHours?: { startHour: number; endHour: number; intensity: 1 | 2 | 3 }[];
  /**
   * What is happening at the point now (v0.17), for wording only, never to change the forecast. `rainingNow`: the
   * latest radar frame (fresh, within 20 minutes) shows echo over the point; `recentRain`: the nearby gauge measured
   * rain in its last two completed hours. null when that source can't say.
   */
  observedNow?: { rainingNow: boolean | null; recentRain: boolean | null };
  /** Observed recent days, oldest first (card architecture, Dec 28: the prevailing pattern uses recent observed
   *  weather where available). Optional: the engine does not supply it yet; fixtures may. */
  recentDays?: { label: string; wet: boolean | null; date?: string; in?: number; hours?: number }[];
  /** Rain measured so far today at the gauge (rainwatch/observed.py): observation, apart from the forecast. */
  observedToday?: { in: number; hours: number; through: string; station: string };
  evidence?: Evidence;
  /** Set on the device only (ageCard): hours the card has aged since its first hour. Never in live.json. */
  nowOffset?: number;
  /** 'illustrative' for fixtures; 'live' only for the card built from the real forecast (rainwatch/card.py). */
  provenance: { type: 'illustrative' | 'live'; note: string; generated?: string };
}

export interface RainInterval {
  startHour: number; endHour: number; hours: number;
  members: number; configuredMembers: number; models: Record<string, number>; reducedCoverage: boolean;
  steps: Record<string, number>;
  pMeasurable?: number; medianIn?: number; p10In?: number; p90In?: number;
  averageRate?: { measurable: number; heavy: number; medianInPerHour: number };
  intensityBasis?: 'interval average' | 'hourly';
  /** The interval's class by occurrence (rain at some time in it) and by its average rate (the hourly icons). */
  occurrenceClass?: 'measurable' | 'possible' | 'dry'; averageClass?: 'measurable' | 'possible' | 'dry';
}
export interface Protection {
  fromHour: number; toHour: number; pHourly: number; pInside: number; pTouching: number;
  members: number; basis: string; rainJacket: 'inside' | 'touching' | null;
  insideIntervals: [number, number][]; partialIntervals: [number, number][];
}
