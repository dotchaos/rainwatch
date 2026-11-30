# Is it raining here now? Five observation rules, November 2026 (read-only)

Evaluation times: 4290 (every 10 minutes, Oct 31 5:01 PM – Nov 30 10:59 AM PST), the same timestamps and footprint for every rule; each rule sees only files already published at that time (publish time = archive Last-Modified). Truth: Mint gauge SFOC1 accumulator, 742 intervals.

Rules: R1 existing radar rule (N0Q 5x5 box max >= 15 dBZ, frame <= 20 min old); R2 MRMS PrecipRate > 0 in the same box (newest readable file <= 10 min old); R3 R1 OR R2; R4 R1 AND R2; R5 MRMS 2-of-3 (at least two of the newest three 2-minute files > 0). Full definitions in tools/obs_compare.py.

Gauge labels (evaluation times): dry 1085, dry_day 2336, edge 337, heavier 305, light 227

## Sources and latency

| Source | Cadence | Published vs its own timestamp (min): median / p90 / max | File size (MB, median) | Files per check |
|---|---|---|---|---|
| N0Q mosaic (IEM) | 5 min | -1.3 / -1.3 / 2.8 | 4.1 | 1 (already fetched by the engine for the nowcast) |
| MRMS PrecipRate (NOAA AWS) | 2 min | 2.8 / 3.0 / 45.5 | 0.6 | 1 (R2, R3, R4) or 3 (R5) |

N0Q files appear about 1.3 minutes *before* their nominal time (IEM stamps the composite with the upcoming 5-minute mark), so their timestamp does not give the age of the radar scans inside them.

| At evaluation time | Age of newest available file (min): median / p90 | Evaluations with nothing fresh |
|---|---|---|
| N0Q | 2.0 / 4.0 | 0 |
| MRMS | 3.0 / 3.0 | 16 |

## Pooled results

| Rule | Detection, all gauge-wet | Light (0.01–0.02") | Heavier (>= 0.03") | Wet intervals with any Y | False positive, dry | False positive, dry days | Missing (all evaluations) |
|---|---|---|---|---|---|---|---|
| R1 radar (existing) | 57.5% (306/532) | 34.4% (78/227) | 74.8% (228/305) | 76/89 (light 27/38) | 2.6% (28/1085) | 0.4% (9/2336) | 0.0% (0/4290) |
| R2 MRMS | 71.8% (382/532) | 52.9% (120/227) | 85.9% (262/305) | 86/89 (light 35/38) | 1.8% (19/1085) | 0.1% (2/2320) | 0.4% (16/4290) |
| R3 radar OR MRMS | 73.9% (393/532) | 56.4% (128/227) | 86.9% (265/305) | 86/89 (light 35/38) | 3.9% (42/1085) | 0.5% (11/2336) | 0.0% (0/4290) |
| R4 radar AND MRMS | 55.5% (295/532) | 30.8% (70/227) | 73.8% (225/305) | 76/89 (light 27/38) | 0.5% (5/1085) | 0.0% (0/2336) | 0.0% (0/4290) |
| R5 MRMS 2-of-3 | 71.4% (380/532) | 55.1% (125/227) | 83.6% (255/305) | 86/89 (light 35/38) | 1.8% (19/1085) | 0.1% (2/2317) | 0.4% (19/4290) |

Rates exclude missing evaluations from the denominator. A wet interval only says >= 0.01" fell somewhere in about an hour; showers are intermittent inside it, so no rule should reach 100% per evaluation.

## Oscillation

Computed on the evenly spaced evaluations only (every 12–14 minutes; one in five grid times sits 2 minutes after the previous one and is left out here), close to the card's 15-minute update cycle.

| Rule | Rain/no-rain changes per day, whole month | During gauge events, per event-hour | Single-evaluation 'rain' blips | Single-evaluation 'no rain' dropouts inside rain |
|---|---|---|---|---|
| R1 radar (existing) | 5.37 | 0.82 | 33 | 21 |
| R2 MRMS | 6.11 | 1.11 | 43 | 23 |
| R3 radar OR MRMS | 7.12 | 1.07 | 51 | 29 |
| R4 radar AND MRMS | 4.10 | 0.80 | 21 | 13 |
| R5 MRMS 2-of-3 | 5.91 | 1.08 | 38 | 23 |

## By rain event (gauge-defined)

Onset: first Y from 1 hour before the first wet interval. 'Late >=' is the verifiable minimum delay (first Y after the first wet interval ended). Cessation: last Y up to 1 hour after the last wet interval. 'Early >=' is the verifiable minimum (no Y after the last wet interval began). '–' = nothing verifiable either way; finer timing cannot be established from an hourly gauge.

