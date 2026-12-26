# Addendum K power analysis, revision R2 (final cluster-aware claim rules; no flight)

Script `Code/paper/addk_power.py`. Supersedes revision R1 (exact-McNemar power, kept in git history at 52af71d). Inputs: paired development outcomes of the specialised benchmark (seeds 350-354; 200 matched missions per configuration, the K grid of gust levels x1.5-x3 and 0.20-0.40 kg, both paths) and the heading replication counts.

**Every simulated rule is the registered one:** clustered McNemar (Durkalski et al. 2003, one-sided), Holm over the family, and the seed-cluster bootstrap 95 % lower bound > 0. Each simulated K seed cluster (line + zigzag) is one development seed cluster drawn with replacement **jointly** for all configurations, which keeps (i) the within-seed dependence of the two paths, (ii) the paired discordance of each comparison and (iii) the correlation between comparisons that share V4.

## Assumed paired discordance rates (development)

| Comparison | V4-only wins p10 | Competitor-only p01 | Effect | Half effect | Supplementary: exact-McNemar power at N, dev / half (alpha 0.025) |
|---|---|---|---|---|---|
| V4 vs L1 (tuned) | 17.5 % | 5.5 % | +12.0 pp | +6.0 pp | N = 1600: 1.000 / 1.000 |
| V4 vs NMPC + DOB (tuned) + prior03_w | 16.5 % | 9.5 % | +7.0 pp | +3.5 pp | N = 1600: 1.000 / 0.829 |
| V4 vs NMPC + DOB (tuned) | 21.5 % | 7.5 % | +14.0 pp | +7.0 pp | N = 800: 1.000 / 0.988 |
| V4 vs INDI (tuned) | 26.0 % | 7.5 % | +18.5 pp | +9.2 pp | N = 800: 1.000 / 1.000 |
| V4 vs INDI (tuned) + prior03_w | 25.0 % | 7.0 % | +18.0 pp | +9.0 pp | N = 800: 1.000 / 1.000 |
| V4 vs L1 (tuned) + prior03_w | 15.5 % | 7.5 % | +8.0 pp | +4.0 pp | N = 800: 0.997 / 0.715 |
| V4 vs Neural-Fly (tuned) | 26.5 % | 6.0 % | +20.5 pp | +10.2 pp | N = 800: 1.000 / 1.000 |
| V4 vs Neural-Fly (tuned) + prior03_w | 28.5 % | 6.0 % | +22.5 pp | +11.2 pp | N = 800: 1.000 / 1.000 |
| V4 vs PID + I (tuned) | 30.0 % | 2.5 % | +27.5 pp | +13.7 pp | N = 800: 1.000 / 1.000 |
| V4 vs PID + I (tuned) + prior03_w | 28.0 % | 2.5 % | +25.5 pp | +12.8 pp | N = 800: 1.000 / 1.000 |

## F1: HK-A and HK-B jointly (Holm over two, full claim rule; 800 clusters; 2000 studies x 1000 bootstrap resamples)

| Assumed true effects | P(HK-A claimed) | P(HK-B claimed) | P(both) | P(at least one) |
|---|---|---|---|---|
| development effects | 1.000 | 1.000 | 1.000 | 1.000 |
| half the development effects | 1.000 | 0.866 | 0.866 | 1.000 |

## S1: V4 vs the other eight (Holm over eight, full claim rule; 400 clusters each; 1000 studies x 1000 resamples)

| Assumed true effects | P(all eight claimed) | P(at least one) | Per comparison |
|---|---|---|---|
| development effects | 0.998 | 1.000 | NMPC + DOB (tuned) 1.00; INDI (tuned) 1.00; INDI (tuned) + prior03_w 1.00; L1 (tuned) + prior03_w 1.00; Neural-Fly (tuned) 1.00; Neural-Fly (tuned) + prior03_w 1.00; PID + I (tuned) 1.00; PID + I (tuned) + prior03_w 1.00 |
| half the development effects | 0.795 | 1.000 | NMPC + DOB (tuned) 0.99; INDI (tuned) 1.00; INDI (tuned) + prior03_w 1.00; L1 (tuned) + prior03_w 0.80; Neural-Fly (tuned) 1.00; Neural-Fly (tuned) + prior03_w 1.00; PID + I (tuned) 1.00; PID + I (tuned) + prior03_w 1.00 |

## Claim C (C1 + C2 + both C3 non-inferiority gates; Holm over the two comparators; 800 clusters; 400 studies x 400 resamples)

At the development effect only (a 'half effect' is not defined for RMSE distributions). Columns: probability that each condition holds, and that claim C holds.

| Comparator | C1 | C2 | C3 completion | C3 exceedance | Claim C |
|---|---|---|---|---|---|
| L1 (tuned) | 1.000 | 1.000 | 1.000 | 0.990 | 0.990 |
| NMPC + DOB (tuned) + prior03_w | 1.000 | 1.000 | 1.000 | 0.995 | 0.995 |

**Non-inferiority gates when the true difference is exactly 0** (analytic, development cluster variance scaled to 800 clusters; margin 5 pp):

| Comparator | Completion: power (SE) | Exceedance: power (SE) |
|---|---|---|
| L1 (tuned) | 0.995 (1.10 pp) | 0.994 (1.12 pp) |
| NMPC + DOB (tuned) + prior03_w | 1.000 (0.95 pp) | 0.982 (1.23 pp) |

## K9 family F2: HK-G0, V4-G vs canonical V4 (alpha 0.05, full claim rule; 800 clusters; 2000 studies)

The replication's paired outcomes are not available per K cluster, so matched-mission outcomes are simulated from the discordance rates, under two bounding dependence assumptions for the two paths of a seed.

| Assumed true effect | Power, paths independent | Power, paths fully dependent (worst case) |
|---|---|---|
| replication effect (+6.0 pp; 97 : 10 per 1440) | 1.000 | 1.000 |
| half the replication effect | 1.000 | 0.994 |
| first-test gusts-x2 effect (+3.3 pp; 9 : 5 per 120) | 0.973 | 0.788 |
| half the first-test effect | 0.555 | 0.284 |

**K9.5 non-inferiority gates (V4-G vs V4) at a true difference of 0**, unpaired binomial SE at the replication's V4 rates (completion 92 %, exceedances 14 %), conservative for positively correlated pairs: completion 1.000 (independent paths) / 0.961 (fully dependent); exceedance 0.984 / 0.825.

## K9 family F3: V4-G vs L1 (tuned) and vs NMPC + DOB (tuned) + prior03_w (Holm over two)

No development data pair V4-G with the competitors. Under the **no-added-benefit assumption** (V4-G's paired discordance against each competitor equals canonical V4's), F3 has exactly F1's power: 1.00 / 1.00 (vs L1 / vs NMPC) at the development effects and 1.00 / 0.87 at half. No additive gain from the heading recovery is assumed. F4 (the other eight, Holm over eight) likewise equals S1.

## Reading

- **HK-B drives the sample size.** With the final cluster-aware rule, power is 1.00 at the development effect and **0.87 at half the effect** (target 0.80). HK-A: 1.00 / 1.00.
- **90 % power at half the HK-B effect is not reached** within the approved budget; this is stated, not compensated.
- **Meaningful (>= 5 pp)** cannot be reached for HK-B if its true effect is only half the development effect (3.5 pp).
- **HK-G0** is powered at the replication effect and at half of it under either dependence assumption; at half the much weaker first-test effect it is not.
- **Sample size fixed now.** N is never increased, no seed is added, and no hypothesis, comparator, margin or criterion changes after any evaluation result is seen. No early stopping.

<!-- Cups_Y1106 -->
