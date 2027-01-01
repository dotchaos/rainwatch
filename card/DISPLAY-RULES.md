# Display rules

## Source of truth
The canonical scenario datasets are in `scenarios/*.json`; the typed contract is `src/types.ts`. Shared visibility rules are in `src/lib/rules.ts`. All visual changes should be made in shared components, never duplicated per scenario.

## Card architecture (final, Dec 28)
The reference the card is built against. Superseded rules below are retired where this section says so.
Presentation only: the forecasting mechanisms, classifications and thresholds are unchanged. Every block must say
something distinct and useful; nothing is repeated across blocks.

### Intensity: three signals (signal audit, Dec 29)
Every block reads the same three, each worded at its own certainty (docs/signal-audit):
- Sustained (forecast): `intensityAt`, the engine's hourly figure; model periods keep its hourly shape. Forecast
  evidence states each period's average separately.
- Credible burst (possible): `credibleBurst` / `burstRate`, the engine's peak check (two independent hourly families).
  Today: "heavy bursts possible, up to about .20–.30″ an hour around 6 PM", or "possibly up to about …" inside a
  window already named heavy; "heavy" only when the low end is at the heavy rate. The storm sentence uses the same words.
- Observed now (radar): the one reading of now, unchanged.

Next event: a wind product that begins inside the wet weather underway (`underwayUntil`) is not a next event; it stays
in Official alerts. One that begins after that weather ends, or with none underway, is.

### Blocks and visibility
| Block | Presence | Default place |
|---|---|---|
| Now | always | first |
| Going outside | conditional: a useful precaution exists | after Now |
| Today | always | after Now (and Going outside) |
| Next event | conditional: a meaningful change ahead | after Today |
| Official alerts | conditional: an official product is in force | by urgency: first when it calls for action now (a warning, or a flood product in effect now); otherwise after Next event |
| Street flood risk / property protection | conditional: the existing eligibility safeguards | by urgency: after Now when the risk window is within the six-hour planning boundary or underway; otherwise after Next event |
| Hourly forecast | always | after the blocks above |
| Daily forecast | always | last |

### Now
- One coherent statement of the current temperature and conditions.
- Radar observations and immediate radar predictions are separate lines. The observation has its frame time
  ("Radar 9:40 AM: light rain at your block; heavy rain about 8 km south"). An imminent development, when the
  radar nowcast supports it, has a bounded window and is visibly a forecast ("Heavy rain likely here by 10 AM ·
  radar forecast").
- Live radar, observation timestamps and the freshness safeguards stay. No echo does not establish dry conditions.
- **"Around your block"** is a radar estimate for about 1.6 km around the block (the median of the 3x3 pixels at the
  point), not an observation of the street, and is worded as such ("light rain around your block"). It is never the
  strongest pixel of a wider window; stronger rain around it is reported as nearby ("heavy rain about 2 km south").
- **Newer observations supersede older radar hours:** once a now.json frame is newer than the card's own radar
  frame, the card's current-hour radar forecast no longer speaks for now. A heavy radar forecast or "Consider
  waiting" then needs heavy echo still around the block, or (for an approaching threat) the next radar hour heavy and
  heavy echo observed nearby.
- **One reading of now:** a fresh observation (now.json, at most 20 minutes old) sets Now's condition ("Heavy rain",
  or "No rain showing on radar"), Going outside and Today's opening clause; the forecast describes only what follows.
  A stale frame drives no observation, radar forecast or advice.
- The five-minute radar awareness is integrated here as it becomes available.
- The radar/model disagreement note sits here: it is about the next hours.

### Going outside
A conditional precaution, not a clothing forecast. Readouts:
- **From a default of nothing:** ordinary weather gets no mention; otherwise exactly one line.
- **Take rain gear.** Rain gear is warranted now.
- **Take rain gear if out past {time}.** Not needed now, warranted later inside the six hours. The time follows the
  source: a clock time only from hourly data, a part of day from a model period.
- A fresh radar frame showing rain at the block (the echo line) gives **Take rain gear** now, whatever the last full
  forecast said: rain can develop between full updates, and Going outside follows the same fresh observation as Now.
- **Consider waiting**, instead of the rain gear line, only for credible immediate heavy rain: heavy over the block on
  a fresh observation, or a fresh radar nowcast hour (now or next) that is heavy. A model period never makes it.

Rules:
- The block is omitted when no useful precaution exists.
- The visible clothing ladder is gone: no Usual clothes, Rain jacket or Rain boots distinctions.
- The six-hour planning boundary stays. No successive protection windows, optimal outdoor windows or weather
  descriptions.
- Property protection stays separate. The underlying intensity calculations and thresholds are unchanged.

### Today
The shape of the whole local calendar day, where supported:
- the overall pattern;
- rainfall timing;
- the heaviest period and its intensity;
- subsequent rounds;
- meaningful dry breaks, or that their timing is uncertain;
- high and low;
- rain measured so far today, labelled as observed ("0.5″ so far today at the Mint gauge, through 11 AM"), and the
  forecast for the rest of the day ("About 0.2″ more today"). The engine's Today figure runs from now to midnight, so it
  is never called the day's total; after the rain ends the measured amount stays.

Rules:
- Always the calendar day, even when a distinct storm arrives tonight. Today's total is labelled as today's; the
  event's accumulation belongs to Next event.
- In order: rain so far, rain now, each later round with its peak where it lies, possible rain after, dry breaks or
  their uncertainty. A model period already under way has no start time ("heaviest through about 1 PM").
- Rain observed now where the forecast had none opens Today: "Heavy rain now, not in the last forecast; the forecast
  has no more rain today."
- Hours with no forecast are named ("No forecast this evening"), never described as dry.
- No timing precision beyond the source. No evening switch to "Tonight".
- The forecast evidence for today's rain sits here, collapsed.
- **Rain return:** a next round's window starts no earlier than the end of the current rain. This fixes the
  Dec 28 10:10 AM defect, "Until 11 AM" followed by "returns between 10 AM and 1 PM".

### Next event
A conditional block for a meaningful change from the prevailing weather pattern, adverse or improving.

