# Addendum F development results (seeds 21000-21009 benchmark cells, 300-319 delivery mission)

| Variant (on top of the deployed controller) | Delivered (of 400) | Agile circle completed (of 20) | Parcel cells completed (of 20) | No-parcel tracking, median RMSE (cm) | Eligible |
|---|---|---|---|---|---|
| (none: V1) | 288 | 0 | 16 | 28.1 | reference |
| +task | 289 | 19 | 19 | 28.1 | reference |
| +ti0.5+task | 185 | 20 | 16 | 1.6 | no |
| +ti1+task | 242 | 20 | 17 | 2.5 | no |
| +ti2+task | 265 | 20 | 19 | 4.6 | no |
| +ti4+task | 279 | 20 | 18 | 8.3 | no |
| +ki1+task | 289 | 19 | 19 | 10.0 | yes |
| +ki4+task | 290 | 20 | 18 | 4.0 | yes **selected** |

Selected integral: ki4.
