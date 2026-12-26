# Tuning with the arm damping on (development seeds 300-309, wind x2, 0.3-0.5 kg, 60 flights per setting)

The setting that finishes the most flights is kept (ties: the first listed). Ours keeps its settings.

## nf

| Setting | Finished |
|---|---|
| nf,q=1,ks=0 | 36 of 60 (60 %) |
| nf,q=1,ks=1 | 29 of 60 (48 %) |
| nf,q=10,ks=0 | 34 of 60 (57 %) |
| nf,q=10,ks=1 | 25 of 60 (42 %) |
| nf,q=100,ks=0 | 39 of 60 (65 %) |
| nf,q=100,ks=1 | 18 of 60 (30 %) |
| nf,q=1000,ks=0 | 37 of 60 (62 %) |
| nf,q=1000,ks=1 | 4 of 60 (7 %) |

Chosen: **nf,q=100,ks=0** (39 of 60).

## l1

| Setting | Finished |
|---|---|
| l1,a=5,wc=6 | 33 of 60 (55 %) |
| l1,a=5,wc=12 | 32 of 60 (53 %) |
| l1,a=5,wc=25 | 35 of 60 (58 %) |
| l1,a=10,wc=6 | 34 of 60 (57 %) |
| l1,a=10,wc=12 | 30 of 60 (50 %) |
| l1,a=10,wc=25 | 33 of 60 (55 %) |
| l1,a=20,wc=6 | 31 of 60 (52 %) |
| l1,a=20,wc=12 | 34 of 60 (57 %) |
| l1,a=20,wc=25 | 34 of 60 (57 %) |

Chosen: **l1,a=5,wc=25** (35 of 60).

## indi

| Setting | Finished |
|---|---|
| indi,fc=3 | 35 of 60 (58 %) |
| indi,fc=6 | 34 of 60 (57 %) |
| indi,fc=12 | 29 of 60 (48 %) |
| indi,fc=25 | 31 of 60 (52 %) |

Chosen: **indi,fc=3** (35 of 60).

## pidi

| Setting | Finished |
|---|---|
| pidi,ki=0.5 | 35 of 60 (58 %) |
| pidi,ki=1 | 31 of 60 (52 %) |
| pidi,ki=2 | 31 of 60 (52 %) |
| pidi,ki=4 | 26 of 60 (43 %) |
| pidi,ki=8 | 22 of 60 (37 %) |

Chosen: **pidi,ki=0.5** (35 of 60).

