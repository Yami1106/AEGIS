# 3. Development history and the original 83 % result

**Rule for this file:** every number below is a historical result of the stated version, rule and seeds. None of them is an AEGIS
result. AEGIS results come only from experiments that flew AEGIS (heading replication, development; Addendum K9, reserved seeds).

Sources: `VERSION_HISTORY.md` and `ARCHIVE_MANIFEST.json` on branch `versions` (one folder per original branch; tags `archive/<branch>`),
`Plots/benchmark/audit_83_percent.md`, `Plots/benchmark/claims_and_scope.md`, `Plots/armature_damping.md`, `Plots/paper/results.md`,
`Plots/paper/improvements.md`, `Code/paper/PREREGISTRATION.md`.

## 3.1 Evolution (Oct 20 – Dec 1 2026)

| Phase / version | Introduced | Why | Measured improvement (as recorded) | Problems that remained |
|---|---|---|---|---|
| Phase 1 (Oct 20–Nov 1): SE(3) baseline, NMPC studies, Q-learning/SAC side studies (branches `main`, `aerial-manipulator-control`, tags `archive/*`) | 4-link model, lift-off, geometric control, planar NMPC | foundation | geometric 2.43 cm vs NMPC 0.13 cm on random arm motion (`press-wall-task5`) | no payload handling, no wind model |
| Bayesian load estimate (`arm-random-motions`) | momentum-based Bayesian payload estimate | unknown payload | zigzag with unknown 0.4 kg: 22.78 → 2.12 cm | estimate corrupted by wind |
| Analytic weighing (`analytic-vs-bayesian-estimate`, `analytical_method`, Nov 14–18) | closed-form payload mass from joint torques, bench calibration; payload-aware reach, safe grasp, tilt retune | professor's suggestion: analytic ground truth | 96.4 % accuracy (7.6 g RMS) vs Bayesian 88.0 %; 54 of 55 flights ≥ 90 % | crashes with heavy loads in strong wind |
| Arm as a tail (`arm-as-tail`, `arm-as-tail-redesign`) | arm-yaw as a "cheetah tail"; RL on arm joints | yaw authority | tail did not beat the no-arm reference; RL converged to the closed-form posture | **rejected** |
| Wind-aware flight (`arm-as-tail`, Nov 19) | momentum wind observer + wind feed-forward + gust-aware tilt stiffening | heavy-load crashes were wind-blind | heavy loads in gusts 6–8 m/s: 43 → 70 % finished (L1 50 %, INDI 47 %) | parcel protection not measured |
| Armature + inertia-scaled arm damping (`armature-arm-damping`, Nov 19–22) | servo armature model; damping sized from the weighed parcel | arm swing after the grasp | the **83 % vs 53 %** slide (section 3.2) | baselines lacked the damping; small sample; later audited |
| Proof study (`wind-aware-arm-damped`, Nov 19–24) | Neural-Fly baseline; damping for every method; floor rule | fix the slide's asymmetry | same seeds 200–204: ours 73 % vs L1 53 %, INDI 40 %, PID+I 50 %, Neural-Fly 43 % (30 flights each) | small sample |
| Pre-registered study (`paper-validation`, H1, Nov 25) | equal-budget tuning (40 Sobol × 60 flights), fresh seeds 500–519, 120 flights/method, NMPC+DOB added | confirmatory test | finished 87 % vs NMPC+DOB 75 %, L1 52 %, INDI 51 %, PID+I 45 %, Neural-Fly 40 % (McNemar p ≤ 0.0013 vs every method) | **delivered** only 55 % vs NMPC 60 % (not ahead) |
| Addenda A–D (Nov 26) | A delay predictor; B confirmatory vs NMPC+DOB; C wind-aware heading (for every method); D parcel-safe acceleration cap | steady-wind failure; parcel delivery | D (seeds 900–919, every method same 0.25 g cap and heading): finished 100 % vs 84–91 %; delivered 74 % vs NMPC 71 %, L1 70 %, INDI 71 % (H9 not significant, p = 0.66) | delivery advantage not established |
| Addendum E (Nov 26) | PPO arm absorber + learned cap | adaptive parcel protection | H11 failed (p = 0.41) | see `learning_experiments.md` |
| Addendum F → **V4** (Nov 27) | position integral (k_i 4), parcel-only cap (`cap_task`), attitude bandwidth 8.8835 | no-parcel tracking 22.4 → 3.8 cm; agile circle 0 → 57/60; delivery 71.8 → 70.2 % (within margin) | **V4 flight core** | torque weakness on AdaptiveQuadBench |
| V4 + `prior03_w` (Nov 27–28) | temporary 0.3 kg prior + carrying wrist | grasp transient | 1963 vs 1576 of 2240 delivered (weighing only), oracle 1610 | heading loss dominates heavy-parcel failures |
| **Canonical V4 frozen** (`a5c377d`) | — | registered baseline | K: +13.6 pp vs tuned L1, +6.6 pp vs NMPC+shared (reserved seeds) | J: not ahead of NMPC+shared (−0.6 pp) |
| Rejected V4 modifications (Nov 19–30) | W1 whole-body control, V4-P posture, M1–M3, arm-yaw actuation, attitude feed-forward, torque observers, learned mass in the loop | see `failed_approaches.md` | none passed | — |
| **AEGIS** = V4 + `wh_gov` (Nov 30) | 60° heading-reference governor | heading loss = dominant failure (37/58 medium-payload failures) | dev replication +6.04 pp; **K9 reserved seeds +6.1 pp [+4.8, +7.4]** | strong-gust failures remain (44 % at 4.14 m/s) |

