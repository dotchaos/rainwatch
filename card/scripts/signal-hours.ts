/**
 * Read-only (signal audit, Dec 29): what a card says about rain intensity, per hour and in its blocks, for the archive
 * scoring in tools/signal_score.py.  npx vite-node scripts/signal-hours.ts card.json [card.json ...] > out.jsonl
 *   hourly     the shared sustained intensity (intensityAt: the engine's hourly figure, rainHours)
 *   average    the alternative considered and measured: a model period's average rate (Forecast evidence's figure)
 *   burst      the credible burst (peakRate, two independent hourly families), as the card states it
 * plus the Today and Next event text as rendered, at the card's own generation time.
 */
import { readFileSync } from 'node:fs';
import type { Scenario } from '../src/types';
import { credibleBurst, intensityAt, rateClass } from '../src/lib/derive';
import { nextEvent, todayBlock } from '../src/lib/blocks';

for (const f of process.argv.slice(2)) {
  const s = JSON.parse(readFileSync(f, 'utf8')) as Scenario;
  const gen = Date.parse(s.provenance?.generated ?? '');
  const hours = [];
  for (let h = 0; h < 72; h++) {
    const i = intensityAt(s, h), b = (s.rainBlocks ?? []).find(x => x.startHour <= h && h < x.endHour);
    hours.push([i, i && b && b.res > 1 ? Math.max(1, rateClass(b.in / b.res)) : i]);
  }
  const t = todayBlock(s, gen, null), e = nextEvent(s, gen);
  process.stdout.write(JSON.stringify({ file: f, generated: s.provenance?.generated, hours, burst: credibleBurst(s, 0, 72),
    today: t.text.join(' '), next: e ? [e.title, ...e.lines].join(' ') : null }) + '\n');
}
