# Learned Model Correction for Aerial Contact Inspection — demo simulation

RBE 594 capstone starter (Sahil Gajera, Ashish Sukumar).

A MuJoCo + Gymnasium + Stable-Baselines3 demo of the proposal's pipeline. A drone with an arm
approaches a wall and presses an NDT probe against it. It then holds a steady normal force with
the probe perpendicular to the wall. An RL policy outputs a model correction
`d_hat = [F_n_hat, tau_pitch_hat]`, not motor commands. The correction is injected into the
controller's prediction model, and the result is compared with a nominal controller and a
disturbance observer (DOB). The same pipeline runs in 2-D, in 3-D, and on the team's own drone
with its 4-DoF arm.

**Start here: open `results/index.html` in a browser.** It has one result video per test case.

![sensor fusion](results/sensor_fusion.png)

---

## 1. The sensor array: "pre-contact sensing head"

Each sensor below is cheap and well known (see our sensor slides). Each one also **fails in a
different distance regime**. Grouped on the probe, they hand off to each other and cover the
whole approach → impact → hold sequence:

```
distance to wall    4 m ............. 5 cm ....... 0 ....... in contact
3-4x ToF (VL53L1X)  |==================|
capacitive (FDC1004)            |=========|
load cell (HX711)                           |=================|
IMU + arm encoders  |================================================|
```

| Part | From our slides | Cost | What it gives alone | Where it fails |
|---|---|---|---|---|
| 3× (2-D) or 4× (3-D) single-point ToF, fanned ±15° | VL53L1X (slide 5) | $12–25 each | distance along each beam | < 4 cm (min range), glass/black, sunlight |
| Capacitive electrode on the tip face | TI FDC1004 (slide 12) | $5–30 | very precise gap in the last 5 cm | > 5 cm, needs calibration per material |
| Load cell behind the tip | load cell + HX711 (slide 16) | $5–20 | contact force | blind before contact, 80 Hz |
| IMU + arm encoders | already on the drone | — | probe orientation | no wall information |
| **Total** | | **≈ $50–150** | | |

**What the group measures that no single part can:**

1. **Continuous gap and closing speed from 4 m down to contact.** A Kalman filter fuses ToF
   (far), capacitive (near) and "load cell > threshold ⇒ gap = 0". Closing speed and
   **time-to-contact** follow from it.
2. **Wall orientation relative to the probe.** A line fit (2-D) or plane fit (3-D, 4-beam
   cross) through the ToF hit points, combined with IMU + encoders, keeps the probe
   perpendicular on tilted and turned walls.
3. **An impact warning *before* the impact.** This is the core argument of the proposal: a DOB
   only reacts after the error appears, while a policy that sees time-to-contact can prepare
   for it.

**Ablations built into the code:**
* `head="single_tof"`: one ToF beam, no capacitive pad. On a tilted wall the probe cannot
  align, so it never gets a valid reading. In 3-D it can crash.
* `obs_set="basic"`: the RL policy does not see the pre-contact features (`rl_basic`,
  `rl3d_basic`).

## 2. Three robots, one task

| variant | robot | arm | inner controller | env class |
|---|---|---|---|---|
| `2d` | H-frame quad, planar (x, z, pitch) | 1-DoF servo arm | model inversion (placeholder for NMPC) | `acrl.env.AerialContactEnv` |
| `3d` | same H-frame quad, free-flying | 1-DoF servo arm | geometric SE(3) + 4-rotor allocation | `acrl.env3d.AerialContactEnv3D` |
| `team` | **team drone** (`team/aerial_manipulator_custom.xml`, 1.05 kg) | **team 4-DoF arm** (yaw, shoulder, elbow, wrist) | **team `SE3Controller`** (`team/quadrotor_sim.py`) at 1 kHz | `acrl.env_team.AerialContactEnvTeam` |

All three share the sensing head, the noise models, the reward, the metrics and the RL
interface. The robots' detailed looks are visual only (no mass, no collisions), so the physics
stays simple.

### How the team files are used

