# Signal audit (Dec 29)

One corrective pass before step 4: engine signals the card stopped stating when the blocks replaced the hero (#65),
one intensity rule for every block, Next event eligibility, and an archive check. No thresholds, calibration or
layout changed.

## 1. Engine → card signals, old (cced70da) vs new (e7e717b0)

| Engine signal | Before #65 | After #65 | This PR |
|---|---|---|---|
| Credible burst (`peakRate`: two independent hourly families agree on the heaviest hour and rate) | Hero sentence, flood-alert storms only ("up to about .20–.35″ an hour around 6 PM") | Next event storm sentence only, so only for a storm not yet underway; never on rain days | Today states it whenever it falls today (any hazard), and the storm sentence uses the same function |
| Hourly rain intensity (rainHours) | Hero, Next rain, Looking ahead, hourly | Same, via `rainClass` | Unchanged; now the one documented rule (`intensityAt`) |
| Radar observation now | Hero, Going outside | Now, Going outside, Today (one reading of now) | Unchanged |
| Storm underway: ease time, end, remaining total | Hero | Today (easing / continuing tonight), Looking ahead ("Included in X″ total through …") | Unchanged |
| What the card says, in the archive (data/cards) | Hero headline | Still only the retired hero's headline: the blocks were not recorded | `goingOutside`, `today`, `nextEvent` added (as rendered at generation time) |

Every other card field read by the old components is still read (checked by listing the functions the old and new
components call; the only ones dropped, `goingOutside` and `nearDisagreement`, were retired by decision in #65–#67).

## 2. Shared intensity: three signals, three levels of certainty

- **Sustained** (forecast): `intensityAt`, the engine's hourly figure. Inside a 3- or 6-hour model period this is
  the matched ensemble median's hourly shape. Forecast evidence keeps stating each period's average separately.
- **Credible burst** (a possibility): `credibleBurst` / `burstRate`. It is worded as possible: "heavy bursts possible,
  up to about …", or "possibly up to about …" inside a window already named heavy. It is "heavy" only when its low
  end is at the heavy rate.
- **Observed now** (radar): unchanged. It is the fresh now.json reading around the block.

**Considered and not adopted:** naming a model period by its average rate (the evidence's "on average" figure). In
the archive, that would have turned the Dec 26 heavy hours into moderate, 6–13 h ahead. The hourly shape placed them
with no false heavy hours (see 3).

## 3. Archive scoring

`tools/native_replay.py` (now with the archived HRRR runs and the record's NBM/ECMWF hours, so the peak check runs)
rebuilt 883 forecasts, Nov 22 – Dec 29: all replayable ones. `card/scripts/signal-hours.ts` read what each card says.
`tools/signal_score.py` scored it against the engine's own verification truth (Mint gauge SFOC1) and storm detection.
Heavy is 0.20″/h (cfg.heavy_in). Matches are within ±1 h. Full tables: [archive-score.md](archive-score.md).

Gauge storms in the window: Nov 24 (heavy), Nov 29, Nov 30, Dec 3, Dec 20 (heavy), Dec 24, Dec 26 (heavy), Dec 28
(heavy, through Dec 29 10 AM). Only **five gauge-heavy hours** exist in the whole archive, so these are small numbers.

Missed heavy (forecast-hour pairs, all storms):

| signal | 0–6 h | 6–12 h | 12–24 h | 24–48 h |
|---|---|---|---|---|
| hourly (what the blocks say) | 24/30 | 22/30 | 58/60 | 115/115 |
| period average (not adopted) | 29/30 | 30/30 | 60/60 | 115/115 |
| credible burst | 30/30 | 28/30 | 60/60 | 115/115 |
| hourly + burst (this PR) | 24/30 | 22/30 | 58/60 | 115/115 |
| forecast median ≥ heavy | 29/30 | 30/30 | 60/60 | 115/115 |
| forecast chance of heavy ≥ alert_prob | 29/30 | 30/30 | 60/60 | 115/115 |

All the hits are Dec 26. Nov 24, Dec 20 and Dec 28 were missed by every signal at every lead.

False heavy: hourly 1 of 18 said-heavy hours (Nov 24, 0–6 h); burst 0 of 2. Nothing was said heavy in dry or
moderate periods (outside storms: none). Dec 1, Dec 3, Nov 29/30 and Dec 24 were never called heavy.

Peak timing (Dec 26, the only storm with stated heavy hours): the hourly signal was within 1 h at 0–24 h leads
(median 1.0 h; n = 5, 6, 2). The burst was 1 h off (n = 1).

## 4. Communication vs forecast accuracy

- **Communication (this PR changes it):** the burst rate and time are now said on rain days and during a storm
  already underway. In the archive the burst never caught a heavy hour the hourly signal missed. Its value is the
  stated rate and the certainty wording, not extra hits; it was 0 for 2 on false heavy. Wind products inside the
  weather already underway no longer take Next event.
- **Forecast accuracy (this PR does not change it):** four of the five heavy hours were missed by the forecast itself
  at every lead. That includes Dec 28 noon (0.29″), which every source called moderate. No wording rule can recover
  them. This is for step 4 (the radar nowcast by lead time), not for the card.

## Limits

- Replays have no NWS alerts and use placeholder temperatures.
- NBM and ECMWF are available only for the forecast record's first hours.
- Nov 13–22 cards are in an older archive format and were not replayed.
- Five heavy hours cannot support any recalibration, and none is proposed.
