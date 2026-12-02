/** Review aid (#51): the property guidance a card gives, from the same derivations as the app. Run under the code
 *  before and after a change to compare:  npx vite-node scripts/property-guidance.ts card.json [...]
 *  Prints, per card: the storm's voice, the hero (headline, preparation line, risk styling, caveat), the Street flood
 *  risk panel and the NWS module's products. For replayed cards (tools/property_guidance_replay.py) it also prints
 *  what was published, so the "before" run can be checked against it. */
import { readFileSync } from 'node:fs';
import type { Scenario } from '../src/types';
import { eventHero, floodStorm, nowNext, stormVoice } from '../src/lib/derive';
import * as today from '../src/lib/today';

const out: Record<string, unknown> = {};
for (const f of process.argv.slice(2)) {
  const s = JSON.parse(readFileSync(f, 'utf8')) as Scenario & { _published?: Record<string, string> };
  const st = floodStorm(s), e = eventHero(s), n = nowNext(s), p = today.propertyFlood(s);
  // before #51 the module left flood products out (they were in Street flood risk); the signature had a second argument
  const al = (today.officialAlerts as (x: Scenario, withFlood?: boolean) => { event: string; kind: string; when: string }[])(s);
  out[f.split('/').pop()!] = {
    ...(s._published ? { published: s._published } : {}),
    voice: st ? stormVoice(s, st) : null,
    nowNext: n ? { headline: n.headline, action: n.action, note: n.note } : null,
    hero: e ? { headline: e.headline, action: e.advisory?.action, risk: e.advisory?.risk, caveat: e.advisory?.caveat } : null,
    streetFloodRisk: p && p.state !== 'none' ? { state: p.state, label: p.label, source: p.source, action: p.action, caveat: p.caveat } : null,
    nwsModule: al.map(a => `${a.event} (${a.kind}) · ${a.when}`),
  };
}
process.stdout.write(JSON.stringify(out, null, 1) + '\n');
