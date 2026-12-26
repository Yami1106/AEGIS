# Medium-payload (0.2-0.4 kg) consolidated development results: full frozen V4 vs competitors

**Selection disclosure.** The 0.2-0.4 kg range was chosen *after* seeing development results: V4 delivered 39 of 40 at 0.3 kg in gusts x2 on seeds 310-314. 0.3 kg is also V4's initial mass assumption. The envelope stages (M1, M2) therefore use development seeds 330-334, which played no part in that observation. Nothing here is a fresh-seed result.

**Configuration.** Full canonical V4 = `ours` + `config.json` + `V4_PERT` + `prior03_w` (0.3 kg prior, carrying wrist 0.6 rad, zeta 0.8007). All 440 V4 files match `v4_manifest.json` (`v4i_manifest.verify`). Interpreter: the aerial-contact venv, MuJoCo 3.16.0; stored and re-flown logs agree exactly.

**Comparison types:**
- **Complete system:** each competitor in its frozen configuration (`BASE_PERT`: wind-aware heading, heading integral, 0.25 g cap); NMPC uses its tracking setting.
- **Shared component:** the same competitors + V4's mission layer `prior03_w`.
- The two types are always reported separately.

## 1. Matched-comparison check of the headline M2 result (V4 +25.8 pp over NMPC tracking)

In all 120 M2 mission pairs (V4, NMPC tracking, NMPC tracking + `prior03_w`):
- the mission key is identical: path, parcel mass, seed and condition;
- the stored condition perturbations are identical: offset direction, torque, steady wind, motor errors;
- the logged true-wind sequence is identical (difference 0.0).

Rows are aligned by mission before the exact McNemar test, and the bootstrap resamples whole flight seeds. Result: V4 97 vs NMPC tracking 66 of 120; paired +37 / -6, McNemar p = 1.6e-6; +25.8 pp [95 % CI +15.8, +35.0]. **Verified as a properly matched, paired comparison.**

## 2. Delivered per mass

### Stage M1: mass x wind, centred parcel (seeds 330-334; 10 missions per mass and wind level)

### M1, gusts x0 (gust RMS 0.0 m/s, 95th pct 0.0 m/s, drag 0.00 N = 0 % of weight)

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Total |
|---|---|---|---|---|---|---|
| V4 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 50/50 |
| NMPC tracking | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 50/50 |
| L1 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 50/50 |
| INDI | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 50/50 |
| NMPC tracking + prior03_w | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 50/50 |
| L1 + prior03_w | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 50/50 |
| INDI + prior03_w | 10/10 | 10/10 | 10/10 | 10/10 | 9/10 | 49/50 |

### M1, gusts x1 (gust RMS 1.4 m/s, 95th pct 2.3 m/s, drag 0.79 N = 4 % of weight)

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Total |
|---|---|---|---|---|---|---|
| V4 | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 50/50 |
| NMPC tracking | 10/10 | 10/10 | 10/10 | 9/10 | 10/10 | 49/50 |
| L1 | 10/10 | 10/10 | 10/10 | 10/10 | 8/10 | 48/50 |
| INDI | 10/10 | 10/10 | 10/10 | 8/10 | 8/10 | 46/50 |
| NMPC tracking + prior03_w | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 50/50 |
| L1 + prior03_w | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 | 50/50 |
| INDI + prior03_w | 10/10 | 10/10 | 10/10 | 10/10 | 8/10 | 48/50 |

### M1, gusts x2 (gust RMS 2.8 m/s, 95th pct 4.6 m/s, drag 1.65 N = 9 % of weight)

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Total |
|---|---|---|---|---|---|---|
| V4 | 9/10 | 9/10 | 9/10 | 8/10 | 8/10 | 43/50 |
| NMPC tracking | 10/10 | 9/10 | 8/10 | 5/10 | 5/10 | 37/50 |
| L1 | 7/10 | 8/10 | 6/10 | 7/10 | 4/10 | 32/50 |
| INDI | 7/10 | 7/10 | 5/10 | 5/10 | 5/10 | 29/50 |
| NMPC tracking + prior03_w | 10/10 | 10/10 | 7/10 | 6/10 | 6/10 | 39/50 |
| L1 + prior03_w | 9/10 | 8/10 | 6/10 | 5/10 | 6/10 | 34/50 |
| INDI + prior03_w | 9/10 | 8/10 | 6/10 | 6/10 | 5/10 | 34/50 |

