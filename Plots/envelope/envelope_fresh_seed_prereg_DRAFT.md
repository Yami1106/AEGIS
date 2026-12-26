# DRAFT: fresh-seed validation of V4's operating envelope (NOT pre-registered, NOT executed)

**Status.** This is a draft written after the development envelope study (`envelope_report.md`). It becomes binding only when the
user approves it and it is committed to `Code/paper/PREREGISTRATION.md`, before any flight. No seed listed here has been flown. Runs
must not compete with the final pre-registered evaluation; it goes first.

## Hypotheses

**HE1 (primary).** For parcels of 0.20-0.40 kg in strong and extreme gusts (x2 and x3), full frozen V4 delivers more missions than
NMPC tracking (complete system). One-sided exact McNemar on paired missions, alpha 0.05.

**HE2 (primary, fairness).** The same comparison against NMPC tracking given V4's mission layer (`prior03_w`). Holm correction over
HE1 and HE2.

**Secondary** (Holm within the family, reported in full whatever the outcome):
- the same against L1, INDI, L1 + `prior03_w` and INDI + `prior03_w`;
- the per-gust-level differences (x2, x3);
- the disturbance conditions (offset 4 cm, external force, external torque, combined; gusts x2; 0.2 / 0.3 / 0.4 kg);
- the calm and x1 levels, where no advantage is expected (the claim does not cover them).

## Design

**Seeds.** 24000-24019. Checked unused (not in code and not on disk under `Capstone_local_files/paper`), and distinct from every
listed held-out set: AQB 2026; MuJoCo 23000-23029, 1300-1319, 1600-1639, 1400-1439; grasp 4000-4009.

**Primary missions:** 20 seeds x line and zigzag x 0.20 / 0.25 / 0.30 / 0.35 / 0.40 kg x gusts x2 and x3 = 400 per configuration.

**Secondary disturbance missions:** 20 seeds x 2 paths x 0.2 / 0.3 / 0.4 kg x 4 conditions = 480 per configuration.

**Configurations, exactly as in the development study:**
- V4, verified against `v4_manifest.json` before launch;
- NMPC tracking, L1 and INDI, complete system (`BASE_PERT`, frozen settings);
- the same three + `prior03_w`.

No configuration is tuned further.

**Size and cost:**
- primary core (V4 and both NMPC arms): 1200 flights;
- all seven configurations, primary: 2800 flights;
- with the disturbance set: 6160 flights.

Recommended if time is short: the primary core first, then the remaining arms.

**Interpreter.** The aerial-contact venv (`C:/Users/Yami/.venvs/aerial-contact/Scripts/python.exe`, MuJoCo 3.16.0), the same as all
stored results.

## Scoring and analysis (unchanged)

- **Delivered:** completed, never more than 1 m from the path, and payload acceleration never above 0.5 g for 50 ms.
- **Statistics:** paired exact McNemar; cluster bootstrap with cluster = flight seed (seed x path x load key), 95 % CI.
- **Also reported:** completion, threshold exceedances, tracking RMSE, path end, rotor saturation, energy and duration, and curves of
  delivery vs mass and vs wind.

## Stopping and reporting

- Every flight is reported; there is no early stopping.
- A failed hypothesis is reported as such. The light and heavy results of the full benchmark remain part of the record.

<!-- Cups_Y1106 -->
