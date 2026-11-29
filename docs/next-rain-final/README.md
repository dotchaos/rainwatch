# Next rain: final implementation (Nov 29 spec, corrected after the PR #41 review)

This change is presentation only. `rainwatch/` is untouched: forecast calculations, thresholds, source precedence, the gear rule, flood validation, alerts and evidence values are unchanged. Two new scripts in `tools/` produce fixture data only.

## How data fields become displayed periods

| Step | Source field | Rule |
|---|---|---|
| Hours | `rainSignals.hours[h].state` | Each whole hour gets one class: `unknown`, a missing entry or an `unknownHours` hour → **Unknown**; `dry` → **Dry**; `possible` → **Possible rain**; `measurable` → **Light rain** unless intensity says more. |
| Intensity | `rainHours[].intensity` | 2 → **Moderate**, 3 → **Heavy**. An engine moderate or heavy hour outranks a lower class. |
| Merging | class, `sevAt` (gear rung) | Adjacent hours merge when class and gear match. They never merge across the flood storm's heavy period (`floodStorm().heavy`), a top-rung window (`criticalWindows`), or **a native interval boundary of moderate or heavy rain** (`rainBlocks` edges). Adjacent heavy radar hours therefore stay separate periods, drawn with a 1px light divider. Radar/model source changes alone never split a period. |
| Time | `provenance.generated`, device clock | The bar starts at the actual time, inside the card's aged hour (`nowOffset`). Every section uses that one effective time. Past what `ageCard` can advance (6 h, or local midnight), the card shows an explicit **Forecast out of date** state instead (see Aging). |
| Amount | `rainBlocks` (native intervals) | Shown only when complete, non-overlapping intervals exactly tile the period. Successive radar hours and model blocks may be combined (review decision). An interval that began before now, an overlap, a gap or a straddled 3-hour block → no amount. Displayed as "About 0.2″". |
| Headline | the first run of adjacent measurable periods | **One class throughout:** that class plus the whole window ("Light rain this afternoon · 1–7 PM · About 0.2″"). **Mixed classes:** "Rain" plus the whole window, with a separate **"Heaviest rain: …"** line naming the first heavy window, if any ("Rain this morning · 2 AM–4 PM / Heaviest rain: 7–11 AM"). The maximum intensity never describes the whole event. Rain already falling reads "… continuing · Until 4 AM" (and "Heaviest rain: until 1 AM"). Without measurable rain, the first Possible period is named. If every period is dry: "Dry for the next 24 hours". |
| Key | periods | A one-row legend under the day labels lists only the classes on the bar, in plain words, at 14px. It may wrap at narrow widths. |
| Dry stretch | periods | The first Dry period of 2 h or more after rain begins. |
| Panel | the selected period | Exact hours, class and intensity range, supported amount, each hour's chance (labelled "each hour") and the native intervals with their original amounts. Nothing is selected by default. |
| Burst | lab or fixture prop only | Never derived from live data. |
| No hourly states | — | "Rain forecast unavailable" (never silently omitted). Heat cards have no Next rain section, as before. |

## Aging
- **Effective time.** Every section reads the same effective time: the card's aged hour from `ageCard`, with Next rain placed within it to the minute.
- **When the card goes stale.** The device clock can pass the last hour `ageCard` can reach: it stops at 6 h and never crosses local midnight. The card is then *stale* (`isStale`).
- **What the stale card shows.** Header, a "Forecast out of date" notice, official NWS products (flood products included, since Flood risk is hidden) and the links.
- **What the stale card hides.** Now and next, Going outside, Flood risk, Next rain and the hourly forecast. Old gear guidance is never presented as current.

## Fixtures (`card/src/lib/nextrain-cases.ts`, `card/scenarios/nextrain/`)
- **A:** the saved live card from Nov 29, 11:44 AM, with and without the burst.
- **B:** intermittent rain (synthetic, from A).
- **C:** Nov 24, 11:08 PM, **rebuilt from the saved hourly forecast** by `tools/nov24_fixture.py`, using the engine's own functions on the saved per-hour values:
  - hourly states: `card.signal_state`;
  - gear: `card.rain_level`, with the driveway level gated as the current engine gates it (corroborated only by the Flood Advisory, which no longer counts);
  - intensity: `shading.intensity` on the saved primary median;
  - radar amounts: 0.67″ and 0.49″;
  - heavy-hour chance and the radar/model disagreement.

  Every one of the 72 hours has saved values, so none is Unknown; an hour missing from the save would be Unknown. Not saved, so not shown: 3-hour model amounts (the hourly row shows "No data" there, as it does for any hour without a precipitation value), temperatures and sky conditions. No synthetic ensemble states are used.