### Event 1: Sat Oct 31 11:43 PM – Sun 4:43 AM PST · 0.17" · 4 wet intervals (1 light) · peak 0.1"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 52.2% (12/23) | 0.0% (0/5) | 66.7% (12/18) | 3/4 | 12:05 AM | – | 5:19 AM | – | 6 | 0 |
| R2 | 56.5% (13/23) | 0.0% (0/5) | 72.2% (13/18) | 3/4 | 12:05 AM | – | 4:31 AM | – | 6 | 0 |
| R3 | 56.5% (13/23) | 0.0% (0/5) | 72.2% (13/18) | 3/4 | 12:05 AM | – | 5:19 AM | – | 6 | 0 |
| R4 | 52.2% (12/23) | 0.0% (0/5) | 66.7% (12/18) | 3/4 | 12:05 AM | – | 4:31 AM | – | 6 | 0 |
| R5 | 56.5% (13/23) | 0.0% (0/5) | 72.2% (13/18) | 3/4 | 12:05 AM | – | 4:31 AM | – | 6 | 0 |

### Event 2: Tue Nov 3 7:43 AM – Tue 8:43 PM PST · 0.16" · 6 wet intervals (4 light) · peak 0.08"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 25.0% (9/36) | 4.2% (1/24) | 66.7% (8/12) | 3/6 | 8:09 AM | – | 6:47 PM | 56 min | 6 | 0 |
| R2 | 52.8% (19/36) | 45.8% (11/24) | 66.7% (8/12) | 6/6 | 8:09 AM | – | 8:27 PM | – | 22 | 0 |
| R3 | 52.8% (19/36) | 45.8% (11/24) | 66.7% (8/12) | 6/6 | 8:09 AM | – | 8:27 PM | – | 22 | 0 |
| R4 | 25.0% (9/36) | 4.2% (1/24) | 66.7% (8/12) | 3/6 | 8:09 AM | – | 6:47 PM | 56 min | 6 | 0 |
| R5 | 50.0% (18/36) | 37.5% (9/24) | 75.0% (9/12) | 6/6 | 7:33 AM | – | 8:27 PM | – | 22 | 0 |

### Event 3: Fri Nov 13 12:43 AM – Fri 9:43 PM PST · 0.97" · 16 wet intervals (5 light) · peak 0.19"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 56.2% (54/96) | 31.0% (9/29) | 67.2% (45/67) | 16/16 | 1:17 AM | – | 9:43 PM | – | 23 | 0 |
| R2 | 72.9% (70/96) | 55.2% (16/29) | 80.6% (54/67) | 16/16 | 1:17 AM | – | 9:43 PM | – | 31 | 0 |
| R3 | 72.9% (70/96) | 55.2% (16/29) | 80.6% (54/67) | 16/16 | 1:17 AM | – | 9:43 PM | – | 31 | 0 |
| R4 | 56.2% (54/96) | 31.0% (9/29) | 67.2% (45/67) | 16/16 | 1:17 AM | – | 9:43 PM | – | 23 | 0 |
| R5 | 69.8% (67/96) | 55.2% (16/29) | 76.1% (51/67) | 16/16 | 1:17 AM | – | 9:55 PM | – | 27 | 0 |

### Event 4: Sat Nov 14 1:43 AM – Sat 7:43 AM PST · 0.04" · 3 wet intervals (3 light) · peak 0.02"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 27.8% (5/18) | 27.8% (5/18) | — | 2/3 | 3:07 AM | 24 min | 7:43 AM | – | 5 | 0 |
| R2 | 33.3% (6/18) | 33.3% (6/18) | — | 2/3 | 3:07 AM | 24 min | 7:55 AM | – | 5 | 0 |
| R3 | 38.9% (7/18) | 38.9% (7/18) | — | 2/3 | 3:07 AM | 24 min | 7:55 AM | – | 5 | 0 |
| R4 | 22.2% (4/18) | 22.2% (4/18) | — | 2/3 | 3:07 AM | 24 min | 7:43 AM | – | 5 | 0 |
| R5 | 38.9% (7/18) | 38.9% (7/18) | — | 2/3 | 3:07 AM | 24 min | 7:55 AM | – | 5 | 0 |

### Event 5: Sun Nov 15 1:43 PM – Mon 1:43 AM PST · 0.86" · 11 wet intervals (4 light) · peak 0.25"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 87.5% (56/64) | 83.3% (20/24) | 90.0% (36/40) | 11/11 | 1:31 PM | – | 2:37 AM | – | 4 | 0 |
| R2 | 90.6% (58/64) | 75.0% (18/24) | 100.0% (40/40) | 11/11 | 1:55 PM | – | 1:23 AM | – | 5 | 0 |
| R3 | 93.8% (60/64) | 83.3% (20/24) | 100.0% (40/40) | 11/11 | 1:31 PM | – | 2:37 AM | – | 2 | 0 |
| R4 | 84.4% (54/64) | 75.0% (18/24) | 90.0% (36/40) | 11/11 | 1:55 PM | – | 1:23 AM | – | 7 | 0 |
| R5 | 95.3% (61/64) | 87.5% (21/24) | 100.0% (40/40) | 11/11 | 1:55 PM | – | 1:23 AM | – | 5 | 0 |

