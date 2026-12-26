# Work before AEGIS: summary

`Capstone_local_files/_archive_previous_work/` (1.1 GB of checkpoints, videos and logs) was reduced to this page on 2026-12-25. The source is in
`previous_work_src/`. The later branches are in `VERSION_HISTORY.md` on branch `versions`.

| Work | Idea | Result | Fate |
|---|---|---|---|
| Learned model correction for contact inspection (`acrl/`, `scripts/`, `team/`) | A drone presses a probe on a wall. An RL policy corrects the controller's force model, using a cheap sensor head (time-of-flight, capacitive pad, load cell) that sees the wall before contact | With the sensor head, RL succeeded in 90 to 100 % of episodes in every condition of `eval_table*.md`; without it, in 0 to 55 %. The normal controller and a disturbance observer ranged from 0 to 100 %. One training seed, 20 episodes per cell | Dropped when the project moved to carrying parcels |
| SAC force tracking and Task 5 (`sac_checkpoints_2026-11-01`, `task5_training_2026-11-03`) | Three seeds each of an RL model correction | Best checkpoints and results are on branch `versions` (`press-wall-task5`, `reading-quality-rl`, `arm-random-motions`) | Not adopted |
| Arm as a tail, ideal simulator and slalom RL (`arm_as_tail_*`) | Swing the arm to help the drone turn or brake | Did not beat the drone without an arm; two later attempts reached the same answer | Rejected |
| RL arm posture (`rl_arm_policies/`) | RL moves all four arm joints during wind-aware flight | Learned nearly the same posture as the closed-form rule (`eval_dev.json`) | Rejected |

To run the wall-contact demo again, install `previous_work_src/requirements.txt` and follow `previous_work_src/ORIGINAL_README.md`. Its trained
policies were not kept, so they must be trained again and will differ slightly.

<!-- Cups_Y1106 -->
