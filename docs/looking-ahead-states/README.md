# Looking ahead from hourly rain states (Nov 30)

## What changed
- **Engine (`rainwatch/card.py`).** `rainSignals.hours` now runs through the end of the fifth local day (the Looking ahead horizon) instead of 72 hours. Every hour uses the same `signal_state` and thresholds as before.
  - Missing data stays `unknown`.
  - `dryUntilHour` and the calm headline still read only the first 72 hours.
  - No forecast value, daily total, gear rung or model weighting changes, so the calculation version stays 0.28.
- **Recorded engine outputs.** For 18th & Shotwell, Boston, London and Honolulu the only difference is the added hours: the first 72 are identical, and `latest.json` and the details page are unchanged (verified).
- **Card (`card/src/lib/derive.ts`).** Next rain and Looking ahead now share one hourly classifier (`hourClass`).
  - When a card's states cover every Looking ahead hour, each strip hour takes that class: Possible, Light, Moderate, Heavy, Dry or Unknown.
  - Older cards without five-day states keep the gear-based strips unchanged. That includes the illustrative fixtures and archived cards.
- **Key.** Looking ahead uses Next rain's compact key (Poss., Light, Mod., Heavy, No data), with only the classes shown and Dry omitted. The full names remain the accessible names.
- **Unresolved timing.** A fully covered day with a measurable total but no Possible-or-wetter hour shows "Rain timing uncertain" in place of the strip. The amount stays, and the day is never described as dry.
- **Accessible text** names each class and time window, and never says "no rain" beside a displayed amount.

## Validation
- **3:01 AM card, Nov 30.** The published card, with the five-day states from the 3:00 AM analysis run. That run shares the same issuance: its first 72 states and its day totals are identical to the card's.
  - Thursday: Possible 10 AM–midnight.
  - Friday: Possible midnight–4 PM.
  - Tomorrow and Wednesday: Dry.
  - Daily amounts are identical to the published card.
- **The 15 verifiable historical rows (Nov 17–30)** all now show Possible hours; none shows a light-or-heavier hour or an uncertain timing line. The amounts are unchanged. Fixture: `card/scenarios/lookahead/history.json`, built by `tools/lookahead_history.py`.
- **Next rain and Looking ahead** match hour for hour across the overlapping 24 hours.
- **Covered cases:**
  - a genuinely dry day (dry strip, "Dry", "no rain");
  - a mixed-intensity day (Possible, Light, Moderate and Heavy);
  - incomplete coverage (hatched, "Incomplete", "No data");
  - synthetic unresolved timing.
- **Layout at 320 px and 390 px:**
  - no horizontal overflow;
  - the key stays on one line, except at 320 px when all five classes are present, where it wraps (approved).

## Daily amount wording (review decision, Nov 30)
| Condition | Display |
|---|---|
| Positive daily median below 0.05", with rain-classified hours | <0.1" |
| Zero daily median, with Possible hours | Possible |
| Fully covered, genuinely dry day | Dry |
| Incomplete coverage | Incomplete |

Larger totals keep their formatting. Older cards without five-day states keep their strips. Where such a card shows an amount but no rain on the strip, its accessible text reads "rain timing not shown", never "no rain".