### Event 6: Mon Nov 16 10:43 AM – Mon 11:43 AM PST · 0.08" · 1 wet intervals (0 light) · peak 0.08"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 50.0% (3/6) | — | 50.0% (3/6) | 1/1 | 11:11 AM | – | 11:47 AM | – | 1 | 0 |
| R2 | 66.7% (4/6) | — | 66.7% (4/6) | 1/1 | 11:09 AM | – | 11:47 AM | – | 1 | 0 |
| R3 | 66.7% (4/6) | — | 66.7% (4/6) | 1/1 | 11:09 AM | – | 11:47 AM | – | 1 | 0 |
| R4 | 50.0% (3/6) | — | 50.0% (3/6) | 1/1 | 11:11 AM | – | 11:47 AM | – | 1 | 0 |
| R5 | 50.0% (3/6) | — | 50.0% (3/6) | 1/1 | 11:11 AM | – | 11:59 AM | – | 1 | 0 |

### Event 7: Wed Nov 18 1:43 AM – Thu 11:43 AM PST · 3.19" · 26 wet intervals (7 light) · peak 0.93"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 70.7% (111/157) | 54.8% (23/42) | 76.5% (88/115) | 24/26 | 1:31 AM | – | 12:43 PM | – | 28 | 0 |
| R2 | 86.0% (135/157) | 71.4% (30/42) | 91.3% (105/115) | 26/26 | 1:43 AM | – | 12:43 PM | – | 28 | 0 |
| R3 | 87.3% (137/157) | 76.2% (32/42) | 91.3% (105/115) | 26/26 | 1:31 AM | – | 12:43 PM | – | 24 | 0 |
| R4 | 69.4% (109/157) | 50.0% (21/42) | 76.5% (88/115) | 24/26 | 1:43 AM | – | 12:43 PM | – | 26 | 0 |
| R5 | 86.6% (136/157) | 76.2% (32/42) | 90.4% (104/115) | 26/26 | 1:43 AM | – | 12:43 PM | – | 24 | 0 |

### Event 8: Thu Nov 19 9:43 PM – Thu 10:43 PM PST · 0.01" · 1 wet intervals (1 light) · peak 0.01"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 33.3% (2/6) | 33.3% (2/6) | — | 1/1 | 10:05 PM | – | 10:17 PM | – | 2 | 0 |
| R2 | 33.3% (2/6) | 33.3% (2/6) | — | 1/1 | 10:05 PM | – | 10:17 PM | – | 2 | 0 |
| R3 | 33.3% (2/6) | 33.3% (2/6) | — | 1/1 | 10:05 PM | – | 10:17 PM | – | 2 | 0 |
| R4 | 33.3% (2/6) | 33.3% (2/6) | — | 1/1 | 10:05 PM | – | 10:17 PM | – | 2 | 0 |
| R5 | 33.3% (2/6) | 33.3% (2/6) | — | 1/1 | 10:05 PM | – | 10:17 PM | – | 2 | 0 |

### Event 9: Fri Nov 20 2:43 AM – Fri 7:43 AM PST · 0.07" · 4 wet intervals (3 light) · peak 0.04"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 60.0% (15/25) | 47.4% (9/19) | 100.0% (6/6) | 4/4 | 2:27 AM | – | 7:53 AM | – | 8 | 0 |
| R2 | 60.0% (15/25) | 47.4% (9/19) | 100.0% (6/6) | 4/4 | 2:39 AM | – | 7:53 AM | – | 8 | 0 |
| R3 | 68.0% (17/25) | 57.9% (11/19) | 100.0% (6/6) | 4/4 | 2:27 AM | – | 7:53 AM | – | 8 | 0 |
| R4 | 52.0% (13/25) | 36.8% (7/19) | 100.0% (6/6) | 4/4 | 2:39 AM | – | 7:53 AM | – | 8 | 0 |
| R5 | 56.0% (14/25) | 47.4% (9/19) | 83.3% (5/6) | 4/4 | 1:49 AM | – | 7:53 AM | – | 10 | 0 |