- **D:** dry day.
- **E:** missing data 9 PM–1 AM.
- **F:** A aged by +2 h 36 m (current), plus +6 h 30 m and across midnight (both stale).
- **S:** the Nov 18 storm card with the engine's exported hourly states. This pairing is already used in `near-term.test.ts` and is labelled.
- **U:** an archived card without hourly states.

**Maintained illustrative fixtures:** october, rain, rain-soon, storm, storm-ahead, incomplete and upcoming. `tools/fixture_rain_states.py` writes their hourly states from their own facts: gear hour → measurable, `unknownHours` → unknown, otherwise dry. No hour is "possible", because fixtures have no probabilities. With the states removed, each JSON is otherwise identical (verified).

Lab route: `?lab&nextrain&case=A|B|C|D|E|F|S|U[&burst][&min=N][&sel=H]`.

## Screenshots
- `after/` holds every state at 390 px. A, the burst, the selection, C and the storm are also at 320 and 430 px; B and E at 320 px.
- `before/` holds `main` with the same fixtures at 390 px.

Automated checks on every shot found no horizontal overflow in the bar or axis, no overlapping or clipped labels and no text under 14 px.

Keyboard: Tab to a period; Enter or Space opens it; Escape, Close or a second tap dismisses it.

## Regression
- **vitest:** 388 passed, 4 skipped; the 4 skips are older and not from this PR. `live.test.ts` passes.
- **pytest:** 173 passed.
- **`npm run build`:** `tsc -b` passes.
- **Test changes:**
  - Three test files (`rules`, `unknown`, `amounts`) rewrite the rain fixture's forecast. They now drop the fixture's new hourly states, which describe the original forecast; the cases run exactly as before.
  - `aged-hourly`: no amount bands; the no-data markers still align.
  - `near-term`: the lead line is replaced by the headline; the library wording is unchanged.

## Audit of the 33 superseded tests

There are 27 test definitions; three are loops over two storm cards, giving 33 instances. Retired tests are deleted. Still-relevant invariants are re-expressed in `nextrain.test.ts` under "reinstated invariants".

