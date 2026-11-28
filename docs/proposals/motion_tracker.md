# Radar motion tracker: proposal v2 (for review)

**Status:** proposal only. Nothing is implemented and no production change is authorized. The radar input (IEM N0Q mosaic) and the reflectivity conversion (Z = 200R^1.6, 55 dBZ cap) stay as they are, and the current tracker remains the control.

**Evidence:** all from read-only tools on branch `audit-nov24`: `motion_audit`, `frame_dupes`, `motion_replay`, `motion_bench`. Three storms: Nov 15, Nov 18 and Nov 24–25 2026.

**Changes since v1**, following the independent review:

- **R1 is the primary metric.** Its 0.068″ target is provisional.
- **Steering-wind agreement is diagnostic only**, not ground truth and not a required improvement.
- **Confidence is judged against forecast error**, not against a motion proxy.
- **Simple alternatives are benchmarked on identical samples**, and they change the bar a replacement has to clear (section 3).
- **R1 and R2 were checked for comparability.** The v1 conclusion that production processing makes things worse was a sampling artifact, and I've withdrawn it (section 3.4).

---

## 1. Problem

At 11:05 PM on Nov 24, the tracker reported 11 km/h with "high" confidence. In fact every consecutive 5-minute pair of radar frames showed 54–62 km/h. Four defects combine:

1. **The full-span estimate locks onto stationary structure.** In each storm, 35–44 of 53 consecutive pairs show about 0 km/h. About 12–14 of those per storm are near-duplicate frames. In the rest the estimate is zero while the strong echo moves at 27–55 km/h.
2. **Refinement is confined to ±8 pixels around that first guess.** On Nov 24 it stopped at the edge of its window. The true shift was about 40 pixels.
3. **Confidence measures only whether the pairs agree with each other.** It never checks the vector the forecast actually uses.
4. **Near-duplicate frames and stationary echo contaminate the pair statistics.**

## 2. How a tracker is judged

