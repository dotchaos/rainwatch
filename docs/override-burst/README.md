# Radar override and burst-preserving estimate: findings (Dec 26 2026)

Read-only. No forecast, threshold or synthesis change. Full tables: `results.md`; rerun with
`python -m tools.override_burst_study DATA_DIR docs/override-burst/results.md`.

## What the archive can support
1,026 gauge hours at SFOC1 (Nov 13 to Dec 26, 8 AM), 7 storms with a 0.10" hour, 7 hours at 0.20"+ in 4 storms, 4 of
them in one storm (Nov 18-19). The older replay (62 storms since Jan 2024, `replay.md`) holds single-model forecasts one
to two days ahead, with no radar nowcast or ensemble members, so it cannot test either method. The gauge data ends at
8 AM today, before the heavy rounds, so today's outcome is not scored. Intervals resample whole storms.

## Findings
1. **Radar earns the hour in progress for detection, not for amount.** Heavy hours caught 5 of 7 (models 3 of 7), at 12
   false alarms against 4. Its amounts are worse than the models' (error on wet hours +0.027", 95% +0.009 to +0.046).
2. **Radar does not earn the second hour.** Caught 0 of 7 heavy hours with 7 false alarms; allowing an hour either way,
   2 of 7 with 5 false. Models: 3 of 7 with 4 false (2 allowing an hour). Amount error +0.039" (95% +0.010 to +0.069).
   Taking the higher heavy chance of the two caught 5 of 7 with 7 false, allowing an hour either way.
3. **When radar cuts the models to a third or less** (the Dec 26 pattern): in the second hour it was closer in 5 of 14;
   the gauge averaged 0.090", radar 0.009", models 0.111". In the hour in progress radar was closer in 7 of 10.
4. **Burst-preserving values improve peak size.** Next-six-hour peak: 0.47 of the gauge against 0.34 for the median; peak
   error -0.023" (95% -0.030 to -0.015), and the same without the Nov 18-19 storm. Still about half the real peak.
5. **They did not improve timing or detection.** Timing -0.07 h (95% -0.43 to +0.03). Consequential windows 11 of 26 for
   both, 5 false for both. Limiting radar to one hour also gave 11 of 26 and 5 false; no radar gave 8 of 26 and 2 to 3 false. Hour by hour, 2-6 h ahead, no gain in amount error (+0.003", 95% -0.006 to +0.009).

## Limits
Few heavy hours; one gauge about a mile from the block, read at :43; many issue hours share a storm; eight combinations
were compared, so small differences mean little. "Consequential" uses the site's provisional drainage levels.

## Suggested next step (not implemented)
Shadow-score two candidates beside the live forecast: radar for the hour in progress only, and the higher of radar's and
the models' heavy chance in the second hour, each with burst values for peak size. Decide after more storms; set the
pass mark before looking.