| # | Test (file) | Original invariant | Status | Replacement coverage |
|---|---|---|---|---|
| 1 | `${name}: linear axis, width proportional to duration` ×2 (option-b) | Bar position and width proportional to time | **Relevant** | "linear time axis: left and width proportional to time, contiguous, never drawn over each other" (A, C, S) |
| 2 | `${name}: headline, timeline, detail card and hourly agree` ×2 (option-b) | One amount everywhere; storm total from `rainTotals` | **Relevant** (amount part) / retired (hourly band, detail card) | "amounts are the engine's own … the storm total is unchanged" |
| 3 | `${name}: selection is an outline only; initial selection is the heaviest eligible interval` ×2 (option-b) | Selection doesn't change fill; heaviest is the default | Outline: **relevant**. Default: retired (no default, approved) | "selection is an outline only …"; "none pressed by default" |
| 4 | the overlap case keeps the production behaviour … (option-b) | An overlapping model amount keeps its whole interval and isn't added to radar | **Relevant** | "an overlapping model interval keeps its whole range and amount and is never added to the radar hours" |
| 5 | a chosen model interval renders its own detail (option-b) | A chosen interval shows its own details | **Relevant** | "selection (section 8): a chosen period opens the panel …" |
| 6 | selection and heaviest-period outlines are distinct (option-b) | The two outlines can't be confused | Heaviest outline retired; the analogue (selection vs burst) is **relevant** | "… the selection and burst outlines differ" (2px solid vs 2px 3/3 dashed) |
| 7 | timeline order: heading, chart, legend, … (option-b) | Fixed render order | **Relevant** (new order) | "render order: heading, headline, summary, bar, details, dry stretch, evidence; then the hourly forecast" |
| 8 | the overlap explanation appears exactly once; the shortened bar … (option-b) | Shortened model bar explained once, not selectable | Retired (no shortened bars or source seams) | Overlap amounts covered by #4 |
| 9 | (superseded Nov 19) the overlapping model band is explained beneath the grid … (option-b) | Hourly band overlap note | Retired (spec 11 removes hourly amount bands) | "hourly row: no 3-hour bands and no fixed radar/model note" |
| 10 | the dashed Heaviest key is set apart from the intensity tiers (option-b) | Legend for the heaviest outline | Retired | Legend of classes: "a one-row key under the day labels …" |
| 11 | the timeline and every eligible interval stay interactive; the group is reachable by Tab (default-selection) | Every interval interactive and keyboard-reachable | **Relevant** | "every period is an interactive, labelled button reachable by Tab …"; browser keyboard check |
| 12 | Thu 7:57 AM: the event's only interval … nothing is selected (default-selection) | No default when no eligible event interval | **Relevant**, now universal | "renders: no selection …"; "none pressed by default" |
| 13 | `${name}: existing priority within the event; unchanged from before` ×2 (default-selection) | Default selection = heaviest event interval | Retired (no default selection, approved) | — |
| 14 | the heaviest-period highlight is independent of the default selection (default-selection) | Heaviest outline vs default | Retired (neither exists) | Heavy window named in its own line: headline tests |
| 15 | a chosen interval is selected and shows its details normally (default-selection) | Manual selection works | **Relevant** | selection tests, plus "is kept across a refresh by absolute time …" |
| 16 | Thu 7:57 AM: an interval outside the event can still be chosen manually … (default-selection) | Any interval can be chosen | **Relevant** | "any period can be chosen, including dry periods and periods outside the rain event" |
| 17 | model interval: time left, "intensity · Models" right … (presentation) | Detail card layout | Retired (new panel) | Panel content test in "selection (section 8)" |
| 18 | source annotations are plain text: "Radar · hourly" … (presentation) | Source labels | Retired (spec 5: no source labels) | Asserted absent in "renders: no selection, no trace stripes, no source seam …" |
| 19 | `${name}: one band per actual radar/model interval, contiguous, no amounts in hour cells` ×3 (presentation) | Bands mirror intervals; hour cells carry no amounts | Bands retired; "no amounts in hour cells" **relevant** | "the hourly row never carries rain amounts in its hour cells" |
| 20 | a shortened overlapping model band keeps its original 3-hour range … (presentation) | Hourly overlap band | Retired | #4 |
| 21 | supporting line replaces the amounts explainer (presentation) | Fixed hourly note present | Retired (spec 11 removes it) | Asserted absent |
| 22 | each band is announced with its whole period, amount, length and source (presentation) | Accessible names for amounts | **Relevant** (moved) | Periods have accessible names (#11); every native interval is listed with its range, amount, length and source in evidence (#2) |
| 23 | dry intervals keep their place on the shared hourly scale (hourly-empty) | Hourly bands don't collapse | Retired (no bands); column alignment kept | `aged-hourly` column and no-data alignment |
| 24 | positive amounts keep their band, amount and "3h total" … (hourly-empty) | Hourly band amounts | Retired | — |
| 25 | radar/model overlap is unchanged: hatched shortened band … (hourly-empty) | Hourly overlap band | Retired | #4 |
| 26 | Nov 18: the chart explains 2.14″ of intervals vs the 2.7″ total (today) | Interval amounts never presented as the storm total | **Relevant** | "the interval amounts are never presented as the storm total" |
| 27 | the model bar starts where radar ends, keeps its whole-interval amount, … overlapping (today) | Never drawn over; whole-interval amount kept | **Relevant** | #1 (contiguous, no overlap) and #4 |

## Remaining limitations
1. **Short periods:** a period that doesn't line up with the 3-hour model blocks gets no amount. This is approved.
2. **Rain already falling:** no amount for the remaining hours; the full native amounts stay in evidence. This is approved.
3. **Dark mode:** none. Out of scope.
4. **Fixture C:** has no 3-hour model amounts, temperatures or sky conditions, because they weren't saved.
5. **Fixture S:** pairs the 12:51 AM card with the engine's 12:14 AM states. It is labelled as such and used for storm review only.
