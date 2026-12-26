# 9. Novelty and claims audit

Sources: `Plots/AEGIS/AEGIS_claims_vs_evidence.md`, `Plots/AEGIS/FINAL_CLAIMS_AUDIT.md` (30/30 automated number checks), the literature
check `Plots/benchmark/novelty_matrix.md` (abstract-level reading unless stated), `Plots/benchmark/damping_novelty_review.md`,
`Plots/benchmark/claims_and_scope.md`. Status values: **Supported**, **Partially supported**, **Unsupported**.

## 9.1 Claims table

| # | Proposed claim | Supporting evidence | Source artifact | Status | Recommended defensible wording |
|---|---|---|---|---|---|
| 1 | **Integrated payload-aware control architecture** improves unknown-parcel transport in strong gusts | K: AEGIS 1201/1600 vs ten tuned configurations (+12.7 to +32.8 pp, all Holm-supported); the components are established | `addendum_K_analysis.json` K9 F3/F4; `methodology.md` | **Supported (as an integration result)** | "We integrate established components (geometric control, a momentum observer, gain scheduling, critically damped servos, a reference governor) into a controller for unknown-parcel transport; in a pre-registered simulation evaluation it delivered more 0.2–0.4 kg parcels in strong gusts than all ten tuned configurations we implemented." Do **not** call the components novel. |
| 2 | **Temporary 0.3 kg mass prior** protects the grasp transient | development: 1963 vs 1576 of 2240 (weighing only), oracle 1610; paired decomposition +15–17 pp; light-parcel reach/weighing failures −90 % | `grasp_ml_eval_downstream.md`, report §11 | **Supported (development)**; not separately tested on reserved seeds (it is part of V4/AEGIS) | "In development experiments, a temporary 0.3 kg prior across the grasp delivered 387 more of 2,240 missions than weighing alone, more than giving the controller the true mass." |
| 3 | **Wind-aware heading failure diagnosis**: heading loss is the dominant recoverable failure | heading demand first in 26/45 (V4 audit) and heading loss with yaw saturation in 37/58 medium-payload failures; weathervane moment 0.06 N·m RMS (p90 0.10–0.11) vs yaw room 0.10–0.12 of 0.32 N·m | `V4_failure_mechanisms.md`, `medium_payload_failure_analysis.md`, `extreme_wind_failure_diagnosis.md` | **Supported (development, mechanism-level)**; first-event attribution is not proof of causation in every mission | "A failure audit found heading loss to be the most frequent first failure event in strong gusts (26 of 45; 37 of 58 medium-payload failures)." |
| 4 | **Gradual heading recovery** (60° governor) improves delivery without reducing payload protection | dev replication +6.04 pp [+4.10, +8.06], episodes 1054 → 538; **K9 reserved seeds +6.1 pp [+4.8, +7.4], 109/12, Holm 2.1e-18**, completion +5.5, exceedance −0.6 [−1.8, +0.8] | `heading_replication_results.md`, `addendum_K_analysis.json` K9 | **Supported** | "A memoryless heading-reference governor (a member of the reference-governor family) increased delivery by 6.1 pp on independent missions without a change in payload-threshold exceedances." Claim the *application and validation*, not the governor concept. |
| 5 | **Specialized transportation reliability** (AEGIS leads in its envelope) | K primary as #1; ties at 0.2 kg; ×1 all ≥ 93.5 %; J HJ1b −0.6 pp (canonical V4 vs NMPC+shared, broader); AQB 6th/9 (V4 port) | K, J, AQB files | **Supported within 0.2–0.4 kg, gusts ×1.5–×3; envelope chosen post hoc** | "Within the 0.2–0.4 kg strong-gust envelope (selected after development and validated on reserved seeds)…" Never "best controller" or "state-of-the-art" without scope. |
| 6 | **Operating-envelope characterization** | w90 2.75 [2.64, 2.86] (AEGIS), 2.51 (V4, reproduces development 2.61); observed cells | `addendum_K_analysis.json` D | **Supported as an estimate** | "Estimated 90 % delivery threshold 2.75 m/s RMS gust (model estimate within the tested range, not a guarantee)." AEGIS-vs-V4 envelope improvement is **inconclusive** (different supports). |
| 7 | **Learning improves estimation but not delivery** | HJ4 −65.2 g at 50 ms (registered, pooled calibration); per-prior gain only 5–8 g; downstream 1749 vs 1963 (dev) | `addendum_J_results.json` HJ4; `grasp_ml_eval_*.md` | **Partially supported**: the estimation gain is registered but inflated by the pooled baseline; the "not delivery" part is development evidence | "A physics-informed residual ridge estimated parcel mass more accurately than a pooled-calibration physics estimator at 50–100 ms (registered); feeding faster estimates into the controller reduced delivery in development." |
| 8 | AEGIS beats **state-of-the-art** controllers | beats **our implementations** of L1, INDI, NMPC+DOB, Neural-Fly, PID+I, adapted to our stack | `competitor_fidelity.md` | **Partially supported** | "…against our tuned re-implementations of five published controller families." Not "against the published systems". |
| 9 | Canonical V4 beats NMPC with shared mass handling in broader transport | J HJ1b 609 vs 614, −0.6 pp [−5.9, +4.6] | `addendum_J_results.json` | **Unsupported (inconclusive)** | "Addendum J does not establish superiority over NMPC with shared mass handling in broader conditions." |
| 10 | AEGIS performs well on a general quadrotor benchmark | AQB evaluated the V4 port only: 6th of 9 | `aqb_summary_s2026.json` | **Unsupported for AEGIS** | "The V4 flight core ranked 6th of 9 on AdaptiveQuadBench; AEGIS was not evaluated there." |
| 11 | Inertia-scaled damping is a contribution | formula is textbook critical damping; factorial 625 → 639 of 1200 | `damping_novelty_review.md`, `damping_factorial_dev.md` | **Unsupported as novelty**; supported as an application with small transferable gains (dev) | "An application of standard critical damping." |
| 12 | Robustness to latency | +20 ms actuation latency: all controllers 0/200 | `addendum_J_lat20_note.md` | **Unsupported** (limitation) | State as a limitation. |
| 13 | Payload "slip"/drop prevention | simulator has no grasp contact | `system_parameters.md` §2.7 | **Unsupported as physical** | "payload acceleration threshold exceeded", never "slip". |
| 14 | Hardware readiness | none | — | **Unsupported** | "simulation only". |

