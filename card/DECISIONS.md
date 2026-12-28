# Decision log

## Accepted
- One adaptive weather app, not four apps.
- No rain chart during dry weather.
- Action-first warning for meaningful hazard scenarios.
- 72-hour continuous chart instead of 72 thin hourly bars or per-day tabs.
- Four action-oriented levels per hazard.
- Critical intervals labeled with both day and time.
- Severity encoded with height and fill; uncertainty encoded with dashed outline, never pale fill.
- Warning color reserved for risk information; weather icons remain neutral.
- Separate forecast location and property-specific flood assessment.
- Four canonical fixtures are the regression suite for design changes.
- Critical-window labels and the chart's end times are derived from the interval hours by shared rules, never hand-typed. A fixture label that disagrees with its hours fails validation. (v0.2)
- Critical-window labels must never overlap: they are pushed apart on one row, with a second row only as a fallback. (v0.2)
- Daily temperature bars show each day's low-to-high span on one scale shared by the three rows. (v0.2)
- Scenario-specific wording lives in fixtures, not components (`daysSummary`). (v0.2)
- A rain-only scenario can never reach the Sandbags rung; validation enforces it. (v0.2)
- **Everything time-based follows the forecast.** The alert level, headline and summary, the critical windows, the hottest period, the outdoor window, the dry stretch and the 3-day subtitle are derived from the timeline and daily rows (`src/lib/derive.ts`). Fixtures hold forecast data plus advice that has no timing in it (`alert.actionTitle`, `alert.action`, `alert.context`), and a calm-day note. (v0.3)
- The alert appears only when the forecast reaches the top rung; a flood or heat scenario without Sandbags/Extreme hours shows no alert. (v0.3)
- "Prepare before" = first top-rung hour minus `PREPARE_LEAD_H` (2 h). Provisional: should come from how long preparation actually takes. (v0.3)

- **Live card (v0.4).** Default view reads `live.json`, built every 15 min by rainwatch from NWS, Open-Meteo ensembles/models, radar and the Mint gauge; `?lab` shows the four scenarios. Fixtures stay illustrative and remain the regression suite.
- **Live rain levels use the wetter end of the model runs** (models run low in SF): Rain jacket = measurable rain in at least half of runs; Rain boots = an hour at .20" in at least 20% of runs or drains-falling-behind plausible; Sandbags = the driveway level from the 4 past floods (17th & Folsom) in at least 10% of runs, only when a flood site is configured.
- **All live timing is 'unknown' (dashed)** until calibrated forecast skill exists; nothing live is drawn solid.
- **Live heat levels:** Hot ≥80°F, Very hot ≥90°F, Extreme ≥100°F (simple start; NWS HeatRisk later).
- **Rain words follow the rain pipeline:** icons and descriptions never show rain the rain forecast doesn't, and vice versa. Missing temperatures show "—", never an invented value.

- **Action windows in plain language (v0.5):** the insight/alert states the action rung and its hours, derived from the chart's intervals; the chart labels the same hours. Uncertain timing is hedged in words, never sharpened.

