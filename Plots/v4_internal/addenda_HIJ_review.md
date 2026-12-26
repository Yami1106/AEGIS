# Review of Addenda H, I and J against canonical frozen V4 (2026-11-29)

**Canonical frozen V4** = `ours` + `config.json` (arm zeta 0.8007) + `V4_PERT` + `prior03_w` (0.3 kg prior from 5.0 s to 5.6 s, carrying
wrist +0.6 rad). Interpreter: `aerial-contact` venv (Python 3.14.6, MuJoCo 3.16.0). See `v4_manifest.json`.

No existing protocol was changed. The Addendum J draft (not yet registered) was corrected, with each correction marked **[CORRECTED]**
in `Plots/benchmark/addendum_J_draft.md` on this branch. Addenda H and I are reviewed only; recommendations below.

## Status of the reserved test seeds (archive checked)

| Addendum | Test seeds | Flights on disk | Started? |
|---|---|---|---|
| H, MuJoCo (cells 23000-23029, delivery 1300-1319) | `addh_test` | 0 | no |
| I, damping factorial test (1400-1439) | `damp_factorial/test` | 0 | no |
| J (1600-1639; AQB 2026; grasp 4000-4009) | not defined | 0 | no |

## Addendum H (registered)

- **What it tests:** V5 (V4 + torque observer) against V4, with V4 = `DEPLOYED + ki4 + task` = `V4_PERT`, **without `prior03_w`**.
- **Status:** its development rule selected no V5 (H and H2). The registered text says V5 "is not tested on the fresh seeds, and V4
  remains our controller". The MuJoCo comparison it defines (V5 vs V4 on 23000-23029 / 1300-1319) is therefore moot.
- **What remains:** the AdaptiveQuadBench seed-2026 part (every benchmark controller + ours V1, V4). The port has no arm or parcel
  layer, so `prior03_w` does not apply there and the V4 configuration difference does not affect it.
- **Port defect:** the port lacks V4's yaw-last allocation (Priority 5 of the current request). The registered test fixes "ours V4" as
  the existing port.
- **Recommendation:**
  - Keep Addendum H as registered, as a **component-level** study: its V4 is `V4_PERT`, and its MuJoCo part is cancelled by its own
    rule.
  - Any corrected-port result must be registered separately (or in Addendum J) before seed 2026 is flown. It must not silently replace
    "ours V4".
  - **User decision:** which port flies on seed 2026, with the original 6th-place development result kept either way.

## Addendum I (not yet registered; planned in `damping_factorial_protocol.md`)

- **What it would test:** inertia-scaled vs tuned conventional arm damping, per controller, on 1400-1439.
- Its V4 rows use `V4_PERT` (no `prior03_w`, zeta from the factorial's grid); its baselines use `BASE_PERT` (no shared prior).
- **Nature:** a **component-level** question (the value of a damping family inside each controller). It does not need the canonical
  V4 configuration to be valid.
- **Recommendation:**
  - Register and run it as a component-level study, labelled "V4_PERT configuration, not frozen V4", if it is kept at all.
  - The canonical-V4 comparison against the baselines belongs in Addendum J (HJ1 / HJ3), where V4 is canonical and every baseline gets
    `prior03_w`.
  - Its HJ2 reference in the Addendum J draft should say that it is component-level.
  - **User decision:** run I (component-level) or drop it for time; Addendum J does not depend on it.

## Addendum J (draft): corrections made

1. V4 definition:
   - **0.3 kg** temporary prior, 5.0-5.6 s;
   - **+0.6 rad** carrying wrist (missing before);
   - arm damping zeta **0.8007** (the draft said 1.0, which no V4 flight used);
   - the arm-yaw servo is not in the damping rule.
2. Complete runtime configuration, plus a pointer to the manifest and its automatic check.
3. Exact interpreter and MuJoCo version; another MuJoCo build changes outcomes.
4. Shared baseline handling = full `prior03_w` (prior + wrist).
5. The HJ1 "strongest baseline" justification is marked: its numbers came from configurations without `prior03_w`. **[DECISION]** re-fix
   it from a matched comparison. The envelope study's matched results keep NMPC tracking at 0.2-0.4 kg.
6. Earlier `V4_PERT` experiments are stated to be component-level, not evaluations of frozen V4.

The corrected draft still needs the user's approval and its registration in `PREREGISTRATION.md` before any test flight. That is a
main-session step on `paper-validation`, and it was not done here.

<!-- Cups_Y1106 -->
