# Next rain: final implementation (Nov 29 spec)

Presentation only. No forecast calculation, threshold, gear rule, flood gate, alert or evidence value changes. `rainwatch/` is untouched.

## How data fields become displayed periods

| Step | Source field | Rule |
|---|---|---|
| Hours | `rainSignals.hours[h].state` | One display class per whole hour. `unknown`, a missing entry or an `unknownHours` hour → **Unknown**. `dry` → **Dry**. `possible` → **Possible rain**. `measurable` → **Light rain**, unless `rainHours` says otherwise. |
| Intensity | `rainHours[].intensity` | 2 → **Moderate**, 3 → **Heavy**. An engine moderate or heavy hour outranks a lower class, including a `possible` hour. Measurable hours without a stronger intensity stay Light (the card's existing floor). |
| Action level | `timeline.intervals[].severity` (`sevAt`) | Used only as a merge key. |
| Merging | the above | Adjacent hours merge when class and gear level match. Forced breaks: the flood storm's heavy period (`floodStorm().heavy`) and top-rung windows (`criticalWindows`). Radar/model source changes are ignored. |
| Bar extent | `provenance.generated`, device clock | The bar starts at the actual time (the live card passes `Date.now()`; fixtures use generation time). It runs 24 h, the existing `TODAY_H`. Elapsed time is never drawn. |
| Amount | `rainBlocks` (native intervals) | Sum only when intervals of one source tile the period exactly: each starts and ends inside it, and none began before now. Otherwise the amount is omitted. Never split, never overlapping, never mixed radar plus model. Shown as "About 0.2″" (tenths; hundredths below 0.05″). |
| Headline | periods | The first run of adjacent Light/Moderate/Heavy periods, named by its strongest class plus a part of day (most hours wins; ties go earlier). Without measurable rain, the first Possible period. If all periods are dry: "Dry for the next 24 hours". |
| Dry stretch | periods | The first Dry period of ≥ 2 h (existing `DRY_MIN_H`) after rain begins, ending inside the horizon. |
| Panel | period, `rainSignals.hours[].signals[primary].pMeasurable`, `rainBlocks` | Exact hours, class and intensity range, supported amount, each hour's chance (labelled "each hour"), and the native intervals with their original amounts. |
| Burst | lab or fixture prop only | Never derived from live data. |

Nov 29 11:44 AM (fixture A):
- Dry 11:44 AM–1 PM
- Light 1–7 PM, 0.093 + 0.123 = 0.216 → About 0.2″
- Possible 7–10 PM
- Dry 10 PM–4 AM
- Possible 4–10 AM Mon
- Dry 10–11:44 AM Mon

Going outside still reads "Umbrella or jacket, 1–7 PM today".

## Fixtures (`card/src/lib/nextrain-cases.ts`, `card/scenarios/nextrain/`)
- **A:** the saved live card `snapshots/live_20261129T1944Z.json`, with and without the burst (4–5 PM).
- **B:** intermittent, synthetic: A's engine fields edited to three wet periods, dry breaks and one moderate Rain boots hour.
- **C:** Nov 24, reconstructed. The current engine (post-PR36 flood validation) runs the repo's `nov24()` test fixture, with the radar hours set to the saved 0.67″ and 0.49″. No model amounts are invented.
- **D:** dry day.
- **E:** missing data 9 PM–1 AM.
- **F:** A aged on a device clock (+2 h 36 m, and across midnight to 12:30 AM).

Lab route: `?lab&nextrain&case=A|B|C|D|E|F[&burst][&min=N][&sel=H]`.

## Screenshots
- `after/`: every state at 390 px. A, A with the burst and A selected are also at 320 and 430 px; B and E also at 320 px.
- `before/`: `main` with the same fixtures at 390 px.

Automated checks on every shot found:
- no horizontal overflow in the bar or axis;
- no overlapping or clipped labels;
- no text under 14 px.

Keyboard: Tab to a period; Enter or Space opens it; Escape, Close or a second tap dismisses it. Every period is also a button in Forecast evidence, so narrow periods stay reachable.

## Regression
- **vitest:** 368 passed, 37 skipped.
  - 33 of the skips are tests of the replaced timeline and hourly bands, marked `[superseded: Next rain spec, Nov 29]` (4 were already skipped).
  - `live.test.ts` passes.
- **pytest:** 173 passed.
- **`npm run build`** (`tsc -b`) passes.
- **Adapted tests:**
  - `aged-hourly`: no bands; no-data markers still align.
  - `near-term`: the old lead line is replaced by the headline. The library wording is unchanged, and a card with the engine states renders identically outside Next rain.

## Data-contract limitations (reported, not worked around)
1. **Cards without `rainSignals`:** these are the older illustrative fixtures (october, rain, storm and others). They get no Next rain section, because the spec's segmentation basis is missing and no fallback is invented. The live card always has `rainSignals`.
2. **Mixed sources:** a period covered partly by radar hours and partly by model blocks gets no amount, even when the intervals don't overlap. The spec says "compatible" without defining whether radar plus model qualifies. This needs a decision.
3. **Period edges vs 3-hour blocks:** model blocks are 3 h UTC-aligned, so a period that doesn't line up with them gets no amount (fixture B: 1–3 PM sits inside a 1–4 PM block). Amounts will often be missing for short periods.
4. **Rain already falling:** when rain is falling now, the first hour's interval began before now, so the headline has no amount (C: "Heavy rain now · Now–1 AM"). This follows "no manufactured partial amounts".
5. **Burst:** no field marks a burst. It exists only as a fixture prop until a rule is approved.
6. **Dark mode:** none. The card has no dark tokens, so only light mode was built and tested (user decision).
7. **Fixture C:**
   - The saved 11:08 PM forecast has no 3-hour model amounts or per-hour states for 1–3 AM. The engine fixture's ensemble makes those hours dry, whereas the saved forecast had pAny 0.52–0.57.
   - In the hourly row, hours without saved amounts show "No data".
8. **Stale cards:** `ageCard` stops at 6 h and never crosses midnight. In F (12:30 AM), Going outside and the hourly row still read 5 PM, while Next rain uses the device time. Live cards refresh every 15 min, so this only affects very stale cards.

## Choices for design review (spec silent)
- **Headline:** covers the first run of adjacent wet periods, named by its strongest class ("Heavy rain this morning · 2 AM–4 PM", Nov 18). It reads "… now" when the run has started.
- **Dry stretch:** the first one of ≥ 2 h after rain starts. Only one is shown.
- **Flood risk placement:** the non-urgent Flood risk section moved from between Next rain and Hourly to after Hourly, to follow the spec's order. Urgent Flood risk stays above Going outside.
- **Clock words in ranges:** use the card's existing "midnight" and "noon". The axis uses "12 AM" and "Noon" per spec.
