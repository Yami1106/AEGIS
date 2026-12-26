# Damping factorial: tuning (seeds 300-309, 200 missions per setting)

Rule: most delivered; then most completed; then lowest median tracking; then the smaller zeta.

| Controller | Family | zeta 0.25 | zeta 0.5 | zeta 0.8 | zeta 1.2 | zeta 2 | zeta 3 | Chosen |
|---|---|---|---|---|---|---|---|---|
| V4 (ours) | conventional | 155 / 183 | 149 / 186 | 138 / 185 | 131 / 183 | 38 / 153 | 76 / 186 | 0.25 |
| V4 (ours) | inertia-scaled | 156 / 185 | 151 / 185 | 150 / 184 | 123 / 174 | 58 / 154 | 68 / 184 | 0.25 |
| Neural-Fly | conventional | 108 / 128 | 111 / 131 | 101 / 131 | 102 / 132 | 28 / 97 | 53 / 126 | 0.5 |
| Neural-Fly | inertia-scaled | 111 / 129 | 111 / 131 | 109 / 131 | 89 / 123 | 41 / 101 | 59 / 122 | 0.5 |
| L1 | conventional | 132 / 150 | 129 / 149 | 122 / 151 | 118 / 150 | 10 / 64 | 27 / 95 | 0.25 |
| L1 | inertia-scaled | 138 / 150 | 131 / 149 | 130 / 152 | 118 / 147 | 16 / 56 | 36 / 95 | 0.25 |
| INDI | conventional | 115 / 138 | 116 / 139 | 111 / 142 | 112 / 145 | 17 / 97 | 61 / 141 | 0.5 |
| INDI | inertia-scaled | 118 / 139 | 114 / 137 | 118 / 142 | 97 / 133 | 29 / 97 | 63 / 137 | 0.8 |
| PID + I | conventional | 96 / 113 | 95 / 115 | 87 / 115 | 85 / 112 | 25 / 84 | 46 / 104 | 0.25 |
| PID + I | inertia-scaled | 99 / 114 | 99 / 115 | 94 / 115 | 76 / 107 | 34 / 84 | 49 / 104 | 0.5 |
| NMPC + DOB | conventional | 37 / 39 | 34 / 39 | 34 / 40 | 35 / 41 | 6 / 29 | 20 / 57 | 0.25 |
| NMPC + DOB | inertia-scaled | 35 / 38 | 37 / 40 | 35 / 40 | 30 / 36 | 10 / 29 | 24 / 50 | 0.5 |

Cells: delivered / completed of 200.
