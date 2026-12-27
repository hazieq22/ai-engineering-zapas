# Model Selection Decision Record (MSDR)

**Project:** Sales Forecasting and Restocking Decision Support for Retail Store

**Course:** SAIA3113 AI Engineering, Topic 5 Lab

**Version:** 1.0 | **Date:** 15 December 2026 | **Owner:** Hazieq Aiman Bin Hamizi (A24AI0033)

**Decision:** PROVISIONAL. Candidate A (LightGBM) is selected for further development. Candidate C (rule-based baseline) is kept as the fallback.

Labels used in this record: **Observed** means measured in this run. **Inferred risk** means a risk reasoned from evidence but not measured. **N.V.** means not verified. **Not Tested** means the candidate was not run.

---

## 1. Decision context and traceability

The task is to forecast the total sales of each store–product pair over the next 3 weeks. Three weeks is the period that one order must cover: an order arrives after 2 weeks, and the next order is placed 1 week later. The forecast is later used to suggest how much stock to order.

The decision is traced to these requirements in `docs/week2_requirements_vn2.md`.

| ID | Requirement used in this decision | How it is used here |
|---|---|---|
| FR1 | The system shall forecast sales for each store–product pair over the order period. | Hard filter H2 and the task definition (3-week total) |
| FR2 | The system shall not treat out-of-stock weeks as demand. | Hard filter H2 and the training and scoring rules |
| NFR1 | WAPE shall be 50% or lower on held-out weeks. | Acceptance threshold |
| NFR3 | A full forecast run for all pairs shall take 60 seconds or less. | Hard filter H4 |
| NFR4 | Re-running the pipeline shall give the same output. | Fixed seed and manifest hash check |
| RAI2 | The WAPE gap between StoreFormat 1 and StoreFormat 2 shall be 10 points or lower. | Supplementary check |

**Topic 5 acceptance rule (set before the run):** a candidate is acceptable if its WAPE is 50% or lower **and** it beats the rule-based baseline (Candidate C).

**Architecture.** Raw VN2 files go into the Topic 3 pipeline (`notebooks/week3_pipeline_vn2.ipynb`), which writes one prepared table. The forecasting model reads that table, produces a 3-week forecast per pair, and passes it to the restocking step. This record covers only the forecasting model.

**Audited input.** `data/processed/vn2_prepared.csv` (98,835 rows, 599 pairs, 165 weeks) with manifest `data/week3_vn2_manifest.json`. The evaluation notebook checks the file hash against the manifest before use (Observed: PASS).

**Topic 4 gate.** GO WITH CONDITIONS (`docs/week4_data_quality_report_vn2.md`). The conditions are: (1) exclude out-of-stock weeks from training and scoring, (2) report StoreFormat 1 and 2 separately, and (3) treat test-week stock flags as N.V. The data is public (CC BY 4.0) and has no personal data, so development and evaluation use is permitted.

## 2. Build / buy / adopt / adapt position

**Required capability.** Numeric demand forecasting for 599 weekly series, many with zero-sales weeks, using only in-stock weeks.

**Position.** Build a task-specific model, and compare it with an adopted statistical method and a simple baseline.

- **Build (Candidate A).** LightGBM is not a pretrained model. It is a library that trains a new model on the project data (VN2 sales history).
- **Adopt (Candidate B).** CrostonOptimized from statsforecast is an existing method for intermittent demand. It is used as it is, with no new training design.
- **Rule-based baseline (Candidate C).** A seasonal 13-week moving average. It has no training; it applies a fixed formula. The method comes from the benchmark script published with the VN2 dataset. Any model must beat it to be useful.
- **Adopt a pretrained model (Candidate D).** Chronos-Bolt (Small) is a pretrained time-series model. It is used zero-shot, with no training on the project data.
- **Buy (not needed).** No paid or hosted service is used. Free, local options meet the requirements, and no API keys or secrets are needed.
- **Adapt / fine-tune (deferred).** No fine-tuning is planned. Chronos-Bolt was tested without fine-tuning and scored below A and C. There is no evidence yet that fine-tuning would close this gap.

## 3. Candidate evidence

All sources were checked on 15 December 2026.

| ID | Candidate | Exact model / version | Access path | Licence | Evidence | Test status |
|---|---|---|---|---|---|---|
| A | LightGBM regressor | `lightgbm.LGBMRegressor`, lightgbm 4.7.0 | Local CPU (pip) | MIT | S01 | Tested |
| B | CrostonOptimized | `statsforecast.models.CrostonOptimized`, statsforecast 2.1.1 | Local CPU (pip) | Apache-2.0 | S02 | Tested |
| C | Rule-based baseline (seasonal moving average) | Written from `vn2_benchmark.py` (SupChains/VN2) | Local CPU (own code) | Data CC BY 4.0 | S03 | Tested |
| D | Chronos-Bolt (Small) | `amazon/chronos-bolt-small`, revision 772f3d25, chronos-forecasting 3.0.0 | Local CPU after weight download | Apache-2.0 | S04, S08 | Tested |