- **Dry breaks (v0.8):** only forecast-dry hours (≥80% of runs dry, no measurable typical amount; 2+ in a row) split rain; uncertain hours are bridged as intermittent; on-and-off measured from runs (≥50% of raining runs with their own 2+ h break). Thresholds provisional.
- **Missing data is unknown, never dry (v0.9):** the live forecast always covers the full 72-hour chart (engine floor of 73 hours; 5 days of ensemble data); any hour it can't cover is marked `unknownHours`, hatched on the chart, excluded from every dry or rain claim, and the card says how far the forecast reaches. Prompted by the Nov 15, 2026 horizon bug.
- **Rain amounts on the card (v0.10):** day rows and the insight show whole-run median totals in tenths ("~0.5""); later rain more than a day away is named with its amount. The 10th–90th range stays on the details page. Prompted by the Nov 15, 2026 comparison: Rainwatch matched NWS and WU on totals but showed none.
- **Integrated hierarchy and icon library (v0.11):** the card follows the approved integrated design: Now & next → Next 3 days (graph) → Next hours → More information (daily rows, totals, details, sources). The six 2-hourly snapshots become consecutive scrolling hours under the heading "Next hours". This replaces the derived headings ("Today and tonight", "Overnight"), and each midnight is marked with the day instead. Weather icons come from one library (WEATHER-ICONS.md) with golden sun, neutral clouds and blue precipitation, kept separate from severity colours.
- **Integrated design (v0.12):** the card follows the approved integrated design screenshots (Nov 15, 2026). Now & next has an event headline, a detail line and one action line, with the alert built in. The graph shows three calendar days of 3-hour blocks with AM/PM labels and no window tags or legend. Daily rows are two lines with no icons or temperature bars. The lab uses chips. Replaced: the separate alert block and grey insight box, the continuous 72-hour bars with window tags and legend, and the daily temperature bars and icons.
- **Graph horizon, hour labels, callouts (v0.12.2):** the graph covers the rolling 72 hours from now and is never extended beyond them. Events still under way at the edge are described in the text ("where this outlook ends"), never implied dry. The hourly row says Noon and Midnight, and the graph keeps AM/PM half-days. Sandbags risk-window callouts return on the graph for validated local flood days only; other rungs get none.
- **Graph refinements (v0.12.3, from the v0.12.2 sign-off):** TODAY is always named on the graph. Sandbags blocks are drawn to the hour on flood days. The end-of-outlook line moves from the hero into More information.

## Open questions
- When to promote live intervals from dashed to solid (needs calibration from the storm report card).
- Whether the live card replaces the current rainwatch page.
- Preparation lead time for "Protect your driveway before …" (2 h placeholder).
- Derivation thresholds: dry stretch ≥2 h in daylight (7 AM–7 PM), "Dry until …" when dry now; outdoor window ends at the first Very hot hour.
- Calibrated confidence thresholds for solid vs dashed intervals.
- Validated local hydrology/driveway risk model and alert provenance.
- Whether an action ladder is the best encoding for both rainfall and property consequences.
- Narrow-screen chart label collisions: resolved for critical windows (v0.2). Screen-reader checks still open; a text list of intervals now accompanies the chart.
- How to display temperature/humidity/overnight recovery during heatwaves.
- Official alert integration, forecast sourcing, uncertainty communication, and user-configurable property risk.

## Editing protocol
1. State the user-facing problem.
2. Identify the shared component, rule, token, or scenario data affected.
3. Change canonical source.
4. Run `npm test` and `npm run build`.
5. Review all four scenarios, including calm state.
6. Record any new decision here.

- **Five-day rows (v0.13, accepted for the lab Nov 15 2026; live deployment on hold).** Five compact rows on one shared midnight-to-midnight axis replace the daily rows in More information when the card carries `rainHours`.
  - Approved: the layout, intensity colours separate from the gear rungs, overnight arrows, missing-data hatching.
  - Rain intensity and gear are different scales and are never merged. The storm shows why: the strips tell the rainfall story across days, and the graph tells the preparation story.
  - Intensity breakpoints are kept provisionally (light <0.10"/h, moderate 0.10–0.20"/h, heavy ≥0.20"/h, median of the runs); revisit with live forecasts.
  - Heatwave strips stay neutral for now.
  - Review refinements: a continuous track with no internal hour lines (the axis is the reference), a thin, soft now mark, a tighter heading and axis, a quieter legend.
  - Live deployment waits for live-data coverage: the engine must emit `rainHours` and five days, and fetch about 6 days of model data. That is a separate step.
- **Open-ended rain has no end time (v0.13).** When rain runs into missing data or the end of the graph, its last hour is where the forecast stops, not when the rain stops.
  - Headlines and action lines give only the start ("Rain Tue from about 5 PM", "Rain boots · from Tue 9 PM").
  - The detail says "Still raining at Wed 8 AM, where the forecast ends."

- **Strip shading: hybrid B, controlled trial (Nov 15 2026; not deployed).** The engine decides which hours are wet; each wet stretch is shaded from the runs' probability-matched amounts (rainwatch/shading.py). They are scaled to the median run total, so the strip adds up to the amount shown, and capped at the typical run's heaviest hour, so the strip never shows a burst the typical run doesn't have. Wet hours are never lighter than light.
  - Rejected: C, shading a whole stretch by the typical run's peak, which exaggerates every storm.
  - Recording A and B every hour (data/shading/) started Nov 15 to score both against the Mint gauge.
  - Per-day check on every card: the strip adds up inside the runs' 10th–90th percentile day total, with no more heavy or moderate-and-heavier hours than three runs in four.
- **Open-ended later rain:** "More rain from Wed 1 AM." with no end time and no partial amount when the rain runs to the graph edge or into missing data. Fixed Nov 15 2026 on the review branch.
- **Hero prioritisation (open question, not a blocker):** when a later event is much bigger than the current one (e.g. 0.3" now, ~1.1" Wednesday), it should not sit only in secondary copy.
- **Upcoming weather voice (Nov 15 2026):** awareness → anticipation → action as an event nears and its consequence grows (DISPLAY-RULES). Only awareness is built ("Keep an eye on Wednesday"); the other modes wait for testing on real weather. Not a generalized copy-generation system.
- **One amount story (Nov 15 2026, in review):** event and day amounts stay distinct; one rounding policy; event totals over each event's catchment; strip matched per local day. No change to the intensity scale or wet hours.
- **Rain wording by evidence (Nov 15 2026, in review):** within the hour is now; "on and off" only when breaks are supported (runs or radar/gauge), "at times" for light rain, "Rain" for moderate or heavier; no "intermittent". Observations change words, never the forecast.
- **The card keeps time (Nov 15 2026, in review):** aged on the device by whole hours since its first hour (max 6, never across local midnight); past hours cleared, forecast unchanged.
- **One storm, evidence-based voice (Nov 16 2026, in review, v0.19).** Rain is grouped into storms; onset, heavy period, peaks and the time to prepare are distinct facts from one source. No fixed time switch for urgency: action only with an official NWS flood product, or a validated and likely local flood level; anticipation when heavy rain is likely; awareness otherwise. Model frequency alone never orders property action while the flood levels are unvalidated (`flood_validated = false`). Provisional constants: LIKELY_P 0.5, PEAK_GAP_H 2, PREPARE_LEAD_H 2 before the heavy period.
  - Sandbags on the graph only with action voice (John, Nov 16): a red Sandbags bar is a recommendation, so it needs the same evidence as "Protect your driveway". Hero, graph and five-day row speak at one level of urgency.
  - Day words: "Rain, heavy at times possible" unless most runs have a heavy hour. "Intense rain" retired.
  - LIKELY_P is a wording convention: model runs are not independent, calibrated probabilities, so "41% of runs" is never shown or read as a 41% chance.
- **Flood potential (Nov 16 2026, exploration, lab only: `?lab&potential`).** A third state between Boots and Sandbags: an emerging flood concern, drawn over the solid Boots bars, never replacing them, and labelled "Flood potential · not a recommendation yet". Proposed trigger, all on the storm's peak window: at least 2 model systems with 10% of their own runs at the flood level (systems, not runs, because one system's members are correlated); at least 2 hours with 10% of all runs at the level (not a single spike); half the runs reaching drains-falling-behind at some hour (counted per run over the window, as runs peak at different hours). Never escalated by the clock; replaced by Sandbags only by action evidence.
  - Real data (Mon 9 AM, Wed 4–8 AM): 3 of 3 systems, 3 hours, 60% of runs reach drains falling behind (33% reach the flood level at some hour; the hourly maximum is 21%). All met.
  - Not used: NWS discussion keywords (Monday's "flooding" was coastal: waves at Pacifica), and the trend (heavy-hour share 0 → 18% Sun morning → ~40% since Sun 11 PM; flood-level shares not yet recorded over time).
  - **Shipped Nov 16 2026 (John):** the flood-potential state goes live (state 2 of the spec: warm-grey field, dashed Sandbags-colour border, over solid Boots; key "Potential flooding · Not yet a sandbag recommendation"), before the phone test. Thresholds stay provisional; the hourly flood record (data/flood) is how they get scored.
- **Going out (Nov 16 2026, in review, v0.20):** the gear ladder becomes what to wear out (Usual clothes, Umbrella or jacket, Rain gear). Property risk is a separate signal on the same graph: potential flooding floats above, Sandbags appears only when recommended. Heat keeps its own rungs for now (a matching heat ladder is a later step).
- **Going out silhouette (John, Nov 16 2026, final pass):** approved direction. One colour per hour (clothing levels don't stack); hourly precision, no aggregation or widening; flood signals are overlays in their own band (dashed potential, solid actionable), never part of the clothing shape.
- **Hero event selection (Nov 16 2026, in review, v0.22):** the hero leads with the most consequential storm, not the current or earliest. Stateless: the ranking itself (transient bursts never lead) keeps the headline from thrashing between 15-minute updates; nothing is remembered between updates.

## PR B — Today First homepage (2026-11-18, under review)
- Masthead "Rainwatch · Weather when it matters"; plain headings: Today, Flood risk, Going outside, Hourly forecast, Looking ahead.
- Hero headline is weather only ("Heavy rain Wednesday morning"); the flood consequence moves to the Flood risk row, which is
  prominent and placed before Going outside when there is a signal, one quiet "No elevated signal" line otherwise, and absent
  without a flood site. Model agreement is never shown as a calibrated chance of flooding.
- Today's rain bars use the engine's rain blocks at source resolution (radar hourly, model 3-hour totals); a 3-hour total is one
  bar. Colour is the existing intensity category; the heavy band is the hero storm's heavy period. Sources are named, never summed.
- Once rain has started the hero figure is labelled "more rain" (remaining forecast); storm-to-date gauge totals are deferred.
- Going outside: Usual clothes / Umbrella or jacket / Rain gear from the same rungs as the Going out chart, which stays one tap away.
- Looking ahead starts tomorrow (today is the Today section); every day keeps its own row.
- Engine: rain blocks gain an additive `src` field; no amounts, thresholds or intervals change.
- Interval amounts are not the storm total (accepted at merge, Nov 18). The rain chart's "Where these amounts come from" says
  so with the numbers (Nov 18: intervals 2.14" vs total 2.7" over the same hours) and why: each interval is a typical run for
  those hours alone, so when runs disagree on timing the intervals are drier than a typical run's whole storm. The total is the
  guide to how much; the intervals show when. Tested in today.test.ts.

## PR C — Forecast evidence (2026-11-18, under review)
- Details renamed "Forecast evidence"; reorganised around questions: The short answer, Right now, How much and when,
  Flooding, Do the sources agree?, Track record, About this forecast (#about). Every existing piece kept; no values change.
- Scenario lab moves from the homepage's top bar to the last line of About this forecast.
- Homepage gaps are listed in docs/pr-c/AUDIT.md as proposals, not implemented.

## Option B rainfall timeline (2026-11-19, under review)
Implements docs/spec-rainfall-timeline.md (PR #8, amended):
- Fixed-height segments on a linear axis; width = duration, colour = existing three-tier intensity, text = amount.
- Segments are a radio group, and selection is an outline only. The initial selection is the heaviest eligible interval, which drives the detail card. The heaviest-period outline and note come from the storm rule and need not match the selection.
- The radar/model overlap is unchanged from production (PR #6/#7).
- Hourly forecast at source resolution: one tile per model block, with the temperature at the block's start.
- Looking ahead labels days inside the storm total's window. The hero states the total's window.
- Order: Today, Flood risk (only when there is a signal), Going outside, Rainfall timeline, Flood risk (otherwise), Hourly, Looking ahead. Urgent flood guidance keeps its PR B prominence.
## Reliability messaging (2026-11-19, under review)
- Heavy rain now: "Heaviest rain is underway." then an easing time only when supported: a clock time at about/near
  timing, a part of day at coarse timing, nothing when the heavy period runs past the forecast. The amount follows.
- Official NWS alerts: a neutral panel naming the National Weather Service, above Today, for non-flood alerts.
  Flood products stay in Flood risk's official state (not repeated). Rainwatch's own signals never use this panel.
- Radar/model disagreement: the engine's next-hours comparison in plain words, no ratio. Shown when one source says
  rain and the other dry, or when both say rain and the larger amount reaches 0.10" (Moderate tier) for the period.
## Presentation refinement (2026-11-19, approved to implement)
Forecast calculations, thresholds and the default selection are unchanged.
- NWS alerts are a native disclosure in the Going outside surface. Collapsed it shows a count by product type
  ("2 weather advisories", or "1 warning · 1 advisory" when mixed) and the product names, deduplicated, most
  serious first. Expanded it lists each product with its expiry. "Until further notice" appears only when the
  engine marks the alert open-ended. A link appears only for a verified api.weather.gov alert URL, carried as
  additive engine data. A warning opens by default and has stronger emphasis.
- The selected interval is one readout: the time and "intensity · source" on one row, then the amount and
  "over N hours".
- Source annotations are plain text: "Radar · hourly" and "Models · 3-hour intervals".
- Hourly forecast: one continuous hourly scale with equal cells, each hour's own icon and temperature.
  - Rain is one band per actual radar or model interval. A 3-hour amount appears once, with "3h total" and faint
    hour guides, and is never repeated per hour.
  - A model band shortened by radar hours keeps its amount, uses the
    timeline's overlap hatching, and is not selectable. Its original range and total are stated in a left-aligned line beneath the grid: "Hatched model interval: 7–10 AM · 3h total (overlaps radar)" (range from the actual interval).
  - At most 48 hours, ending where a complete interval ends. The line under it reads: "Radar is hourly.
    Forecast amounts cover 3-hour periods."
  - This supersedes the Option B hourly tiles (one tile per model block).
- Screenshot fixture: the archived published card from Thu Nov 19, 7:57 AM (tools/archive_live.py; sha256 in
  the data branch's archive_live.md).
## Default selection only for a rain event (2026-11-19, approved)
- An interval is selected automatically only when the engine classifies a rain event: hazard 'rain' or 'flood'
  (some hour in the 72-hour outlook reaches "Umbrella or jacket"). The card adds no rainfall threshold of its own.
- With hazard 'none' ("Dry…" / "Only a slight chance of showers") nothing is selected and no detail card shows.
  The timeline and every eligible interval stay interactive, and details show normally once the reader chooses.
- When a rain event exists, the default belongs to that event. The existing priority (heaviest intensity, then the
  largest amount) applies only to eligible intervals whose hours overlap the engine's event hours: timeline.intervals,
  the same stretches as rainTotals' startHour/endHour. If no eligible interval covers the event, nothing is selected.
  On the Thu 7:57 AM card, 7–10 AM overlaps radar, so there is no fallback to Fri 4–7 AM.
- Interval eligibility is unchanged, and the shortened overlap interval is never selectable. Manual selection works
  on any eligible interval. The heaviest-period highlight is independent of the selection.
- Keyboard: with nothing selected, Tab reaches the first eligible interval. Arrow keys move both the selection and
  the focus.
## Hourly forecast empty states (2026-11-19, approved design)
- A zero-precipitation interval has no visible rectangle: the track stays empty, with no 0.00", dash or placeholder.
  The interval keeps its place on the hourly scale. The track has no fill or guides of its own.
- Positive amounts, 3-hour spans, radar hours and the radar/model overlap treatment are unchanged.
- An hour with no precipitation value (no source interval, or a missing-data hour) is a hatched track labelled
  "No data", never shown as dry and never inferred as zero.
- When the forecast data stops before 48 hours, the hourly scale runs on through the missing hours (as No data, up
  to 48) instead of ending where the data ends. Fully covered forecasts keep their 48-hour ending on a complete
  interval.
- Row height is fixed (46px) across dry, rain and missing intervals.
## Near-term shower uncertainty (2026-11-19, approved direction, PR #20)
- The engine classifies each hour as measurable, possible, dry or unknown (`rainSignals`, additive). Radar and the
  ensemble are each judged on their own with the existing thresholds and are never combined:
  - measurable: the primary source is wet (P(≥0.01") ≥ 0.5), the same test that sets gear;
  - dry: every available signal has P ≤ 0.2 and a median under 0.01";
  - possible: otherwise, or radar shows rain over the point now (engine `observed_now`, 15 dBZ, frame ≤ 20 min old);
  - unknown: no radar or ensemble covers the hour. A missing source is never read as zero; NWS PoP and single model
    runs are evidence only.
- The rainfall timeline lead reads the states only:
  - "Showers possible A–B[, then dry until T]" when the current or next hour is possible;
  - "Dry until T" from the engine's dryUntilHour;
  - neither when measurable rain starts within 6 hours, so storm guidance is unchanged.
  - Ranges are whole classified hours.
- The hazard-none headline says "Dry for the next 3 days" only when all 72 hours are covered and dry. Otherwise it
  keeps the existing wordings: "Only a slight chance of showers", or "… through …" for incomplete coverage.
- Possible showers never change amounts, gear, hazards, flood levels or the default selection. No trace (below 0.01")
  threshold.
## Rain-hazard dry wording follows the engine states (2026-11-19, approved)
- A categorical dry sentence in the rain-hazard detail appears only when every hour of the period it names is `dry` in
  `rainSignals`:
  - "Dry after that." and the after half of "Dry before and after.": every hour to the end of the 72 hours;
  - "Dry until then." and the before half: now until the rain;
  - "Then dry …": the named stretch;
  - "Dry in between.": the gaps between events.
- Possible or unknown hours remove the sentence. Nothing replaces it: when the only thing cutting a dry stretch short is
  possible or unknown hours, no shorter "Then dry …" is substituted.
- The headline, gear, timing, amounts, probabilities, hazards and selection are unchanged. Cards without rainSignals
  keep the earlier wording.
## "Next rain" heading (2026-11-19, approved)
- The rainfall timeline section heading reads "Next rain" (was "Rainfall timeline"). The section's content, selection
  and accessibility wiring (`aria-labelledby="timeline-h"`) are unchanged.
## Evidence integrity (2026-11-22, PR #26 follow-up)
- Two exceedance definitions, never interchanged:
  - **per-hour**: the probability of ≥0.20" in one hour (`p_heavy` on rows, `p` in the archive, `evidence.pHeavy` on
    the card). It is the share of model runs, or of radar samples where radar leads, and is raised to a 2% floor on
    radar-led hours. It drives gear and stage decisions exactly as before. It is never shown as a count of runs.
  - **event-level**: k of n model runs whose own first rain event has an hour ≥ the level (`outlook.threshold`). Raw,
    never floored. It is the only basis for the storm report's threshold verdict.
- Counts shown to readers are counts. The engine carries the raw ensemble count per hour (`heavy_runs {k, n}`) and
  flags the floor (`p_heavy_floored`). The card's "Heavy hour (0.20"+)" evidence line reads the count for the hour
  where the most runs reach 0.20": "17 of 122 model runs in the most likely hour", or "none of 122 model runs in any
  hour". The old line ("in X% of model runs") showed the floored per-hour maximum as a storm-wide share of runs.
  Cards without counts omit the line.
- The storm report scores a forecast only on hours it covered (its saved combined-product hours):
  - window ends before the storm starts: "forecast ended before the storm", not scored (the Nov 15 "24 h" case);
  - window ends before the storm ends: start is scored; peak, peak time, total and threshold are "not scored";
  - the outlook's first rain event starts more than 6 h outside the storm: its event claims are "not scored";
  - no outlook saved: no threshold verdict (per-hour chances only). The per-hour maximum is kept as
    `p_heavy_hour_max` for reference.
- No change to amounts, probabilities, thresholds, gear, hazards, flood rules or selection (goldens: additive keys only).
- Reproducible evidence (v0.28, archive only): each saved forecast carries `prov` (location, time zone, issue time,
  calculation version and commit, units, outlook window, model references by content hash, per-family peaks and
  event-level counts at 0.10/0.20/0.30"). Each distinct model run is stored once in `data/runs`; ECMWF and GFS as
  verified 3-hour totals, never as hourly values. `tools/reconstruct.py` recomputes the ensemble claims from them.
## Card hierarchy cleanup (2026-11-22)
- The hero's heading reads "Current conditions" (was "Today") in both views. The event labels ("Upcoming storm · …",
  "Storm underway · …"), headline wording, timing and today's high/low are unchanged.
- The collapsed NWS summary names each product in full, type word kept ("Coastal flood warning · High surf warning ·
  Coastal flood advisory"), so products of one hazard at different severities stay distinct. Counts, filtering and
  order are unchanged.
- **Reverses the earlier "one quiet line when there is none" rule:** with no elevated street-flood signal the whole
  "Street flood risk" section is left off the card, including the coastal-flood note. Coastal products still appear
  in the NWS summary. Elevated states (potential, official, validated) are unchanged, as are the flood calculations
  and the evidence page.
- NWS alerts start collapsed on page load, warnings included; the reader expands them (Nov 22, reverses "a warning
  opens by default"). A warning keeps its stronger emphasis in the collapsed summary.
## Official alerts are authority, not evidence; local flood pushes wait for validation (2026-11-25)
- An NWS flood product (watch, warning, advisory) no longer corroborates a radar-derived local level (drains falling
  behind, driveway risk). It is shown on the card and pushed in its own words, as before. Reason: on Nov 24 at
  11:08 PM a Flood Advisory issued at 11:01 PM from "Doppler radar indicated heavy rain" let the radar's own 0.67"
  stand (driveway 78%); the Mint gauge measured 0.29" for 10:43–11:43 PM and the street did not flood.
- While `flood_validated` is false, Rainwatch sends none of its own local flood-risk pushes (driveway risk, long
  soaker). The card's potential state is unchanged (no percentages) and is never pushed. NWS pushes and the heavy-rain
  push are unchanged.
- (same day) The heavy-rain push also stops counting an NWS flood product as corroboration for a radar-only heavy
  hour: "Heavy rain possible in the next hour" stays the wording unless the ensemble, a model run or the Mint gauge
  shows it. Its message no longer says an NWS product would count.
## Architecture check-in corrections (2026-11-30, PR under review)
- **The hero is for exceptional weather.** An ordinary rain day (the first gear rung, or a flood-hazard card with no
  storm leading) no longer gets a hero headline, detail or "Next rain" label; the conditions row stays. Heat, flood
  storm and official-alert heroes, the calm and ordinary-heat insights, and the upcoming-event module are unchanged.
  `ordinaryRainHero` is the seam for a later conditional significant-weather module. No significance threshold is
  introduced. Reason: the 12:38 PM card featured Thursday's rain in a hero labelled "Next rain" while the Next rain
  section showed possible rain tonight.
- **Next rain is the single chronological readout:** the earliest event leads, possible or measurable. Possible hours
  running straight into measurable rain are its onset (one event, mixed-class wording).
- **Dry wording:**
  - "Dry after that." and the after half of "Dry before and after." need hours after the rain. Rain that runs to the
    end of the 72 hours gets neither. The 12:38 PM card said "Dry after that." about rain running to the 72-hour
    edge, with possible rain forecast on Friday.
  - "Dry through …" (partial coverage) and the no-gear "Dry for the next 3 days" need every hour dry in `rainSignals`.
  - Every dry sentence uses the shared hourly states; missing data is never dry.
- **Looking ahead:** a day with Possible hours and no measurable-rain hour reads "Possible rain". Amounts, strips,
  temperatures and layout are unchanged.
- Unchanged: forecast calculations, gear thresholds, observation policy, flood safeguards, styling, radar and MRMS
  detection, and experimental sources. The forecast archive's `headline` and `detail` record what the hero shows (none
  on an ordinary rain day). The gear line is unchanged.
## Module responsibilities and horizons (2026-11-30, PR #47 under review)
- **Horizons:**

  | Module | Horizon |
  |---|---|
  | Current conditions | now |
  | Going outside | 6 hours |
  | Hourly forecast | 72 hours |
  | Next weather event | 7 days |
  | Daily forecast | 7 days |

  Next rain and Looking ahead use the available coverage (5 days) until the coverage extension (PR #48). Nothing is
  extrapolated.
- **Going outside:** the next six hours, the existing gear thresholds, windows clipped to the six hours, and when
  protection starts if it is not needed now. The 72-hour chart is removed.
- **Hourly forecast:** 72 hours. Icons follow the shared hourly class, not the gear rung; possible rain is the cloud
  with one outlined raindrop, labelled "Possible rain", no transparency.
- **Next rain (next weather event):**
  - no bar;
  - the whole coverage is searched; the earliest event leads;
  - a possible onset is kept apart ("Possible rain from 1 AM · Rain 2–4 AM", approved wording);
  - day parts only from two local days ahead (the upcoming-event lead-time rule);
  - with no event: coverage stated ("Dry through …").
  - The fixture-only burst annotation and the period selection went with the bar.
- **Removed:** ordinary rain heroes at every gear rung, calm-day headlines and the "Keep an eye on …" panel (its
  relative criteria do not establish significance).
- **Kept:** exceptional heat (including "Best outdoor window"), official alerts, the flood storm hero and every flood
  validation safeguard. No significance threshold.
- **Unchanged:** forecast calculations, gear thresholds, observation policy, palette and styling, daily descriptions
  (with the accepted possible-rain correction), amounts and strips.
- (review, same day)
  - **Going outside names the protection ladder's rungs:** Usual clothes, Rain jacket, Rain boots. This replaces the
    v0.20 card vocabulary "Umbrella or jacket" and "Rain gear" in Going outside; the lab chart keeps it.
  - **Dry stretches:** any supported length, ending where rain is possible or forecast again, with lead-time wording.
    The end-of-tomorrow limit is removed.
  - **Coverage:** a forecast that reaches its normal horizon reads "Dry through <day>" with no warning; coverage
    warnings only for gaps and shortened forecasts.

## Native-resolution correction (Nov 30, 2026)
Ensemble members are pooled over common native-compatible intervals instead of hour by hour (option A). Engine:
`rainwatch/native.py`; rules and evidence status in its module notes.
- **Schedules are fixed and source-specific.** They are never inferred from the values of an individual run.
  - ECMWF: 3-hourly to 144 h, then 6-hourly. Verified.
  - GFS: 3-hourly to 240 h. Confirmed in the data to 216 h; the documentation is indirect.
  - ICON: 6-hourly from 30 h. The switch at 30 h is a conservative assumption: the actual switch is somewhere in
    30–48 h.
  - Run times come from Open-Meteo metadata. ICON's metadata is stale, so its run time is the end of its run minus
    180 h. An unknown run time assumes the oldest plausible run, so coarser steps come earlier, never later.
- **Common intervals:** an hour is a boundary only if it is a boundary of every model with data there. Member totals
  are sums of native amounts: never split, never counted twice. In practice: 3 hours, then 6 hours from about 30 h.
- **Occurrence sets the class.** P(measurable at some time in the interval), with the existing thresholds. Intensity
  and Rain boots use the interval's average rate, with the existing rate thresholds; it is never a peak hourly rate.
- **Interval figures stay with their intervals.**
  - Data contract: `rainSignals.intervals`. An hour's ensemble signal is `{ interval: k }`.
  - The figures appear in the accessible descriptions and the Forecast evidence, never as an hourly probability.
  - The hourly presentation is unchanged: no visible period boundaries.
- **Coverage:**
  - Members count only when their model covers the whole interval, or for days, the whole day.
  - Contributing models and member counts are recorded.
  - Reduced coverage is not missing data; no contributing model is unknown.
  - On a radar-led hour, an interval already under way is not an ensemble signal (some of its rain may have fallen),
    so the near-term radar treatment is unchanged.
- **Going outside: Rain jacket follows the chance of meeting measurable rain anywhere in the six hours** (per member,
  over the window's intervals), not one hour's chance.
  - pInside counts intervals wholly inside the window; pTouching adds intervals only partly inside it, at either end.
  - Both reach the threshold, or the hourly sources do: the usual timing.
  - Only pTouching reaches it: Rain jacket, "Timing uncertain". This is conservative protection under timing
    uncertainty, not a longer horizon.
  - No onset is taken from a partly overlapping interval, and no end time from the end of a model period.
  - Rain boots thresholds and the radar are unchanged.
- **Next rain:** model-derived edges are windows.
  - Near: "Possible rain overnight · Between 7 PM and 4 AM"; rain under way "ending by 1 PM".
  - Far: parts of days, never "from" ("Rain Thursday morning"; "Possible rain, then light rain Tuesday afternoon to
    early Wednesday").
  - Windows over 12 hours are named by where they start and end.
  - Far dry stretches are named by the whole parts of days they cover ("Dry from 4 AM tomorrow through Wednesday
    night").
  - Radar edges keep their clock times.
- **Looking ahead: local calendar days, midnight to midnight.** No source provides independent local-day totals:
  Open-Meteo's daily sums add its hourly values, and the models' steps fall on UTC hours.
  - Each member's day total takes whole native steps, plus the share of hours of a step that crosses midnight, at
    that model's own step. This is a documented approximation for day totals only, never for timing.
  - The split steps are recorded in the day's `allocation`. The numbers equal the previous day totals.
- **Not in this change:** the seven-day extension, gear, flood and heat thresholds, and the module architecture.
- **Revision (same day, after the replay review): two statistics, one evidence base (calc 0.29).** The 194-forecast
  replay showed occurrence classes turning 789 measurable hours into 2,848. Unchanged daily totals mean the
  difference is in interpretation: rain likely at some time in a period, not rain throughout it.
  - **Interval-average rate.** Hourly `p_any`, `p_heavy` and `p` keep their meaning: the share of members at or above a
    rate. For model hours this is now the native interval's average rate. Gear rungs, hazard selection, heat
    guidance, rain periods and storms, flood-storm extent, heavy-push eligibility, the details page and the archive
    read it as before.
  - **Occurrence.** `p_occ` on rows, `occurrence` on card hours, `occurrenceClass` on intervals: measurable rain at
    some time in the interval. Read only by Next rain (event selection and window wording), the daily descriptions
    ("Rain at times"; heat words keep precedence) and Going outside's Rain jacket (`protection`).
  - **Hourly forecast and strips** show the interval average (superseded Dec 28: they read the card's one class, `rainClass`; see Rain clarity). The icons are interval-average forecast conditions, not
    independently resolved hourly predictions; their accessible description names the period and its occurrence.
  - **Going outside timing:** clock times only from hourly-resolved hours. Model periods wholly inside the window read
    "Sometime between 7 and 10 PM", or "Sometime before 10 AM" when the period starts now. Partial or combined
    periods read "Timing uncertain".
  - **Never a peak:** the heavy push and the bottom line name the model period and say "average"
    ("to average 0.20"/hr or more over Mon 4 PM–7 PM"). `heavyRuns` counts the interval statistic, and `heavyBasis`
    says what `pHeavy` is per hour. The details chart notes that model hours are period averages.
  - **Archive:** calc version 0.29. Each record carries `defs` and the intervals with their occurrence. Hourly `p`/`pa`
    of 0.28 and 0.29 are not comparable hour by hour.

## Seven-day coverage (Dec 1, 2026)
- **Horizons.**
  - Looking ahead: seven future local days, Tomorrow through the seventh. The card's daily rows run from today, not
    shown, so `stripDays` is 8.
  - Next rain: searches from now through the end of the seventh future day, the same endpoint as Looking ahead
    (`nextRainDays` 8), and stops earlier only where contiguous forecast coverage stops (final review, Dec 1).
  - Unchanged: current conditions (now), Going outside (6 h), the hourly forecast (72 h), and the gear and hazard
    decision horizons.
- **Sources.** Ensembles and conditions are fetched for 9 GMT days, enough to reach the end of the seventh future
  local day.
  - Native resolution is unchanged: the last days lie in the 6-hour common intervals, and ECMWF is 6-hourly past 144 h.
  - Each model counts only where it covers an interval or a whole day.
- **Coverage.** Differing source horizons and aging runs are explicit.
  - A run that ends inside the week drops out of the intervals and days it no longer covers, and the day records it
    (`coverage`). Examples: ECMWF 06/18 UTC at 144 h; ICON at 180 h.
  - Hours no model covers are unknown, never dry. A partly covered final day has no amount and reads "Rain forecast
    incomplete".
- **ECMWF past 144 h (resolved Dec 1).** Open-Meteo reported the latest ECMWF ensemble run as 06 UTC.
  - Its metadata's `data_end_time` is that run's end (+147 h). The served series nonetheless ran to 06 UTC + 354 h, in
    6-hour steps, ending exactly where the 00 UTC run's 360 h would (tools/ecmwf_tail_probe.py).
  - Open-Meteo documents run stitching for its Forecast API, not for the Ensemble API. The Ensemble API has no run
    parameter, so the tail cannot be confirmed: its provenance is unresolved.
  - Members past the reported run's documented end (06/18 UTC: 144 h) are therefore not pooled. An unknown run time
    is cut at the short runs' 144 h.
  - The archive keeps the served values. Provenance records `used_until` and `excluded_hours`, and the schedule notes
    say why.
  - Those intervals and days are pooled from GFS and ICON, as reduced coverage, never missing or dry.
- **Calendar days.** Midnight to midnight, with native steps that cross midnight allocated per member (calc 0.29).

## Property protection guidance (#51, Dec 1 2026, PR under review)
- **Principle.** Official alert authority, forecast rain severity and validated local property risk are independent
  signals. An official flood product does not substitute for local risk validation.
- **Before.** An NWS flood product overlapping a storm put it in action voice: "Protect your driveway now", Sandbags,
  red styling and an official Street flood risk state, next to "Local driveway risk isn't validated yet." Seven
  archived cards said this (Nov 18 9 AM–2 PM PT, Nov 18 10 PM, Nov 19 3 AM, Nov 24 11 PM–midnight PT), each under a
  Flood Advisory.
- **Now.**
  - Action voice (driveway instruction, Sandbags, red) only for a validated local level reached in at least half the
    runs: the existing action criteria, unchanged.
  - Unvalidated potential: conditional preparation ("If your property is prone to flooding, consider preparing flood
    barriers …"), with the caveat. The hero and Street flood risk show the same line.
  - Flood products move to the NWS module, beside the other products, with their own source, times, link and the
    warning/watch styling. Street flood risk loses its official state and no longer lists the product.
  - Calm and heat cards carry the NWS alerts too (engine), so a Flood Warning with no model flood signal is shown;
    before, it was dropped (flood products were left out of the module and only rain and flood cards carried alerts).
  - An alert whose time has passed on an aged card is dropped from the module.
  - Engine wording: `alert.prepare` is conditional; `alert.context` (the caveat) is sent only while unvalidated.
- **Unchanged.** Forecast thresholds, rungs and flood-potential checks; escalation.py; local flood pushes only with
  `flood_validated`; NWS pushes; the heavy push; module horizons; calc version (presentation only).
- **Replay.** tools/property_guidance_replay.py rebuilds the seven archived cards' guidance inputs (gear, heavy and
  flood shares, official products) and card/scripts/property-guidance.ts reads them under both versions. The old code
  reproduces all seven published headlines and action lines. With the change:
  - five lead with "Heavy rain now" (anticipation), Street flood risk shows the conditional line with the caveat, and
    the Flood Advisory is in the NWS module;
  - two (Nov 18 2:07 PM and 10:03 PM PT) were one-hour top-rung bursts (12% and 43% of runs at the flood level in
    the current hour). Under the transient-burst rule they do not lead the hero, so the card reads as a rain day with
    Going outside "Rain boots"; the Flood Advisory stays in the NWS module.
- **Review correction (Dec 1).** The hero's two-hour minimum must not suppress otherwise qualifying property
  guidance. Panel eligibility is now separate (`propertyStorm`: the ranked storms with top-rung hours and a heavy
  period, without the hero's transient exclusion; the hero's storm whenever one leads, so the two agree). The two
  bursts now show Street flood risk "Potential localized flooding", "If your flood barriers are up, keep them in
  place; the heaviest rain is falling now.", with the caveat; removing the advisory leaves the panel identical. No new
  threshold, no forecast change. The lab flood-potential checks are not met in either burst (0 of 3 systems, 1 hour)
  and do not gate the panel, as before. Both replays are fixtures (card/scenarios/replay/) with regression tests.


- **Rain clarity (Dec 28, after the 6:58 AM card review).** The card failed to say today's timing, amount, intensity and
  dry windows although the forecast held them. Cause: calc 0.29 (Dec 1) left the hourly icons and the Looking ahead
  strips on the interval average while Next rain and the daily words read occurrence, so one hour could be dry in one
  module and possible or light in another (Saturday "Possible rain" beside "Dry"). Decision: one classification,
  `rainClass` (occurrence sets the class, the interval average names its intensity), for every module; protection
  levels stay separate. Next rain names the next meaningful period (it ends with its steady rain; the multi-day pattern
  is a separate line), its heaviest window (moderate included), and today's labelled total; dry windows answer today
  first and say when today's breaks can't be resolved; Going outside shows the current recommendation first; hourly
  icons show light, moderate and heavy. No forecast, threshold, flood safeguard or horizon change. Regression fixture:
  the Dec 28 7:14 AM archived forecast (card/scenarios/nextrain/dec28-0714.json; the 6:58 AM card is not archived).

## Five-minute cycle (Dec 28, plan step 3)
Accepted plan step 3: one dispatch chain every 5 minutes; one update workflow with a fast mode (newest radar frame,
observed conditions to now.json, redeploy of the last full site) and the full forecast, unchanged, when the last
full run is 14+ minutes old. Radar frames are cached between runs (about one IEM download per run). Fast-cycle records
are archived with the next full run's data commit (no commit per fast run). The card shows observed conditions only,
with the frame time, in Current conditions; no new permanent block. Motion stays the production algorithm (step 2
concluded); the fast mode runs no nowcast because nothing on the card reads one between full runs yet.
## Card architecture (Dec 28, final)
Accepted with John: four persistent blocks (Now, Today, Hourly forecast, Looking ahead) and four conditional ones
(Going outside, Next event, Official alerts, Street flood risk), with official alerts and property protection placed
by urgency. Going outside becomes a conditional precaution (Take rain gear / … if out past … / Consider waiting); the
clothing ladder is no longer shown, and the gear thresholds are unchanged. Next event is a meaningful change from the
prevailing pattern, adverse or improving. Today always covers the calendar day. Retired: the event hero, the Next rain
section, the clothing ladder in view, and today's high and low in the Now line. Specification and the nine acceptance
scenarios: DISPLAY-RULES "Card architecture"; tests: src/lib/card-architecture.test.ts.
