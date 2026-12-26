# Does an off-centre parcel hurt our controller? (feasibility for active payload identification)

V4 (deployed controller + position integral + parcel-only cap), development seeds 300-319, heavy parcels (0.3-0.5 kg), winds x1 and
x2, both paths: 240 missions per row. The parcel is a point mass at the given offset in the gripper frame; the controller is not told
the offset. Delivered = never more than 1 m off, no crash, no floor contact, no parcel slip (0.5 g for 50 ms). Experiment
`experiments.py payload_offset_dev`, option `payload_com`.

| Parcel centre of mass, gripper frame | Delivered (of 240) | Wind x1 / x2 | Parcel slips | Off path or crashed | Tracking (median, cm) |
|---|---|---|---|---|---|
| centred | 191 | 110 / 81 | 28 | 21 | 12.0 |
| x +5 cm (gripper x: forward-and-up at the heavy-parcel carrying pose) | **118** | 75 / 43 | **95** | 27 | 12.4 |
| x -5 cm (backward-and-down) | 198 | 116 / 82 | 21 | 21 | 13.5 |
| y +5 cm (sideways) | 178 | 108 / 70 | 34 | 28 | 13.5 |
| y +10 cm (sideways) | **101** | 68 / 33 | 44 | **95** | 18.5 |
| z +5 cm (gripper z: toward the wrist, closer in) | 208 | 115 / 93 | 14 | 18 | 12.6 |
| z -5 cm (further out from the wrist) | 174 | 104 / 70 | 38 | 28 | 12.2 |

## What this means, together with the observability check (payload_observability.md)

- Frames: gripper x lies in the arm's plane, perpendicular to the gripper (straight up when the arm is held horizontal; forward-and-up,
  about (0.85 forward, 0.53 up), at the heavy-parcel carrying pose, where the arm hangs 32-41 deg from vertical); gripper z points
  back along the arm toward the wrist; y is sideways. (Correction: an earlier version of this table had the two z rows' names swapped
  and called +x "above the grip".)
- An unknown centre-of-mass offset matters: +5 cm along gripper x cuts deliveries from 191 to 118 (mostly slips), 10 cm sideways to
  101 (the drone can no longer hold its roll), and 5 cm further out to 174.
- The offset also biases the existing mass estimate, which assumes the weight sits at the gripper: by +88 to +100 g (+x), -52 to
  -114 g (-x), -63 to -115 g (closer in) and +48 to +63 g (further out); a sideways offset does not bias it.
- The sideways offset is never visible to the joints, only to the drone body's roll response; the in-plane offset needs two hand
  angles (payload_observability.md).
- So identification could help, but only if knowing the offset leads to a better action: for example, rotating the wrist so the
  weight hangs below the grip, compensating the roll moment, or choosing to re-grasp. Development seeds only; no claim yet.
