# Tuning on development seeds 300-309 (wind x2, 0.3-0.5 kg, 60 flights per setting)

Every method is tuned the same way: the setting that finishes the most flights is kept (ties: the first listed).

## zeta

| Setting | Finished |
|---|---|
| damp,zeta=0.5 | 48 of 60 (80 %) |
| damp,zeta=0.7 | 48 of 60 (80 %) |
| damp,zeta=1 | 51 of 60 (85 %) |
| damp,zeta=1.5 | 43 of 60 (72 %) |
| damp,zeta=2 | 44 of 60 (73 %) |

Chosen: **damp,zeta=1** (51 of 60).

## l1

| Setting | Finished |
|---|---|
| l1,a=5,wc=6 | 30 of 60 (50 %) |
| l1,a=5,wc=12 | 31 of 60 (52 %) |
| l1,a=5,wc=25 | 31 of 60 (52 %) |
| l1,a=10,wc=6 | 30 of 60 (50 %) |
| l1,a=10,wc=12 | 30 of 60 (50 %) |
| l1,a=10,wc=25 | 30 of 60 (50 %) |
| l1,a=20,wc=6 | 31 of 60 (52 %) |
| l1,a=20,wc=12 | 27 of 60 (45 %) |
| l1,a=20,wc=25 | 25 of 60 (42 %) |

Chosen: **l1,a=5,wc=12** (31 of 60).

## indi

| Setting | Finished |
|---|---|
| indi,fc=3 | 33 of 60 (55 %) |
| indi,fc=6 | 29 of 60 (48 %) |
| indi,fc=12 | 28 of 60 (47 %) |
| indi,fc=25 | 23 of 60 (38 %) |

Chosen: **indi,fc=3** (33 of 60).

## pidi

| Setting | Finished |
|---|---|
| pidi,ki=0.5 | 31 of 60 (52 %) |
| pidi,ki=1 | 28 of 60 (47 %) |
| pidi,ki=2 | 26 of 60 (43 %) |
| pidi,ki=4 | 27 of 60 (45 %) |
| pidi,ki=8 | 19 of 60 (32 %) |

Chosen: **pidi,ki=0.5** (31 of 60).