### M1, gusts x3 (gust RMS 4.1 m/s, 95th pct 6.9 m/s, drag 2.56 N = 14 % of weight)

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Total |
|---|---|---|---|---|---|---|
| V4 | 6/10 | 6/10 | 5/10 | 4/10 | 5/10 | 26/50 |
| NMPC tracking | 3/10 | 1/10 | 0/10 | 1/10 | 0/10 | 5/50 |
| L1 | 3/10 | 2/10 | 0/10 | 1/10 | 1/10 | 7/50 |
| INDI | 2/10 | 1/10 | 0/10 | 0/10 | 1/10 | 4/50 |
| NMPC tracking + prior03_w | 3/10 | 1/10 | 1/10 | 2/10 | 1/10 | 8/50 |
| L1 + prior03_w | 3/10 | 2/10 | 1/10 | 1/10 | 1/10 | 8/50 |
| INDI + prior03_w | 2/10 | 1/10 | 0/10 | 0/10 | 0/10 | 3/50 |

### M1, pooled over the four wind levels

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Total |
|---|---|---|---|---|---|---|
| V4 | 35/40 | 35/40 | 34/40 | 32/40 | 33/40 | 169/200 |
| NMPC tracking | 33/40 | 30/40 | 28/40 | 25/40 | 25/40 | 141/200 |
| L1 | 30/40 | 30/40 | 26/40 | 28/40 | 23/40 | 137/200 |
| INDI | 29/40 | 28/40 | 25/40 | 23/40 | 24/40 | 129/200 |
| NMPC tracking + prior03_w | 33/40 | 31/40 | 28/40 | 28/40 | 27/40 | 147/200 |
| L1 + prior03_w | 32/40 | 30/40 | 27/40 | 26/40 | 27/40 | 142/200 |
| INDI + prior03_w | 31/40 | 29/40 | 26/40 | 26/40 | 22/40 | 134/200 |

### Stage M2, offset, gusts x2

| Configuration | 0.2 kg | 0.3 kg | 0.4 kg | Total |
|---|---|---|---|---|
| V4 | 10/10 | 9/10 | 9/10 | 28/30 |
| NMPC tracking | 9/10 | 5/10 | 4/10 | 18/30 |
| L1 | 6/10 | 3/10 | 3/10 | 12/30 |
| INDI | 6/10 | 3/10 | 1/10 | 10/30 |
| NMPC tracking + prior03_w | 10/10 | 6/10 | 5/10 | 21/30 |
| L1 + prior03_w | 8/10 | 6/10 | 3/10 | 17/30 |
| INDI + prior03_w | 7/10 | 4/10 | 3/10 | 14/30 |

### Stage M2, force, gusts x2

| Configuration | 0.2 kg | 0.3 kg | 0.4 kg | Total |
|---|---|---|---|---|
| V4 | 9/10 | 9/10 | 5/10 | 23/30 |
| NMPC tracking | 7/10 | 5/10 | 2/10 | 14/30 |
| L1 | 7/10 | 5/10 | 2/10 | 14/30 |
| INDI | 6/10 | 4/10 | 2/10 | 12/30 |
| NMPC tracking + prior03_w | 7/10 | 4/10 | 2/10 | 13/30 |
| L1 + prior03_w | 7/10 | 5/10 | 2/10 | 14/30 |
| INDI + prior03_w | 7/10 | 4/10 | 2/10 | 13/30 |

### Stage M2, torque, gusts x2