### Event 10: Sat Nov 21 5:43 PM – Sat 7:43 PM PST · 0.04" · 2 wet intervals (1 light) · peak 0.03"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 23.1% (3/13) | 42.9% (3/7) | 0.0% (0/6) | 1/2 | 5:25 PM | – | 6:03 PM | 40 min | 1 | 0 |
| R2 | 61.5% (8/13) | 71.4% (5/7) | 50.0% (3/6) | 2/2 | 5:25 PM | – | 7:31 PM | – | 3 | 0 |
| R3 | 61.5% (8/13) | 71.4% (5/7) | 50.0% (3/6) | 2/2 | 5:25 PM | – | 7:31 PM | – | 3 | 0 |
| R4 | 23.1% (3/13) | 42.9% (3/7) | 0.0% (0/6) | 1/2 | 5:25 PM | – | 6:03 PM | 40 min | 1 | 0 |
| R5 | 61.5% (8/13) | 71.4% (5/7) | 50.0% (3/6) | 2/2 | 5:25 PM | – | 7:31 PM | – | 3 | 0 |

### Event 11: Tue Nov 24 10:43 PM – Wed 1:43 AM PST · 0.44" · 3 wet intervals (0 light) · peak 0.29"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 100.0% (17/17) | — | 100.0% (17/17) | 3/3 | 9:53 PM | – | 2:41 AM | – | 0 | 0 |
| R2 | 100.0% (17/17) | — | 100.0% (17/17) | 3/3 | 9:53 PM | – | 2:41 AM | – | 0 | 0 |
| R3 | 100.0% (17/17) | — | 100.0% (17/17) | 3/3 | 9:53 PM | – | 2:41 AM | – | 0 | 0 |
| R4 | 100.0% (17/17) | — | 100.0% (17/17) | 3/3 | 9:53 PM | – | 2:41 AM | – | 0 | 0 |
| R5 | 100.0% (17/17) | — | 100.0% (17/17) | 3/3 | 9:53 PM | – | 2:41 AM | – | 0 | 0 |

### Event 12: Wed Nov 25 8:43 AM – Wed 9:43 AM PST · 0.01" · 1 wet intervals (1 light) · peak 0.01"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 0.0% (0/5) | 0.0% (0/5) | — | 0/1 | — | never Y | — | never Y | 0 | 0 |
| R2 | 0.0% (0/5) | 0.0% (0/5) | — | 0/1 | — | never Y | — | never Y | 0 | 0 |
| R3 | 0.0% (0/5) | 0.0% (0/5) | — | 0/1 | — | never Y | — | never Y | 0 | 0 |
| R4 | 0.0% (0/5) | 0.0% (0/5) | — | 0/1 | — | never Y | — | never Y | 0 | 0 |
| R5 | 0.0% (0/5) | 0.0% (0/5) | — | 0/1 | — | never Y | — | never Y | 0 | 0 |

### Event 13: Sun Nov 29 7:43 AM – Sun 8:43 PM PST · 0.37" · 8 wet intervals (5 light) · peak 0.12"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 34.0% (16/47) | 10.3% (3/29) | 72.2% (13/18) | 5/8 | 8:33 AM | – | 8:49 PM | – | 14 | 0 |
| R2 | 42.6% (20/47) | 27.6% (8/29) | 66.7% (12/18) | 8/8 | 6:53 AM | – | 8:51 PM | – | 18 | 0 |
| R3 | 51.1% (24/47) | 31.0% (9/29) | 83.3% (15/18) | 8/8 | 6:53 AM | – | 8:51 PM | – | 20 | 0 |
| R4 | 25.5% (12/47) | 6.9% (2/29) | 55.6% (10/18) | 5/8 | 8:33 AM | – | 8:49 PM | – | 10 | 0 |
| R5 | 40.4% (19/47) | 31.0% (9/29) | 55.6% (10/18) | 8/8 | 6:53 AM | – | 8:51 PM | – | 20 | 0 |

### Event 14: Mon Nov 30 6:43 AM – Mon 10:43 AM PST · 0.03" · 3 wet intervals (3 light) · peak 0.01"/interval

| Rule | Detection in wet intervals | Light | Heavier | Intervals with any Y | First Y (PST) | Late >= | Last Y (PST) | Early >= | Changes | Missing |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | 15.8% (3/19) | 15.8% (3/19) | — | 2/3 | 7:39 AM | – | 7:53 AM | 110 min | 2 | 0 |
| R2 | 78.9% (15/19) | 78.9% (15/19) | — | 3/3 | 6:25 AM | – | 10:23 AM | – | 7 | 0 |
| R3 | 78.9% (15/19) | 78.9% (15/19) | — | 3/3 | 6:25 AM | – | 10:23 AM | – | 7 | 0 |
| R4 | 15.8% (3/19) | 15.8% (3/19) | — | 2/3 | 7:39 AM | – | 7:53 AM | 110 min | 2 | 0 |
| R5 | 78.9% (15/19) | 78.9% (15/19) | — | 3/3 | 6:49 AM | – | 10:23 AM | – | 7 | 0 |

