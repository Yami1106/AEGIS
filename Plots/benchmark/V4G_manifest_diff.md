# V4-G manifest and exact difference from canonical V4

**V4-G** = canonical frozen V4 with gradual heading recovery. The implementation keeps its name `wh_gov` (60 deg), unchanged. It is a separate, independently reproducible configuration and is **not** merged into canonical V4.

- Canonical V4 manifest: `addendum_J_v4_manifest.json`, SHA-256 (LF) `b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb` (unchanged).
- V4-G manifest: `V4G_manifest.json`, SHA-256 (LF) `ed16b6697f74845ddf2b50ac774440e9db84983b3e9f40ee29e0a0719ef7d7d1` (written by `Code/paper/v4g_manifest.py`).
- Hook code: `Code/paper/v4i_hooks.py` blob `8e4f29c84247c360e4fcc99557067068706b8793`; harness blob `7e04fc12499826f1457ccf4dbb00c375dc721c44`.

## Exact difference of the runtime settings (`canonical_pert`)

```diff
 definition:  ours + config.json settings['ours'] + experiments.V4_PERT + handling prior03_w   (unchanged)
 config_settings_ours: k_obs 2.8827, wn_gust 8.8835, gust_full 0.0324, zeta 0.8007            (unchanged)
-  "wind_heading": true
+  "v4i": {"wind_heading_r": {"governor_deg": 60.0}}
   every other key (yaw_ti 0.5, acc_cap 3.924 = 0.40 g carrying, att_wn 8.8835, cmd_tau 0, pos_ki 4, cap_task, handling
   {prior 0.3, wrist 0.6, ...}) unchanged
```

## Frozen hook options

| tau (s) | threshold (weight fraction) | rate (deg/s) | hold | hysteresis | governor (deg) |
|---|---|---|---|---|---|
| 1.0 | 0.06 | 45.0 | False | 1.0 | 60.0 |

Rule: target = wrap(psi + clip(wrap(target - psi), -60 deg, +60 deg)) after the wind-aware target is computed; the 45 deg/s rate limit then applies as before; inputs: estimated attitude and observer force only.

## Checks

- All 1600 K9 jobs pass `v4i_manifest.verify` and differ from their canonical-V4 core job **only** by the two lines above (same method, controller parameters and mission fields).
- Replica sanity (`addendum_K9_sanity.json`): the hook with the governor off reproduces two stored canonical-V4 development flights bit for bit, and with the 60 deg governor reproduces two archived replication flights bit for bit.
- Evidence history kept: the first heading-recovery test failed criterion A1 and that verdict is unchanged; the independent development replication passed every criterion.

<!-- Cups_Y1106 -->