## 9.2 What not to claim as an invention
Momentum observers (Ruggiero et al. 2014; Tomić et al. 2017), geometric SE(3) control (Lee et al. 2010), critical damping and its
Routh–Hurwitz analysis, gain scheduling on inertia (cf. FlyAware 2026, abstract-level), acceleration/rate limiting, reference governors
(Garone et al. 2017), joint-torque payload identification (standard for fixed arms; online aerial estimators exist), flatness feed-forward.

## 9.3 Unsupported or mis-scoped claims found in current presentations and reports

| Where | Statement | Problem | Fix |
|---|---|---|---|
| `AEGIS_WPI_12_Slides.pptx` slide 11 (user's deck) and the first WPI 14-slide deck | "vs L1 at 0.20 kg −0.3 pp; at 0.40 kg +25.9 pp" under AEGIS | canonical V4 numbers attributed to AEGIS | label as canonical V4, or use AEGIS descriptive 74 vs 71 % / 73 vs 38 % |
| Conference-deck draft, heading video slide; first placement render | baseline "loses its heading" / "Lost control at 19.5 s" | registered failure was leaving the 1 m corridor | corrected (deck and re-rendered video) |
| LaTeX report §3.3 | both paths "mean speed of 0.75 m/s" | line is 0.25 m/s | correct in the final report |
| LaTeX report Table `tab:j` | INDI completed "--" | value exists (472) | fill in |
| Earlier decks (83 % slide) | "upper bound" | same controller with perfect information, not a bound | "oracle-information variant" |
| Earlier showcase decks | "83 % vs 53 %" presented as a result | retired (30 flights, old rule, asymmetric damping) | historical milestone only, with the audit |
| Any text | "state of the art", "best controller", "AEGIS on AdaptiveQuadBench" | scope | use the defensible wording above |

The automated audit (`FINAL_CLAIMS_AUDIT.md`) found no failed hypothesis reported as supported and no AEGIS performance inferred from
V4-only experiments in the report and final presentation; the items above were found in later decks and in this package's re-checks.

## 9.4 Publication potential (assessment, not a claim)
- **Strengths:** pre-registered, cluster-aware, equal-budget evaluation with complete-system and shared-component comparisons; a
  mechanism-driven, independently validated single change (governor); honest negative results (RL, learned mass in the loop, observers).
- **Weaknesses a reviewer will raise:** simulation only; attached-mass parcel with an acceleration surrogate; competitors are our own
  adaptations inside our stack; envelope chosen post hoc; components individually established; no hardware.
- **Plausible venue type:** an application/systems paper or workshop paper on evaluation methodology for aerial transport, or a short
  letter on heading-reference management for manipulator-carrying quadrotors, after hardware or higher-fidelity validation. A
  top-venue control-theory novelty claim is not supported by this evidence.

<!-- Cups_Y1106 -->