Qualifying developments:
- **An approaching storm:** the existing storm event, not yet underway.
- **First measurable rain after dry days:** today and the days before the rain are not wet.
- **Significant heat:** the existing heat event, not yet underway, with overnight lows where supported.
- **Significant wind:** an official wind product starting later, when no storm carries it.
- **Dry weather returning:** 2 or more dry days following 2 or more consecutive wet days.

Definitions:
- **Wet day:** measurable rain by the established classifications and daily forecasts. Possible rain alone does
  not make a day wet.
- **Prevailing pattern:** recent observed weather (`recentDays`: the Mint gauge's last three local days, from the
  archived hourly totals; wet at 0.01″ or more, dry only with 22+ reported hours, otherwise unknown), rain measured
  today, today's forecast and the outlook. Previous forecasts are never described as observed conditions.
- **Unknown is not dry:** a day with unknown hours, no daily amount or an unknown observation is neither wet nor dry,
  so it can neither make dry weather return nor count as a dry day before rain.

Rules:
- A temporary lull in today's rain is not an event; more of the same does not qualify.
- Midnight is not an eligibility boundary: a distinct storm arriving tonight qualifies.
- Say the event's timing, duration, peak intensity and total accumulation as applicable. A total that stops short of
  the event's end says how far it goes ("the total covers rain through the end of Thursday only"), in Next event and
  in Looking ahead ("Included in 2.8″ total through Thu"); no full-event total is invented.
- Never duplicate Today. Never present an improvement as an all-clear.
- When several qualify, the earliest is shown.

### Hourly forecast and Daily forecast ("Looking ahead" until Dec 31)
- Unchanged: the scrollable 72-hour hourly forecast starting now; seven future days with amounts, temperatures and
  strips; the shared classifications, native-resolution safeguards and evidence.
- Repetition is removed without losing meaning: the storm-total figure appears on the storm's first day only
  ("Included in 2.8″ storm total"); later days read "In storm total". "Continues overnight" stays, because each
  row's says something different.

### Official alerts and property protection
- Official alerts keep their severity, source, links and exact validity times.
- Prominence goes by urgency and required action, not by the alert existing.
- Official regional alerts stay independent of the local property-protection prediction.
- Property protection keeps its eligibility, validation caveats and conditional action language. Definitive local
  instructions are never given for unvalidated risk.
- A daily amount alone never establishes localized flood risk.
- Radar corroboration and notification safeguards are unchanged.

### Retired by this section
- The event hero in Now ("Upcoming storm · …"): its content moves to Next event.
- The Next rain section: its content moves to Today and Next event.
- The Going outside clothing ladder: replaced by the precaution readouts above.
- Today's high and low in the Now line: they appear in Today only.

### Acceptance scenarios
Illustrative fixtures, each rendered whole at 390px and checked at 320px:
1. Completely dry week.
2. Heatwave approaching.
3. Last day of a stormy week.
4. Intermittent showers today.
5. Dry today, ordinary rain in three days.
6. Rain today, significant storm tomorrow.
7. Intense rain approaching within 30 minutes.
8. Severe storm underway with elevated flood potential.
9. Approaching storm changes course.

Missing data, stale observations and forecast uncertainty are checked across them.

Acceptance criteria:
- The immediate situation is clear within five seconds.
- Today is coherent.
- Next event names a meaningful development.
- Going outside appears only with a useful precaution.
- Ordinary weather is quiet and compact; significant weather is prominent.
- All readouts are mutually consistent.
- No unsupported precision or certainty, and no contradictory guidance.

## Prioritization
- When `alert` exists, show the alert first and reduce current temperature to a compact supporting line.
- When no alert exists, show the current condition and temperature as the hero.
- Show the timeline only if `hazard != none` and timeline data exists.
- Show `insight` only when present; never fabricate a dry window from a display component.
- Always show six hourly points and three daily points.

## Confidence
- `higher`: solid fill with no uncertainty border.
- `shifting` or `unknown`: full severity fill with dashed border.
- This is a visual contract, **not** a validated model cutoff. A future forecast-confidence service must set this field using calibrated forecast skill. Radar or HRRR agreement alone is not sufficient to label a forecast certain.

## Flood semantics
- The `Sandbags` level and driveway action require independent property-specific flood risk assessment. The upstream 17th & Folsom indicator has not been validated against driveway flooding at 18th & Shotwell.

## Property protection guidance (#51, Dec 1 2026)
Three independent signals, each in its own place, none standing in for another:

| Signal | Source | Where | Urgency |
|---|---|---|---|
| Official alert authority | NWS products in force or coming (flood products included) | NWS module, first on the card | the product's own: warnings and watches have the strong treatment, advisories and statements the neutral one |
| Forecast rain severity | share of runs with a heavy hour; the model flood signal | hero (weather words), Going outside, hourly, Next rain | anticipation / awareness wording |
| Validated local property risk | local flood level validated at the address (`flood_validated`) and reached in at least half the runs | hero preparation line, Street flood risk, Sandbags | the only red action state |

- **Instructions.** "Protect your driveway before X / now", "Keep your driveway protected", Sandbags (graph rung,
  callouts, action line) and the "SANDBAGS · DRIVEWAY FLOOD RISK" level appear only for validated local risk that
  meets the existing action criteria (`stormVoice` action). Red action styling and the warning-style Street flood
  risk panel (`fstate-validated`) only there.
- **Unvalidated potential** (a model flood signal, local levels unvalidated): preparation is conditional on the
  reader's property, with the storm's own timing: "If your property is prone to flooding, consider preparing flood
  barriers before about 2 AM Wednesday." / "… now, ahead of the heaviest rain this morning." / once the heaviest rain
  is falling: "If your flood barriers are up, keep them in place; the heaviest rain is falling now." Never a claim that
  the property will flood, never sandbags. The caveat "Local driveway risk isn't validated yet." stays with it; it is
  dropped once the levels are validated.
- **Official products.** Shown only in the NWS module: event name, National Weather Service as source, the product's
  own times, the official alert link (which carries the NWS safety instructions), pushed on their own path. A flood
  product does not change the hero, the voice, Street flood risk or the graph, whatever its type or how it overlaps a
  storm, and is not repeated in Street flood risk (nor in its evidence). It is shown whatever the forecast hazard:
  a Flood Warning with dry models is still shown (calm and heat cards carry the alerts too). An alert whose time has
  passed on an aged card is dropped.
