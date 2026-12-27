# Radar and nowcasting research: findings (read-only), decision threshold P >= 0.5

Storms: Nov 13 (464/464 frames, 464 MRMS), Nov 15 (236/236 frames, 236 MRMS), Nov 18 (500/500 frames, 499 MRMS), Nov 24 (128/128 frames, 128 MRMS), Nov 29 (248/248 frames, 247 MRMS), Dec 1 (212/212 frames, 211 MRMS), Dec 3 (200/200 frames, 199 MRMS), Dec 24 (272/272 frames, 272 MRMS), Dec 20 (380/380 frames, 380 MRMS), Dec 26 (344/344 frames, 344 MRMS).

## 1. Skill by actual lead time

Issue times every 5 min through 10 storms. Truth: MRMS at the block, 15-min mean; wet >= 0.02 in/h, heavy >= 0.2 in/h. Radar = the production member set at that lead (yes if >= 50% of 735 members). Persistence = the truth at issue time carried forward. Models = the latest archived hourly forecast issued at or before the issue time, for the clock hour holding the valid time (ensemble: chance of a measurable hour >= 50%; HRRR / NBM: hourly amount >= 0.01"; Rainwatch published = the blend the card used, radar-led for its first two hours). Hourly sources are scored against an instant, which favours sub-hourly sources; section 1b scores everything over clock hours.

### Wet (instant state at the valid time)

| lead (min) | source | n | hits | misses | false alarms | POD | FAR | CSI | Brier |
|---|---|---|---|---|---|---|---|---|---|
| 5 | radar | 2674 | 630 | 257 | 38 | 0.71 | 0.06 | 0.68 | 0.081 |
| 5 | persistence | 2674 | 798 | 89 | 89 | 0.90 | 0.10 | 0.82 | – |
| 5 | ens | 2508 | 682 | 166 | 505 | 0.80 | 0.43 | 0.50 | 0.193 |
| 5 | hrrr | 2362 | 344 | 452 | 295 | 0.43 | 0.46 | 0.32 | – |
| 5 | nbm | 2445 | 721 | 123 | 687 | 0.85 | 0.49 | 0.47 | – |
| 5 | rainwatch | 2508 | 559 | 289 | 235 | 0.66 | 0.30 | 0.52 | 0.155 |
| 15 | radar | 2674 | 565 | 322 | 72 | 0.64 | 0.11 | 0.59 | 0.111 |
| 15 | persistence | 2674 | 668 | 219 | 219 | 0.75 | 0.25 | 0.60 | – |
| 15 | ens | 2508 | 678 | 168 | 506 | 0.80 | 0.43 | 0.50 | 0.193 |
| 15 | hrrr | 2362 | 345 | 448 | 290 | 0.44 | 0.46 | 0.32 | – |
| 15 | nbm | 2445 | 720 | 120 | 694 | 0.86 | 0.49 | 0.47 | – |
| 15 | rainwatch | 2508 | 516 | 330 | 241 | 0.61 | 0.32 | 0.47 | 0.170 |
| 30 | radar | 2674 | 500 | 387 | 84 | 0.56 | 0.14 | 0.51 | 0.134 |
| 30 | persistence | 2674 | 607 | 280 | 280 | 0.68 | 0.32 | 0.52 | – |
| 30 | ens | 2508 | 672 | 171 | 509 | 0.80 | 0.43 | 0.50 | 0.194 |
| 30 | hrrr | 2362 | 340 | 448 | 286 | 0.43 | 0.46 | 0.32 | – |
| 30 | nbm | 2445 | 716 | 119 | 707 | 0.86 | 0.50 | 0.46 | – |
| 30 | rainwatch | 2508 | 473 | 370 | 233 | 0.56 | 0.33 | 0.44 | 0.183 |
| 45 | radar | 2674 | 441 | 446 | 97 | 0.50 | 0.18 | 0.45 | 0.156 |
| 45 | persistence | 2674 | 574 | 313 | 313 | 0.65 | 0.35 | 0.48 | – |
| 45 | ens | 2508 | 666 | 174 | 512 | 0.79 | 0.43 | 0.49 | 0.194 |
| 45 | hrrr | 2362 | 339 | 444 | 278 | 0.43 | 0.45 | 0.32 | – |
| 45 | nbm | 2445 | 716 | 113 | 716 | 0.86 | 0.50 | 0.46 | – |
| 45 | rainwatch | 2508 | 428 | 412 | 231 | 0.51 | 0.35 | 0.40 | 0.195 |
| 60 | radar | 2674 | 401 | 486 | 98 | 0.45 | 0.20 | 0.41 | 0.171 |
| 60 | persistence | 2674 | 544 | 343 | 343 | 0.61 | 0.39 | 0.44 | – |
| 60 | ens | 2508 | 660 | 177 | 515 | 0.79 | 0.44 | 0.49 | 0.195 |
| 60 | hrrr | 2362 | 348 | 440 | 260 | 0.44 | 0.43 | 0.33 | – |
| 60 | nbm | 2445 | 716 | 112 | 715 | 0.86 | 0.50 | 0.46 | – |
| 60 | rainwatch | 2508 | 450 | 387 | 286 | 0.54 | 0.39 | 0.40 | 0.200 |
| 90 | radar | 2674 | 326 | 561 | 109 | 0.37 | 0.25 | 0.33 | 0.206 |
| 90 | persistence | 2674 | 505 | 382 | 382 | 0.57 | 0.43 | 0.40 | – |
| 90 | ens | 2508 | 648 | 183 | 517 | 0.78 | 0.44 | 0.48 | 0.195 |
| 90 | hrrr | 2362 | 355 | 431 | 239 | 0.45 | 0.40 | 0.35 | – |
| 90 | nbm | 2445 | 719 | 102 | 724 | 0.88 | 0.50 | 0.47 | – |
| 90 | rainwatch | 2508 | 564 | 267 | 447 | 0.68 | 0.44 | 0.44 | 0.207 |
| 120 | radar | 2674 | 224 | 663 | 125 | 0.25 | 0.36 | 0.22 | 0.238 |
| 120 | persistence | 2674 | 468 | 419 | 419 | 0.53 | 0.47 | 0.36 | – |
| 120 | ens | 2508 | 636 | 189 | 520 | 0.77 | 0.45 | 0.47 | 0.195 |
| 120 | hrrr | 2362 | 361 | 419 | 244 | 0.46 | 0.40 | 0.35 | – |
| 120 | nbm | 2445 | 723 | 90 | 739 | 0.89 | 0.51 | 0.47 | – |
| 120 | rainwatch | 2508 | 649 | 176 | 544 | 0.79 | 0.46 | 0.47 | 0.203 |

### Heavy (instant state at the valid time)

| lead (min) | source | n | hits | misses | false alarms | POD | FAR | CSI | Brier |
|---|---|---|---|---|---|---|---|---|---|
| 5 | radar | 2674 | 30 | 4 | 146 | 0.88 | 0.83 | 0.17 | 0.040 |
| 5 | persistence | 2674 | 24 | 10 | 10 | 0.71 | 0.29 | 0.55 | – |
| 5 | ens | 2508 | 14 | 11 | 46 | 0.56 | 0.77 | 0.20 | 0.017 |
| 5 | hrrr | 2362 | 3 | 22 | 73 | 0.12 | 0.96 | 0.03 | – |
| 5 | nbm | 2445 | 11 | 14 | 52 | 0.44 | 0.83 | 0.14 | – |
| 5 | rainwatch | 2508 | 13 | 12 | 146 | 0.52 | 0.92 | 0.08 | 0.039 |
| 15 | radar | 2674 | 24 | 10 | 143 | 0.71 | 0.86 | 0.14 | 0.039 |
| 15 | persistence | 2674 | 11 | 23 | 23 | 0.32 | 0.68 | 0.19 | – |
| 15 | ens | 2508 | 14 | 11 | 46 | 0.56 | 0.77 | 0.20 | 0.017 |
| 15 | hrrr | 2362 | 4 | 21 | 66 | 0.16 | 0.94 | 0.04 | – |
| 15 | nbm | 2445 | 11 | 14 | 54 | 0.44 | 0.83 | 0.14 | – |
| 15 | rainwatch | 2508 | 9 | 16 | 128 | 0.36 | 0.93 | 0.06 | 0.037 |
| 30 | radar | 2674 | 18 | 16 | 128 | 0.53 | 0.88 | 0.11 | 0.038 |
| 30 | persistence | 2674 | 8 | 26 | 26 | 0.24 | 0.76 | 0.13 | – |
| 30 | ens | 2508 | 14 | 11 | 46 | 0.56 | 0.77 | 0.20 | 0.017 |
| 30 | hrrr | 2362 | 6 | 19 | 55 | 0.24 | 0.90 | 0.07 | – |
| 30 | nbm | 2445 | 11 | 14 | 57 | 0.44 | 0.84 | 0.13 | – |
| 30 | rainwatch | 2508 | 5 | 20 | 99 | 0.20 | 0.95 | 0.04 | 0.032 |
| 45 | radar | 2674 | 8 | 26 | 104 | 0.24 | 0.93 | 0.06 | 0.034 |
| 45 | persistence | 2674 | 3 | 31 | 31 | 0.09 | 0.91 | 0.05 | – |
| 45 | ens | 2508 | 14 | 11 | 46 | 0.56 | 0.77 | 0.20 | 0.017 |
| 45 | hrrr | 2362 | 6 | 19 | 49 | 0.24 | 0.89 | 0.08 | – |
| 45 | nbm | 2445 | 11 | 14 | 61 | 0.44 | 0.85 | 0.13 | – |
| 45 | rainwatch | 2508 | 0 | 25 | 72 | 0.00 | 1.00 | 0.00 | 0.027 |
| 60 | radar | 2674 | 2 | 32 | 90 | 0.06 | 0.98 | 0.02 | 0.031 |
| 60 | persistence | 2674 | 2 | 32 | 32 | 0.06 | 0.94 | 0.03 | – |
| 60 | ens | 2508 | 14 | 11 | 46 | 0.56 | 0.77 | 0.20 | 0.017 |
| 60 | hrrr | 2362 | 7 | 18 | 66 | 0.28 | 0.90 | 0.08 | – |
| 60 | nbm | 2445 | 9 | 16 | 62 | 0.36 | 0.87 | 0.10 | – |
| 60 | rainwatch | 2508 | 1 | 24 | 63 | 0.04 | 0.98 | 0.01 | 0.025 |
| 90 | radar | 2674 | 1 | 33 | 54 | 0.03 | 0.98 | 0.01 | 0.027 |
| 90 | persistence | 2674 | 3 | 31 | 31 | 0.09 | 0.91 | 0.05 | – |
| 90 | ens | 2508 | 14 | 11 | 46 | 0.56 | 0.77 | 0.20 | 0.017 |
| 90 | hrrr | 2362 | 5 | 19 | 140 | 0.21 | 0.97 | 0.03 | – |
| 90 | nbm | 2445 | 9 | 16 | 46 | 0.36 | 0.84 | 0.13 | – |
| 90 | rainwatch | 2508 | 9 | 16 | 55 | 0.36 | 0.86 | 0.11 | 0.021 |
| 120 | radar | 2674 | 1 | 33 | 33 | 0.03 | 0.97 | 0.01 | 0.022 |
| 120 | persistence | 2674 | 2 | 32 | 32 | 0.06 | 0.94 | 0.03 | – |
| 120 | ens | 2508 | 14 | 11 | 46 | 0.56 | 0.77 | 0.20 | 0.017 |
| 120 | hrrr | 2362 | 6 | 18 | 173 | 0.25 | 0.97 | 0.03 | – |
| 120 | nbm | 2445 | 9 | 16 | 33 | 0.36 | 0.79 | 0.16 | – |
| 120 | rainwatch | 2508 | 14 | 11 | 46 | 0.56 | 0.77 | 0.20 | 0.017 |

### 1b. Measurable rain in a clock hour (>= 0.01", truth = MRMS integrated over the hour)

Lead = minutes from issue to the middle of the hour. Radar: its median member rates integrated over the hour (only where the whole hour is within 120 min).

| lead (min) | source | n | hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|
| ~30 | radar | 654 | 171 | 153 | 7 | 0.53 | 0.04 | 0.52 |
| ~30 | ens | 614 | 224 | 81 | 64 | 0.73 | 0.22 | 0.61 |
| ~30 | hrrr | 578 | 110 | 177 | 42 | 0.38 | 0.28 | 0.33 |
| ~30 | nbm | 599 | 254 | 48 | 99 | 0.84 | 0.28 | 0.63 |
| ~30 | rainwatch | 614 | 143 | 162 | 34 | 0.47 | 0.19 | 0.42 |
| ~60 | radar | 1308 | 293 | 355 | 26 | 0.45 | 0.08 | 0.43 |
| ~60 | ens | 1224 | 444 | 162 | 132 | 0.73 | 0.23 | 0.60 |
| ~60 | hrrr | 1151 | 216 | 354 | 84 | 0.38 | 0.28 | 0.33 |
| ~60 | nbm | 1193 | 504 | 96 | 198 | 0.84 | 0.28 | 0.63 |
| ~60 | rainwatch | 1224 | 288 | 318 | 73 | 0.48 | 0.20 | 0.42 |
| ~90 | radar | 882 | 152 | 280 | 24 | 0.35 | 0.14 | 0.33 |
| ~90 | ens | 827 | 294 | 110 | 88 | 0.73 | 0.23 | 0.60 |
| ~90 | hrrr | 778 | 151 | 235 | 41 | 0.39 | 0.21 | 0.35 |
| ~90 | nbm | 805 | 340 | 60 | 130 | 0.85 | 0.28 | 0.64 |
| ~90 | rainwatch | 827 | 297 | 107 | 108 | 0.74 | 0.27 | 0.58 |

## 2. Transition events and how soon the radar nowcast recognised them

Events from the truth series (15-min mean, wet >= 0.02 in/h): arrival = 30+ min dry then 15+ min wet; cessation = 30+ min wet then 30+ min dry; dry window = a dry spell of 30+ min between wet spells; rapid intensification = from under 0.10 to >= 0.20 in/h within 30 min. A forecast 'predicts' the event if its predicted time is within 15 min of the observed one (arrival: first lead with P(wet) >= 50% while dry now; cessation: first lead after which P(wet) < 50% for 30 min while wet now; intensification: first lead with P(heavy) >= 50%). 'Stable' = every later issue up to the event agreed. Times are frame times; section 3 adds publication latency.

| event | n | recognised (stable) | median lead, stable (min) | recognised at all | median lead, first (min) | never before it happened |
|---|---|---|---|---|---|---|
| arrival | 39 | 14 | 2 | 17 | 10 | 22 |
| cessation | 20 | 20 | 15 | 20 | 45 | 0 |
| intensify | 6 | 5 | 10 | 5 | 10 | 1 |

### Dry windows (usable breaks of 30+ min inside a storm)

For each observed break: the last issue before it began that said 'dry for the next 30 min' starting within 15 min of the break's start, and how long before the break that was.

| storm | break (PST) | length (min) | foreseen | said by (min before) |
|---|---|---|---|---|
| Nov 13 | Fri 1:50 AM–2:25 AM | 35 | no |  |
| Nov 13 | Fri 3:00 AM–4:35 AM | 95 | yes | 35 |
| Nov 13 | Fri 4:55 AM–5:30 AM | 35 | no |  |
| Nov 13 | Fri 5:40 AM–7:55 AM | 135 | no |  |
| Nov 13 | Fri 8:10 AM–9:00 AM | 50 | yes | 10 |
| Nov 13 | Fri 1:10 PM–5:20 PM | 250 | yes | 35 |
| Nov 13 | Fri 5:45 PM–6:15 PM | 30 | yes | 10 |
| Nov 13 | Fri 7:55 PM–9:35 PM | 100 | yes | 10 |
| Nov 13 | Fri 9:50 PM–3:50 AM | 360 | no |  |
| Nov 15 | Sun 7:45 PM–8:25 PM | 40 | no |  |
| Nov 15 | Sun 9:00 PM–9:50 PM | 50 | yes | 60 |
| Nov 18 | Wed 2:05 AM–2:35 AM | 30 | no |  |
| Nov 18 | Wed 6:10 AM–6:55 AM | 45 | yes | 25 |
| Nov 18 | Wed 2:55 PM–3:45 PM | 50 | yes | 60 |
| Nov 18 | Wed 4:20 PM–8:35 PM | 255 | yes | 15 |
| Nov 18 | Wed 10:25 PM–12:55 AM | 150 | yes | 55 |
| Nov 18 | Thu 1:10 AM–1:40 AM | 30 | no |  |
| Nov 18 | Thu 5:00 AM–6:05 AM | 65 | yes | 55 |
| Nov 18 | Thu 6:20 AM–6:55 AM | 35 | yes | 10 |
| Nov 18 | Thu 7:35 AM–11:30 AM | 235 | yes | 35 |
| Nov 18 | Thu 11:45 AM–12:35 PM | 50 | no |  |
| Nov 29 | Sun 8:40 AM–1:50 PM | 310 | no |  |
| Nov 29 | Sun 3:15 PM–4:40 PM | 85 | yes | 50 |
| Nov 29 | Sun 5:45 PM–6:20 PM | 35 | no |  |
| Nov 29 | Sun 6:30 PM–8:35 PM | 125 | no |  |
| Dec 1 | Mon 9:50 PM–10:55 PM | 65 | yes | 15 |
| Dec 3 | Thu 5:20 AM–5:50 AM | 30 | yes | 35 |
| Dec 3 | Thu 11:00 AM–11:40 AM | 40 | yes | 60 |
| Dec 3 | Thu 12:45 PM–1:45 PM | 60 | yes | 50 |
| Dec 24 | Fri 12:30 AM–1:55 AM | 85 | yes | 20 |
| Dec 20 | Sun 7:15 PM–8:20 PM | 65 | no |  |
| Dec 20 | Sun 8:35 PM–10:20 PM | 105 | yes | 15 |
| Dec 20 | Sun 10:45 PM–12:35 AM | 110 | yes | 10 |
| Dec 20 | Mon 12:55 AM–1:30 AM | 35 | yes | 15 |
| Dec 20 | Mon 2:30 AM–3:15 AM | 45 | yes | 25 |
| Dec 20 | Mon 3:25 AM–4:05 AM | 40 | yes | 15 |
| Dec 20 | Mon 5:45 AM–6:20 AM | 35 | yes | 50 |
| Dec 26 | Sat 2:45 AM–4:25 AM | 100 | no |  |
| Dec 26 | Sat 4:40 AM–5:35 AM | 55 | no |  |
| Dec 26 | Sat 7:25 AM–8:25 AM | 60 | yes | 60 |
| Dec 26 | Sat 2:40 PM–4:35 PM | 115 | no |  |

### Rain that was forecast to arrive but did not (or came much later), and all-clear reliability

- Forecasts (any issue) that put rain at the block within 60 min when none came within 15 min of that time and for 30 min after: **7** issue times. In 5 of them a later issue withdrew the arrival before the predicted time.
- All-clears (rain in the last 30 min, forecast dry for the next 60 min): **541** issue times; **334** were premature (rain returned within the hour for at least 10 min, 62%).
  When premature, rain returned after: 0–15 min: 227, 15–30 min: 62, 30–45 min: 48, 45–60 min: 30

## 3. Five- versus fifteen-minute refresh

Publication time of a forecast made from frame t = when the first scheduled run after the frame is available picks it up, plus processing. Measured: IEM N0Q frame published a median -1.3 min after its valid time (n=2984); radar fetched 46 s and the page deployed 78 s after a run starts (median of 25 runs, Dec 27). Runs every 15 min (as now) or every 5 min, at a uniformly random phase. Lead = published time before the observed event (negative = after it).

| event | n | 15-min refresh: median lead (min) | 5-min refresh: median lead (min) | gain (min) | events communicated before they happened: 15 / 5 |
|---|---|---|---|---|---|
| arrival | 39 | -8.7 | -6.9 | 1.9 | 20% / 21% |
| cessation | 20 | 11.9 | 12.8 | 0.9 | 77% / 88% |
| intensify | 6 | 0.7 | 7.1 | 6.4 | 54% / 60% |

Each event is simulated at 20 random run phases; n counts events. The page polls every 5 min while open (and on opening), so a reader sees an update up to 5 min after publication, at either cadence.

IEM N0Q file time minus label time (negative = written before its label): median -1.3 min, 90th percentile -1.2 min, n=2984.

## 4. Dec 26, issue by issue

Truth (MRMS at the block, 15-min mean, in/h) and what each 5-minute issue said: P(wet) at 15/30/60/90 min, the predicted arrival or end, and the motion used. Rows every 15 min are the ones today's cadence could have published (phase :00).

| frame (PST) | truth now | P(wet) +15 / +30 / +60 / +90 | predicts | motion |
|---|---|---|---|---|
| **Sat 9:00 AM** | 0.17 | 1.00 / 0.90 / 0.47 / 0.23 | dry from 10:00 AM | steering low, 70 km/h toward 39° |
| Sat 9:05 AM | 0.15 | 1.00 / 1.00 / 0.99 / 0.94 |  | radar low, 11 km/h toward 99° |
| Sat 9:10 AM | 0.14 | 1.00 / 1.00 / 0.98 / 0.89 |  | radar low, 10 km/h toward 90° |
| **Sat 9:15 AM** | 0.12 | 1.00 / 0.99 / 0.95 / 0.82 |  | radar low, 17 km/h toward 38° |
| Sat 9:20 AM | 0.10 | 0.99 / 0.99 / 0.83 / 0.77 |  | radar low, 55 km/h toward 21° |
| Sat 9:25 AM | 0.08 | 0.93 / 0.92 / 0.80 / 0.59 |  | radar low, 17 km/h toward 38° |
| **Sat 9:30 AM** | 0.07 | 0.69 / 0.72 / 0.62 / 0.52 |  | steering low, 70 km/h toward 39° |
| Sat 9:35 AM | 0.05 | 0.76 / 0.60 / 0.42 / 0.40 | dry from 10:20 AM | radar low, 16 km/h toward 42° |
| Sat 9:40 AM | 0.03 | 0.22 / 0.29 / 0.46 / 0.55 | rain from 10:55 AM | radar low, 16 km/h toward 42° |
| **Sat 9:45 AM** | 0.01 | 0.34 / 0.47 / 0.63 / 0.77 | rain from 10:25 AM | radar low, 17 km/h toward 38° |
| Sat 9:50 AM | 0.02 | 0.39 / 0.57 / 0.87 / 0.90 | rain from 10:15 AM | radar low, 17 km/h toward 38° |
| Sat 9:55 AM | 0.08 | 0.70 / 0.83 / 0.98 / 0.84 |  | radar low, 17 km/h toward 38° |
| **Sat 10:00 AM** | 0.13 | 1.00 / 0.98 / 0.92 / 0.86 |  | radar low, 8 km/h toward 0° |
| Sat 10:05 AM | 0.13 | 1.00 / 0.95 / 0.74 / 0.64 |  | radar low, 17 km/h toward 38° |
| Sat 10:10 AM | 0.07 | 0.92 / 0.84 / 0.76 / 0.79 |  | radar low, 4 km/h toward 67° |
| **Sat 10:15 AM** | 0.03 | 0.54 / 0.70 / 0.86 / 0.96 | rain from 10:25 AM | radar low, 17 km/h toward 38° |
| Sat 10:20 AM | 0.07 | 0.94 / 0.95 / 0.99 / 1.00 |  | radar low, 17 km/h toward 38° |
| Sat 10:25 AM | 0.12 | 1.00 / 0.92 / 0.57 / 0.72 |  | radar high, 81 km/h toward 44° |
| **Sat 10:30 AM** | 0.15 | 1.00 / 0.90 / 0.49 / 0.60 |  | steering low, 74 km/h toward 46° |
| Sat 10:35 AM | 0.15 | 1.00 / 1.00 / 1.00 / 0.75 |  | radar low, 65 km/h toward 5° |
| Sat 10:40 AM | 0.16 | 1.00 / 1.00 / 1.00 / 0.98 |  | radar low, 16 km/h toward 42° |
| **Sat 10:45 AM** | 0.19 | 0.91 / 0.81 / 0.76 / 0.83 |  | steering low, 74 km/h toward 46° |
| Sat 10:50 AM | 0.21 | 1.00 / 1.00 / 0.97 / 0.91 |  | radar low, 21 km/h toward 44° |
| Sat 10:55 AM | 0.22 | 0.92 / 0.94 / 0.86 / 0.31 | dry from 12:20 PM | radar low, 103 km/h toward 17° |
| **Sat 11:00 AM** | 0.19 | 1.00 / 0.97 / 0.97 / 1.00 |  | steering low, 62 km/h toward 33° |
| Sat 11:05 AM | 0.18 | 1.00 / 1.00 / 1.00 / 0.99 |  | radar low, 17 km/h toward 38° |
| Sat 11:10 AM | 0.17 | 0.92 / 0.85 / 0.36 / 0.00 | dry from 12:05 PM | radar low, 54 km/h toward 76° |
| **Sat 11:15 AM** | 0.15 | 1.00 / 1.00 / 1.00 / 1.00 |  | steering low, 62 km/h toward 33° |
| Sat 11:20 AM | 0.15 | 1.00 / 1.00 / 1.00 / 1.00 |  | steering low, 62 km/h toward 33° |
| Sat 11:25 AM | 0.13 | 1.00 / 1.00 / 1.00 / 1.00 |  | steering low, 62 km/h toward 33° |
| **Sat 11:30 AM** | 0.14 | 1.00 / 0.99 / 0.98 / 0.93 |  | radar low, 12 km/h toward 58° |
| Sat 11:35 AM | 0.10 | 0.73 / 0.67 / 0.96 / 0.88 |  | radar low, 89 km/h toward 48° |
| Sat 11:40 AM | 0.09 | 0.55 / 0.33 / 0.20 / 0.00 | dry from 12:00 PM | radar low, 112 km/h toward 61° |
| **Sat 11:45 AM** | 0.07 | 0.84 / 0.88 / 0.99 / 0.67 |  | radar low, 96 km/h toward 48° |
| Sat 11:50 AM | 0.08 | 0.95 / 0.89 / 0.68 / 0.65 |  | radar low, 14 km/h toward 47° |
| Sat 11:55 AM | 0.08 | 0.95 / 0.90 / 0.81 / 0.78 |  | radar low, 19 km/h toward 38° |
| **Sat 12:00 PM** | 0.07 | 1.00 / 1.00 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| Sat 12:05 PM | 0.07 | 0.95 / 1.00 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| Sat 12:10 PM | 0.05 | 0.96 / 0.97 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| **Sat 12:15 PM** | 0.05 | 0.96 / 1.00 / 0.97 / 0.42 | dry from 1:45 PM | radar low, 112 km/h toward 17° |
| Sat 12:20 PM | 0.04 | 0.88 / 0.97 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| Sat 12:25 PM | 0.04 | 0.89 / 0.98 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| **Sat 12:30 PM** | 0.05 | 0.88 / 0.91 / 0.59 / 0.21 | dry from 1:40 PM | radar low, 25 km/h toward 90° |
| Sat 12:35 PM | 0.07 | 0.91 / 0.83 / 0.54 / 0.23 | dry from 1:40 PM | radar low, 30 km/h toward 96° |
| Sat 12:40 PM | 0.10 | 0.92 / 0.66 / 0.25 / 0.10 | dry from 1:25 PM | radar high, 74 km/h toward 51° |
| **Sat 12:45 PM** | 0.12 | 1.00 / 1.00 / 1.00 / 0.95 |  | steering low, 71 km/h toward 29° |
| Sat 12:50 PM | 0.13 | 1.00 / 1.00 / 1.00 / 0.87 |  | steering low, 71 km/h toward 29° |
| Sat 12:55 PM | 0.12 | 1.00 / 1.00 / 0.98 / 0.89 |  | radar low, 19 km/h toward 29° |
| **Sat 1:00 PM** | 0.10 | 0.98 / 0.95 / 0.89 / 0.89 |  | radar low, 14 km/h toward 133° |
| Sat 1:05 PM | 0.07 | 0.95 / 0.91 / 0.87 / 0.88 |  | radar low, 16 km/h toward 138° |
| Sat 1:10 PM | 0.05 | 0.38 / 0.15 / 0.06 / 0.00 | dry from 1:20 PM | steering low, 78 km/h toward 66° |
| **Sat 1:15 PM** | 0.04 | 0.37 / 0.22 / 0.12 / 0.00 | dry from 1:25 PM | steering low, 78 km/h toward 66° |
| Sat 1:20 PM | 0.03 | 0.33 / 0.18 / 0.07 / 0.00 | dry from 1:30 PM | steering low, 78 km/h toward 66° |
| Sat 1:25 PM | 0.03 | 0.42 / 0.16 / 0.03 / 0.00 | dry from 1:40 PM | steering low, 78 km/h toward 66° |
| **Sat 1:30 PM** | 0.02 | 0.37 / 0.19 / 0.00 / 0.00 | dry from 1:35 PM | steering low, 78 km/h toward 66° |
| Sat 1:35 PM | 0.02 | 0.41 / 0.08 / 0.00 / 0.00 | rain from 1:40 PM | steering low, 78 km/h toward 66° |
| Sat 1:40 PM | 0.02 | 0.21 / 0.08 / 0.00 / 0.00 |  | steering low, 78 km/h toward 66° |
| **Sat 1:45 PM** | 0.03 | 0.01 / 0.04 / 0.29 / 0.68 | rain from 3:00 PM | radar low, 69 km/h toward 14° |
| Sat 1:50 PM | 0.03 | 0.20 / 0.14 / 0.00 / 0.00 |  | steering low, 78 km/h toward 66° |
| Sat 1:55 PM | 0.03 | 0.30 / 0.03 / 0.00 / 0.00 | dry from 2:00 PM | radar low, 81 km/h toward 53° |
| **Sat 2:00 PM** | 0.03 | 0.21 / 0.04 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| Sat 2:05 PM | 0.03 | 0.18 / 0.04 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| Sat 2:10 PM | 0.05 | 0.20 / 0.11 / 0.00 / 0.00 |  | radar low, 84 km/h toward 53° |
| **Sat 2:15 PM** | 0.06 | 0.23 / 0.10 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| Sat 2:20 PM | 0.07 | 0.73 / 0.57 / 0.26 / 0.15 | dry from 3:00 PM | radar low, 12 km/h toward 122° |
| Sat 2:25 PM | 0.06 | 0.73 / 0.65 / 0.41 / 0.20 | dry from 3:20 PM | radar low, 13 km/h toward 128° |
| **Sat 2:30 PM** | 0.04 | 0.55 / 0.53 / 0.41 / 0.30 | dry from 3:20 PM | radar low, 12 km/h toward 122° |
| Sat 2:35 PM | 0.03 | 0.24 / 0.31 / 0.13 / 0.00 |  | radar low, 42 km/h toward 88° |
| Sat 2:40 PM | 0.01 | 0.11 / 0.23 / 0.27 / 0.05 |  | radar low, 31 km/h toward 78° |
| **Sat 2:45 PM** | 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| Sat 2:50 PM | 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| Sat 2:55 PM | 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| **Sat 3:00 PM** | 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |  | steering low, 70 km/h toward 58° |

Observed transitions: arrival: Sat 4:25 AM, Sat 5:35 AM, Sat 8:25 AM, Sat 4:35 PM; cessation: Sat 7:25 AM, Sat 2:40 PM, Sat 5:05 PM; window: Sat 2:45 AM–4:25 AM, Sat 4:40 AM–5:35 AM, Sat 7:25 AM–8:25 AM, Sat 2:40 PM–4:35 PM; intensify: Sat 10:50 AM


---

# Radar and nowcasting research: findings (read-only), decision threshold P >= 0.3

Storms: Nov 13 (464/464 frames, 464 MRMS), Nov 15 (236/236 frames, 236 MRMS), Nov 18 (500/500 frames, 499 MRMS), Nov 24 (128/128 frames, 128 MRMS), Nov 29 (248/248 frames, 247 MRMS), Dec 1 (212/212 frames, 211 MRMS), Dec 3 (200/200 frames, 199 MRMS), Dec 24 (272/272 frames, 272 MRMS), Dec 20 (380/380 frames, 380 MRMS), Dec 26 (344/344 frames, 344 MRMS).

## 1. Skill by actual lead time

Issue times every 5 min through 10 storms. Truth: MRMS at the block, 15-min mean; wet >= 0.02 in/h, heavy >= 0.2 in/h. Radar = the production member set at that lead (yes if >= 50% of 735 members). Persistence = the truth at issue time carried forward. Models = the latest archived hourly forecast issued at or before the issue time, for the clock hour holding the valid time (ensemble: chance of a measurable hour >= 50%; HRRR / NBM: hourly amount >= 0.01"; Rainwatch published = the blend the card used, radar-led for its first two hours). Hourly sources are scored against an instant, which favours sub-hourly sources; section 1b scores everything over clock hours.

### Wet (instant state at the valid time)

| lead (min) | source | n | hits | misses | false alarms | POD | FAR | CSI | Brier |
|---|---|---|---|---|---|---|---|---|---|
| 5 | radar | 2674 | 733 | 154 | 84 | 0.83 | 0.10 | 0.75 | 0.081 |
| 5 | persistence | 2674 | 798 | 89 | 89 | 0.90 | 0.10 | 0.82 | – |
| 5 | ens | 2508 | 775 | 73 | 761 | 0.91 | 0.50 | 0.48 | 0.193 |
| 5 | hrrr | 2362 | 344 | 452 | 295 | 0.43 | 0.46 | 0.32 | – |
| 5 | nbm | 2445 | 721 | 123 | 687 | 0.85 | 0.49 | 0.47 | – |
| 5 | rainwatch | 2508 | 621 | 227 | 291 | 0.73 | 0.32 | 0.55 | 0.155 |
| 15 | radar | 2674 | 658 | 229 | 143 | 0.74 | 0.18 | 0.64 | 0.111 |
| 15 | persistence | 2674 | 668 | 219 | 219 | 0.75 | 0.25 | 0.60 | – |
| 15 | ens | 2508 | 772 | 74 | 760 | 0.91 | 0.50 | 0.48 | 0.193 |
| 15 | hrrr | 2362 | 345 | 448 | 290 | 0.44 | 0.46 | 0.32 | – |
| 15 | nbm | 2445 | 720 | 120 | 694 | 0.86 | 0.49 | 0.47 | – |
| 15 | rainwatch | 2508 | 579 | 267 | 296 | 0.68 | 0.34 | 0.51 | 0.170 |
| 30 | radar | 2674 | 592 | 295 | 160 | 0.67 | 0.21 | 0.57 | 0.134 |
| 30 | persistence | 2674 | 607 | 280 | 280 | 0.68 | 0.32 | 0.52 | – |
| 30 | ens | 2508 | 769 | 74 | 757 | 0.91 | 0.50 | 0.48 | 0.194 |
| 30 | hrrr | 2362 | 340 | 448 | 286 | 0.43 | 0.46 | 0.32 | – |
| 30 | nbm | 2445 | 716 | 119 | 707 | 0.86 | 0.50 | 0.46 | – |
| 30 | rainwatch | 2508 | 528 | 315 | 296 | 0.63 | 0.36 | 0.46 | 0.183 |
| 45 | radar | 2674 | 539 | 348 | 161 | 0.61 | 0.23 | 0.51 | 0.156 |
| 45 | persistence | 2674 | 574 | 313 | 313 | 0.65 | 0.35 | 0.48 | – |
| 45 | ens | 2508 | 766 | 74 | 754 | 0.91 | 0.50 | 0.48 | 0.194 |
| 45 | hrrr | 2362 | 339 | 444 | 278 | 0.43 | 0.45 | 0.32 | – |
| 45 | nbm | 2445 | 716 | 113 | 716 | 0.86 | 0.50 | 0.46 | – |
| 45 | rainwatch | 2508 | 479 | 361 | 299 | 0.57 | 0.38 | 0.42 | 0.195 |
| 60 | radar | 2674 | 490 | 397 | 167 | 0.55 | 0.25 | 0.46 | 0.171 |
| 60 | persistence | 2674 | 544 | 343 | 343 | 0.61 | 0.39 | 0.44 | – |
| 60 | ens | 2508 | 762 | 75 | 756 | 0.91 | 0.50 | 0.48 | 0.195 |
| 60 | hrrr | 2362 | 348 | 440 | 260 | 0.44 | 0.43 | 0.33 | – |
| 60 | nbm | 2445 | 716 | 112 | 715 | 0.86 | 0.50 | 0.46 | – |
| 60 | rainwatch | 2508 | 508 | 329 | 376 | 0.61 | 0.43 | 0.42 | 0.200 |
| 90 | radar | 2674 | 414 | 473 | 170 | 0.47 | 0.29 | 0.39 | 0.206 |
| 90 | persistence | 2674 | 505 | 382 | 382 | 0.57 | 0.43 | 0.40 | – |
| 90 | ens | 2508 | 757 | 74 | 761 | 0.91 | 0.50 | 0.48 | 0.195 |
| 90 | hrrr | 2362 | 355 | 431 | 239 | 0.45 | 0.40 | 0.35 | – |
| 90 | nbm | 2445 | 719 | 102 | 724 | 0.88 | 0.50 | 0.47 | – |
| 90 | rainwatch | 2508 | 643 | 188 | 612 | 0.77 | 0.49 | 0.45 | 0.207 |
| 120 | radar | 2674 | 321 | 566 | 174 | 0.36 | 0.35 | 0.30 | 0.238 |
| 120 | persistence | 2674 | 468 | 419 | 419 | 0.53 | 0.47 | 0.36 | – |
| 120 | ens | 2508 | 753 | 72 | 761 | 0.91 | 0.50 | 0.47 | 0.195 |
| 120 | hrrr | 2362 | 361 | 419 | 244 | 0.46 | 0.40 | 0.35 | – |
| 120 | nbm | 2445 | 723 | 90 | 739 | 0.89 | 0.51 | 0.47 | – |
| 120 | rainwatch | 2508 | 753 | 72 | 752 | 0.91 | 0.50 | 0.48 | 0.203 |

### Heavy (instant state at the valid time)

| lead (min) | source | n | hits | misses | false alarms | POD | FAR | CSI | Brier |
|---|---|---|---|---|---|---|---|---|---|
| 5 | radar | 2674 | 32 | 2 | 206 | 0.94 | 0.87 | 0.13 | 0.040 |
| 5 | persistence | 2674 | 24 | 10 | 10 | 0.71 | 0.29 | 0.55 | – |
| 5 | ens | 2508 | 16 | 9 | 92 | 0.64 | 0.85 | 0.14 | 0.017 |
| 5 | hrrr | 2362 | 3 | 22 | 73 | 0.12 | 0.96 | 0.03 | – |
| 5 | nbm | 2445 | 11 | 14 | 52 | 0.44 | 0.83 | 0.14 | – |
| 5 | rainwatch | 2508 | 15 | 10 | 184 | 0.60 | 0.92 | 0.07 | 0.039 |
| 15 | radar | 2674 | 27 | 7 | 215 | 0.79 | 0.89 | 0.11 | 0.039 |
| 15 | persistence | 2674 | 11 | 23 | 23 | 0.32 | 0.68 | 0.19 | – |
| 15 | ens | 2508 | 16 | 9 | 92 | 0.64 | 0.85 | 0.14 | 0.017 |
| 15 | hrrr | 2362 | 4 | 21 | 66 | 0.16 | 0.94 | 0.04 | – |
| 15 | nbm | 2445 | 11 | 14 | 54 | 0.44 | 0.83 | 0.14 | – |
| 15 | rainwatch | 2508 | 11 | 14 | 167 | 0.44 | 0.94 | 0.06 | 0.037 |
| 30 | radar | 2674 | 22 | 12 | 201 | 0.65 | 0.90 | 0.09 | 0.038 |
| 30 | persistence | 2674 | 8 | 26 | 26 | 0.24 | 0.76 | 0.13 | – |
| 30 | ens | 2508 | 16 | 9 | 92 | 0.64 | 0.85 | 0.14 | 0.017 |
| 30 | hrrr | 2362 | 6 | 19 | 55 | 0.24 | 0.90 | 0.07 | – |
| 30 | nbm | 2445 | 11 | 14 | 57 | 0.44 | 0.84 | 0.13 | – |
| 30 | rainwatch | 2508 | 7 | 18 | 138 | 0.28 | 0.95 | 0.04 | 0.032 |
| 45 | radar | 2674 | 17 | 17 | 184 | 0.50 | 0.92 | 0.08 | 0.034 |
| 45 | persistence | 2674 | 3 | 31 | 31 | 0.09 | 0.91 | 0.05 | – |
| 45 | ens | 2508 | 16 | 9 | 92 | 0.64 | 0.85 | 0.14 | 0.017 |
| 45 | hrrr | 2362 | 6 | 19 | 49 | 0.24 | 0.89 | 0.08 | – |
| 45 | nbm | 2445 | 11 | 14 | 61 | 0.44 | 0.85 | 0.13 | – |
| 45 | rainwatch | 2508 | 2 | 23 | 110 | 0.08 | 0.98 | 0.01 | 0.027 |
| 60 | radar | 2674 | 9 | 25 | 146 | 0.26 | 0.94 | 0.05 | 0.031 |
| 60 | persistence | 2674 | 2 | 32 | 32 | 0.06 | 0.94 | 0.03 | – |
| 60 | ens | 2508 | 16 | 9 | 92 | 0.64 | 0.85 | 0.14 | 0.017 |
| 60 | hrrr | 2362 | 7 | 18 | 66 | 0.28 | 0.90 | 0.08 | – |
| 60 | nbm | 2445 | 9 | 16 | 62 | 0.36 | 0.87 | 0.10 | – |
| 60 | rainwatch | 2508 | 1 | 24 | 103 | 0.04 | 0.99 | 0.01 | 0.025 |
| 90 | radar | 2674 | 2 | 32 | 107 | 0.06 | 0.98 | 0.01 | 0.027 |
| 90 | persistence | 2674 | 3 | 31 | 31 | 0.09 | 0.91 | 0.05 | – |
| 90 | ens | 2508 | 16 | 9 | 92 | 0.64 | 0.85 | 0.14 | 0.017 |
| 90 | hrrr | 2362 | 5 | 19 | 140 | 0.21 | 0.97 | 0.03 | – |
| 90 | nbm | 2445 | 9 | 16 | 46 | 0.36 | 0.84 | 0.13 | – |
| 90 | rainwatch | 2508 | 9 | 16 | 99 | 0.36 | 0.92 | 0.07 | 0.021 |
| 120 | radar | 2674 | 1 | 33 | 76 | 0.03 | 0.99 | 0.01 | 0.022 |
| 120 | persistence | 2674 | 2 | 32 | 32 | 0.06 | 0.94 | 0.03 | – |
| 120 | ens | 2508 | 16 | 9 | 92 | 0.64 | 0.85 | 0.14 | 0.017 |
| 120 | hrrr | 2362 | 6 | 18 | 173 | 0.25 | 0.97 | 0.03 | – |
| 120 | nbm | 2445 | 9 | 16 | 33 | 0.36 | 0.79 | 0.16 | – |
| 120 | rainwatch | 2508 | 16 | 9 | 92 | 0.64 | 0.85 | 0.14 | 0.017 |

### 1b. Measurable rain in a clock hour (>= 0.01", truth = MRMS integrated over the hour)

Lead = minutes from issue to the middle of the hour. Radar: its median member rates integrated over the hour (only where the whole hour is within 120 min).

| lead (min) | source | n | hits | misses | false alarms | POD | FAR | CSI |
|---|---|---|---|---|---|---|---|---|
| ~30 | radar | 654 | 171 | 153 | 7 | 0.53 | 0.04 | 0.52 |
| ~30 | ens | 614 | 260 | 45 | 114 | 0.85 | 0.30 | 0.62 |
| ~30 | hrrr | 578 | 110 | 177 | 42 | 0.38 | 0.28 | 0.33 |
| ~30 | nbm | 599 | 254 | 48 | 99 | 0.84 | 0.28 | 0.63 |
| ~30 | rainwatch | 614 | 143 | 162 | 34 | 0.47 | 0.19 | 0.42 |
| ~60 | radar | 1308 | 293 | 355 | 26 | 0.45 | 0.08 | 0.43 |
| ~60 | ens | 1224 | 516 | 90 | 228 | 0.85 | 0.31 | 0.62 |
| ~60 | hrrr | 1151 | 216 | 354 | 84 | 0.38 | 0.28 | 0.33 |
| ~60 | nbm | 1193 | 504 | 96 | 198 | 0.84 | 0.28 | 0.63 |
| ~60 | rainwatch | 1224 | 288 | 318 | 73 | 0.48 | 0.20 | 0.42 |
| ~90 | radar | 882 | 152 | 280 | 24 | 0.35 | 0.14 | 0.33 |
| ~90 | ens | 827 | 346 | 58 | 155 | 0.86 | 0.31 | 0.62 |
| ~90 | hrrr | 778 | 151 | 235 | 41 | 0.39 | 0.21 | 0.35 |
| ~90 | nbm | 805 | 340 | 60 | 130 | 0.85 | 0.28 | 0.64 |
| ~90 | rainwatch | 827 | 297 | 107 | 108 | 0.74 | 0.27 | 0.58 |

## 2. Transition events and how soon the radar nowcast recognised them

Events from the truth series (15-min mean, wet >= 0.02 in/h): arrival = 30+ min dry then 15+ min wet; cessation = 30+ min wet then 30+ min dry; dry window = a dry spell of 30+ min between wet spells; rapid intensification = from under 0.10 to >= 0.20 in/h within 30 min. A forecast 'predicts' the event if its predicted time is within 15 min of the observed one (arrival: first lead with P(wet) >= 50% while dry now; cessation: first lead after which P(wet) < 50% for 30 min while wet now; intensification: first lead with P(heavy) >= 50%). 'Stable' = every later issue up to the event agreed. Times are frame times; section 3 adds publication latency.

| event | n | recognised (stable) | median lead, stable (min) | recognised at all | median lead, first (min) | never before it happened |
|---|---|---|---|---|---|---|
| arrival | 39 | 21 | 0 | 24 | 30 | 15 |
| cessation | 20 | 18 | 8 | 18 | 42 | 2 |
| intensify | 6 | 5 | 15 | 5 | 15 | 1 |

### Dry windows (usable breaks of 30+ min inside a storm)

For each observed break: the last issue before it began that said 'dry for the next 30 min' starting within 15 min of the break's start, and how long before the break that was.

| storm | break (PST) | length (min) | foreseen | said by (min before) |
|---|---|---|---|---|
| Nov 13 | Fri 1:50 AM–2:25 AM | 35 | yes | 25 |
| Nov 13 | Fri 3:00 AM–4:35 AM | 95 | yes | 40 |
| Nov 13 | Fri 4:55 AM–5:30 AM | 35 | yes | 10 |
| Nov 13 | Fri 5:40 AM–7:55 AM | 135 | yes | 5 |
| Nov 13 | Fri 8:10 AM–9:00 AM | 50 | yes | 15 |
| Nov 13 | Fri 1:10 PM–5:20 PM | 250 | yes | 35 |
| Nov 13 | Fri 5:45 PM–6:15 PM | 30 | yes | 15 |
| Nov 13 | Fri 7:55 PM–9:35 PM | 100 | yes | 10 |
| Nov 13 | Fri 9:50 PM–3:50 AM | 360 | yes | 10 |
| Nov 15 | Sun 7:45 PM–8:25 PM | 40 | no |  |
| Nov 15 | Sun 9:00 PM–9:50 PM | 50 | yes | 60 |
| Nov 18 | Wed 2:05 AM–2:35 AM | 30 | no |  |
| Nov 18 | Wed 6:10 AM–6:55 AM | 45 | yes | 25 |
| Nov 18 | Wed 2:55 PM–3:45 PM | 50 | yes | 60 |
| Nov 18 | Wed 4:20 PM–8:35 PM | 255 | yes | 30 |
| Nov 18 | Wed 10:25 PM–12:55 AM | 150 | yes | 45 |
| Nov 18 | Thu 1:10 AM–1:40 AM | 30 | yes | 5 |
| Nov 18 | Thu 5:00 AM–6:05 AM | 65 | yes | 55 |
| Nov 18 | Thu 6:20 AM–6:55 AM | 35 | yes | 10 |
| Nov 18 | Thu 7:35 AM–11:30 AM | 235 | no |  |
| Nov 18 | Thu 11:45 AM–12:35 PM | 50 | yes | 10 |
| Nov 29 | Sun 8:40 AM–1:50 PM | 310 | no |  |
| Nov 29 | Sun 3:15 PM–4:40 PM | 85 | yes | 55 |
| Nov 29 | Sun 5:45 PM–6:20 PM | 35 | yes | 50 |
| Nov 29 | Sun 6:30 PM–8:35 PM | 125 | no |  |
| Dec 1 | Mon 9:50 PM–10:55 PM | 65 | yes | 15 |
| Dec 3 | Thu 5:20 AM–5:50 AM | 30 | no |  |
| Dec 3 | Thu 11:00 AM–11:40 AM | 40 | yes | 60 |
| Dec 3 | Thu 12:45 PM–1:45 PM | 60 | yes | 45 |
| Dec 24 | Fri 12:30 AM–1:55 AM | 85 | yes | 60 |
| Dec 20 | Sun 7:15 PM–8:20 PM | 65 | yes | 60 |
| Dec 20 | Sun 8:35 PM–10:20 PM | 105 | yes | 10 |
| Dec 20 | Sun 10:45 PM–12:35 AM | 110 | yes | 30 |
| Dec 20 | Mon 12:55 AM–1:30 AM | 35 | yes | 15 |
| Dec 20 | Mon 2:30 AM–3:15 AM | 45 | no |  |
| Dec 20 | Mon 3:25 AM–4:05 AM | 40 | yes | 15 |
| Dec 20 | Mon 5:45 AM–6:20 AM | 35 | yes | 50 |
| Dec 26 | Sat 2:45 AM–4:25 AM | 100 | yes | 5 |
| Dec 26 | Sat 4:40 AM–5:35 AM | 55 | no |  |
| Dec 26 | Sat 7:25 AM–8:25 AM | 60 | no |  |
| Dec 26 | Sat 2:40 PM–4:35 PM | 115 | no |  |

### Rain that was forecast to arrive but did not (or came much later), and all-clear reliability

- Forecasts (any issue) that put rain at the block within 60 min when none came within 15 min of that time and for 30 min after: **20** issue times. In 17 of them a later issue withdrew the arrival before the predicted time.
- All-clears (rain in the last 30 min, forecast dry for the next 60 min): **394** issue times; **214** were premature (rain returned within the hour for at least 10 min, 54%).
  When premature, rain returned after: 0–15 min: 124, 15–30 min: 47, 30–45 min: 42, 45–60 min: 23

## 3. Five- versus fifteen-minute refresh

Publication time of a forecast made from frame t = when the first scheduled run after the frame is available picks it up, plus processing. Measured: IEM N0Q frame published a median -1.3 min after its valid time (n=2984); radar fetched 46 s and the page deployed 78 s after a run starts (median of 25 runs, Dec 27). Runs every 15 min (as now) or every 5 min, at a uniformly random phase. Lead = published time before the observed event (negative = after it).

| event | n | 15-min refresh: median lead (min) | 5-min refresh: median lead (min) | gain (min) | events communicated before they happened: 15 / 5 |
|---|---|---|---|---|---|
| arrival | 39 | -8.0 | -4.5 | 3.5 | 29% / 27% |
| cessation | 20 | 2.9 | 3.6 | 0.7 | 58% / 71% |
| intensify | 6 | 4.7 | 9.5 | 4.8 | 79% / 83% |

Each event is simulated at 20 random run phases; n counts events. The page polls every 5 min while open (and on opening), so a reader sees an update up to 5 min after publication, at either cadence.

IEM N0Q file time minus label time (negative = written before its label): median -1.3 min, 90th percentile -1.2 min, n=2984.

## 4. Dec 26, issue by issue

Truth (MRMS at the block, 15-min mean, in/h) and what each 5-minute issue said: P(wet) at 15/30/60/90 min, the predicted arrival or end, and the motion used. Rows every 15 min are the ones today's cadence could have published (phase :00).

| frame (PST) | truth now | P(wet) +15 / +30 / +60 / +90 | predicts | motion |
|---|---|---|---|---|
| **Sat 9:00 AM** | 0.17 | 1.00 / 0.90 / 0.47 / 0.23 | dry from 10:20 AM | steering low, 70 km/h toward 39° |
| Sat 9:05 AM | 0.15 | 1.00 / 1.00 / 0.99 / 0.94 |  | radar low, 11 km/h toward 99° |
| Sat 9:10 AM | 0.14 | 1.00 / 1.00 / 0.98 / 0.89 |  | radar low, 10 km/h toward 90° |
| **Sat 9:15 AM** | 0.12 | 1.00 / 0.99 / 0.95 / 0.82 |  | radar low, 17 km/h toward 38° |
| Sat 9:20 AM | 0.10 | 0.99 / 0.99 / 0.83 / 0.77 |  | radar low, 55 km/h toward 21° |
| Sat 9:25 AM | 0.08 | 0.93 / 0.92 / 0.80 / 0.59 |  | radar low, 17 km/h toward 38° |
| **Sat 9:30 AM** | 0.07 | 0.69 / 0.72 / 0.62 / 0.52 |  | steering low, 70 km/h toward 39° |
| Sat 9:35 AM | 0.05 | 0.76 / 0.60 / 0.42 / 0.40 |  | radar low, 16 km/h toward 42° |
| Sat 9:40 AM | 0.03 | 0.22 / 0.29 / 0.46 / 0.55 | rain from 10:20 AM | radar low, 16 km/h toward 42° |
| **Sat 9:45 AM** | 0.01 | 0.34 / 0.47 / 0.63 / 0.77 | rain from 10:00 AM | radar low, 17 km/h toward 38° |
| Sat 9:50 AM | 0.02 | 0.39 / 0.57 / 0.87 / 0.90 | rain from 10:00 AM | radar low, 17 km/h toward 38° |
| Sat 9:55 AM | 0.08 | 0.70 / 0.83 / 0.98 / 0.84 |  | radar low, 17 km/h toward 38° |
| **Sat 10:00 AM** | 0.13 | 1.00 / 0.98 / 0.92 / 0.86 |  | radar low, 8 km/h toward 0° |
| Sat 10:05 AM | 0.13 | 1.00 / 0.95 / 0.74 / 0.64 |  | radar low, 17 km/h toward 38° |
| Sat 10:10 AM | 0.07 | 0.92 / 0.84 / 0.76 / 0.79 |  | radar low, 4 km/h toward 67° |
| **Sat 10:15 AM** | 0.03 | 0.54 / 0.70 / 0.86 / 0.96 |  | radar low, 17 km/h toward 38° |
| Sat 10:20 AM | 0.07 | 0.94 / 0.95 / 0.99 / 1.00 |  | radar low, 17 km/h toward 38° |
| Sat 10:25 AM | 0.12 | 1.00 / 0.92 / 0.57 / 0.72 |  | radar high, 81 km/h toward 44° |
| **Sat 10:30 AM** | 0.15 | 1.00 / 0.90 / 0.49 / 0.60 |  | steering low, 74 km/h toward 46° |
| Sat 10:35 AM | 0.15 | 1.00 / 1.00 / 1.00 / 0.75 |  | radar low, 65 km/h toward 5° |
| Sat 10:40 AM | 0.16 | 1.00 / 1.00 / 1.00 / 0.98 |  | radar low, 16 km/h toward 42° |
| **Sat 10:45 AM** | 0.19 | 0.91 / 0.81 / 0.76 / 0.83 |  | steering low, 74 km/h toward 46° |
| Sat 10:50 AM | 0.21 | 1.00 / 1.00 / 0.97 / 0.91 |  | radar low, 21 km/h toward 44° |
| Sat 10:55 AM | 0.22 | 0.92 / 0.94 / 0.86 / 0.31 |  | radar low, 103 km/h toward 17° |
| **Sat 11:00 AM** | 0.19 | 1.00 / 0.97 / 0.97 / 1.00 |  | steering low, 62 km/h toward 33° |
| Sat 11:05 AM | 0.18 | 1.00 / 1.00 / 1.00 / 0.99 |  | radar low, 17 km/h toward 38° |
| Sat 11:10 AM | 0.17 | 0.92 / 0.85 / 0.36 / 0.00 | dry from 12:15 PM | radar low, 54 km/h toward 76° |
| **Sat 11:15 AM** | 0.15 | 1.00 / 1.00 / 1.00 / 1.00 |  | steering low, 62 km/h toward 33° |
| Sat 11:20 AM | 0.15 | 1.00 / 1.00 / 1.00 / 1.00 |  | steering low, 62 km/h toward 33° |
| Sat 11:25 AM | 0.13 | 1.00 / 1.00 / 1.00 / 1.00 |  | steering low, 62 km/h toward 33° |
| **Sat 11:30 AM** | 0.14 | 1.00 / 0.99 / 0.98 / 0.93 |  | radar low, 12 km/h toward 58° |
| Sat 11:35 AM | 0.10 | 0.73 / 0.67 / 0.96 / 0.88 |  | radar low, 89 km/h toward 48° |
| Sat 11:40 AM | 0.09 | 0.55 / 0.33 / 0.20 / 0.00 | dry from 12:30 PM | radar low, 112 km/h toward 61° |
| **Sat 11:45 AM** | 0.07 | 0.84 / 0.88 / 0.99 / 0.67 |  | radar low, 96 km/h toward 48° |
| Sat 11:50 AM | 0.08 | 0.95 / 0.89 / 0.68 / 0.65 |  | radar low, 14 km/h toward 47° |
| Sat 11:55 AM | 0.08 | 0.95 / 0.90 / 0.81 / 0.78 |  | radar low, 19 km/h toward 38° |
| **Sat 12:00 PM** | 0.07 | 1.00 / 1.00 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| Sat 12:05 PM | 0.07 | 0.95 / 1.00 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| Sat 12:10 PM | 0.05 | 0.96 / 0.97 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| **Sat 12:15 PM** | 0.05 | 0.96 / 1.00 / 0.97 / 0.42 |  | radar low, 112 km/h toward 17° |
| Sat 12:20 PM | 0.04 | 0.88 / 0.97 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| Sat 12:25 PM | 0.04 | 0.89 / 0.98 / 1.00 / 1.00 |  | steering low, 71 km/h toward 29° |
| **Sat 12:30 PM** | 0.05 | 0.88 / 0.91 / 0.59 / 0.21 | dry from 1:55 PM | radar low, 25 km/h toward 90° |
| Sat 12:35 PM | 0.07 | 0.91 / 0.83 / 0.54 / 0.23 | dry from 1:55 PM | radar low, 30 km/h toward 96° |
| Sat 12:40 PM | 0.10 | 0.92 / 0.66 / 0.25 / 0.10 | dry from 1:40 PM | radar high, 74 km/h toward 51° |
| **Sat 12:45 PM** | 0.12 | 1.00 / 1.00 / 1.00 / 0.95 |  | steering low, 71 km/h toward 29° |
| Sat 12:50 PM | 0.13 | 1.00 / 1.00 / 1.00 / 0.87 |  | steering low, 71 km/h toward 29° |
| Sat 12:55 PM | 0.12 | 1.00 / 1.00 / 0.98 / 0.89 |  | radar low, 19 km/h toward 29° |
| **Sat 1:00 PM** | 0.10 | 0.98 / 0.95 / 0.89 / 0.89 |  | radar low, 14 km/h toward 133° |
| Sat 1:05 PM | 0.07 | 0.95 / 0.91 / 0.87 / 0.88 |  | radar low, 16 km/h toward 138° |
| Sat 1:10 PM | 0.05 | 0.38 / 0.15 / 0.06 / 0.00 | dry from 1:30 PM | steering low, 78 km/h toward 66° |
| **Sat 1:15 PM** | 0.04 | 0.37 / 0.22 / 0.12 / 0.00 | dry from 1:45 PM | steering low, 78 km/h toward 66° |
| Sat 1:20 PM | 0.03 | 0.33 / 0.18 / 0.07 / 0.00 | dry from 1:45 PM | steering low, 78 km/h toward 66° |
| Sat 1:25 PM | 0.03 | 0.42 / 0.16 / 0.03 / 0.00 | dry from 1:50 PM | steering low, 78 km/h toward 66° |
| **Sat 1:30 PM** | 0.02 | 0.37 / 0.19 / 0.00 / 0.00 | dry from 1:55 PM | steering low, 78 km/h toward 66° |
| Sat 1:35 PM | 0.02 | 0.41 / 0.08 / 0.00 / 0.00 | dry from 1:55 PM | steering low, 78 km/h toward 66° |
| Sat 1:40 PM | 0.02 | 0.21 / 0.08 / 0.00 / 0.00 |  | steering low, 78 km/h toward 66° |
| **Sat 1:45 PM** | 0.03 | 0.01 / 0.04 / 0.29 / 0.68 | rain from 2:50 PM | radar low, 69 km/h toward 14° |
| Sat 1:50 PM | 0.03 | 0.20 / 0.14 / 0.00 / 0.00 |  | steering low, 78 km/h toward 66° |
| Sat 1:55 PM | 0.03 | 0.30 / 0.03 / 0.00 / 0.00 | dry from 2:15 PM | radar low, 81 km/h toward 53° |
| **Sat 2:00 PM** | 0.03 | 0.21 / 0.04 / 0.00 / 0.00 | dry from 2:10 PM | steering low, 70 km/h toward 59° |
| Sat 2:05 PM | 0.03 | 0.18 / 0.04 / 0.00 / 0.00 | dry from 2:10 PM | steering low, 70 km/h toward 59° |
| Sat 2:10 PM | 0.05 | 0.20 / 0.11 / 0.00 / 0.00 |  | radar low, 84 km/h toward 53° |
| **Sat 2:15 PM** | 0.06 | 0.23 / 0.10 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| Sat 2:20 PM | 0.07 | 0.73 / 0.57 / 0.26 / 0.15 | dry from 3:20 PM | radar low, 12 km/h toward 122° |
| Sat 2:25 PM | 0.06 | 0.73 / 0.65 / 0.41 / 0.20 | dry from 3:40 PM | radar low, 13 km/h toward 128° |
| **Sat 2:30 PM** | 0.04 | 0.55 / 0.53 / 0.41 / 0.30 | dry from 3:55 PM | radar low, 12 km/h toward 122° |
| Sat 2:35 PM | 0.03 | 0.24 / 0.31 / 0.13 / 0.00 | rain from 3:05 PM | radar low, 42 km/h toward 88° |
| Sat 2:40 PM | 0.01 | 0.11 / 0.23 / 0.27 / 0.05 | rain from 3:25 PM | radar low, 31 km/h toward 78° |
| **Sat 2:45 PM** | 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| Sat 2:50 PM | 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| Sat 2:55 PM | 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |  | steering low, 70 km/h toward 59° |
| **Sat 3:00 PM** | 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |  | steering low, 70 km/h toward 58° |

Observed transitions: arrival: Sat 4:25 AM, Sat 5:35 AM, Sat 8:25 AM, Sat 4:35 PM; cessation: Sat 7:25 AM, Sat 2:40 PM, Sat 5:05 PM; window: Sat 2:45 AM–4:25 AM, Sat 4:40 AM–5:35 AM, Sat 7:25 AM–8:25 AM, Sat 2:40 PM–4:35 PM; intensify: Sat 10:50 AM