## 3.2 The original 83.3 % vs 53.3 % comparison

| Item | Value |
|---|---|
| Where presented | Nov 23 deck, slide 10; earlier showcase deck slide 25; WPI 12-slide deck slide 1 |
| Source commit | `d8db8f2` (Nov 19), `Plots/armature_damping.md`; PID+I added in `1521804` |
| Controllers | **Ours** = wind-aware flight (momentum observer feed-forward + gust-aware tilt) + payload-aware (inertia-scaled) arm damping. **Baselines** = payload-aware flight + L1 adaptive (tuned a 5, w_c 12), + INDI (tuned f_c 3 Hz), + high-integral PID (k_i 0.5) — **without** the arm damping. "Upper bound" = ours told the true wind and mass. Settings tuned on dev seeds 300–309 (ζ 1.0, l1_a 5, l1_wc 12, indi_fc 3, pidi_ki 0.5). |
| Sample | test seeds 200–204, slow line and zigzag, heavy parcels 0.3/0.4/0.5 kg, wind ×2 (gusts up to 6–8 m/s): **30 flights per method** |
| Success criterion then | "finished": no crash = tilt ≤ 100° and ≤ 5 m from the path, over 20 s. Floor contact **not** counted; parcel not scored. |
| Result | ours 25/30 (83.3 %), upper bound 25/30, L1 16/30 (53.3 %), INDI 16/30, PID+I 14/30 (46.7 %); 95 % intervals ≈ 66–93 % vs 36–70 % |
| Reproducibility | all 150 flights re-flown from the exact commits: identical logs (max difference 0.0), identical outcomes (`audit_83_percent.md` §1) |

**Asymmetries identified (audit §3):**
1. Only ours had the arm damping. In the same table ours without wind handling but with damping scored 53 %, and the damping sized for
   the empty gripper scored 87 % (so the payload-aware sizing was not what helped).
2. Floor contact was not a failure: a robot upright on the floor 1.5 m below the path counted as "finished".
3. 30 flights per method; intervals ±15 points.
4. Finishing, not delivering, was reported.
5. NMPC+DOB and Neural-Fly were missing.
6. The "upper bound" is the same controller with perfect information, not a bound on any controller.

**Floor-contact audit (same 30 flights per method; floor contact = CoM below 0.2 m at any time):**

| Method | Slide rule | + no floor contact | + never > 1 m off | Delivered (0.5 g, 50 ms) |
|---|---|---|---|---|
| Ours | 25/30 | **22/30 (73 %)** | 19/30 | 7/30 (23 %) |
| Ours told true wind and mass | 25/30 | 23/30 | 20/30 | 14/30 |
| L1 (no damping) | 16/30 | 15/30 | 10/30 | 4/30 |
| INDI (no damping) | 16/30 | 13/30 | 8/30 | 2/30 |
| PID+I (no damping) | 14/30 | 11/30 | 9/30 | 3/30 |
| L1 + same damping | 18/30 | 16/30 | 11/30 | not recorded |
| INDI + same damping | 13/30 | 12/30 | 10/30 | not recorded |
| PID+I + same damping | 17/30 | 15/30 | 9/30 | not recorded |

With a 0.3 m floor threshold: ours 22, upper bound 23, L1 14, INDI 11, PID+I 11 of 30.

**Why the criteria changed.** Under the strict delivery rule the 83 % result shrinks to 7 of 30 delivered. The rule was therefore
replaced, in stages, by: floor contact counts (paper primary rule) → 1 m corridor → delivery (0.5 g for 50 ms), with equal-budget tuning,
identical arm damping for every method, larger fresh-seed samples, NMPC+DOB and Neural-Fly added, and finally the cluster-aware registered
Addenda J and K. The number was retired in commit `8873e5d` ("Claims sheet: retire the early 83 % vs 53 % armature result").

**How to use it in the report:** as a historical development milestone that motivated the strict evaluation, with its scope (30 flights,
old finish rule, baselines without damping) and the audit table. Never as an AEGIS result.

<!-- Cups_Y1106 -->