- **Panel eligibility is separate from hero eligibility** (review, Dec 1). Street flood risk speaks about the
  storm the hero leads with when there is one; otherwise about the most consequential storm that meets the panel's
  existing criteria: top-rung hours (at least 10% of runs at the flood level) and a heavy period (`propertyStorm`).
  The hero's two-hour minimum (a transient burst never leads) applies to the hero only: a one-hour burst keeps the
  ordinary rain presentation and Going outside, and Street flood risk still shows its conditional guidance with the
  caveat. No new threshold; the lab flood-potential checks (agreement, sustained, size) do not gate the panel.
- **One message.** The hero's preparation line and caveat are exactly what Street flood risk shows. Street flood risk
  has two states with a signal: Potential localized flooding (model signal, neutral panel) and Localized flooding
  likely at this address (validated); no official state.
- **Expiry.** An official product ending does not change the local guidance: the voice never depended on it.
- **Unchanged:** forecast thresholds and rungs, the flood-potential checks, the radar escalation safeguard
  (escalation.py), local flood pushes only with `flood_validated`, NWS pushes, the transient-burst rule for the hero (a
  top-rung burst shorter than 2 hours that is not action never leads), and every module horizon.
- Prototype fixtures include illustrative warnings solely for UI testing. Do not display these as actionable real-world advice.

## Responsibilities and horizons (architecture check-in, Nov 30)
Each module answers one question from the same engine evidence and the card's one precipitation class (`rainClass`, Dec 28: occurrence sets the class, the interval average names its intensity); none
reinterprets the weather on its own. The horizons are product requirements. Where the card's data is shorter, the
module says so; nothing is extrapolated.

| Module | Question | Horizon | Now |
|---|---|---|---|
| Current conditions | What is happening outside? | now | unchanged; observation research is separate |
| Going outside | What should I wear or bring? | next 6 hours | Rain jacket / Rain boots (unchanged thresholds), clipped to the window |
| Hourly forecast | How will weather evolve hour by hour? | next 72 hours | 72 hours; icons from the card's class (`rainClass`), possible / light / moderate / heavy each its own glyph |
| Next rain ("next weather event") | When is the next weather event? | 7 days | from now through the end of the seventh future day, the same endpoint as Looking ahead (`nextRainDays` 8), within contiguous coverage |
| Daily forecast | What does a particular day look like? | 7 days | today (estimated full day) and seven future local days (`stripDays` 8) |

Conditional modules: official alerts (NWS products, as before), significant weather and property protection.
- **Hero:** exceptional weather only. That means the flood storm hero, the heat hero with an alert, the heat-specific
  "Best outdoor window", and a flood alert's own hero. Ordinary rain days at every gear rung (`ordinaryRainHero`) and
  calm days (`heroNowNext`) show no headline; the conditions row stays.
- **No upcoming-event panel:** "Keep an eye on …" was removed. Its relative event-selection criteria do not
  establish significance.
- **No significance threshold exists.** A conditional significant-weather module would decide in `ordinaryRainHero`.
  It must never displace the chronological next event.