## Dry-period 'rain' indications, listed

| PST | Label | R1 | R2 | R3 | R4 | R5 | N0Q box max dBZ | MRMS box max mm/h |
|---|---|---|---|---|---|---|---|---|
| Sun Nov 1 11:15 PM | dry | Y | N | Y | N | N | 18.5 | 0.0 |
| Mon Nov 2 8:43 PM | dry_day | Y | N | Y | N | N | 17.5 | 0.0 |
| Tue Nov 3 1:47 PM | dry | Y | Y | Y | Y | Y | 22.0 | 1.3 |
| Tue Nov 3 1:59 PM | dry | N | Y | Y | N | N | 3.0 | 0.4 |
| Tue Nov 3 2:01 PM | dry | N | Y | Y | N | Y | 3.0 | 0.4 |
| Thu Nov 5 12:47 AM | dry_day | Y | N | Y | N | N | 16.5 | 0.0 |
| Thu Nov 5 2:39 AM | dry_day | Y | N | Y | N | N | 27.5 | 0.0 |
| Thu Nov 5 9:01 PM | dry_day | Y | N | Y | N | N | 18.5 | 0.0 |
| Fri Nov 6 2:49 AM | dry_day | Y | N | Y | N | N | 16.0 | 0.0 |
| Mon Nov 9 11:57 PM | dry_day | Y | N | Y | N | N | 15.0 | 0.0 |
| Tue Nov 10 12:23 AM | dry_day | Y | N | Y | N | N | 25.0 | 0.0 |
| Wed Nov 11 5:07 AM | dry_day | Y | N | Y | N | N | 18.0 | 0.0 |
| Mon Nov 16 3:15 AM | dry | Y | N | Y | N | N | 19.5 | 0.0 |
| Mon Nov 16 3:39 AM | dry | Y | N | Y | N | N | 18.0 | 0.0 |
| Mon Nov 16 3:41 AM | dry | Y | N | Y | N | N | 18.0 | 0.0 |
| Mon Nov 16 3:53 AM | dry | Y | N | Y | N | N | 21.0 | 0.0 |
| Mon Nov 16 4:05 AM | dry | Y | N | Y | N | N | 20.0 | 0.0 |
| Mon Nov 16 4:17 AM | dry | Y | N | Y | N | N | 21.0 | 0.0 |
| Mon Nov 16 4:29 AM | dry | Y | N | Y | N | N | 20.0 | 0.0 |
| Mon Nov 16 4:31 AM | dry | Y | N | Y | N | N | 23.5 | 0.0 |
| Mon Nov 16 4:43 AM | dry | Y | N | Y | N | N | 17.0 | 0.0 |
| Mon Nov 16 4:55 AM | dry | Y | N | Y | N | N | 16.5 | 0.0 |
| Mon Nov 16 5:19 AM | dry | Y | N | Y | N | N | 15.5 | 0.0 |
| Mon Nov 16 4:23 PM | dry | N | Y | Y | N | Y | — | 0.5 |
| Tue Nov 17 2:39 PM | dry_day | N | Y | Y | N | Y | — | 0.6000000000000001 |
| Tue Nov 17 2:41 PM | dry_day | N | Y | Y | N | Y | — | 0.6000000000000001 |
| Thu Nov 19 1:45 PM | dry | N | Y | Y | N | Y | — | 0.30000000000000004 |
| Thu Nov 19 3:37 PM | dry | Y | N | Y | N | N | 17.0 | 0.0 |
| Thu Nov 19 3:49 PM | dry | Y | N | Y | N | N | 20.5 | 0.0 |
| Thu Nov 19 3:51 PM | dry | Y | N | Y | N | N | 20.5 | 0.0 |
| Fri Nov 20 1:25 AM | dry | Y | N | Y | N | N | 32.0 | 0.0 |
| Fri Nov 20 1:37 AM | dry | Y | Y | Y | Y | Y | 37.0 | 2.8000000000000003 |
| Sat Nov 21 9:43 AM | dry | Y | N | Y | N | N | 25.5 | 0.0 |
| Sat Nov 21 3:19 PM | dry | Y | Y | Y | Y | Y | 27.5 | 0.2 |
| Sat Nov 21 3:33 PM | dry | N | N | N | N | Y | — | 0.0 |
| Sat Nov 21 3:45 PM | dry | N | Y | Y | N | Y | — | 0.2 |
| Sat Nov 21 9:59 PM | dry | N | Y | Y | N | Y | — | 0.30000000000000004 |
| Sat Nov 21 10:01 PM | dry | N | Y | Y | N | Y | — | 0.30000000000000004 |
| Tue Nov 24 4:03 PM | dry | Y | N | Y | N | N | 22.0 | 0.0 |
| Tue Nov 24 4:15 PM | dry | Y | N | Y | N | N | 19.5 | 0.0 |
| Tue Nov 24 4:39 PM | dry | Y | N | Y | N | N | 16.5 | 0.0 |
| Tue Nov 24 4:53 PM | dry | Y | N | Y | N | N | 18.0 | 0.0 |
| Tue Nov 24 5:05 PM | dry | Y | N | Y | N | N | 34.5 | 0.0 |
| Tue Nov 24 5:17 PM | dry | Y | N | Y | N | N | 26.0 | 0.0 |
| Tue Nov 24 9:15 PM | dry | N | Y | Y | N | Y | — | 0.2 |
| Tue Nov 24 9:27 PM | dry | Y | Y | Y | Y | Y | 19.0 | 1.9000000000000001 |
| Tue Nov 24 9:39 PM | dry | Y | Y | Y | Y | Y | 15.5 | 0.30000000000000004 |
| Tue Nov 24 9:41 PM | dry | N | Y | Y | N | Y | 12.0 | 0.30000000000000004 |
| Fri Nov 27 2:59 AM | dry_day | Y | N | Y | N | N | 24.0 | 0.0 |
| Sun Nov 29 10:17 PM | dry | N | N | N | N | Y | — | 0.0 |
| Sun Nov 29 10:43 PM | dry | N | Y | Y | N | Y | — | 0.5 |
| Mon Nov 30 12:23 AM | dry | N | Y | Y | N | Y | — | 0.8 |
| Mon Nov 30 3:55 AM | dry | N | Y | Y | N | N | — | 0.6000000000000001 |
| Mon Nov 30 5:09 AM | dry | N | Y | Y | N | Y | — | 0.8 |
| Mon Nov 30 5:11 AM | dry | N | Y | Y | N | Y | — | 0.8 |