| Metric | Role | Definition |
|---|---|---|
| **R1**: radar-relative rain error | **Primary acceptance metric** | At each 5-minute issue time, the latest frame's rain rate is extrapolated along the method's motion vector for 60 minutes at 9 fixed points: the block, plus 8 points 5 km away at 45° steps. It's compared with the rain the following frames actually observed at those points. Same frames and same Z-R on both sides, so Z-R error cancels. Mean absolute error in inches over wet cases, where forecast or observed is ≥ 0.01″. |
| **R2**: delivered nowcast error | Secondary product metric | Production's delivered median (ensemble of 735 variants) for the next clock hour at the block, against radar-observed. |
| Heavy-hour detection | **Guardrail** | Hits, misses, false alarms and CSI for 60-minute totals ≥ 0.20″ (John's local threshold). |
| Confidence vs R1 error | **Acceptance metric** | R1 error by confidence class. "High" must have lower error than "low". |
| Temporal stability | Diagnostic and guardrail | Share of consecutive issue times where speed jumps by more than 30 km/h or direction by more than 60°. |
| V2: agreement with 0.8 × 700 hPa wind | **Diagnostic only** | Vector difference. An accurate tracker can legitimately disagree with the steering wind. |
| ~~V1: verified vector error~~ | Dropped | Both references I tried (phase correlation of strong echo; cross-correlation with persistent echo removed) report near-zero motion at 62% of Nov 24 times, even though the frames weren't stale. A single vector for the whole box is ambiguous when a band barely moves while cells travel along it. |

Results are always reported **by storm, by lead time (0–15, 15–30, 30–60 min) and by observed intensity (< 0.05″, 0.05–0.20″, ≥ 0.20″ in the 60 minutes)**, never pooled alone.

R1 can't fully separate translation error from storms growing or decaying. Every method is affected equally, because all of them extrapolate the same latest frame.

## 3. Baselines on identical samples

Replay covers each storm's peak 6 hours, plus 6 hours on either side, at every 5-minute issue time.

**Methods**

| Method | Motion used |
|---|---|
| production | the current tracker's vector, unchanged, including its steering fallback |
| persistence | no motion |
| steering | 0.8 × the 700 hPa wind (GFS, Open-Meteo historical forecasts) |
| pair_median | median of the consecutive 5-minute pair vectors the tracker already computes |
| pair_median_mv | the same, ignoring pairs under 3 km/h, when at least 2 moving pairs remain |

### 3.1 Set A: every issue time (651 issue times × 9 points; all four methods on the same samples)

**R1: wet-case mean absolute error (in, lower is better)**

| Method | Nov 15 | Nov 18 | Nov 24 | Pooled | Pooled bias |
|---|---|---|---|---|---|
| production | 0.0507 | 0.1149 | 0.0781 | **0.0853** | −0.014 |
| persistence | 0.0698 | 0.1678 | 0.0919 | 0.1187 | −0.004 |
| **steering** | **0.0460** | **0.0992** | **0.0701** | **0.0750** | −0.032 |
| pair_median | 0.0691 | 0.1435 | 0.0878 | 0.1066 | −0.015 |

**By lead time (pooled)**

| Method | 0–15 min | 15–30 min | 30–60 min |
|---|---|---|---|
| production | 0.0286 | 0.0390 | 0.0662 |
| persistence | 0.0362 | 0.0456 | 0.0802 |
| steering | **0.0252** | **0.0344** | **0.0612** |
| pair_median | 0.0341 | 0.0421 | 0.0737 |

**By observed 60-minute rain (pooled; all cases in each bin)**

| Method | < 0.05″ (n = 3,778) | 0.05–0.20″ (n = 1,198) | ≥ 0.20″ (n = 883) |
|---|---|---|---|
| production | 0.0095 | 0.0741 | 0.1908 |
| persistence | 0.0160 | 0.1121 | 0.2432 |
| steering | **0.0081** | **0.0575** | **0.1766** |
| pair_median | 0.0128 | 0.0977 | 0.2271 |

**Heavy (≥ 0.20″ in 60 min), pooled**

| Method | Hits | Misses | False alarms | CSI |
|---|---|---|---|---|
| production | **620** | 263 | 196 | 0.575 |
| persistence | 468 | 415 | 280 | 0.402 |
| steering | 598 | 285 | **96** | **0.611** |
| pair_median | 471 | 412 | 198 | 0.436 |

### 3.2 Set B: issue times with at least 2 moving pairs (101 × 9; all five methods on the same samples)

| Method | Nov 15 | Nov 18 | Nov 24 | Pooled |
|---|---|---|---|---|
| production | 0.0379 | 0.0731 | **0.1073** | 0.0764 |
| persistence | 0.0438 | 0.1793 | 0.1461 | 0.1388 |
| steering | 0.0375 | **0.0469** | 0.1217 | **0.0715** |
| pair_median | 0.0371 | 0.0530 | 0.1320 | 0.0772 |
| pair_median_mv | **0.0361** | 0.0545 | 0.1244 | 0.0753 |

Set B is a selected subset (about 15% of times), so it isn't directly comparable to Set A.

### 3.3 Confidence vs production's own R1 error (Set A, pooled)

| Confidence | Issue times | Production MAE | Persistence MAE (same samples) |
|---|---|---|---|
| high | 89 | **0.0556** | 0.0715 |
| medium | 16 | 0.1020 | 0.1445 |
| low | 546 | 0.0881 | 0.1233 |
| (steering fallback used) | 210 | 0.1110 | 0.1649 |

### 3.4 R1 and R2 comparability

The two v1 numbers covered different samples (60 minutes from issue at 9 points, versus the next clock hour at the block) and were aggregated differently. On R2's own samples (next clock hour, block only, wet cases):

| Storm | n | Deterministic extrapolation (production vector) | Delivered ensemble median |
|---|---|---|---|
| Nov 15 | 132 | 0.0601 | **0.0545** |
| Nov 18 | 160 | 0.1611 | **0.1469** |
| Nov 24 | 78 | 0.1077 | **0.0906** |
| Pooled | 370 | 0.1138 | **0.1024** |

On identical samples, production's processing (ensemble of positions, timing and intensity, then the median) **reduces** error by about 10%. The v1 statement that the delivered forecast was worse is withdrawn.

## 4. What the baselines mean

1. **Steering-wind extrapolation beats the current tracker.**
   - It's better in every storm, every lead time and every intensity bin: 12% lower pooled R1 error.
   - It has half the heavy-hour false alarms (96 vs 196), at the cost of 22 fewer hits.
   - This is a simple, real-time-available alternative. Production already fetches the 700 hPa wind.
2. **Simply aggregating the pair vectors is not enough.**
   - The pair median is worse than production overall. Most pairs are the zero-locked ones.
   - Ignoring near-zero pairs helps only on the small subset where moving pairs exist.
3. **Steering is not uniformly better.**
   - On Nov 24's moving-pair subset, production beats steering (0.107 vs 0.122).
   - That is the convective case where the cells really did move faster than the band.
   - So a good tracker likely needs radar information, not just the steering wind.
4. **Confidence ranks the right way but is rarely confident.**
   - "High" has the lowest error (0.056 vs 0.088 for "low").
   - But it's assigned only 14% of the time.
5. **The bar for a replacement is the best simple alternative, not production.**
   - The provisional 0.068″ target is 20% below production, and only 9% below steering.

**Caveats.**
- Three storms.
- The steering wind is from GFS historical forecasts at hourly resolution.
- R1 scores radar against radar.
- None of this is gauge verification; that's a separate, closed investigation.

## 5. Candidates

Two are evaluated in the replay harness only, before any shadow deployment.

- **S, simple:** steering-anchored extrapolation. Use 0.8 × the 700 hPa wind. Replace it with the radar-tracked vector only when that vector comes from at least 3 moving, mutually consistent pairs and disagrees with steering by a fixed margin. Two parameters, fixed in advance.
- **F, full (v1's changes A–E):**
  - A. Screen out near-duplicate frames.
  - B. Remove stationary structure before correlating.
  - C. Estimate motion from the median of valid pairs; use the full span only to refine.
  - D. Confidence based on the vector actually used.
  - E. Diagnostics in the output.

F is worth building only if it beats S.

## 6. Acceptance criteria (fixed before any candidate is run)

1. **R1, primary.**
   - Pooled wet-case error at most **0.068″**: 20% below production (0.0853), and also below steering (0.0750).
   - In **every storm**, no worse than the better of production and steering: 0.046 / 0.099 / 0.070.
2. **No tuning to one storm.**
   - Parameters are set once.
   - Leave-one-storm-out: settings chosen on two storms must pass criterion 1 on the third, for all three rotations.
   - Nov 24 is never the tuning target.
3. **Lead time and intensity.** No lead-time bin and no intensity bin worse than production by more than 5%.
4. **Heavy-hour guardrail.** Pooled hits at least 620, false alarms at most 196, CSI at least 0.611 (the best simple alternative).
5. **Confidence.**
   - R1 error for "high" lower than "medium", and "medium" lower than "low", pooled and in each storm that has at least 20 "high" cases.
   - "High" must not be awarded on steering fallback.
6. **Stability guardrail.** No storm with a higher unstable share than production (0.116 / 0.192 / 0.181).
7. **R2 check.** Delivered next-hour error no worse than production's in any storm (0.0545 / 0.1469 / 0.0906).
8. **Isolation.** Radar source and Z-R unchanged; golden-test differences confined to radar-nowcast fields.

Steering agreement (V2) is reported as a diagnostic only.

## 7. Proposed sequence

1. Add candidates S and F to the replay harness, read-only. Report the full tables above for each.
2. If a candidate passes section 6, run it in shadow beside production through the next storms: logged, not used, and scored with the same metrics against live data and the benchmark archive.
3. Decide on replacement only after a shadow period you've reviewed.

**Decisions for John:**

- Approve step 1, read-only.
- Confirm the per-storm rule in criterion 1. The alternative is per-storm no worse than production only, with steering as a pooled-only bar.