| Configuration | 0.2 kg | 0.3 kg | 0.4 kg | Total |
|---|---|---|---|---|
| V4 | 8/10 | 8/10 | 8/10 | 24/30 |
| NMPC tracking | 7/10 | 6/10 | 6/10 | 19/30 |
| L1 | 7/10 | 4/10 | 4/10 | 15/30 |
| INDI | 6/10 | 5/10 | 4/10 | 15/30 |
| NMPC tracking + prior03_w | 9/10 | 6/10 | 6/10 | 21/30 |
| L1 + prior03_w | 8/10 | 6/10 | 4/10 | 18/30 |
| INDI + prior03_w | 8/10 | 5/10 | 4/10 | 17/30 |

### Stage M2, combined, gusts x2

| Configuration | 0.2 kg | 0.3 kg | 0.4 kg | Total |
|---|---|---|---|---|
| V4 | 7/10 | 7/10 | 8/10 | 22/30 |
| NMPC tracking | 6/10 | 5/10 | 4/10 | 15/30 |
| L1 | 6/10 | 4/10 | 3/10 | 13/30 |
| INDI | 4/10 | 4/10 | 1/10 | 9/30 |
| NMPC tracking + prior03_w | 8/10 | 7/10 | 5/10 | 20/30 |
| L1 + prior03_w | 9/10 | 5/10 | 4/10 | 18/30 |
| INDI + prior03_w | 6/10 | 3/10 | 4/10 | 13/30 |

### M2 pooled over its four conditions

| Configuration | 0.2 kg | 0.3 kg | 0.4 kg | Total |
|---|---|---|---|---|
| V4 | 34/40 | 33/40 | 30/40 | 97/120 |
| NMPC tracking | 29/40 | 21/40 | 16/40 | 66/120 |
| L1 | 26/40 | 16/40 | 12/40 | 54/120 |
| INDI | 22/40 | 16/40 | 8/40 | 46/120 |
| NMPC tracking + prior03_w | 34/40 | 23/40 | 18/40 | 75/120 |
| L1 + prior03_w | 32/40 | 22/40 | 13/40 | 67/120 |
| INDI + prior03_w | 28/40 | 16/40 | 13/40 | 57/120 |

### E3: damping-factorial missions with Neural-Fly and PID + I (seeds 310-319, nominal, gusts x1 + x2; 40 missions per mass)

Complete system = conventional damping at each controller's tuned zeta; shared damping = inertia-scaled damping. Geometric control: no transport-mission data exist (only in the general benchmark cells), so it is not listed.

| Configuration | 0.2 kg | 0.3 kg | 0.4 kg | Total |
|---|---|---|---|---|
| V4 (full) | 38/40 | 39/40 | 38/40 | 115/120 |
| L1 | 36/40 | 34/40 | 25/40 | 95/120 |
| INDI | 36/40 | 33/40 | 27/40 | 96/120 |
| Neural-Fly | 30/40 | 27/40 | 25/40 | 82/120 |
| PID + I | 24/40 | 22/40 | 22/40 | 68/120 |
| NMPC frozen | 11/40 | 8/40 | 8/40 | 27/120 |
| NMPC tracking (own zeta) | 40/40 | 38/40 | 32/40 | 110/120 |
| L1 (inertia-scaled damping) | 36/40 | 34/40 | 26/40 | 96/120 |
| INDI (inertia-scaled damping) | 36/40 | 33/40 | 29/40 | 98/120 |
| Neural-Fly (inertia-scaled damping) | 30/40 | 27/40 | 25/40 | 82/120 |
| PID + I (inertia-scaled damping) | 23/40 | 22/40 | 23/40 | 68/120 |
| NMPC frozen (inertia-scaled damping) | 11/40 | 7/40 | 8/40 | 26/120 |

### E2: handling-evaluation missions (seeds 310-319; 7 offsets x gusts x1 / x2 / 2 m/s headwind / 2 m/s crosswind; 560 per mass)

| Configuration | 0.2 kg | 0.3 kg | 0.4 kg |
|---|---|---|---|
| V4 (full) | 528/560 | 529/560 | 498/560 |
| L1 + prior03_w | 455/560 | not flown | not flown |
| INDI + prior03_w | 448/560 | not flown | not flown |

## 3. Paired V4 vs competitors per mass (M1 pooled over winds; complete system and shared component separately)