## Replay: Mon Nov 30, 6:31–9:29 AM PST, every 2 minutes

Independent check: rain observed in person at 18th & Shotwell about 7:53–7:57 AM (start and end not observed). Gauge: SFOC1 rose 0.01" between 6:43 and 7:43 AM.

| PST | N0Q frame (nominal) | box max dBZ | Newest MRMS (valid) | box mm/h, newest 3 | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|---|---|---|---|
| 6:31 | 6:30 | — | 6:28 | 0, 0, 0.3 | N | N | N | N | N |
| 6:33 | 6:30 | — | 6:30 | 0, 0, 0 | N | N | N | N | N |
| 6:35 | 6:35 | — | 6:32 | 0, 0, 0 | N | N | N | N | N |
| 6:37 | 6:35 | — | 6:34 | 0, 0, 0 | N | N | N | N | N |
| 6:39 | 6:35 | — | 6:36 | 0, 0, 0 | N | N | N | N | N |
| 6:41 | 6:40 | — | 6:38 | 0, 0, 0 | N | N | N | N | N |
| 6:43 | 6:40 | — | 6:40 | 0, 0, 0 | N | N | N | N | N |
| 6:45 | 6:45 | — | 6:42 | 0, 0, 0 | N | N | N | N | N |
| 6:47 | 6:45 | — | 6:44 | 0.9, 0, 0 | N | Y | Y | N | N |
| 6:49 | 6:45 | — | 6:46 | 0.9, 0.9, 0 | N | Y | Y | N | Y |
| 6:51 | 6:50 | — | 6:48 | 1, 0.9, 0.9 | N | Y | Y | N | Y |
| 6:53 | 6:50 | — | 6:50 | 0.8, 1, 0.9 | N | Y | Y | N | Y |
| 6:55 | 6:55 | — | 6:52 | 0.8, 0.8, 1 | N | Y | Y | N | Y |
| 6:57 | 6:55 | — | 6:54 | 0, 0.8, 0.8 | N | N | N | N | Y |
| 6:59 | 6:55 | — | 6:56 | 0, 0, 0.8 | N | N | N | N | N |
| 7:01 | 7:00 | — | 6:56 | 0, 0, 0.8 | N | N | N | N | N |
| 7:03 | 7:00 | — | 7:00 | 0, 0, 0 | N | N | N | N | N |
| 7:05 | 7:05 | — | 7:02 | 0, 0, 0 | N | N | N | N | N |
| 7:07 | 7:05 | — | 7:04 | 0, 0, 0 | N | N | N | N | N |
| 7:09 | 7:05 | — | 7:06 | 0, 0, 0 | N | N | N | N | N |
| 7:11 | 7:10 | — | 7:08 | 0, 0, 0 | N | N | N | N | N |
| 7:13 | 7:10 | — | 7:10 | 0, 0, 0 | N | N | N | N | N |
| 7:15 | 7:15 | — | 7:12 | 0, 0, 0 | N | N | N | N | N |
| 7:17 | 7:15 | — | 7:14 | 0, 0, 0 | N | N | N | N | N |
| 7:19 | 7:15 | — | 7:16 | 0.3, 0, 0 | N | Y | Y | N | N |
| 7:21 | 7:20 | — | 7:18 | 0.3, 0.3, 0 | N | Y | Y | N | Y |
| 7:23 | 7:20 | — | 7:20 | 0.3, 0.3, 0.3 | N | Y | Y | N | Y |
| 7:25 | 7:25 | — | 7:22 | 1.4, 0.3, 0.3 | N | Y | Y | N | Y |
| 7:27 | 7:25 | — | 7:24 | 1.4, 1.4, 0.3 | N | Y | Y | N | Y |
| 7:29 | 7:25 | — | 7:26 | 0.9, 1.4, 1.4 | N | Y | Y | N | Y |
| 7:31 | 7:30 | 28.5 | 7:28 | 0.9, 0.9, 1.4 | Y | Y | Y | Y | Y |
| 7:33 | 7:30 | 28.5 | 7:30 | 1.6, 0.9, 0.9 | Y | Y | Y | Y | Y |
| 7:35 | 7:35 | 30.0 | 7:32 | 1.6, 1.6, 0.9 | Y | Y | Y | Y | Y |
| 7:37 | 7:35 | 30.0 | 7:34 | 1.6, 1.6, 1.6 | Y | Y | Y | Y | Y |
| 7:39 | 7:35 | 30.0 | 7:36 | 2.4, 1.6, 1.6 | Y | Y | Y | Y | Y |
| 7:41 | 7:40 | 29.5 | 7:38 | 2.4, 2.4, 1.6 | Y | Y | Y | Y | Y |
| 7:43 | 7:40 | 29.5 | 7:40 | 1.2, 2.4, 2.4 | Y | Y | Y | Y | Y |
| 7:45 | 7:45 | 24.5 | 7:42 | 1.2, 1.2, 2.4 | Y | Y | Y | Y | Y |
| 7:47 | 7:45 | 24.5 | 7:44 | 2.2, 1.2, 1.2 | Y | Y | Y | Y | Y |
| 7:49 | 7:45 | 24.5 | 7:44 | 2.2, 1.2, 1.2 | Y | Y | Y | Y | Y |
| 7:51 | 7:50 | 32.5 | 7:46 | 2.2, 2.2, 1.2 | Y | Y | Y | Y | Y |
| 7:53 ◀ observed rain | 7:50 | 32.5 | 7:48 | 3, 2.2, 2.2 | Y | Y | Y | Y | Y |
| 7:55 ◀ observed rain | 7:55 | 26.0 | 7:52 | 2, 2, 3 | Y | Y | Y | Y | Y |
| 7:57 ◀ observed rain | 7:55 | 26.0 | 7:54 | 1.8, 2, 2 | Y | Y | Y | Y | Y |
| 7:59 | 7:55 | 26.0 | 7:54 | 1.8, 2, 2 | Y | Y | Y | Y | Y |
| 8:01 | 8:00 | — | 7:56 | 1.8, 1.8, 2 | N | Y | Y | N | Y |
| 8:03 | 8:00 | — | 7:58 | 1.4, 1.8, 1.8 | N | Y | Y | N | Y |
| 8:05 | 8:05 | — | 8:00 | 1.4, 1.4, 1.8 | N | Y | Y | N | Y |
| 8:07 | 8:05 | — | 8:02 | 1, 1.4, 1.4 | N | Y | Y | N | Y |
| 8:09 | 8:05 | — | 8:04 | 1, 1, 1.4 | N | Y | Y | N | Y |
| 8:11 | 8:10 | — | 8:08 | 0.3, 1, 1 | N | Y | Y | N | Y |
| 8:13 | 8:10 | — | 8:10 | 0.3, 0.3, 1 | N | Y | Y | N | Y |
| 8:15 | 8:15 | — | 8:12 | 0, 0.3, 0.3 | N | N | N | N | Y |
| 8:17 | 8:15 | — | 8:14 | 0, 0, 0.3 | N | N | N | N | N |
| 8:19 | 8:15 | — | 8:16 | 0, 0, 0 | N | N | N | N | N |
| 8:21 | 8:20 | — | 8:16 | 0, 0, 0 | N | N | N | N | N |
| 8:23 | 8:20 | — | 8:20 | 0, 0, 0 | N | N | N | N | N |
| 8:25 | 8:25 | — | 8:22 | 0.4, 0, 0 | N | Y | Y | N | N |
| 8:27 | 8:25 | — | 8:24 | 0.4, 0.4, 0 | N | Y | Y | N | Y |
| 8:29 | 8:25 | — | 8:26 | 0.3, 0.4, 0.4 | N | Y | Y | N | Y |
| 8:31 | 8:30 | 7.0 | 8:28 | 0.3, 0.3, 0.4 | N | Y | Y | N | Y |
| 8:33 | 8:30 | 7.0 | 8:30 | 0.4, 0.3, 0.3 | N | Y | Y | N | Y |
| 8:35 | 8:35 | 15.0 | 8:32 | 0.4, 0.4, 0.3 | Y | Y | Y | Y | Y |
| 8:37 | 8:35 | 15.0 | 8:32 | 0.4, 0.4, 0.3 | Y | Y | Y | Y | Y |
| 8:39 | 8:35 | 15.0 | 8:34 | 0.4, 0.4, 0.4 | Y | Y | Y | Y | Y |
| 8:41 | 8:40 | 8.5 | 8:38 | 0.3, 0.3, 0.4 | N | Y | Y | N | Y |
| 8:43 | 8:40 | 8.5 | 8:38 | 0.3, 0.3, 0.4 | N | Y | Y | N | Y |
| 8:45 | 8:45 | 10.0 | 8:42 | 0, 0, 0.3 | N | N | N | N | N |
| 8:47 | 8:45 | 10.0 | 8:44 | 0, 0, 0 | N | N | N | N | N |
| 8:49 | 8:45 | 10.0 | 8:46 | 0, 0, 0 | N | N | N | N | N |
| 8:51 | 8:50 | — | 8:48 | 0, 0, 0 | N | N | N | N | N |
| 8:53 | 8:50 | — | 8:50 | 0, 0, 0 | N | N | N | N | N |
| 8:55 | 8:55 | — | 8:52 | 0, 0, 0 | N | N | N | N | N |
| 8:57 | 8:55 | — | 8:54 | 0, 0, 0 | N | N | N | N | N |
| 8:59 | 8:55 | — | 8:54 | 0, 0, 0 | N | N | N | N | N |
| 9:01 | 9:00 | — | 8:58 | 0, 0, 0 | N | N | N | N | N |
| 9:03 | 9:00 | — | 8:58 | 0, 0, 0 | N | N | N | N | N |
| 9:05 | 9:05 | — | 9:00 | 0, 0, 0 | N | N | N | N | N |
| 9:07 | 9:05 | — | 9:02 | 0, 0, 0 | N | N | N | N | N |
| 9:09 | 9:05 | — | 9:06 | 0, 0, 0 | N | N | N | N | N |
| 9:11 | 9:10 | — | 9:08 | 0, 0, 0 | N | N | N | N | N |
| 9:13 | 9:10 | — | 9:10 | 0, 0, 0 | N | N | N | N | N |
| 9:15 | 9:15 | — | 9:12 | 0, 0, 0 | N | N | N | N | N |
| 9:17 | 9:15 | — | 9:14 | 0, 0, 0 | N | N | N | N | N |
| 9:19 | 9:15 | — | 9:16 | 0.3, 0, 0 | N | Y | Y | N | N |
| 9:21 | 9:20 | — | 9:18 | 0.3, 0.3, 0 | N | Y | Y | N | Y |
| 9:23 | 9:20 | — | 9:20 | 0.3, 0.3, 0.3 | N | Y | Y | N | Y |
| 9:25 | 9:25 | — | 9:22 | 0.3, 0.3, 0.3 | N | Y | Y | N | Y |
| 9:27 | 9:25 | — | 9:24 | 0.3, 0.3, 0.3 | N | Y | Y | N | Y |
| 9:29 | 9:25 | — | 9:26 | 0.3, 0.3, 0.3 | N | Y | Y | N | Y |

During the observed rain (7:53, 7:55, 7:57): R1 YYY; R2 YYY; R3 YYY; R4 YYY; R5 YYY

- R1: 4 changes over the 3-hour replay; Y from 7:31–7:59, 8:35–8:39
- R2: 7 changes over the 3-hour replay; Y from 6:47–6:55, 7:19–8:13, 8:25–8:43, 9:19–9:29
- R3: 7 changes over the 3-hour replay; Y from 6:47–6:55, 7:19–8:13, 8:25–8:43, 9:19–9:29
- R4: 4 changes over the 3-hour replay; Y from 7:31–7:59, 8:35–8:39
- R5: 7 changes over the 3-hour replay; Y from 6:49–6:57, 7:21–8:15, 8:27–8:43, 9:21–9:29
