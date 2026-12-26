# Operating envelope and thrust equivalence

Seeds 200-209 (200-204 the test seeds; 205-209 new), slow line and zigzag, parcel picked up at 5 s. Settings chosen on development seeds, nothing re-tuned: {
 "zeta": 1.0,
 "l1_a": 5.0,
 "l1_wc": 12.0,
 "indi_fc": 3.0,
 "pidi_ki": 0.5
}. Wind x1 = gust standard deviation 1 m/s.

## Heavy loads (0.3-0.5 kg): flights finished, by wind

| Method | x1 (gusts to ~3.0 m/s) | x1.25 (gusts to ~3.8 m/s) | x1.5 (gusts to ~4.5 m/s) | x1.75 (gusts to ~5.3 m/s) | x2 (gusts to ~6.0 m/s) | x2.5 (gusts to ~7.5 m/s) |
|---|---|---|---|---|---|---|
| L1 adaptive (tuned) | 88 % | 72 % | 72 % | 55 % | 50 % | 40 % |
| INDI (tuned) | 73 % | 58 % | 62 % | 48 % | 52 % | 33 % |
| High-integral PID (tuned) | 88 % | 72 % | 70 % | 60 % | 50 % | 43 % |
| Ours | 95 % | 92 % | 93 % | 85 % | 83 % | 68 % |
| Ours told the true wind and mass | 95 % | 95 % | 93 % | 90 % | 83 % | 72 % |

## Strongest wind each method handles with >= 90 % of flights finished, per load (20 flights per cell)

| Method | 0.1 kg | 0.2 kg | 0.3 kg | 0.4 kg | 0.5 kg |
|---|---|---|---|---|---|
| L1 adaptive (tuned) | x2.5 (~7.5 m/s) | x2 (~6.0 m/s) | x1.25 (~3.8 m/s) | x1 (~3.0 m/s) | below x1 |
| INDI (tuned) | x2 (~6.0 m/s) | x2 (~6.0 m/s) | x1 (~3.0 m/s) | below x1 | below x1 |
| High-integral PID (tuned) | x2.5 (~7.5 m/s) | x2 (~6.0 m/s) | x1.5 (~4.5 m/s) | below x1 | below x1 |
| Ours | x2.5 (~7.5 m/s) | x2.5 (~7.5 m/s) | x2.5 (~7.5 m/s) | x1.5 (~4.5 m/s) | x1 (~3.0 m/s) |
| Ours told the true wind and mass | x2.5 (~7.5 m/s) | x2 (~6.0 m/s) | x2 (~6.0 m/s) | x1.75 (~5.3 m/s) | x1 (~3.0 m/s) |

## Thrust equivalence: wind x2, heavy loads (60 flights per cell)

Ours on the standard 10 N rotors: **50 of 60 (83 %)**.

| Baseline | 10 N | 11 N (+10 %) | 12 N (+20 %) | 13 N (+30 %) | 14 N (+40 %) |
|---|---|---|---|---|---|
| L1 adaptive (tuned) | 30 (50 %) | 35 (58 %) | 35 (58 %) | 40 (67 %) | 44 (73 %) |
| INDI (tuned) | 31 (52 %) | 31 (52 %) | 34 (57 %) | 37 (62 %) | 42 (70 %) |
| High-integral PID (tuned) | 30 (50 %) | 38 (63 %) | 35 (58 %) | 35 (58 %) | 42 (70 %) |