#### 0.2 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 35 of 40 | 36 | 1 | 10.3 | 26 | - | - | - | - |
| NMPC tracking | 33 of 40 | 34 | 1 | 29.0 | 8 | +4 / -2 | 0.688 | 0.688 | +5.0 [-7.5, +15.0] |
| L1 | 30 of 40 | 31 | 1 | 16.3 | 16 | +5 / -0 | 0.0625 | 0.125 | +12.5 [+2.5, +22.5] |
| INDI | 29 of 40 | 29 | 0 | 17.0 | 17 | +6 / -0 | 0.0312 | 0.0938 | +15.0 [+5.0, +25.0] |

#### 0.2 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 35 of 40 | 36 | 1 | 10.3 | 26 | - | - | - | - |
| NMPC tracking + prior03_w | 33 of 40 | 35 | 2 | 27.2 | 6 | +4 / -2 | 0.688 | 0.75 | +5.0 [-7.5, +15.0] |
| L1 + prior03_w | 32 of 40 | 32 | 0 | 16.2 | 16 | +4 / -1 | 0.375 | 0.75 | +7.5 [-2.5, +17.5] |
| INDI + prior03_w | 31 of 40 | 31 | 0 | 16.9 | 18 | +5 / -1 | 0.219 | 0.656 | +10.0 [+0.0, +20.0] |

#### 0.25 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 35 of 40 | 36 | 1 | 10.3 | 26 | - | - | - | - |
| NMPC tracking | 30 of 40 | 32 | 2 | 29.4 | 7 | +6 / -1 | 0.125 | 0.125 | +12.5 [+0.0, +25.0] |
| L1 | 30 of 40 | 31 | 1 | 17.5 | 15 | +5 / -0 | 0.0625 | 0.125 | +12.5 [+2.5, +22.5] |
| INDI | 28 of 40 | 28 | 0 | 18.4 | 17 | +7 / -0 | 0.0156 | 0.0469 | +17.5 [+7.5, +27.5] |

#### 0.25 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 35 of 40 | 36 | 1 | 10.3 | 26 | - | - | - | - |
| NMPC tracking + prior03_w | 31 of 40 | 33 | 2 | 27.1 | 6 | +6 / -2 | 0.289 | 0.289 | +10.0 [-2.5, +22.5] |
| L1 + prior03_w | 30 of 40 | 30 | 0 | 16.5 | 15 | +5 / -0 | 0.0625 | 0.125 | +12.5 [+5.0, +20.0] |
| INDI + prior03_w | 29 of 40 | 29 | 0 | 17.7 | 17 | +6 / -0 | 0.0312 | 0.0938 | +15.0 [+7.5, +22.5] |

#### 0.3 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 34 of 40 | 38 | 4 | 12.0 | 29 | - | - | - | - |
| NMPC tracking | 28 of 40 | 29 | 1 | 25.3 | 6 | +6 / -0 | 0.0312 | 0.0312 | +15.0 [+5.0, +25.0] |
| L1 | 26 of 40 | 26 | 0 | 14.6 | 15 | +8 / -0 | 0.00781 | 0.0156 | +20.0 [+7.5, +32.5] |
| INDI | 25 of 40 | 26 | 1 | 17.1 | 13 | +9 / -0 | 0.00391 | 0.0117 | +22.5 [+12.5, +32.5] |

#### 0.3 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 34 of 40 | 38 | 4 | 12.0 | 29 | - | - | - | - |
| NMPC tracking + prior03_w | 28 of 40 | 29 | 1 | 24.0 | 6 | +6 / -0 | 0.0312 | 0.0312 | +15.0 [+7.5, +22.5] |
| L1 + prior03_w | 27 of 40 | 27 | 0 | 14.3 | 17 | +7 / -0 | 0.0156 | 0.0312 | +17.5 [+7.5, +27.5] |
| INDI + prior03_w | 26 of 40 | 26 | 0 | 16.6 | 13 | +8 / -0 | 0.00781 | 0.0234 | +20.0 [+7.5, +32.5] |