| Evidence ID | Source | Purpose |
|---|---|---|
| S01 | LightGBM documentation (lightgbm.readthedocs.io) and the LICENSE file in the installed package | Identity, version, licence |
| S02 | statsforecast documentation (nixtlaverse.nixtla.io) and installed package metadata | Identity, version, licence, intermittent-demand model |
| S03 | SupChains/VN2 repository: `vn2_benchmark.py`, `LICENSE-DATA`, `CITATION.cff` | Baseline method and data licence |
| S04 | Hugging Face model card `amazon/chronos-bolt-small` | Identity, size (48M parameters), licence |
| S05 | `docs/week4_data_quality_report_vn2.md` | Data gate and conditions |
| S06 | `evaluation/week5_evaluation_results.csv`, `evaluation/week5_summary.json` | Scores, coverage, latency |
| S07 | `evaluation/week5_run_config.json` | Environment, versions, parameters, seed |
| S08 | `evaluation/week5_chronos_results.csv`, `evaluation/week5_chronos_summary.json`, `notebooks/week5_chronos.ipynb` | Candidate D scores, checkpoint and run time |

**Configuration fixed before evaluation.**
- **A.** Tweedie objective, 300 trees, learning rate 0.05, 31 leaves, seed 42. Features are the last in-stock sale, 4/13/26-week in-stock means, the zero-sales share, the recent out-of-stock share, the same 3 weeks last year, the week of year, and the store format. It is trained on 104 weeks of history before the origin, and a training window is skipped if it touches a stockout week.
- **B.** Default settings, fitted per pair on in-stock weeks only.
- **C.** Seasonal factors from the mean sales of each ISO week across all pairs, then the mean of the last 13 deseasonalised in-stock weeks, multiplied by the factors of the 3 target weeks.

## 4. Seven-axis comparison

| Axis | A — LightGBM (Build) | B — Croston (Adopt) | C — Rule-based | D — Chronos-Bolt |
|---|---|---|---|---|
| Privacy | Local; no data leaves (Observed) | Local (Observed) | Local (Observed) | Local after download (Observed) |
| Lineage / licence | MIT, Microsoft (S01) | Apache-2.0, Nixtla (S02) | Own code; VN2 data CC BY 4.0 (S03) | Apache-2.0 (S04); training data N.V. |
| Performance | WAPE 24.6% on 10 items; 35.1% on all 599 pairs (S06) | 35.4%; 38.5% (S06) | 26.8%; 36.6% (S06) | 40.3%; 40.2% (S08) |
| Functionality | Multi-week forecast; uses store format and past-year features | Per-series forecast for intermittent demand | Per-series seasonal average | Zero-shot forecast (S04) |
| Control | Full control of features, objective and seed | Few settings | Full control; simple rules | Weights fixed; inputs only |
| Cost / TCO | RM 0 licence; about 38 s CPU training per run (Observed) | RM 0; under 1 s (Observed) | RM 0; under 1 s (Observed) | RM 0 licence; no training; 3.4 s for all pairs on a laptop (Observed) |
| Operational effort | Medium: feature code, retraining, monitoring | Low | Very low | Medium: model download and packaging |

**Public benchmark limitations.** The Chronos-Bolt benchmark claims come from its own developers and use other datasets. They were treated as N.V. for this task.

## 5. Hard-filter results

| Hard constraint | A | B | C | D |
|---|---|---|---|---|
| H1: authorised data handling (public data, local, no personal data) | PASS | PASS | PASS | PASS (public weights, run locally) |
| H2: 3-week numeric forecast per pair using in-stock weeks only (FR1, FR2) | PASS | PASS | PASS | PASS (Inferred) |
| H3: free and open licence | PASS (MIT) | PASS (Apache-2.0) | PASS | PASS (Apache-2.0) |
| H4: full run for all pairs ≤ 60 s (NFR3) | PASS (39.1 s, Observed) | PASS (0.1 s) | PASS (0.9 s) | PASS (3.4 s, Observed on laptop) |
| **Outcome** | **Eligible** | **Eligible** | **Eligible** | **Eligible** |

H4 times include training or model loading once plus forecasting all 599 pairs (mean of 5 runs). A, B and C ran on a 2-core cloud CPU. D ran on the owner's laptop (Windows, Python 3.11.5), because the cloud workspace cannot download model weights. All four candidates are shortlisted.

## 6. Private mini evaluation

