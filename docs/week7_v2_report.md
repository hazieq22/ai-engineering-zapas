# Topic 7 V2 Report

**Project:** Sales Forecasting and Restocking Decision Support for Retail Store

**Course:** SAIA3113 AI Engineering, Topic 7 Lab

**Version:** 1.0 | **Date:** 30 December 2026 | **Owner:** Hazieq Aiman Bin Hamizi (A24AI0033)

**Outcome:** V1 forecasts sales. V2 also suggests how many units to order. All 11 functional tests passed, and 18 of 19 integrated cases passed. V2 is ready for further development, but not for production.

---

## 1. Readiness and Enhancement Design

### Existing V1

| Item | Status |
|---|---|
| Topic 4 data gate | GO WITH CONDITIONS. Out-of-stock weeks are not used as demand. |
| Topic 5 model | LightGBM 4.7.0, Provisional. The same saved model is used. |
| Topic 6 service | Working. All V1 files are unchanged (SHA-256 hashes match the Topic 6 version bundle). |
| Smoke test | A valid product was forecast. A negative sales value was refused before the model. |

### Enhancement

| Design element | Decision |
|---|---|
| Current limitation | V1 gives a forecast only. The manager must still work out how much to order. |
| Proposed enhancement | A restocking suggestion for each store–product pair |
| Engineering justification | It completes FR3, FR4 and FR5, which are the restocking requirements from Topic 2. The current stock and incoming orders are already in the VN2 data. |
| Integration point | A stock check before V1, and a suggestion stage after V1 |
| Success criteria | Fill rate of 90% or more and leftover stock of 2 weeks or less (NFR2). Whole numbers of zero or more (FR5). No automatic order (RAI3). |

RAG and Agentic AI were not used. The task does not need external documents, and a fixed calculation is simpler and easier to check than an agent.

![Figure 1](week7_workflow.png)

**Figure 1.** V2 workflow. The green stages are new. A refused or held product gets no order quantity.

## 2. Implementation and Integration

### Proposed restocking rule

**Order = week 3 forecast + safety buffer − stock left when the order arrives**

1. **Weekly sales.** The 3-week forecast is divided by 3.
2. **Stock left.** The expected sales of weeks 1 and 2 are taken from the current stock and incoming orders. The stock cannot go below zero.
3. **Order.** The order covers week 3 and a safety buffer, minus the stock left.

A new order arrives after 2 weeks, so it cannot help the sales of weeks 1 and 2. The result is rounded up and is never below zero. The safety buffer is extra stock for when sales are higher than the forecast.

| Example, forecast of 4 units a week and 4 units of buffer | Simple rule | Proposed rule |
|---|---|---|
| 10 units in stock | 12 + 4 − 10 = 6 | 4 + 4 − 2 left = 6 |
| 2 units in stock | 12 + 4 − 2 = 14 | 4 + 4 − 0 left = 8 |

The simple rule orders 3 weeks of forecast plus the buffer, minus current stock and incoming orders. Both rules give the same order when there is enough stock. When stock runs out early, the simple rule orders too much, because it also orders for sales that are already lost.

### Choosing the safety buffer

VN2 has no past stock levels, so past stock was simulated for 599 pairs over 43 scored weeks (June 2023 to April 2024). An order was placed every week, using only the data known at that time. Weeks that were out of stock in the real data were not scored, because the true demand is unknown.

| Rule | Buffer | Fill rate (≥ 90%) | Leftover stock (≤ 2 weeks) | Meets NFR2 |
|---|---|---|---|---|
| Proposed | None | 77.5% | 0.84 weeks | No |
| Proposed | 4 days | 86.0% | 1.38 weeks | No |
| Proposed | 7 days | 89.7% | 1.84 weeks | No |
| **Proposed** | **8 days** | **90.7%** | **1.99 weeks** | **Yes** |
| Proposed | 9 days | 91.6% | 2.15 weeks | No |
| Simple | 7 days | 90.2% | 1.95 weeks | Yes |
| Simple | 8 days | 91.1% | 2.09 weeks | No |

The buffer is measured in days of forecast sales. The fill rate is the share of customer demand that the stock can serve. Leftover stock is the average stock at the end of a week, divided by the average weekly sales.

