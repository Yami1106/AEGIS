# AEGIS: Payload-Aware Aerial Manipulation in Wind

**AEGIS** (*Adaptive Estimation and Gust-resilient Integrated Stabilization*) is a physics-based flight controller for a
**drone with a robotic arm** that picks up a parcel of **unknown weight**, carries it through **strong, gusty wind**, and places it
on a target, without shaking the parcel too hard.

**Authors:** [Ashish Sukumar](https://github.com/Yami1106) and [Sahil Gajera](https://github.com/sgajera12)
**Advisor:** Prof. Andre Rosendo
RBE 594 Capstone Project, Robotics Engineering, Worcester Polytechnic Institute, December 2026

📄 [Final report (PDF)](Plots/AEGIS/AEGIS_Final_Report.pdf) · 🎞️ [Final presentation (PDF)](Plots/AEGIS/AEGIS_Final_Presentation.pdf) ·
🎬 [Videos](Videos/) · 🧩 [Code guide](Code/README.md)

<p align="center">
  <img src="Videos/gifs/aegis_delivery.gif" height="400" alt="AEGIS picks up a parcel, carries it through gusts along a zigzag path and places it on a pedestal">
  &nbsp;&nbsp;
  <img src="Plots/AEGIS/figures/render_aegis_title.png" height="400" alt="The simulated aerial manipulator: a quadrotor with a four-joint arm holding a parcel">
</p>
<p align="center"><em>Left: one full AEGIS mission (pick-up → transport through 3.4 m/s RMS gusts → placement), 2.5× speed. The plots
under the view show the parcel's acceleration staying below the 0.5 g limit and the load on the busiest rotor.
Right: the simulated aerial manipulator.</em></p>

> **Simulation only.** Everything here runs in MuJoCo with realistic sensor noise, delay, motor lag, model errors and gusts.
> No hardware flights were done.

---

## Results at a glance

On **1,600 unseen test missions** (parcels of 0.2–0.4 kg, gusts of 2.1–4.1 m/s RMS, straight and zigzag routes), pre-registered and
compared against five families of published controllers, all tuned with the same budget:

| | Delivered | AEGIS lead [95 % CI] |
|---|---|---|
| **AEGIS** | **75.1 %** (1201 / 1600) | — |
| NMPC + disturbance observer, with our mass handling (best competitor) | 62.4 % | **+12.7 points** [10.4, 15.1] |
| L1 adaptive control (tuned) | 55.4 % | **+19.7 points** [17.3, 22.1] |

- AEGIS beat **all 10** competitor configurations (L1, NMPC-DOB, INDI, Neural-Fly, PID+I, each alone and with our mass handling).
- The advantage is largest for **heavy parcels in strong wind**: at 0.4 kg AEGIS delivers 73 % vs 38 % for tuned L1.
- AEGIS also tracks the path most closely: median error **16 cm**, versus 21–30 cm for the competitors.

<p align="center">
  <img src="Plots/AEGIS/figures/fig05_aegis_vs_competitors.png" width="720" alt="Bar chart: delivery rate of AEGIS and ten tuned competitor configurations">
</p>

---

## The problem

Carrying a parcel with an arm-equipped drone in wind is harder than ordinary drone flight:

1. **The parcel's mass is unknown.** The moment it is grasped, the robot's total mass, centre of mass and inertia all change.
2. **The parcel sits on an arm,** so it pulls the centre of mass sideways and turns the drone into a weathervane in wind.
3. **Gusts push and twist the drone.** On this vehicle the rotors can produce very little yaw torque (at most 0.32 N·m), so strong
   gusts can spin it off course.
4. **The parcel must not be shaken.** A mission only counts as *delivered* if the drone finishes, stays within **1 m** of its path,
   and the parcel's acceleration never exceeds **0.5 g for 50 ms**.

The robot: a 1.05 kg quadrotor with a 0.47 kg four-joint arm (1.52 kg total), 10 N per rotor, carrying a 0.2–0.4 kg parcel.

---

## How AEGIS works

<p align="center">
  <img src="Plots/AEGIS/figures/fig01_aegis_architecture.png" width="820" alt="Block diagram of the AEGIS controller">
</p>

Every 2 ms, AEGIS:

| Step | What it does | Why it matters |
|---|---|---|
| **Weighs the parcel** | Fits the parcel's mass from the arm's own joint torques (least squares, 10 Hz, ~96 % accurate). For the first 0.6 s after the grasp it assumes **0.3 kg**, then switches to the measurement. | The controller knows what it is carrying. The 0.3 kg guess keeps the arm in a safe pose during the grasp jolt, and delivered more parcels than even being told the true mass immediately. |
| **Measures the wind** | A momentum observer compares the motion the rotors should have produced with what actually happened; the difference is the wind force. | The drone leans into the wind instead of waiting to be pushed. |
| **Stiffens in gusts** | Raises the attitude-control bandwidth (4–12 rad/s) as the measured gusts get stronger. | Soft and gentle in calm air, firm in strong gusts. This was the largest single effect in our ablations. |
| **Protects the parcel** | Caps sideways acceleration at **0.4 g** while carrying. | Keeps a margin below the 0.5 g limit. |
| **Positions the arm** | Chooses the arm's reach from the measured mass so the centre of mass never shifts more than **6 cm**; heavier parcels are held closer. | Less weathervaning and less rotor load. |
| **Damps the arm** | Sets each joint's damping near-critical (ζ = 0.8) for the inertia it is carrying right now. | The parcel settles after corners instead of swinging. |
| **Turns gradually** *(new)* | Keeps the heading command within **±60°** of the current heading and turns at most **45°/s**. | When a gust spins the drone, it recovers smoothly instead of saturating its tiny yaw authority and losing control. |
| **Allocates yaw last** | The rotors serve roll and pitch first; yaw gets what is left. | Losing roll or pitch crashes the drone; losing a little yaw does not. |

There is **no learning in the control loop**: AEGIS is interpretable, physics-based control. We did try several learning approaches
(see [What did not work](#what-did-not-work)).

---

## See it fly

Every comparison below flies the **same mission** (same wind, parcel and route) side by side, so only the controller differs.
Missions are chosen by fixed rules written in the rendering scripts, not by eye. GIFs are sped up 2.5×; full-resolution videos are in
[`Videos/`](Videos/).

### AEGIS vs tuned L1 adaptive control

<p align="center"><img src="Videos/gifs/aegis_vs_l1.gif" width="760" alt="Side by side: L1 adaptive control vs AEGIS on the same zigzag mission"></p>

Zigzag route, 0.3 kg parcel, 3.4 m/s RMS gusts. **L1 (left)** shakes the parcel past the 0.5 g limit right after the grasp (6.0 s).
**AEGIS (right)** carries it through and delivers. [Full video](Videos/aegis_place_vs_l1.mp4)

### Why gradual turning matters

<p align="center"><img src="Videos/gifs/aegis_vs_no_gradual_turning.gif" width="760" alt="Side by side: AEGIS without gradual turning vs AEGIS"></p>

Straight route, 0.4 kg parcel, 2.8 m/s RMS gusts. **Without gradual turning (left)** the drone fights to get its exact heading back,
runs out of yaw torque, loses heading and leaves the 1 m corridor at 19.5 s. **AEGIS (right)** recovers gradually and delivers.
Across the 1,600 test missions, gradual turning alone added **+6.1 points** of delivery [4.8, 7.4].
[Full video](Videos/aegis_place_vs_v4.mp4)

<p align="center"><img src="Plots/AEGIS/figures/fig15_heading_governor_illustration.png" width="640" alt="How the 60 degree heading governor limits the heading command"></p>

### A sharp corner in the strongest gusts (slow motion)

<p align="center"><img src="Videos/gifs/aegis_corner_slowmo.gif" width="640" alt="AEGIS taking a sharp zigzag corner in 4.1 m/s RMS gusts, slow motion"></p>

Unseen test mission: zigzag route, 0.4 kg parcel, 4.1 m/s RMS gusts, played at 0.5× speed. Orange: the parcel's trail; green: the path.
[Full video (0.25×)](Videos/aegis_zigzag_corner_slowmo_0.25x.mp4)

### An honest failure case

<p align="center"><img src="Videos/gifs/aegis_failure_case.gif" width="760" alt="A mission where both controllers exceed the parcel acceleration limit"></p>

AEGIS does not always succeed. Here (zigzag, 0.4 kg, 2.8 m/s RMS gusts) both versions finish the route, but both exceed the 0.5 g
parcel limit, so neither counts as delivered. [Full video](Videos/aegis_place_failure.mp4)

---

## Where the advantage comes from

<p align="center">
  <img src="Plots/AEGIS/figures/fig09_reliability_vs_mass.png" width="620" alt="Delivery rate versus parcel mass for AEGIS, canonical V4, L1 and NMPC">
</p>

With light parcels (0.2 kg) every competent controller does about equally well. As the parcel gets heavier, the competitors fall off
and AEGIS holds steady, because the problems it was built for (an unknown mass, a shifted centre of mass, a swinging arm) grow with
the parcel.

---

## A fair test

We implemented every competitor ourselves on the same robot, sensors and simulator, so we took care that the comparison is fair:

1. **Equal tuning:** every competitor got 40 parameter settings × 60 practice missions, the same budget AEGIS had. AEGIS was not
   retuned for the test.
2. **Pre-registered:** the code, scoring rules and analysis were frozen and registered (Nov 30, 2026) before any test mission was flown.
3. **Matched missions:** every controller flew the identical wind, parcel, route and sensor noise.
4. **Unseen missions:** 1,600 missions on seeds never used during development.
5. **Statistics:** clustered McNemar tests by seed, seed-bootstrap 95 % confidence intervals, Holm correction for multiple comparisons.

We also checked the result is not an artefact of our scoring rule: AEGIS has the highest delivery rate at every parcel limit from
0.3 g to 1.0 g, and with no parcel limit at all it completes 90.1 % of missions versus 78.1 % for the best competitor.

---

## What did not work

Not every idea panned out. We report these so others do not have to repeat them:

- **Using the arm as a "tail"** to help the drone turn (like a cheetah's tail): no gain, because the drone is limited by rotor thrust,
  not by turning inertia.
- **Reinforcement learning (PPO) on the arm joints:** converged to the same pose our analytical rule already chooses.
- **An RL "shock absorber" that learned the acceleration cap:** no significant gain on fresh seeds; it learned an almost constant cap.
- **Machine-learned mass estimation right after the grasp:** more accurate early on, but fewer deliveries in the full system
  (1,749 vs 1,963 of 2,240), because *when* the controller reacts mattered more than how accurate the estimate was.
- **Active centre-of-mass balancing and a sloshing (moving internal mass) parcel:** no reliable gain.

---

## Relation to prior work

Each building block of AEGIS exists in the literature: joint-torque payload estimation, momentum-based disturbance observers
(Ruggiero et al., 2014), adaptive control gains, centre-of-mass compensation for aerial manipulators, and heading/weather-vane modes in
PX4 and ArduPilot. The closest complete system we found is **FlyAware** (RA-L 2026, tested on hardware), which we did not compare
against directly.

Our contribution is at the **system level**: integrating these mechanisms specifically for aerial parcel transport in wind, adding
gradual heading recovery, and validating the whole system in a pre-registered, equal-budget comparison.

---

## Limitations

- **Simulation only;** no hardware validation.
- **The parcel is an attached mass,** not truly grasped (there is no gripper contact model). The 0.5 g rule stands in for "shaken too
  hard to hold".
- **No advantage for light parcels:** at 0.2 kg AEGIS ties with L1.
- **The strongest gusts remain hard:** at 4.1 m/s RMS AEGIS delivers 44 %.
- **Actuator delay:** with 20 ms of extra motor delay, *every* controller (AEGIS included) delivered 0 of 200 missions.
- **The competitors are our own implementations,** not the original authors' code.
- The 0.2–0.4 kg strong-wind test range was chosen after development, then tested on unseen missions.
- There is no formal stability proof for the full system; the evidence is empirical.

---

## Quick start

Requirements: Python 3 with MuJoCo. The registered results were produced with **Python 3.14.6 + MuJoCo 3.16.0**; other versions run
the same code but can flip a few outcomes through floating-point differences.

```bash
git clone https://github.com/Yami1106/AEGIS.git
cd AEGIS
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux / macOS: source .venv/bin/activate
pip install -r Code/requirements.txt              # exact versions: Code/requirements_aerial_contact.txt

python Code/aegis/run_aegis.py --check            # build AEGIS and verify its configuration (no flight)
python Code/aegis/run_aegis.py                    # fly one AEGIS mission: line, 0.3 kg, 2.76 m/s RMS gusts
python Code/aegis/run_aegis.py --traj zigzag --mass 0.4 --gust 2.5
python Code/aegis/run_aegis.py --controller v4    # same mission without gradual turning
```

Example output:

```
AEGIS | line, 0.3 kg, gust x2.0 (2.76 m/s RMS), seed 350 | completed True | delivered True | tracking RMSE 14.7 cm | peak payload acc 0.27 g | 11 s wall
```

`--gust` is a multiple of 1.38 m/s RMS (the test range is ×1.5 to ×3). The demo refuses the seeds reserved for the registered test.

To reproduce the registered evaluations, figures and statistics, see [`Plots/AEGIS/REPRODUCE.md`](Plots/AEGIS/REPRODUCE.md).
The raw flight logs are not included (about 215,000 files); [`Plots/flight_catalog/`](Plots/flight_catalog/) lists every flight and
how to fly any of them again.

---

## Repository layout

```
Code/                      simulator, robot model, AEGIS controller, competitors, experiment runners, analyses
  aerial_manipulator_custom_legs.xml   MuJoCo model of the quadrotor + 4-joint arm
  aegis/                   AEGIS demo (run_aegis.py), figures, videos, results manifest, report source
  paper/                   experiment harness, registered runners and analyses, competitors (NMPC-DOB, ...), scoring
  README.md                code guide: where each AEGIS component lives
Plots/
  AEGIS/                   final report, final presentation, figures, results manifest, claims audit
  benchmark/, envelope/    registered protocols, results and verification reports
  flight_catalog/          index of every simulated flight
  ...                      results of earlier development stages
Videos/                    full-resolution demonstration videos; gifs/ holds the README animations
```

Where each AEGIS component lives in the code: [`Code/README.md`](Code/README.md).

---

## Citation

If you use this work, please cite:

```bibtex
@techreport{sukumar2026aegis,
  title       = {{AEGIS}: Payload-Aware Aerial Manipulation in Wind},
  author      = {Sukumar, Ashish and Gajera, Sahil},
  institution = {Worcester Polytechnic Institute},
  type        = {RBE 594 Capstone Project Report},
  year        = {2026},
  month       = dec
}
```

## Acknowledgements

We thank **Prof. Andre Rosendo** for his guidance and feedback throughout the project. Simulation uses
[MuJoCo](https://mujoco.org/).

## License

Released under the [MIT License](LICENSE). © 2026 Ashish Sukumar and Sahil Gajera.

<!-- Cups_Y1106 -->