- **Property protection** (Street flood risk) and all flood validation safeguards are unchanged (see Property
  protection guidance for the #51 correction).

## Going outside (Nov 30)
- One clothing call for the next six hours (`OUTSIDE_H`): the highest gear rung in that window, by the existing
  thresholds, named by the protection ladder itself: Usual clothes, Rain jacket, Rain boots (never a generic "Rain
  gear"; a Sandbags hour reads Rain boots here, Sandbags being property protection). A recommendation, not a
  visualization: the expandable 72-hour chart is gone. The lab chart keeps the v0.20 "Going out" labels.
- Timing, clipped to the window:
  - needed now: "Now until 3 PM", or "From now" when it lasts past the window;
  - needed later in the window: "From 3 PM today", or "3–5 PM today" when it also ends inside it;
  - nothing is said past the window's end.
- Heat is unchanged.
- Native resolution (Nov 30):
  - Rain jacket reads the engine's `protection` entry for the current hour: the chance of meeting measurable rain
    anywhere in the six hours (existing threshold).
  - When only intervals partly inside the window reach it (`rainJacket: 'touching'`), or several intervals together
    but no single one, the call is Rain jacket with "Timing uncertain". It reads "Timing uncertain, not before 4 PM"
    when rain cannot begin earlier.
  - Clock times come only from hourly-resolved hours. A model period boundary is not an onset or an end: periods
    wholly inside the window read "Sometime between 7 and 10 PM" ("Sometime before 10 AM" when the period starts now).
  - Cards without `protection` keep the hour-by-hour rule.

## Hourly forecast (Nov 30)
- The next 72 hours (`HOURLY_MAX_H`), ending on a source interval boundary. Missing hours stay No data.
- Icons follow the shared hourly class, not the gear rung (WEATHER-ICONS.md rule 7). Possible rain is the cloud with
  one outlined raindrop, labelled "Possible rain". The engine's icon is kept as data.
- Native resolution (calc 0.29): an hour inside a 3- or 6-hour model period shows the period's average rate (the
  interval-average forecast condition, not an independently resolved hour). The presentation is unchanged (no visible
  period boundaries). Its accessible description names the period and its occurrence: "forecast average for 7–10 PM;
  rain possible at some time in that period". Strips in Looking ahead use the same hourly representation. An interval
  probability is never shown as an hourly probability.
- One classification (Dec 28; supersedes the icon and strip half of calc 0.29): icons and Looking ahead strips read the
  same class as Next rain and the daily words (`rainClass`): occurrence sets it (rain at some time in the hour's native
  period), the interval average names its intensity. An hour inside a model period with rain likely at some time in it
  is never drawn dry. Intensity is visible: possible (one outlined drop), light (two short drops), moderate (three
  lines), heavy (three slanted lines). Protection levels stay a separate decision (gear rungs, `protection`).

## Hours inside model periods: a presentation convention (Dec 28 review)
Not hourly forecast resolution. Inside a 3- or 6-hour model period the forecast gives the chance of rain at some time
in the period and the period's average amount, never which hours it falls in. Hourly icons and Looking ahead strips
draw each model hour from its period (`hourDepiction`):
- rain likely at some time in the period but an average rate below measurable: possible (one outlined drop);
- a measurable average rate: that average's intensity (light, moderate, heavy). A period-level expectation, not
  continuous rain through the period;
- radar hours are hourly and drawn as classified.
Next rain and the daily words keep the period's class ("Rain at times"). Forecast evidence keeps each period's
likelihood (runs with rain at some time in it) and its average intensity, and says that the hourly drawing is not hour
by hour.

## Next rain: the next meaningful period (Dec 28; wording revised in review the same day)
- The event ends with its steady rain (hours with the engine's interval-average intensity). Monday's onset and
  Friday's end are never one time range.
- A near event whose rain comes from model periods reads "Rain at times today" ("Light rain at times this afternoon";
  the part of day when it lasts six hours or less, else the day). The window and amount follow, the window in the
  existing native-resolution form: "Between 10 AM and 10 PM · About 0.6″". Possible rain before it is its own line:
  "Rain possible before 10 AM." Radar-resolved, under-way and far events keep their wording.
- Heaviest: heavy keeps "Heaviest rain: 7–11 AM"; moderate at most reads "Heaviest around 11 AM–1 PM (moderate)."
- "Today's total: about 0.6″" only when it differs from the event's own amount as shown.
- Occurrence-only rain after the event: "Rain at times through Friday." (far: the day; near: the part of day).
- Dry windows: a dry stretch only when it starts within the next 24 hours. Otherwise, when today's rain comes from
  model periods: "Timing of dry breaks today is uncertain."; a distant break is never substituted (Looking ahead shows
  those days). Why (the periods' length) is in Forecast evidence.

- **Rain that resumes after a short gap** (production check, Dec 28 9 AM): when the event ends and rain resumes after
  possible rain lasting 3 hours or less, the resumed rain is the rain at times after the event ("Rain at times through
  Friday, with heavier periods."), not a separate event and never omitted. Observed rain keeps its own headline
  ("Light rain continuing · Until 10 AM"). The next round follows it, before today's total, at native resolution
  with its intensity: "Moderate rain returns between 10 AM and 1 PM." (the model period it starts in, a partial
  period at its full span; a radar hour keeps its clock time). Order: current rain and its easing, the next round,
  today's total, the pattern through the coming days.
- The dry-break note names the lengths of today's model periods only; a radar hour is not a model period.

## Going outside: now first (Dec 28)
- When the current hour needs less than the six-hour call, the current recommendation comes first ("Usual clothes ·
  Now"), then the call with its timing. A Rain jacket hour before a later Rain boots call is shown with its onset when
  that hour is hourly-resolved ("Rain jacket · From 2 AM today"). Thresholds and horizons unchanged.

## Now & next (integrated design, v0.12)
Since Nov 30 ordinary rain days and calm days show none of the headline, detail or label below (see Responsibilities
and horizons); `nowNext` still derives them, and the forecast archive's gear line reads it.
Derived by `nowNext` in `src/lib/derive.ts` from the same windows as the graph:
- **Headline names the event and its window.** Rain: "Rain from about 1–10 PM", "Rain until 2 PM", "Two rounds of rain today". Flood, validated local risk only (#51): "Protect your driveway before 2 PM". Extreme heat: "Dangerous heat tomorrow, about 1–6 PM". On a calm day the headline is the insight ("Great weather for getting outside").
- **The detail keeps the insight's notes** (amount, dry spells, later rain, timing may shift, coverage), minus the sentence that restates the gear window.
- **One action line:** the gear rung, with its window when it is above Rain jacket ("Rain boots · 6–9 PM"); "Sandbags · 4–9 PM" with the red shield; the heat action.
- **Flood keeps its small print:** what to do (conditional while unvalidated) and the local-validation caveat.
- **Graph callouts:** only Sandbags risk windows on validated local flood days (`sandbagsCallouts`). Other rungs are named only in the headline and action line.
- **Edge of the outlook:** if rain or heat is forecast in the final hour, More information says "Still raining at <end>, where this outlook ends." (`edgeNote`), below the daily rows and not in the hero. It says nothing about later hours, and never calls them dry.

## Hours and days agree with the graph
- The Next hours row is consecutive from the current hour (12–72 hours, each with its `hour` offset).
- An hour shows a precipitation icon exactly when the graph has gear there. Rain jacket hours show `rain` (or drizzle); Rain boots and Sandbags hours show `heavy-rain` (or a thunderstorm). A dry hour never shows precipitation, whatever the sky model says.
- A daily row shows precipitation when its day has gear on the graph, and a fully forecast day without gear never does.
- "Now" in the hourly row matches the hero's condition.
- The rules check all of this for fixtures and the live card alike.

## Rain amounts
**Amounts are the median of the model runs' own totals, never a sum of hourly medians.** Each run's total over the window is computed first (rainwatch/totals.py), then the median.
- Shown in tenths of an inch with "about"/"~"; under 0.05" no number; 0.05–0.1" reads "under 0.1"" ("<0.1"").
- Day rows: the day's total (today: the rest of it), only for days the forecast fully covers, and only when it is rain worth a number (~0.1"+, or a trace on a day already described as rainy).
- The insight states the amount of the rain stretch it is about ("About 0.5" of rain.").
- Rain more than a day after that stretch is named with its window and amount ("More rain Wed 1–9 AM, about 0.9".") in place of the "Then dry …" note; sooner rain is already implied by "Then dry …".
- Each amount belongs to exactly one rain stretch on the chart (`rainTotals`); the rules reject one that doesn't match.

### One amount story (v0.16, in review)
- **Two kinds of amount, kept distinct.** An *event* amount (the hero, "More rain …") is that event's share of the model runs' rain: its wet hours plus the forecast-dry hours around it, out to halfway to the neighbouring event or the local day boundary, never into missing data. A *day* amount (the five-day rows, the upcoming module) is each run's total for the local day, then the median. When an event is a day's only rain, the two use the same hours and show the same number.
- **One rounding policy.** Every displayed amount: under 0.05" nothing; 0.05–0.09" "under 0.1" / "<0.1""; otherwise tenths rounded half up (0.15 → 0.2, 0.85 → 0.9). Never toFixed (its binary rounding gave 0.15 → 0.1 but 0.25 → 0.3).
- **The strip reconciles per day.** Each day's shading is matched within that day (not across a multi-day event) and adds up to the runs' rain in the hours it shades, less any trimming by the typical-run-peak cap. The rest of the day's total is rain the runs put in hours the forecast calls dry (timing spread); the card's check reports it. The intensity scale and the wet hours are unchanged.

## Upcoming event (two-horizon hero, v0.14, in review)
**Superseded Nov 30: the panel is no longer shown** (see Responsibilities and horizons). `upcomingEvent` remains in
`derive.ts` for reference; its lead-time wording rule (day parts two or more days out) is reused by Next rain.
- Beneath the primary forecast in Now & next, after a subtle divider: day, a short heading, one sentence. No alert container.
- Shown only for a later rain event that is distinct from the one the headline is about, not already named by the hero, with a start inside the forecast data, and materially more consequential:
  - **action first:** it reaches a higher gear rung (the engine's thresholds; inside the graph only).
  - **amount:** at least twice the primary event's amount (whole-run totals).
  - **intensity:** heavier strip rain than the primary event, moderate or more.
- Copy (day form) states information, not interpretation: heading "Wednesday · Around 1.1" of rain" when the amount is reliable (a complete day, and the event ends inside the forecast data); otherwise the rung or "Rain". Sentence: when it begins in day parts ("Beginning early", "in the morning", "in the afternoon", "in the evening", "late"), then "continuing overnight" or "still falling where the forecast ends". A higher-rung event names the rung first ("Rain boots, beginning in the evening.").
  - Either rain reason needs an amount worth a number in tenths (the existing amounts rule), taken from a complete day with no other rain that day.
- Never on heat cards. Never for an event holding a Sandbags window the flood alert already lists. Never from an incomplete day's amount, and never for an event whose start borders missing data. No end time, ever. "Continuing overnight" only when the next day's first hours are forecast wet; "still falling where the forecast ends" when the data stops.
- When shown, the hero detail drops its "More rain …" line for the same event.
- The whole module links to its event's day in the five-day forecast (scroll, focus, brief highlight; instant under reduced motion). Without five-day rows it is not a link.
- No new rainfall threshold: comparisons are relative to the primary event. Official warnings aren't in the card contract yet, so they aren't considered.

## The card keeps time (v0.18, in review)
- Between updates the card ages on the device: "now" is the current hour by the phone's clock, not the hour the forecast was built. Hours already past are cleared (no rain or gear claimed for them), the hourly row starts at the real current hour, current conditions come from that hour, and today's strip moves its now-mark.
- The forecast never moves or changes: every hour still ahead keeps exactly its forecast.
- An event already partly over loses its total (it would count rain that has fallen). Today's row still describes the whole day.
- Flood alert (validated local risk): "Protect your driveway before 2 PM" becomes "Protect your driveway now" once 2 PM arrives.
- Limits: never across local midnight (the day rows would need relabelling), and at most 6 hours (past that the page's "Late" bar applies). The page reloads every 5 minutes and when it comes back into view.

## Rain wording by evidence (v0.17)
- **Within the hour is now.** Rain starting within the next hour reads as current: "Rain until about 11 PM", never "Rain from about 8–11 PM" (read at 8) and never "Dry until then".
- **Name rain by what the data supports.**
  - "Rain on and off": breaks are supported, either because the model runs show their own dry breaks, or because the radar sees no rain over the point right after the gauge measured some.
  - "Rain at times": light rain throughout. Hourly models smear showers into drizzle, so a continuous pattern isn't claimed.
  - "Rain": moderate or heavier somewhere in the spell (continuous is credible), or no intensity data.
  - Never "intermittent" (jargon).
- **On-and-off rain gets its end time and amount** like any other: "Rain on and off until about 11 PM" / "Under 0.1" of rain." Parts of the day ("tomorrow afternoon and evening") only when a later spell spans two days. "Breaks possible" is not added: "on and off" says it.
- **What's happening now** (radar, fresh frames only; the gauge's last two hours) changes words only, never the forecast, graph or gear: "Dry right now." when the forecast has rain now and the radar sees none.
- **"Timing is approximate."** replaces "Timing may shift."
- **Sections:** "Hourly forecast" (each day's label pinned at the row's left edge while its hours scroll by); "Next 5 days" (replaces "More information").

## Upcoming weather: voice and urgency (accepted Nov 15 2026)

**Principle.** Rainwatch speaks like a thoughtful local observer: attentive, conversational and calm. It calls attention to meaningful changes ahead without making every forecast sound like a warning. The farther away an event is, the more the language invites awareness; the closer and more actionable it becomes, the more direct the language gets.

| Mode | When | Voice | Example |
|---|---|---|---|
| Awareness | Meaningful event several days away; no immediate action required | Conversational, lightly anticipatory | Keep an eye on Wednesday |
| Anticipation | Event approaching, generally tomorrow; planning may be useful | More specific about conditions and timing | Tomorrow's looking wet |
| Action | Event imminent or preparation needed | Direct, concrete, time-bound | Heavy rain from 2 PM |

These are communication modes, not rigid time buckets: a serious hazard several days away may need actionable language immediately.

1. **Lead with why the event matters.** The module communicates something worth noticing, not a repeat of the forecast.
2. **Match urgency to consequence.** Ordinary rain should not sound like an emergency; a credible flood risk should not sound casual.
3. **Conversational language is selective.** "Keep an eye on Wednesday" is an example of a voice, not a mandatory template or reusable label.
4. **Preserve the facts.** A conversational headline is followed by a concise, specific forecast: amount, timing, duration or preparation.
5. **Uncertainty through the forecast, not vague alarm.** "Keep an eye on" must not imply an official warning or unsupported risk.
6. **Advance the language as the event approaches.** Reevaluate on every update; a distant-event headline never stays once the event is immediate.
7. **No repetitive narration.** No conversational introduction when the primary headline already communicates the event.
8. **Official warnings override personality.** Established hazard terminology and actionable instructions when warranted.

"Keep an eye on Wednesday" is an invitation to pay attention, not an instruction to keep checking the app: Rainwatch does the monitoring; the reader simply knows what's coming.

Example, Wednesday rain:
- Several days out: **Keep an eye on Wednesday** / Around 1.1" of rain, beginning early and continuing overnight.
- The day before: **Wednesday's looking wet** / Around 1.1" expected, beginning early and continuing overnight.
- During the event: **Rain through tonight** / Around 1.1" expected across the event, only if its end is supported by forecast data.

Implementation: select the event and its consequence first (Upcoming event, below), then the mode, from time until onset, forecast confidence and coverage, severity and action, whether preparation is needed before onset, and whether the headline already represents the event. Copy comes from supported forecast facts only: never invented timing, accumulation, event boundaries or severity to make a sentence sound natural. Test for repetition, exaggerated urgency and inappropriate casualness across all scenarios.

**Built so far (v0.14):** awareness only, for an event two or more local days away that needs no different gear. Tomorrow and gear-changing events keep the plain day form ("Tomorrow · Around 0.1" of rain" / "Rain boots, beginning in the evening."). Anticipation and action modes wait until the voice has been tested on real weather.

## Daily rows (five from v0.13; seven with `stripDays`)
- Today and seven future local days since the seven-day coverage (the card's `stripDays` 8; older cards: five), one
  row each, on one shared axis (local midnight to midnight). Today's row is shown first (Dec 31; hidden from the Today
  First homepage until then), above Tomorrow, under the heading "Daily forecast":
  - its amount is the estimated full day: rain measured so far (Mint gauge, `observedToday`) plus the forecast for the
    rest of the day, in the rows' convention (~0.8″). Without today's measurement it reads "Incomplete" with "Rain
    measured so far today is not available", never the rest of the day shown as the whole. A missing forecast amount
    for the rest of the day is unknown, never zero: "Incomplete" with "Forecast rain for the rest of today is not
    available";
  - rain measured earlier with none left in the forecast reads "Rain earlier · no more rain forecast", never a
    dry-sounding description beside the measured amount;
  - its strip is the forecast from now, with the Now marker. Elapsed hours are a dotted line, keyed "Earlier", and
    said as "earlier hours not shown": never drawn or worded as dry. Observed rain is not plotted until reliable hourly
    observations and an observed-versus-forecast distinction exist;
  - the narrative Today block is unchanged.
  Today's hours before now are empty, not dry. Next rain searches to the same endpoint, so rain on the
  last row is Next rain's event when nothing comes sooner.
- Source coverage: each day's total uses the ensembles whose runs cover the whole local day; fewer than configured
  (a run that ends inside the week, such as ECMWF's 06/18 UTC runs at 144 h) is recorded on the row (`coverage`,
  reduced coverage), never read as missing or dry. ECMWF values served past the reported run's documented end are
  not pooled: their provenance is unresolved (see DECISIONS.md, Seven-day coverage). Hours no model covers are unknown: the day reads "Rain forecast
  incomplete" with no amount, and Next rain's dry statement stops there ("Forecast data is missing after that").
- Days 6–7 lie in the 6-hour common intervals (native resolution); their words, strips and totals follow the same
  rules as the other days. The hourly forecast (72 h), Going outside (6 h) and the hazard decisions keep their
  horizons.
- The strip shows how hard rain falls: light under 0.10"/h, moderate 0.10–0.20"/h, heavy 0.20"/h or more (the config's heavy hour). Live shading (trial, hybrid B): over each wet stretch, the runs' own hourly amounts ranked and placed on the hours the runs agree on (probability-matched), scaled to add up to the median run total the card shows, and never heavier than the typical run's heaviest hour; a wet hour is never drawn lighter than light. It is **not** the gear rung, and the card never converts between them. A Rain boots hour can be light rain: heavy is plausible, not typical.
- Which hours are wet is the engine's decision. Inside the graph's 72 hours, a strip hour is wet exactly when the graph shows rain gear (rain and flood cards; validated). Calm cards have no rain inside 72 hours. Heat graphs are not compared.
- **Description (Nov 30).** With five-day states, a day with Possible hours and no Light-or-wetter hour reads "Possible
  rain" in place of the producer's sky words ("Cloudy"), so it never reads like a forecast-dry day. Amount, strip,
  temperatures and layout are unchanged; days with measurable rain, dry days and older cards keep the producer's
  description.
- **Hourly classes (Nov 30).** When the card's `rainSignals` covers every Looking ahead hour (cards from Nov 30 on), each strip hour takes the same class as in Next rain (`hourClass`, one function for both):
  - Possible: any probabilistic signal is not dry.
  - Light: a measurable hour.
  - Moderate and Heavy: the engine's intensity.
  - Dry: every signal is dry.
  - Missing data: hatched and Unknown.

  Overlapping hours of Next rain and Looking ahead always match. Colours are the shared palette (Dry #E3E6E9, Possible #A9C7DA, Light #729FBE, Moderate #3D739F, Heavy #153D65). Older cards without five-day states keep the gear-based strips above.
- Dry is one flat neutral. Cloud cover is left to the words.
- Rain column: the day's amount, bold when the strip has light or heavier rain. The daily amount is the engine's (the median of the runs' own day totals) and the strip never changes it. Formatting is unchanged: "<0.1"" for 0.05–0.09", tenths above that.
  - "Dry" (quiet) only for a fully covered day with no Possible-or-wetter hour and no measurable total.
  - "Incomplete" when any hour lacks data.
  - A measurable total over a strip with no light-or-heavier hour shows it, quietly.
- **With five-day states, a day whose only rain-classified hours are Possible (review decision, Nov 30):**
  - a positive median under 0.05" reads "<0.1"";
  - a zero (or missing) median reads "Possible";
  - such a day never reads "Dry".
- **Older cards without five-day states** keep their gear-based strips; no timing is invented. Their accessible text never contradicts the amount: a day with an amount but no rain on its strip reads "rain timing not shown", never "no rain".
- **Rain timing uncertain (Nov 30).** When a fully covered day has a measurable total but no hour classified Possible or wetter, the strip is replaced by "Rain timing uncertain". The amount stays, the accessible text says the same, and the day is never called dry. Daily totals are never spread across hours and rain timing is never invented. Incomplete coverage keeps the missing-data treatment.
- Overnight: rain in the last hour of a day and the first of the next gets edge arrows on both rows and "continues overnight" on the earlier one. Each day keeps its own total.
- No forecast: hatched, key entry "No data", and "Rain forecast only covers through …". Never dry, never continuing.
- **Key (Nov 30).** Next rain's compact key: Poss., Light, Mod., Heavy and No data, with only the classes on the shown strips, and Dry omitted. The full class names are the accessible names.
- **Accessible text.** Each strip's accessible text names every class and window ("possible rain 10 AM–midnight"). It says "no rain" only beside "Dry", and never beside a displayed amount.

## Next rain: the next weather event (Nov 30)
- A concise, chronological answer: no bar, key or selection panel (the hourly forecast is the exploratory timeline).
  It searches the whole available coverage (`coverageEnd`: every hour the card has a rain state).
- The headline names the earliest event: a run of measurable periods (light, moderate, heavy) or a run of possible
  periods, whichever starts first. Later measurable rain never displaces earlier possible rain.
- Possible hours that run straight into measurable rain are the event's onset, kept in their own words: "Possible rain
  from 1 AM · Rain 2–4 AM". The measurable part takes the existing name (one class: "Light rain"; several: "Rain").
  The amount covers the whole event, and the heaviest window is its own line.
- Lead time, the upcoming-event rule ("Upcoming weather: voice and urgency"):
  - an event starting two or more local days ahead is named by the part of day it starts in: no clock time, no end
    time ("Light rain from Thursday morning · About 0.3″", "Possible rain from Wednesday night · Rain from early
    Thursday");
  - today and tomorrow keep clock ranges;
  - a dry stretch of any length is named when rain is possible or forecast again after it ("Dry stretch overnight ·
    10 PM–4 AM"; further out, clock times only where near: "Dry from 1 AM tomorrow until Thursday morning"). It never
    crosses possible rain or missing data, and is not named when it runs into a data gap or to the end of the
    coverage.
- No event, forecast at its normal horizon (the end of the daily rows): "Dry through Friday", with no coverage
  warning. Coverage warnings are only for an actual gap ("Dry through Wed 10 AM · Forecast data is missing after
  that.") or a shortened forecast ("No forecast after that yet."). On older cards whose hourly states stop before their
  daily rows: "The hourly rain forecast ends there." Never an unlimited dry period.
- Evidence lists the event's own forecast intervals at their native resolution; the per-period list is gone (it
  fragmented storms).
- Native resolution (Nov 30): an edge from a multi-hour model period is not an onset or an end.
  - Near: "Between 7 PM and 4 AM"; rain under way: "ending by 1 PM".
  - Far: parts of days, never "from" ("Light rain Thursday morning"; "Possible rain, then light rain Tuesday afternoon
    to early Wednesday").
  - A model window over 12 hours is named by where it starts and ends ("Light rain this afternoon to tomorrow
    afternoon").
  - Far dry stretches: the whole parts of days they cover ("Dry from 4 AM tomorrow through Wednesday night").
  - Evidence adds each model period's chance as a count of forecast runs ("7–10 PM: 37 of 122 forecast runs"),
    labelled as rain at some time in the period.
  - Radar edges keep their clock times.
- Naming days in part-of-day windows (Dec 1). Each day is named once; the rule is general, for any day and any part.
  - Within one part of a day: that part only ("Light rain Thursday morning", "tomorrow morning").
  - Within one calendar day, across parts: the day, a comma, then the first and last parts ("Light rain Thursday,
    early morning to evening"; "tomorrow, morning to evening"; "today, morning to evening"). Never "early Thursday to
    Thursday evening". The overnight part (midnight to 6 AM) of a named day reads "early morning".
  - Across days: both days ("Thursday evening to Friday morning", "Thursday evening to early Friday", "this evening
    to tomorrow evening").
  - "tonight" and "overnight" (the night after today) already name their night and are kept ("this afternoon to
    tonight", "overnight to tomorrow evening").
  - A window of 6 hours or less keeps its main part, as before. Clock-time wording near term, possible vs measurable
    wording ("Possible rain, then light rain …" is chosen exactly as before), event selection, amounts, classes and
    horizons are unchanged.

## Missing data
**Missing forecast data is unknown, never dry.** An hour with no rain forecast (past the end of the model data, or a gap in it) is listed in `unknownHours` and:
- the graph hatches any 3-hour block with no forecast; no interval may be drawn over it;
- it is never a dry break, a dry stretch, part of a rain event, or bridged into rain;
- no statement may call it dry: "Dry after that", "Dry before and after", "Dry for the next 3 days" and the 3-day "easing" subtitle require the whole 72 hours to be forecast;
- the insight says how far ahead the forecast reaches ("Forecast only covers through Tue 11 PM."); a calm card says "Dry through Tue 11 PM" with "No forecast after that yet." only when every hour up to there is `dry` in `rainSignals` (Nov 30); otherwise the engine's own headline stands ("Only a slight chance of showers through …");
- a day row with missing rain hours and no forecast rain reads "Rain forecast incomplete".
The producer must fill the full 72 hours whenever data exists; `unknownHours` is a safeguard, not a display mode.

## Dry breaks
Preserve meaningful dry breaks between precipitation events. Do not merge intermittent showers into a continuous rain interval unless the forecast supports that interpretation. Chart intervals and action recommendations must derive from the same underlying forecast data.

How it is applied:
- **Producer (`rainwatch/card.py`)** classifies each hour: *rain* (at least half of model runs measurable), *forecast dry* (at least 80% of runs dry and no measurable typical amount), or *uncertain* (in between). Only 2+ consecutive forecast-dry hours split rain into separate intervals. Uncertain hours never create a break: they are bridged into the surrounding rain and marked `pattern: "intermittent"`.
- A rain period is also `intermittent` when at least half of the model runs that rain in it show their own dry break (2+ dry hours between wet hours) inside the period; otherwise `steady`.
- **Card (`rainEvents`, `jacketPlan`, `labelledWindows`)**: an hour with no interval is forecast dry, so separate intervals are separate events. When the next rain day stays at Rain jacket:
  - continuous (one steady period): "Tomorrow: Rain jacket, about 1–10 PM"; one bar, one label.
  - separate periods: "Tomorrow: Rain jacket, 1–3 PM and 6–10 PM" ("about" once when timing is uncertain), "Dry in between."; one bar and one label per period.
  - intermittent without reliable timing: "Rain jacket tomorrow afternoon and evening" / "Breaks possible. Timing may shift."; the bar is labelled "on and off", with no hours.
- When that day reaches Rain boots or higher, the action-window wording applies unchanged.

## Action windows
Whenever a forecast interval triggers an action rung, display the action and its time window in plain language. Derive both from the same forecast data used by the chart. Never invent a time window or imply greater timing precision than the forecast supports.

How the card applies it (`actionWindow`, `labelledWindows` in `src/lib/derive.ts`):
- Rain: the insight card leads with the next rain event's highest rung and the hours of that rung, e.g. "Tomorrow: Rain jacket, about 12–10 PM"; the same hours are labelled on the chart in that rung's colour. Supporting line: the wider Rain-jacket span if the top rung is shorter, the dry time before/after, and "Timing may shift." when uncertain.
- Flood and heat: the alert summary names the top-rung windows ("Sandbags: …", "Hottest …"), which the chart already labels.
- Uncertain timing (`shifting`/`unknown`): times are hedged in words ("about 12–10 PM", "until about 10 PM", "around Fri 1–6 PM and Sat 12–7 PM") plus "Timing may shift."; the chart keeps the dashed outline and dashed leader. Times are never rounded finer than the forecast hours.

## Derived statements (src/lib/derive.ts)
Fixtures never type a time or a period. From the forecast the card derives:
- **Critical windows**: contiguous top-rung hours, labelled with day and time; dashed leader unless every hour is `higher`.
- **Alert**: shown only if a critical window exists. Flood: "SANDBAGS · DRIVEWAY FLOOD RISK", "Protect your driveway before {first window − 2 h}", count of intense-rain periods. Heat: "EXTREME HEAT · {days}", "Plan to stay cool. {100°+ or max high} ahead.", "Hottest {windows}", and a warm-nights line when a daily low is 70° or more.
- **Insight**: rain = the next action window (see Action windows), with dry time as the supporting line; heat = mornings until the first Very hot hour on each Extreme day; flood = none (the alert speaks); calm = the fixture's note.
- **3-day subtitle**: heat = day with the highest high; rain/flood = worst days by top severity, "easing" when the last day is lower; otherwise empty.
- Validation rejects a hand-written insight on a rain/heat day and overlapping intervals.

## Clock words
- 12 PM is written "noon" and 12 AM "midnight", everywhere times appear (chart labels, alert, insight, axis): "Sun noon–10 PM", "until about midnight".
- The hourly strip's heading (replacing "The next few hours") says when its six snapshots fall: "Today" (all between 5 AM and 8 PM), "Today and tonight", "Overnight", or "This morning".

## Derived labels
- Critical-window labels always carry day and time and are computed from `startHour`/`endHour` (`windowLabel`): "Thu 4–9 PM", "Fri 8 AM–4 PM", "Thu 11 PM–Fri 2 AM". Fixtures no longer carry window labels.
- The chart's axis ends name real times (`timeAt`), e.g. "Thu 9 AM" and "Sun 9 AM".
- `Sandbags` (severity 3) is not allowed when `hazard` is `rain`; only a separately assessed `flood` scenario can reach it.

## Time mapping
Timeline offsets are hours from `startDay` at `startHourLocal` (local clock time), over a 72-hour horizon. For prototype purposes dates are day-name only; production needs ISO timestamps with timezone and DST-safe transformations.

## Storms and voice (v0.19)
- **Storm:** one rain event (forecast-dry hours separate storms). Its times, never interchanged: **onset** (rain starts), **heavy period** (Rain boots or higher, gaps of 2 hours or less bridged), **peaks** (Sandbags hours, gaps of 2 hours or less bridged), **time to prepare** (2 hours before the heavy period, not before the onset).
- **Where each appears:** awareness gives day parts only ("early Wednesday"); anticipation gives onset and heavy period in the detail, the peak in the action line, the time to prepare in the note; action gives the time to prepare in the headline, the peak in the action line. Graph callouts are always the peaks.
- **Voice:** action = validated local flood level in at least half the runs; anticipation = a heavy hour in at least half the runs; awareness = otherwise, or no evidence. Red (risk) only in action. An official NWS flood product is not a voice input (#51): it is shown in the NWS module with its own urgency.
- **Sandbags on the graph:** only in a storm whose voice is action; elsewhere the hours show as Rain boots, no callout. The axis keeps its four rungs.
- **Awareness hero:** the headline names the day; the detail gives the amount and when the heavy bursts may come ("early on" within 6 hours of the start), then "Localized flooding is possible."; the flood line has no time.

## Going out graph (v0.21)
- Rain cards: a continuous shape over the next 72 hours, hour by hour. Bands bottom to top: Usual clothes, Umbrella or jacket, Rain gear, then the flood row ("Flood potential", or "Sandbags" when actionable). Each hour fills its band to the top in its own level's colour; level changes are vertical edges on the hour.
- Visual rule: blue = clothing, warm = flood concern, dashed = potential, solid = actionable. Flood overlays occupy only the flood row, over their windows' exact hours, on top of Rain gear.
- Missing hours: the shape stops; hatch. Approximate timing: dashed top edge. Calm days: no graph. Heat cards: unchanged columns.

## Radar now: observed conditions every 5 minutes (step 3, Dec 28)
- `now.json` (rainwatch/now.py) is written every 5 minutes, by fast and full runs alike. It describes the latest radar
  frame only: the band at the block (the 5x5 window the nowcast reads) and the nearest stronger band within 25 km
  (at least 5 pixels in a 3x3 patch, so single speckles don't count). No prediction, motion or rate.
- Bands use existing scales only: no echo below the engine's echo line (15 dBZ); light, moderate and heavy by the
  Marshall-Palmer rate against the card's intensity scale (0.10″/h, and the config's heavy hour, 0.20″/h). No rain
  rate is shown and nothing is recalibrated.
- The card checks it every minute and whenever the page comes back into view, and shows one line in Current
  conditions, above Live radar: "Radar 9:40 AM: light rain at your block; heavy rain about 8 km south". The time is
  the frame's, in the card's local time.
- No echo reads "no rain showing at your block", never dry or over (the radar can miss drizzle).
- Hidden when the frame is more than 20 minutes old on the device clock (the engine's RADAR_FRESH_MIN), missing,
  or the block is outside it. Every other section still comes from live.json (full forecast, every 15 minutes).
- Known limit for this step: the condition label ("Rain now") comes from the last full run and can lag a newer frame
  by up to 15 minutes; the radar line carries its own time.
