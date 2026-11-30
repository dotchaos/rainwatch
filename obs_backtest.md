# Observed-rain check: engine's "raining now" rule, Nov 1–30 2026 (read-only)

Rule under test (engine.observed_now): latest N0Q frame <= 20 min old; max dBZ in a 5x5-pixel window (about 2.2 km N-S x 1.8 km E-W) around 18th & Shotwell; raining when >= 15 dBZ. All-empty window gives None (not False).

Frames every 10 min: 4273; decoded 4273; labels: dry 984, dry_day 2332, unknown 433, wet 524

Labels: dry = SFOC1 0.00 in its interval and both neighbours and no KSFO precipitation within 60 min; dry_day = also the whole local day dry at SFOC1 and KSFO; wet = SFOC1 >= 0.01 in the interval.

Window all no-data/no-echo (flag would be None): 3786 of 4273 frames.

## Flag rates by label (frames)

| Rule | dry_day | dry | wet (frames) | unknown |
|---|---|---|---|---|
| engine (5x5 max >= 15) | 6/2332 (0.3%) | 27/984 (2.7%) | 310/524 (59.2%) | 52/433 (12.0%) |
| point pixel >= 15 | 0/2332 (0.0%) | 14/984 (1.4%) | 247/524 (47.1%) | 23/433 (5.3%) |
| 3x3 max >= 15 | 3/2332 (0.1%) | 21/984 (2.1%) | 294/524 (56.1%) | 43/433 (9.9%) |
| 5x5 max >= 20 | 3/2332 (0.1%) | 14/984 (1.4%) | 279/524 (53.2%) | 35/433 (8.1%) |
| MRMS rate > 0 within 1 km | 0/778 (0.0%) | 3/329 (0.9%) | 128/175 (73.1%) | 18/143 (12.6%) |
| engine AND MRMS > 0 | 0/778 (0.0%) | 1/329 (0.3%) | 97/175 (55.4%) | 9/143 (6.3%) |

## Wet gauge intervals detected (any frame in the interval flagged)

| Rule | intervals detected | of which light (0.01–0.02") |
|---|---|---|
| engine (5x5 max >= 15) | 78/88 | 29/37 |
| point pixel >= 15 | 67/88 | 19/37 |
| 3x3 max >= 15 | 77/88 | 28/37 |
| 5x5 max >= 20 | 77/88 | 28/37 |
| MRMS rate > 0 within 1 km | 80/88 | 31/37 |
| engine AND MRMS > 0 | 65/88 | 18/37 |

## Dry-period flags (engine rule), each episode

| Start (PST) | Frames | Max 5x5 dBZ | Point dBZ | Echo share <=2 km | MRMS max 1 km (mm/h) | Label |
|---|---|---|---|---|---|---|
| Sun Nov 1 11:10 PM | 1 | 29.0 | nan | 0.43 | — | dry |
| Mon Nov 2 8:40 PM | 1 | 17.5 | nan | 0.08 | — | dry_day |
| Mon Nov 2 9:40 PM | 1 | 15.5 | nan | 0.06 | — | dry_day |
| Thu Nov 5 12:40 AM | 1 | 24.5 | nan | 0.18 | — | dry_day |
| Thu Nov 5 2:30 AM | 1 | 23.0 | nan | 0.08 | 0.0 | dry_day |
| Thu Nov 5 9:00 PM | 1 | 18.5 | nan | 0.16 | 0.0 | dry_day |
| Tue Nov 10 12:20 AM | 1 | 25.0 | nan | 0.08 | — | dry_day |
| Sat Nov 14 12:40 AM | 1 | 24.0 | nan | 0.22 | — | dry |
| Sun Nov 15 4:10 AM | 1 | 15.5 | 10.5 | 0.06 | — | dry |
| Mon Nov 16 3:10 AM | 10 | 23.5 | 21.0 | 1.00 | 0.0 | dry |
| Thu Nov 19 3:40 PM | 2 | 20.5 | 18.0 | 0.51 | — | dry |
| Sat Nov 21 9:40 AM | 2 | 25.5 | 20.5 | 0.73 | — | dry |
| Sat Nov 21 3:10 PM | 1 | 15.5 | 15.5 | 0.06 | — | dry |
| Tue Nov 24 4:00 PM | 2 | 22.0 | 17.0 | 1.00 | 0.0 | dry |
| Tue Nov 24 4:50 PM | 4 | 27.5 | 23.0 | 0.94 | 0.0 | dry |
| Tue Nov 24 9:20 PM | 2 | 23.5 | 12.0 | 0.57 | 0.30000000000000004 | dry |
| Sun Nov 29 10:20 PM | 1 | 18.0 | nan | 0.02 | — | dry |

## Today, Nov 30 (PST)

| PST | 5x5 max | 3x3 | point | MRMS max 1 km | SFOC1 interval in | label |
|---|---|---|---|---|---|---|
| 5:00 AM | None | None | None | 0.7000000000000001 | 0.0 | unknown |
| 5:10 AM | None | None | None |  | 0.0 | unknown |
| 5:20 AM | None | None | None |  | 0.0 | unknown |
| 5:30 AM | None | None | None | 0.0 | 0.0 | unknown |
| 5:40 AM | None | None | None |  | 0.0 | unknown |
| 5:50 AM | None | None | None |  | 0.0 | unknown |
| 6:00 AM | None | None | None | 0.0 | 0.0 | unknown |
| 6:10 AM | None | None | None |  | 0.0 | unknown |
| 6:20 AM | None | None | None |  | 0.0 | unknown |
| 6:30 AM | None | None | None | 0.0 | 0.0 | unknown |
| 6:40 AM | None | None | None |  | 0.0 | unknown |
| 6:50 AM | None | None | None |  | 0.01 | wet |
| 7:00 AM | None | None | None | 0.0 | 0.01 | wet |
| 7:10 AM | None | None | None |  | 0.01 | wet |
| 7:20 AM | None | None | None |  | 0.01 | wet |
| 7:30 AM | 28.5 | 28.5 | 18.0 | 1.6 | 0.01 | wet |
| 7:40 AM | 29.5 | 29.0 | None |  | 0.01 | wet |
| 7:50 AM | 32.5 | None | None |  | 0.01 | wet |
| 8:00 AM | None | None | None | 1.4000000000000001 | 0.01 | wet |
