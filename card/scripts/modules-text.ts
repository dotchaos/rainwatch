/** Review aid: what each persistent module says for one or more cards (same derivations as the app):
 *  npx vite-node scripts/modules-text.ts card.json [...] */
import { readFileSync } from 'node:fs';
import type { Scenario } from '../src/types';
import { nextRain, headline, dryStretch, dryStatement } from '../src/lib/nextrain';
import { goingOutside } from '../src/lib/today';
import { fiveDays, hourClass } from '../src/lib/derive';
import { cardText } from '../src/lib/cardtext';

const out: Record<string, unknown> = {};
for (const f of process.argv.slice(2)) {
  const s = JSON.parse(readFileSync(f, 'utf8')) as Scenario;
  const n = nextRain(s); const h = n ? headline(s, n) : null;
  const go = goingOutside(s);
  out[f.split('/').pop()!] = {
    current: s.current.condition,
    nextRain: h ? { text: h.text, summary: h.summary, heaviest: h.heaviest, dry: dryStretch(s, n!) } : n ? dryStatement(s, n) : null,
    goingOutside: go.windows ? go.windows.map(w => `${w.label}${w.again ? ' again' : ''} · ${w.detail}`) : `${go.label}${go.detail ? ` · ${go.detail}` : ''}`,
    hourly: Array.from({ length: 72 }, (_, i) => hourClass(s, i)).map(c => ({ dry: '.', possible: 'p', light: 'L', moderate: 'M', heavy: 'H', unknown: '?' } as Record<string, string>)[c]).join(''),
    gear: cardText(s).gear.join(''),
    days: (fiveDays(s) ?? []).map(d => `${d.label}: ${d.description}${s.days.find(x => x.label === d.label)?.rainIn !== undefined ? ` (${s.days.find(x => x.label === d.label)!.rainIn}″)` : ''}`),
  };
}
process.stdout.write(JSON.stringify(out, null, 1) + '\n');
