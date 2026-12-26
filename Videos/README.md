# Videos

Rendered from the MuJoCo simulation by `Code/aegis/render_place_videos.py` (full missions with placement) and
`Code/aegis/feedback_snapshots.py` (slow-motion corner). The short GIFs in `gifs/` are sped-up excerpts of these videos, made by
`Code/aegis/make_readme_gifs.py`.

Every mission is chosen by a fixed rule written in the rendering script, not by eye. Two panels play the same mission side by side
(same wind, parcel and route), so only the controller differs. Each badge gives the outcome under the delivery rule: the mission
completes, stays within 1 m of the path, and the parcel's acceleration never exceeds 0.5 g for 50 ms.

| File | Left vs right | Mission | Outcome |
|---|---|---|---|
| `aegis_place_vs_l1.mp4` | tuned L1 adaptive vs AEGIS | development seed 351, zigzag, 0.3 kg, gusts 3.4 m/s RMS | L1 exceeds the parcel limit at 6.0 s; AEGIS delivers |
| `aegis_place_vs_v4.mp4` | AEGIS without gradual turning vs AEGIS | development seed 1100, straight line, 0.4 kg, gusts 2.8 m/s RMS | without gradual turning the drone loses heading and leaves the 1 m corridor at 19.5 s; AEGIS delivers |
| `aegis_place_failure.mp4` | AEGIS without gradual turning vs AEGIS | development seed 363, zigzag, 0.4 kg, gusts 2.8 m/s RMS | **failure case**: both complete, but both exceed the parcel limit |
| `aegis_zigzag_corner_slowmo_0.25x.mp4` | AEGIS only, 0.25x slow motion | test seed 24760, zigzag, 0.4 kg, gusts 4.1 m/s RMS | AEGIS delivers through a sharp corner in the strongest test gusts |

The registered mission is 20 s long. The placement on the destination pedestal after 20 s is added for the demonstration and is not
part of any evaluation. In the simulation the parcel is an attached mass (there is no gripper contact model).

<!-- Cups_Y1106 -->
