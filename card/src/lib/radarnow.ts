import type { Scenario } from '../types';

/** now.json (five-minute cycle, plan step 3): what the latest radar frame shows at the block and nearby.
 *  Observation only: no prediction, motion or rate. Written every 5 minutes by rainwatch/now.py. */
export interface RadarNow {
  generated: string; frameTime: string | null; fresh: boolean;
  block: { dbz: number | null; band: Band } | null;
  nearby: { band: Exclude<Band, 'none'>; km: number; dir: string } | null;
  nearKm: number;
}
type Band = 'none' | 'light' | 'moderate' | 'heavy';

/** A frame older than this says nothing about "now" (the engine's RADAR_FRESH_MIN). */
export const RADAR_NOW_MAX_MIN = 20;

/** The card's UTC offset in minutes, from its own local start hour and generation time (no device time zone). */
function offsetMin(s: Scenario): number | null {
  const g = s.provenance?.generated;
  if (!g || typeof s.startHourLocal !== 'number') return null;
  const u = new Date(g).getUTCHours();
  return ((((s.startHourLocal - u) % 24) + 36) % 24 - 12) * 60;
}
/** A time in the card's local clock, from an ISO instant. */
export function clock(s: Scenario, iso: string): string | null {
  const off = offsetMin(s);
  if (off === null) return null;
  const d = new Date(new Date(iso).getTime() + off * 60000), h = d.getUTCHours(), m = d.getUTCMinutes();
  return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}

// a radar estimate for about 1.6 km around the block (rainwatch/now.py), not an observation of the street: "around"
const AT: Record<Band, string> = { none: 'no rain showing around your block', light: 'light rain around your block',
  moderate: 'moderate rain around your block', heavy: 'heavy rain around your block' };

/** "Radar 11:40 AM: light rain around your block; heavy rain about 8 km south". Observed, with the frame's time; null
 *  when there is no frame, it is older than RADAR_NOW_MAX_MIN on this device's clock, or the block is outside it.
 *  Never says dry or that rain is over: the radar can miss drizzle, so no echo reads "no rain showing". */
export function radarNowLine(s: Scenario, rn: RadarNow | null | undefined, nowMs: number): string | null {
  if (!rn || !rn.frameTime || !rn.block) return null;
  const age = (nowMs - new Date(rn.frameTime).getTime()) / 60000;
  if (!(age <= RADAR_NOW_MAX_MIN)) return null;
  const t = clock(s, rn.frameTime);
  if (!t) return null;
  const near = rn.nearby ? `; ${rn.nearby.band} rain about ${rn.nearby.km} km ${rn.nearby.dir}` : '';
  return `Radar ${t}: ${AT[rn.block.band]}${near}`;
}