**Test set.** `evaluation/week5_private_eval.json`, version 1.0, 10 items. Each item is one store–product pair. Items were chosen by fixed rules that use history only, with a random draw (seed 42) inside each category.

| Category | Rule (history up to 8 April 2024) | Items | Requirement |
|---|---|---|---|
| regular_high | StoreFormat 2, top quarter of recent sales, few zero weeks | F01, F02 | FR1, NFR1 |
| intermittent | StoreFormat 2, at least half of in-stock weeks in the last year had zero sales | F03, F04 | FR1, NFR1 |
| recent_stockout | At least one out-of-stock week in the last 26 weeks | F05, F06 | FR2 |
| format_1 | StoreFormat 1 | F07, F08 | RAI2 |
| format_5 | StoreFormat 5 | F09 | RAI2 |
| quiet_recent | No sales in the last 8 in-stock weeks | F10 | FR1 |

**Ground truth.** The actual total sales over the held-out weeks of 15, 22 and 29 April 2024, taken from the VN2 Week 8 sales file through the prepared table. Stock flags for these weeks are N.V.

**Evaluation conditions.** All candidates used the same forecast origin (8 April 2024), the same 3-week horizon, the same items and the same history. Ground truth was never passed to a model. A, B and C ran with Python 3.13.18 on a 2-core CPU with no GPU (S07). D ran with Python 3.11.5 on the owner's laptop CPU (S08).

**Metrics.** Absolute error per item = |forecast − actual|. WAPE = sum of absolute errors ÷ sum of actual sales. MAE = mean absolute error. A failed forecast is counted as an error, not as zero.

**Results (Observed).**

| Item | Category | Actual | A | B | C | D |
|---|---|---|---|---|---|---|
| F01 | regular_high | 249 | 190.2 | 164.4 | 179.1 | 146.6 |
| F02 | regular_high | 32 | 32.9 | 23.9 | 32.9 | 27.6 |
| F03 | intermittent | 2 | 2.5 | 2.1 | 1.4 | 1.0 |
| F04 | intermittent | 1 | 2.4 | 5.0 | 3.9 | 1.4 |
| F05 | recent_stockout | 0 | 2.1 | 2.4 | 2.1 | 0.9 |
| F06 | recent_stockout | 17 | 13.3 | 14.1 | 17.5 | 12.2 |
| F07 | format_1 | 6 | 5.0 | 3.8 | 4.0 | 2.8 |
| F08 | format_1 | 2 | 4.2 | 2.8 | 2.0 | 2.6 |
| F09 | format_5 | 16 | 7.2 | 7.3 | 8.7 | 3.1 |
| F10 | quiet_recent | 1 | 1.7 | 2.6 | 0.0 | 0.1 |

| Measure | A | B | C | D |
|---|---|---|---|---|
| Planned / attempted / completed / scored | 10 / 10 / 10 / 10 | 10 / 10 / 10 / 10 | 10 / 10 / 10 / 10 | 10 / 10 / 10 / 10 |
| Execution errors | 0 | 0 | 0 | 0 |
| WAPE (10 items) | **24.6%** | 35.4% | 26.8% | 40.3% |
| MAE (units per 3 weeks) | 8.01 | 11.54 | 8.73 | 13.15 |
| Median latency per item | 1.7 ms | 0.2 ms | 1.2 ms | 37 ms (laptop) |
| Training / setup time | 37.9 s | 0 s | 0.04 s | 1.4 s model load |
| Direct cost | RM 0 | RM 0 | RM 0 | RM 0 |
| NFR1: WAPE ≤ 50% | PASS | PASS | PASS | PASS |
| Beats baseline C | YES | NO | (baseline) | NO |

**Supplementary check on all 599 pairs (Observed).** Ten items are too few to prove anything, so the same forecast was repeated for every pair.

| Measure | A | B | C | D |
|---|---|---|---|---|
| WAPE, all 599 pairs | **35.1%** | 38.5% | 36.6% | 40.2% |
| WAPE, StoreFormat 1 | 41.3% | 41.6% | 46.0% | 37.0% |
| WAPE, StoreFormat 2 | 33.6% | 37.8% | 34.4% | 40.9% |
| Format gap (RAI2 ≤ 10 points) | 7.8, PASS | 3.8, PASS | 11.6, FAIL | 3.9, PASS |
| Full run time (NFR3 ≤ 60 s) | 39.1 s, PASS | 0.1 s, PASS | 0.9 s, PASS | 3.4 s, PASS |

**Cost.** All candidates use free libraries on a local CPU, so the direct cost is RM 0. The only cost is compute time. Hosting and maintenance costs were not estimated.