| file | what it is | where it is used now |
|---|---|---|
| `quadrotor_verify_mass_inertia.xml` | bare 1.24 kg quad with ideal wrench actuators (thrust + 3 body moments) | `scripts/verify_models.py` (fall, hover and tracking checks) |
| `quadrotor_test.py` | free-fall / hover-at-m·g sanity test | its checks are re-run headless in `verify_models.py` |
| `quadrotor_sim.py` | Lee et al. SE(3) geometric controller + waypoint / Lissajous tests | `SE3Controller` is imported unmodified as the inner loop of the team robot (`acrl/controllers_team.py`) |
| `quadrotor_pos.py` | earlier version of the same controller, with trajectory markers in the viewer | the marker/trail idea is used in the result videos |
| `aerial_manipulator_custom.xml` | team drone + 4-DoF arm + gripper, torque motors | read by `acrl/team_robot.py` (it stays the source of truth) to build the inspection robot |
| `view_model.py` | opens the custom model in the viewer | unchanged (model path fixed) |

Changes made to the team robot for the inspection task, all in `acrl/team_robot.py`:
* The gripper is replaced by the probe and sensing head, and an NDT payload sits on the forearm.
* Joint torque motors become position servos with the same ±3 N·m limit. A 100 Hz policy
  cannot run a stiff torque PD on such light links.
* **An aft counterweight (0.45 kg) is added.** With the arm held forward, the arm, payload and
  probe need about 1.7 N·m of pitch moment, the 5 N push included. That is right at the team
  file's ±2 N·m limit, and also at what 4 rotors at ±0.1 m can make at hover thrust, so
  nothing is left for control. With the counterweight it needs 0.9 N·m.
  `scripts/verify_models.py` prints this budget. **This is a real design point for the
  hardware.**
* The team `SE3Controller` attitude loop runs at 1 kHz on every physics step, like a real
  flight controller. The team's gains (`k_R` = 0.4, `k_Omega` = 0.15) ring when run at the
  100 Hz RL rate. The gains are scaled per axis by the extra inertia of the arm.

## 3. Results (1 training seed per robot, 20 random episodes per cell)

Success = probe held at 5 N ± 1 N and < 3° tilt for at least 1 s continuously.

| condition | 2-D nominal | 2-D DOB | **2-D RL + array** | 3-D nominal | 3-D DOB | **3-D RL + array** |
|---|---|---|---|---|---|---|
| param_slow (heavy payload) | 55% | 55% | **100%** | 45% | 25% | **95%** |
| param_fast (payload jump) | 95% | 90% | **100%** | 100% | 90% | **100%** |
| nonparam_slow (soft wall) | 60% | 60% | **100%** | 65% | 60% | **100%** |
| nonparam_fast (stiff wall, fast) | 0% | 0% | **100%** | 5% | 0% | **100%** |
| out of distribution | 0% | 0% | **100%** | 0% | 0% | **90%** |

TEAM_RESULTS

The RL policy that cannot see the sensing head (`rl_basic`, `rl3d_basic`) does much worse in
both 2-D and 3-D. Full tables: `results/eval_table*.md`. These numbers come from one training
seed and a hand-tuned DOB, so treat them as a demo, not a final result.

## 4. Result videos

Open **`results/index.html`**. It has one video per test case and per robot: nominal | DOB | RL
side by side, a live force plot, a valid-reading timeline and a closing scorecard.

* Probe tip colour: grey approaching, **red** impact, amber touching, **green** valid reading,
  orange bounced off.
* Red arrow = contact force. Yellow lines = ToF beams. Green target = inspection point.

## 5. Code map

* `acrl/scene.py`: MJCF for the scene and the H-frame robots. `acrl/team_robot.py`: the team robot.
* `acrl/sensors.py`, `acrl/sensors3d.py`: sensor noise, rate, range and dropout models, plus the fusion.
* `acrl/controllers.py`, `controllers3d.py`, `controllers_team.py`: model-based contact
  controllers. **These are placeholders for your CasADi/acados NMPC.** They share the structure
  (prediction model plus additive `d_hat`), so swapping in the NMPC does not change the env or
  the RL code.
* `acrl/env.py`, `env3d.py`, `env_team.py`: Gymnasium envs. Controller modes:
  `nominal | dob | rl | rl+dob`.