#### 0.35 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 32 of 40 | 35 | 3 | 10.8 | 29 | - | - | - | - |
| NMPC tracking | 25 of 40 | 29 | 4 | 23.4 | 11 | +7 / -0 | 0.0156 | 0.0312 | +17.5 [+5.0, +30.0] |
| L1 | 28 of 40 | 29 | 1 | 15.8 | 17 | +5 / -1 | 0.219 | 0.219 | +10.0 [+0.0, +20.0] |
| INDI | 23 of 40 | 24 | 1 | 18.3 | 14 | +9 / -0 | 0.00391 | 0.0117 | +22.5 [+15.0, +30.0] |

#### 0.35 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 32 of 40 | 35 | 3 | 10.8 | 29 | - | - | - | - |
| NMPC tracking + prior03_w | 28 of 40 | 31 | 3 | 24.4 | 12 | +5 / -1 | 0.219 | 0.219 | +10.0 [-2.5, +22.5] |
| L1 + prior03_w | 26 of 40 | 27 | 1 | 13.3 | 15 | +6 / -0 | 0.0312 | 0.0938 | +15.0 [+5.0, +25.0] |
| INDI + prior03_w | 26 of 40 | 27 | 1 | 18.0 | 15 | +6 / -0 | 0.0312 | 0.0938 | +15.0 [+7.5, +22.5] |

#### 0.4 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 33 of 40 | 34 | 1 | 10.9 | 28 | - | - | - | - |
| NMPC tracking | 25 of 40 | 28 | 3 | 23.4 | 11 | +9 / -1 | 0.0215 | 0.0215 | +20.0 [+7.5, +30.0] |
| L1 | 23 of 40 | 25 | 2 | 13.7 | 14 | +10 / -0 | 0.00195 | 0.00586 | +25.0 [+12.5, +37.5] |
| INDI | 24 of 40 | 24 | 0 | 18.8 | 13 | +9 / -0 | 0.00391 | 0.00781 | +22.5 [+15.0, +30.0] |

#### 0.4 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 33 of 40 | 34 | 1 | 10.9 | 28 | - | - | - | - |
| NMPC tracking + prior03_w | 27 of 40 | 28 | 1 | 23.3 | 11 | +7 / -1 | 0.0703 | 0.0703 | +15.0 [+2.5, +27.5] |
| L1 + prior03_w | 27 of 40 | 27 | 0 | 15.1 | 16 | +6 / -0 | 0.0312 | 0.0625 | +15.0 [+7.5, +22.5] |
| INDI + prior03_w | 22 of 40 | 22 | 0 | 18.0 | 13 | +11 / -0 | 0.000977 | 0.00293 | +27.5 [+20.0, +35.0] |

## 4. Unfavourable and out-of-range findings (kept)

- **Calm and gusts x1:** no delivery advantage. Every competent controller delivers about 100 % at 0.2-0.4 kg (M1 x1: V4 50, NMPC 49, L1 48, INDI 46 of 50; with `prior03_w` 48-50).
- **Gusts x2 alone:** the advantage over NMPC tracking is not significant (+12 pp [-2, +24]; with `prior03_w` +8 [-4, +20]). Only x3 is decisively in V4's favour.
- **0.2 kg:** NMPC tracking + `prior03_w` ties V4 in M2 (34 vs 34), and NMPC tracking ties or beats V4 in the nominal E3 missions (40 vs 38 of 40).
- **Persistent torque and combined (M2):** V4's lead over the shared-component competitors is not significant on its own.
- **Outside the range** (E1, seeds 310-314, gusts x2 with disturbances): V4 delivers 21 of 40 at 0.1 kg and 15 of 40 at 0.5 kg. It leads the competitors there too (NMPC 7 / 10), but its absolute reliability is low.
- **AdaptiveQuadBench** (general quadrotor tracking, development seed 7): V4 ranks **6th of 9** (mean rank 5.38; INDI 2.19). V4 is not a general-purpose best tracker.
- **No universal-superiority claim is made.**

<!-- Cups_Y1106 -->