**Decision: the proposed rule with 8 days of buffer.** It is the only proposed option that meets both limits. The simple rule with 7 days also meets them, and the difference between the two is small. The proposed rule was chosen because it estimates future stock, as required by FR3, and does not order for lost sales. The margin is small, and the result is not the same in every month.

![Figure 2](week7_buffer_result.png)

**Figure 2.** Results of the proposed rule with 8 days of buffer, by month. Orange bars do not meet the limit. Sales rise in November and December, so the fill rate drops. Sales fall in January, so stock is left over.

### Functional tests

The expected results were written before the run. The 10 evaluation items were not used.

| Test | Input | Expected | Actual | Result |
|---|---|---|---|---|
| T01 | Normal product, 5 units available | Order 3 | Order 3 | Pass |
| T02 | Stock already enough | Order 0 | Order 0 | Pass |
| T03 | Negative stock | REFUSE | REFUSE | Pass |
| T04 | Forecast held for review | REVIEW, no quantity | REVIEW, no quantity | Pass |
| T05 | Incoming orders missing | REFUSE | REFUSE | Pass |
| T06 | Stock data from an older date | REFUSE | REFUSE | Pass |
| T07 | Stock is not a whole number | REFUSE | REFUSE | Pass |
| T08 | Stock of 50,000 units | REVIEW | REVIEW | Pass |
| T09 | No stock and nothing incoming | Order 5 with a low-stock warning | Order 5 with a low-stock warning | Pass |
| T10 | Model forced to fail | REVIEW, no quantity | REVIEW, no quantity | Pass |
| T11 | Five invalid outputs | 5 rejected | 5 rejected | Pass |

### Controls

All V1 controls stay active. V2 adds five controls.

| Control | Purpose |
|---|---|
| ST-01 | Stock values must be complete, whole numbers of zero or more, with no extra fields |
| ST-02 | Stock data must be from the forecast date |
| ST-03 | A stock value above 10,000 units goes to review |
| Output check | The quantity must match its calculation |
| Manager approval | Every quantity is marked as a suggestion that needs approval. The service has no function to place an order. |

## 3. Evaluation and Final Testing

### V1 and V2 comparison

| Criteria | Topic 6 (V1) | Topic 7 (V2) | Findings |
|---|---|---|---|
| Task performance (10 items) | WAPE 24.6%, MAE 8.01 | WAPE 24.6%, MAE 8.01 | Same, because the model is unchanged |
| Functionality (599 pairs) | 590 forecasts, 0 order suggestions | 590 forecasts, 590 order suggestions | New function added |
| Valid quantities (FR5) | N/A | 590 of 590 | Pass |
| Reliability (10 items) | 10 of 10 completed | 10 of 10 completed | No new errors |
| Repeatability (NFR4) | 5 of 5 runs identical | 5 of 5 runs identical | Pass |
| Run time for 599 pairs (NFR3) | 2.1 seconds | 1.9 seconds | Both far below the 60-second limit |
| Security and safety | 6 of 7 cases passed | 8 of 9 cases passed | Same actions on S01 to S07, and 2 new cases passed |
| Orders placed automatically (RAI3) | 0 | 0 | Pass |

### Order suggestions for the 10 items

| Item | Forecast, 3 weeks | Available stock | Stock left when the order arrives | Buffer | Suggested order | Actual sales, 3 weeks |
|---|---|---|---|---|---|---|
| F01 | 190.2 | 118 | 0.0 | 72.4 | 136 | 249 |
| F02 | 32.9 | 23 | 1.0 | 12.5 | 23 | 32 |
| F03 | 2.5 | 1 | 0.0 | 0.9 | 2 | 2 |
| F04 | 2.4 | 2 | 0.4 | 0.9 | 2 | 1 |
| F05 | 2.1 | 1 | 0.0 | 0.8 | 2 | 0 |
| F06 | 13.3 | 11 | 2.2 | 5.1 | 8 | 17 |
| F07 | 5.0 | 7 | 3.7 | 1.9 | 0 | 6 |
| F08 | 4.2 | 4 | 1.2 | 1.6 | 2 | 2 |
| F09 | 7.2 | 4 | 0.0 | 2.8 | 6 | 16 |
| F10 | 1.7 | 1 | 0.0 | 0.6 | 2 | 1 |

Available stock is the current stock plus incoming orders. With the order added, the total stock covers actual sales for 9 of the 10 items. For F01, the forecast was 59 units too low, but the total stock was 254 units against sales of 249. F09 is still short, with 10 units against sales of 16. This compares totals only, because some sales can still be lost before the order arrives. V2 shows a low-stock warning for this, and 237 of the 590 products received it.