* `acrl/viz.py` + `scripts/make_videos.py`: result videos and `results/index.html`.
* Domain randomisation covers payload mass (including sudden changes), wall stiffness and
  damping, approach speed, wall tilt, wall turn (3-D), start heading (3-D) and distance.

The evaluation grid is the 2×2 table from the proposal:

| | parametric (payload) | non-parametric (contact) |
|---|---|---|
| **slow** | `param_slow`: heavy payload | `nonparam_slow`: soft, bouncy wall |
| **fast / sudden** | `param_fast`: payload jumps mid-contact | `nonparam_fast`: stiff wall, fast approach |

Plus `train` (random draws from the training ranges) and `ood` (outside them).

## 6. Setup (Windows)

Create the virtual environment in a short path. Deeply nested paths can exceed Windows'
260-character limit.

```bash
python -m venv ~/.venvs/aerial-contact
```
```bash
~/.venvs/aerial-contact/Scripts/python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
```
```bash
~/.venvs/aerial-contact/Scripts/python -m pip install -r requirements.txt
```

## 7. Run it

Watch a trained robot live in the MuJoCo viewer (2-D, 3-D, team robot):
```bash
~/.venvs/aerial-contact/Scripts/python scripts/demo.py --viewer --methods rl_array
```
```bash
~/.venvs/aerial-contact/Scripts/python scripts/demo.py --viewer --dim 3 --methods rl3d_array
```
```bash
~/.venvs/aerial-contact/Scripts/python scripts/demo.py --viewer --dim 3 --methods rlteam_array
```

Team model checks (fall, hover, SE(3) tracking, moment budget):
```bash
~/.venvs/aerial-contact/Scripts/python scripts/verify_models.py
```

Train (about 15–20 min each). Use `--obs basic` for the ablation:
```bash
~/.venvs/aerial-contact/Scripts/python scripts/train.py --steps 3000000 --obs array --name rl_array
```
```bash
~/.venvs/aerial-contact/Scripts/python scripts/train.py --dim 3 --steps 3000000 --name rl3d_array
```
```bash
~/.venvs/aerial-contact/Scripts/python scripts/train.py --robot team --steps 3000000 --n-envs 16 --name rlteam_array
```

Evaluate (writes `results/eval_table[_3d|_team].md`):
```bash
~/.venvs/aerial-contact/Scripts/python scripts/evaluate.py --episodes 20
```
```bash
~/.venvs/aerial-contact/Scripts/python scripts/evaluate.py --dim 3 --episodes 20
```
```bash
~/.venvs/aerial-contact/Scripts/python scripts/evaluate.py --robot team --episodes 20
```

All result videos plus `results/index.html`:
```bash
~/.venvs/aerial-contact/Scripts/python scripts/make_videos.py
```

## 8. Suggested next steps

1. **NMPC.** Replace the placeholder controllers with an acados OCP that uses the same
   prediction model, and pass `d_hat` in as an OCP parameter. acados is much easier under
   **WSL2/Ubuntu** than native Windows.
2. **Use the team arm's redundancy.** The shoulder and elbow are currently held fixed. They could
   act as a compliant wrist during impact (lower servo stiffness), or be given to the RL action.
3. **Bench-test the sensing head.** Put 4× VL53L1X, an FDC1004 with a copper pad, and a load
   cell on a rail. Replace the numbers in `SensorConfig` with measured ones.
4. **Statistics.** At least 3 training seeds per method and ≥ 30 episodes per cell, reported as
   mean ± CI.

## Known simplifications

* Wrench-actuated team drone: thrust and moments are applied directly, with no per-rotor
  saturation. The H-frame 3-D robot models 4 rotors.
* MuJoCo soft contact. The effective stiffness is about 4.4 × |solref[0]| (measured, see
  `SOLREF_TO_STIFFNESS`).
* Sensor noise numbers are datasheet-level guesses.
* The DOB fades its normal-axis estimate during contact, and it is only hand-tuned. Tune it
  fairly before drawing conclusions: a weak baseline makes RL look better than it is.
