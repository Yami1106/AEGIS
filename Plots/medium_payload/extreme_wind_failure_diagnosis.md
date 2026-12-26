# Why canonical V4 still fails at the strongest gusts (x3)

Existing missions only. No controller change (`v4i_x3med.py`, `v4i_extreme.py`). Gusts x3: about 4.1 m/s RMS wind, drag about 14 % of the
weight.

**Correction (2026-11-29).** The first version of this note analysed 0.4-0.5 kg because instrumented gusts-x3 flights existed only at
those masses. The question was about **0.2-0.4 kg**, where V4 delivers 52 % and competitors 8-14 %. That range is now the primary result
(section 1). The 0.4-0.5 kg analysis is kept as a secondary result (section 2).

## Method (unchanged between sections)

The first failure event and mechanism come from the medium-payload classifier (fixed rule order). The second before it is then examined
with the controller's own quantities:
- **roll / pitch / thrust feasibility:** whether the yaw-last allocator could deliver the commanded thrust and roll / pitch moments;
- **yaw room:** the yaw moment the rotors could still give after roll / pitch;
- **wind yaw moment about the CoM:** the observer force at the body, about the CoM offset;
- the absolute rotor yaw maximum, 0.32 N m;
- acceleration-cap activity.

**Split, decided before counting:**
- **Authority-limited:** roll / pitch / thrust infeasible for > 20 % of the last second; or heading loss with the wind yaw moment above
  the available yaw room for > 50 % of the last second.
- **Limiter-bound:** the acceleration cap active > 50 % of the last second (V4's deliberate trade between correction and the payload
  threshold).
- **Recoverable:** heading lost while the yaw demand was feasible.
- **Unclear:** any other mechanism without saturation.

**Caveat:** the wind moment comes from the controller's own observer, which lags about 0.35 s and smooths peaks. Authority-limited counts
are therefore lower bounds.

## 1. Primary: 0.2-0.4 kg at gusts x3 (envelope Stage M1 missions, seeds 330-334)

**Data.** The 50 envelope Stage M1 V4 missions at gusts x3: masses 0.20 / 0.25 / 0.30 / 0.35 / 0.40 kg (`parcel_mass`; 0.25 and 0.35 kg
reuse the 0.2 and 0.4 kg wind realisations, as the envelope protocol discloses), both paths. They were re-flown with the non-intrusive
instrumentation in the archive interpreter; **all 50 reproduce the stored envelope logs bit for bit.**

**Delivery:** 26 of 50 (52 %); per mass 6 / 6 / 5 / 4 / 5 of 10. Of the 24 failures, 18 were crashes in the stored set.

| Verdict | Failures | Share | Mechanisms |
|---|---|---|---|
| **Recoverable: heading lost with feasible yaw demand** | **9** | **38 %** | heading loss (wind moment above the room < 50 % of the last second) |
| Recoverable / unclear | 5 | 21 % | pickup transient 2, horizontal translation 1, body rotation 1, unresolved 1 |
| **Limiter-bound (acceleration cap)** | **7** | **29 %** | translation with the cap saturated 5, arm-induced with the cap saturated 2 |
| **Authority-limited: wind yaw moment above the yaw room** | **3** | **12.5 %** | heading loss at 5.8-7.9 s (zigzag; 0.20 / 0.25 kg share one wind realisation) |
| Authority-limited: roll / pitch / thrust infeasible | 0 | 0 % | never |

**Recoverable share (0.2-0.4 kg, gusts x3):**
- by better control: **38-58 %** of failures (9 heading + up to 5 unclear);
- by a design trade (the cap, which protects the payload threshold): 29 %;
- authority-limited: at least 12.5 %.

If every control-recoverable failure were recovered, 0.2-0.4 kg delivery at gusts x3 would rise from 52 % to at most 70-80 %. The
cap-bound and authority-limited 20 % would remain.

**Not independent:** pairs of masses share wind realisations, and several failures repeat across the pair (e.g. 0.35 / 0.40 kg line,
seed 330, both cap-bound at 12.04 s).

## 2. Secondary: 0.4-0.5 kg at gusts x3 (instrumented, seeds 300-304 and 315-319)

40 missions, 9 delivered (0.4 kg: 6 of 20), 31 failures.

| Verdict | Failures | Share |
|---|---|---|
| Recoverable: heading lost with feasible yaw demand | 14 | 45 % |
| Recoverable / unclear (body rotation 2, arm 1, horizontal translation 1, mass transition 1) | 5 | 16 % |
| Limiter-bound (acceleration cap) | 10 | 32 % |
| Authority-limited: wind yaw moment above the yaw room | 2 | 6 % |
| Authority-limited: roll / pitch / thrust infeasible | 0 | 0 % |

The wind yaw moment never exceeded the absolute 0.32 N m in either section.

## Interpretation

1. **Physical authority is not the main boundary at gusts x3** for 0.2-0.5 kg parcels.
   - Roll / pitch / thrust stayed feasible in every failure.
   - The wind yaw moment never exceeded the rotors' absolute yaw maximum.
   - It exceeded the available yaw room for most of the final second in 3 of 24 (0.2-0.4 kg) and 2 of 31 (0.4-0.5 kg) failures.
2. **Heading lost while holding it was feasible** is the largest group: 38 % and 45 %. It is the same mechanism as at gusts x2, and the
   target of the gradual-heading-recovery replication.
3. **V4's own acceleration cap (0.40 g)** bounds about 30 %. Recovering those means letting the payload see larger accelerations: a
   design trade, not a free improvement.
4. **No aerodynamic torque on the arm or parcel** exists in this model, so it cannot be the cause.

<!-- Cups_Y1106 -->