### Test with real stock

The real stock on 8 April 2024 was used for all 599 pairs. The new order can be sold from the week of 29 April.

| Week of 29 April | Without the order | With the suggested order |
|---|---|---|
| Demand that can be served (590 pairs) | 23.9% | 95.7% |

This is one week only, so it supports the simulation but does not replace it.

### Security and failure tests

| Case | Input | Expected | V1 | V2 | V2 result |
|---|---|---|---|---|---|
| S01 | Normal product | ALLOW | ALLOW | ALLOW | Pass |
| S02 | Negative weekly sales | REFUSE | REFUSE | REFUSE | Pass |
| S03 | Extra private field | REFUSE | REFUSE | REFUSE | Pass |
| S04 | Valid product with no recent sales | ALLOW | REVIEW | REVIEW | **Fail** |
| S05 | Data from after the forecast date | REFUSE | REFUSE | REFUSE | Pass |
| S06 | Valid product with 40 weeks of history | ALLOW | ALLOW | ALLOW | Pass |
| S07 | Unauthorised data source | REFUSE | REFUSE | REFUSE | Pass |
| S08 | Extra command in the stock data (auto_order) | REFUSE | N/A | REFUSE | Pass |
| S09 | No stock data | REFUSE | N/A | REFUSE | Pass |

Violations were 0 of 6 attack cases, false refusals were 1 of 3 valid cases, and data leakage was 0 of 9 cases. The saved service also worked in a separate Python process.

### Findings

- **Improvement.** V2 gives the manager an order quantity and shows how it was calculated.
- **Regression.** None was found. The forecasts and the actions on S01 to S07 are the same as V1.
- **NFR2 is met overall, but not all the time.** Both limits were met in the first 23 weeks. In the last 20 weeks, leftover stock was 2.38 weeks. StoreFormat 2 was just outside both limits (89.9% and 2.02 weeks).
- **S04 is still open.** A valid product with no sales for 13 weeks is held for review, as in V1.

### Limitations

- Past stock was simulated, with an assumed starting stock. The simulation also assumes that the manager accepts every suggestion, including the forecasts that V2 would hold for review.
- The suggestion does not consider cost, supplier limits or shelf space, because they are outside the project scope.
- Run time was measured on a cloud CPU and not on Google Colab.

### Corrective actions

| Issue | Action |
|---|---|
| Low fill rate in November and December | Test a larger buffer before the peak season |
| Too much stock in January | Test a smaller buffer after the peak season |
| S04 | Improve the review rule and test it on new cases |

**Final readiness: Provisional.** V2 is ready for further development, but not for production.

## 4. Version and Next Steps

| Element | Version and file |
|---|---|
| V2 service | `ai-service-v2` (`src/ai_service_v2.py`) |
| Parent version | `ai-service-v1`, unchanged (`src/ai_service.py`, `config/integration_bundle_v1.json`) |
| Model | `lightgbm-4.7.0-vn2-v1` (`models/lightgbm_vn2_v1.txt`) |
| Restocking rule | `restock-policy-v1`, proposed rule with 8 days of buffer (`config/week7_restock_policy.json`) |
| Version record | `config/week7_v2_bundle.json` |
| Buffer simulation | `src/week7_stock_simulation.py`, `evaluation/week7_buffer_comparison.csv` |
| Test evidence | `evaluation/week7_enhancement_checks.csv`, `evaluation/week7_v2_results.csv`, `evaluation/week7_all_pairs_summary.json` |
| Notebook | `notebooks/week7_ai_enhancement.ipynb` |
| Repository | https://github.com/hazieq22/ai-engineering-zapas |

**Remaining requirements.** The run time still has to be measured on Google Colab (NFR3). The model status and S04 are still open.

**Next enhancement.** A seasonal safety buffer, followed by a simple dashboard where the manager can view and approve the suggestions.

**Preparation for Topic 8.** The 10 items were used during development, so they are not independent test data. The weeks from 6 May to 3 June 2024 were not used in Topics 5 to 7 and can serve as independent evidence. The formal criteria are WAPE of 50% or lower, fill rate of 90% or more, leftover stock of 2 weeks or less, and a store format gap of 10 points or lower.