**Failure analysis.**
- **High-volume item F01.** All four models under-forecast (actual 249, forecasts 147–190). D was the furthest off. This one item causes 59 of A's 80 units of total error, so the 10-item WAPE mostly reflects F01. Without F01, C has the lowest error on the other 9 items (17.4 units against 21.3 for A). A's 10-item lead is therefore weak evidence by itself.
- **Intermittent items F03 and F04.** B, the method made for intermittent demand, gave the worst result on F04 (5.0 against an actual of 1). A had the lowest total error in this category.
- **Zero-demand item F05.** A, B and C predicted about 2 units and D about 1 unit when actual sales were 0. The extra stock this causes is small.
- **StoreFormat 5 item F09.** All models under-forecast. D predicted only 3.1 against an actual of 16. There are only 3 StoreFormat 5 pairs, so the models have little data for this format.

- **Chronos-Bolt (D) overall.** D forecasts low on high-sales pairs, which gives it the highest WAPE. It was the best model on StoreFormat 1 (37.0%), which suggests a pretrained model helps where the history is short.

**Post-evaluation acceptance.** A passes both acceptance rules, on the 10 items and on all 599 pairs. B and D pass NFR1 but do not beat the baseline. C passes NFR1 but fails RAI2 on the full check.

**Evaluation limitations.**
- There is only one forecast origin, so the result may change at other times of the year.
- A's lead over C is small: 2.2 WAPE points on the 10 items and 1.5 points on all pairs.
- Test-week stock flags are N.V. A stockout in those weeks would make the actual sales lower than the true demand.
- StoreFormat 5 has 3 pairs, which is too few for any conclusion.
- D ran on a different machine from A, B and C, so its times are not directly comparable. Its forecasts are comparable, because the data, items and rules were the same.

## 7. Selected model and trade-offs

**Decision: PROVISIONAL. A (LightGBM, lightgbm 4.7.0, local CPU) is selected.**

**Reasons.**
1. A has the lowest WAPE of all four candidates on the 10 items (24.6%) and on all 599 pairs (35.1%).
2. A is the only candidate that passes NFR1, beats the baseline and passes RAI2.
3. A is better than C on StoreFormat 1 (41.3% against 46.0%), which is the weaker format.

**Why not D.** The pretrained model needs no training and runs fast, but it has the highest WAPE (40.3% and 40.2%) and does not beat C.

**Trade-offs accepted.**
- A needs about 38 seconds of training, against under 1 second for C. This is still within the 60-second limit.
- A needs more code and more maintenance than C.

**Why the decision is Provisional and not Selected.** The margin over C is small, and it comes from a single forecast origin. C is therefore kept in the pipeline as the fallback and as the benchmark that every future version must beat.

**Governance.** All candidates run locally on public data with open licences. No API keys or secrets are used. The decision does not show that A is ready for production.

## 8. Adaptation / intervention decision

This is a task-specific trained model, so prompting, RAG and fine-tuning do not apply. The next interventions are listed in order.

1. **Rolling-origin backtest.** Repeat the evaluation at several origins in the history period, so that the result does not depend on one date. This tests whether A's lead over C holds.
2. **Fix the high-volume under-forecast.** Check F01-type pairs, and test a trend feature or a different objective.
3. **Simple ensemble of A and C.** Average the two forecasts, because C was better on several small items.
4. **Keep the stockout rules.** Continue to exclude out-of-stock weeks from training labels and moving averages (FR2).

Chronos-Bolt (D) is not fine-tuned. Its result does not justify the extra effort for now. It may be useful later as part of an ensemble for StoreFormat 1.

## 9. Revisit / swap triggers

| Trigger | Action |
|---|---|
| A does not beat C when tested on several past dates (rolling-origin backtest) | Tune A first (features and settings). If A still does not beat C, use an ensemble (average of A and C). Update this MSDR |
| WAPE rises above 50% on a new period (NFR1) | Retrain A; if it still fails, fall back to C |
| Format gap rises above 10 points (RAI2) | Report it, then add format-specific features or weights |
| Full run time exceeds 60 seconds (NFR3) | Reduce the training window or the number of trees |
| The Topic 4 gate or the VN2 data licence changes | Stop and redo the hard filters |
| A newer pretrained model, or a fine-tuned Chronos-Bolt, beats A on the same items | Re-run Section 6 with it and update the decision |
| Test-week stock flags show stockouts | Re-score without those weeks |

## 10. Decision version

- **Version:** 1.0, 15 December 2026. **Owner:** Hazieq Aiman Bin Hamizi (A24AI0033). **Reviewer:** not yet reviewed.
- **Models tested:** lightgbm 4.7.0, statsforecast 2.1.1 (CrostonOptimized), rule-based baseline, and Chronos-Bolt (Small).
- **Evaluation set:** `evaluation/week5_private_eval.json` v1.0. **Evidence:** S01–S08.
