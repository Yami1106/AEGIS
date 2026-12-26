# AEGIS final deliverables

**AEGIS (Adaptive Estimation and Gust-resilient Integrated Stabilization).** *AEGIS: Payload-Aware Flight Control for Robust Aerial
Transportation in Gusty Environments.* RBE 594 capstone, Ashish Sukumar and Sahil Gajera, December 2026.

AEGIS is the final controller. Internally it is called V4-G, or `wh_gov`: canonical V4 plus gradual heading recovery.
- **Mapping and attribution rules:** `AEGIS_name_mapping.md`.
- **Scope:** every result is from simulation.
- **Main claim:** specialised, for 0.2–0.4 kg parcels in strong gusts. AEGIS is not claimed to be universally superior.

## Headline results

These come from the independent, pre-registered Addendum K: 1,600 matched missions on reserved seeds 24000–24799.

| | Delivered | vs AEGIS [95 % seed-cluster CI] |
|---|---|---|
| **AEGIS** | 1201 / 1600 (75.1 %) | — |
| Canonical V4 (AEGIS without heading governor) | 1104 | −6.1 pp [−7.4, −4.8] |
| NMPC+DOB (tuned) with shared mass handling | 998 | −12.7 pp [−15.1, −10.4] |
| L1 (tuned) | 886 | −19.7 pp [−22.1, −17.3] |

- **Operating envelope:** estimated 90 % delivery up to 2.75 m/s RMS gust [2.64, 2.86].
- **Limitations** (all in `AEGIS_Final_Recommendation_and_Limitations.md`):
  - Addendum J: superiority over NMPC with shared mass handling not established (−0.6 pp [−5.9, +4.6]);
  - AdaptiveQuadBench: the V4 port ranks 6th of 9 (AEGIS was not evaluated there).

## Deliverables

| Deliverable | File |
|---|---|
| Final report (IEEE format, 8 pages) | `AEGIS_Final_Report.pdf` |
| Final presentation (PDF export of the slides; videos are in `../../Videos/`) | `AEGIS_Final_Presentation.pdf` |
| Earlier LaTeX draft of the report (the final PDF was edited on Overleaf) | `../../Code/aegis/report/` |
| Publication figures (PDF + 300 dpi PNG) | `figures/` |
| One-page executive summary | `AEGIS_Executive_Summary.pdf` / `.md` |
| Final controller recommendation and limitations | `AEGIS_Final_Recommendation_and_Limitations.pdf` / `.md` |
| Claim-versus-evidence table | `AEGIS_claims_vs_evidence.md` |
| Claims audit (30 / 30 number checks pass) | `FINAL_CLAIMS_AUDIT.md`, `FINAL_CLAIMS_AUDIT_checks.json` |
| Reproduction guide | `REPRODUCE.md` |

## Supporting files

| File | Contents |
|---|---|
| `AEGIS_results_manifest.md` / `.json` | Authoritative manifest of 18 experiments. Each records: configuration, commit, interpreter, seeds, flights, units, delivery, effect, CI, corrected p, criteria, verdict and source paths. Generated from the result files. |
| `AEGIS_name_mapping.md` | Research names vs implementation identifiers; name-conflict check |
| `data/k_descriptive.json` | Descriptive K statistics from the frozen loader: completion, exceedances, tracking, energy, controller time, per-cell counts |
| `AEGIS_raw_data_index.json` | Raw flight data. Kept outside the repo; folder file counts, bytes and SHA-256 digests. |
| `configs/nmpc_track_setting.json` | Tracking-tuned NMPC setting used in J (local-only file, copied here) |
| `env/` | pip freeze of the archive interpreter and of the AdaptiveQuadBench environments |

## Regenerating everything

Run each script with the aerial-contact interpreter, in this order:

1. `Code/aegis/k_descriptive.py`
2. `results_manifest.py`
3. `figures.py`
4. `diagrams.py`
5. `make_overleaf.py`
6. `slides/build_deck.py`
7. `docs_to_pdf.py`
8. `claims_audit.py`
9. `make_repro_package.py`

All of them read the registered result files and fly nothing.

<!-- Cups_Y1106 -->
