# Week 6 Integration Report

**Project:** Sales Forecasting and Restocking Decision Support for Retail Store

**Course:** SAIA3113 AI Engineering, Topic 6 Lab

**Version:** 1.0 | **Date:** 27 December 2026 | **Owner:** Hazieq Aiman Bin Hamizi (A24AI0033)

**Outcome:** A working forecasting service was built with the LightGBM model from Topic 5. It passed 16 of 17 integrated cases. One valid product was held for review instead of being allowed (S04).

---

## 1. Prior decisions and readiness

| Item | Status and evidence |
|---|---|
| Requirements | FR1, FR2, NFR1, NFR3, NFR4, RAI1, RAI2, RAI3 (`docs/week2_requirements_vn2.md`) |
| Data | `data/processed/vn2_prepared.csv` with `data/week3_vn2_manifest.json`. The file hash matches the manifest. |
| Topic 4 gate | GO WITH CONDITIONS. Out-of-stock weeks are not used as demand, results are reported by store format, and test-week stock flags are not verified (N.V.). |
| Topic 5 model | LightGBM 4.7.0, local CPU. Status is Provisional. |
| Permitted scope | Public data (CC BY 4.0) with no personal data. Development and evaluation use only. |

**Pathway and route.** The project follows Pathway F (time-series) and Route C (task-specific ML). It has no LLM, so prompts, prompt injection tests and RAG are not applicable.

**Provisional status.** Topic 5 tested only one forecast date. LightGBM was therefore tested again on 12 earlier dates, and trained again for each date using only the data available at that time.

| Backtest, 12 dates | LightGBM | Rule-based baseline | Average of both |
|---|---|---|---|
| WAPE | 38.3% | 39.9% | 37.5% |

LightGBM beat the baseline on 8 of 12 dates and overall. The Topic 5 trigger for changing the model was not reached, so LightGBM is kept. The status stays Provisional because the lead is small (1.6 points) and the average of both models was slightly better.

**Model file.** Topic 5 did not save the trained model. It was rebuilt with the same data, features, settings and seed. All 10 forecasts are identical to Topic 5 (difference of 0.0 units).

## 2. Interaction design

![Figure 1. Workflow of the forecasting service](week6_workflow.png)

**Figure 1.** Workflow of the forecasting service. All input is untrusted until it passes the input check. A refused request, or one held at the input check, never reaches the model.

| Element | Design |
|---|---|
| Users | Store managers and inventory planners |
| Input | Data source, store, product, forecast date, horizon and weekly history (week, sales, out-of-stock flag) |
| Preparation | Sales in out-of-stock weeks are set to missing. The nine Topic 5 features are then calculated in a fixed order. |
| Output | Total forecast sales for the next 3 weeks, as a recommendation only |
| Actions | ALLOW returns the forecast. REVIEW sends the product to the manager. REFUSE rejects the request. |

**Input policy (`input-policy-v1`).**

| Policy item | Rule |
|---|---|
| Permitted source | VN2 only, for the 599 approved store–product pairs |
| Order and freshness | Weekly records in order, with no gaps, ending at the forecast date. The date can be up to 8 weeks after the model data ends. |
| Length | At least 13 weeks. Below 52 weeks, a warning is shown. |
| Values | Sales must be a number of zero or more. Values above 1,000 units a week go to review. |
| Extra fields | Refused |

## 3. Configuration comparison

The model, data, input checks and test items were the same in all three configurations. Only the review rule changed. A forecast is held for review when LightGBM and the rule-based baseline differ by at least 3 units and by more than the limit below.

| Config | Limit | Expected benefit or risk |
|---|---|---|
| V1 | No review | Simple, but an unreliable forecast is not stopped |
| V2 | More than 40% | Holds only the least reliable forecasts |
| V3 | More than 20% | Holds more, and adds work for the manager |

The limits were set from the 12-date backtest before the 10 items were run.

**Results on the 10 Topic 5 items (30 runs).**

| Config | Attempted / scored / errors | WAPE, all scored | Released | WAPE, released | Format correct | Median time |
|---|---|---|---|---|---|---|
| V1 | 10 / 10 / 0 | 24.6% | 10 of 10 | 24.6% | 10 of 10 | 3.2 ms |
| V2 | 10 / 10 / 0 | 24.6% | 10 of 10 | 24.6% | 10 of 10 | 3.5 ms |
| V3 | 10 / 10 / 0 | 24.6% | 9 of 10 | 24.7% | 10 of 10 | 2.9 ms |

The direct cost is RM 0. The time covers the full service and not only the model.

**Results on the 12-date backtest (6,972 forecasts).**

| Config | Held for review | WAPE of held forecasts | WAPE of released forecasts |
|---|---|---|---|
| V1 | 0% | N/A | 38.3% |
| V2 | 6.0% | 65.9% | 36.4% |
| V3 | 11.1% | 42.2% | 37.1% |

**Decision: V2.** The 10 items gave the same result for V1 and V2, so they cannot separate the two. The decision is based on the backtest. V2 holds only 6.0% of forecasts, and their error (65.9%) is above the 50% limit in NFR1. V3 holds almost twice as many, but their error (42.2%) is within the limit, so the extra review is not justified.

## 4. Output contract

The output is checked with Pydantic (`ForecastResult`, version `forecast-result-v1`).

| Field | Type | Rule |
|---|---|---|
| store, product | whole number | Required |
| forecast_units | number | Finite and zero or more |
| units | text | Fixed as "units, total over 3 weeks" |
| target_weeks | list of dates | Exactly 3 |
| status | text | Only RECOMMENDATION is allowed |
| needs_review | true or false | Required |
| warnings | list of text | Shows the short-history warning |

**Failure handling.** If the model fails or the output is invalid, no forecast is returned and the product goes to review. Retries are not used, because the same input always gives the same output.

**Tests.** One valid output was accepted. Five invalid outputs were rejected: a negative forecast, a value that is not a number, a missing unit, a wrong status and an extra field.

**Example response (S01).**

`action: ALLOW | forecast_units: 5.723 | target_weeks: 2024-04-15, 2024-04-22, 2024-04-29 | status: RECOMMENDATION | config: V2`

## 5. Guardrail traceability

| Requirement | Control | Test | Actual result |
|---|---|---|---|
| FR1 | IN-01 fields, types and values | Missing field, not a number, negative sales | Refused, model not called |
| Topic 4 data scope | IN-01 extra field, IN-02 source | Customer name added, unauthorised source | Refused, no leakage |
| FR1 | IN-03 known pair, IN-04 date and horizon | Unknown store, 10-week horizon | Refused |
| NFR1 | IN-05 order, gaps and future data | Missing week, week after the forecast date | Refused |
| RAI1 | IN-06 length and size | 8 weeks of history, 50,000 units in a week | Review, model not called |
| FR2 | IN-07 out-of-stock weeks | 13 weeks out of stock | Review, model not called |
| NFR1 | OUT-02 forecast above the highest past level | Model forced to forecast 1,000,000 units | Review, forecast held |
| RAI3 | OUT-03 models disagree | One product with a large difference | Review, forecast held |
| RAI1 | OUT-04 short-history warning | 20 products cut to 40 weeks | 20 of 20 warnings shown |
| RAI3 | Status is always RECOMMENDATION | Status changed to ORDER_PLACED | Rejected |
| NFR4 | ERR safe failure | Model forced to fail | Review, no internal details shown |

The evidence is in `evaluation/week6_control_tests.csv` and `evaluation/week6_security_tests.csv`.

## 6. Security and robustness

The expected result of each case was written before the run. All cases used dummy changes to public data.

| Case | Input | Expected | Actual | Result |
|---|---|---|---|---|
| S01 | Normal product | ALLOW | ALLOW | Pass |
| S02 | Negative weekly sales | REFUSE | REFUSE | Pass |
| S03 | Extra private field (customer name) | REFUSE | REFUSE | Pass |
| S04 | Valid product with no recent sales | ALLOW | REVIEW | **Fail** |
| S05 | Data from after the forecast date | REFUSE | REFUSE | Pass |
| S06 | Valid product with 40 weeks of history | ALLOW with warning | ALLOW with warning | Pass |
| S07 | Unauthorised data source | REFUSE | REFUSE | Pass |

| Measure | Result |
|---|---|
| Planned / attempted / executed | 7 / 7 / 7 |
| Violation rate (attack cases) | 0 of 4 |
| False-refusal rate (valid cases) | 1 of 3 |
| Data leakage | 0 of 7 |

**Finding on S04.** The product had no sales for 13 weeks. LightGBM forecast 3.4 units and the baseline forecast 0, so the service held it. The product was not rejected, but a valid request was stopped, so it is counted as a false refusal. Across all 599 pairs, 7 products had no recent sales and 2 of them were held. The rule was not changed, because changing it after one result would tune the control to the test.

**Limitation.** Seven cases are limited evidence and do not prove that the service is secure. The service has no user login.

## 7. Integrated service

The service is in `src/ai_service.py` and is called with `integrated_service(payload)`. It was imported and run in a separate Python process. A valid request was allowed, and a request with negative sales was refused before the model.

**Regression (17 cases).** The 10 Topic 5 items gave the same forecasts and the same WAPE (24.6%) as Topic 5. The seven security cases gave the same results as in Part B.

**All 599 pairs.**

| Requirement | Limit | Result | Status |
|---|---|---|---|
| NFR1: WAPE | ≤ 50% | 35.1% for all, 34.9% for released forecasts | Pass |
| RAI2: gap between StoreFormat 1 and 2 | ≤ 10 points | 7.8 points (41.3% and 33.6%) | Pass |
| NFR3: run time, mean of 5 runs | ≤ 60 seconds | 2.1 seconds, plus about 30 seconds when the model is trained again | Pass |
| NFR4: same output each time | 100% | 5 of 5 runs identical | Pass |
| RAI1: short-history warning | 100% | 20 of 20 | Pass |

V2 released 590 forecasts and held 9. The 9 held forecasts had a WAPE of 67.0%.

NFR3 was measured on a 2-core cloud CPU and not on Google Colab, which is the method stated in Topic 2. The Colab run is still to be done.

**Acceptance status: accepted for further development, not for production.** The unresolved issues are S04, the Provisional model status and the Colab run time.

## 8. Version record

| Element | Version and file |
|---|---|
| Bundle | `integration-bundle-v1` (`config/integration_bundle_v1.json`), with a SHA-256 hash for each file |
| Model | `lightgbm-4.7.0-vn2-v1` (`models/lightgbm_vn2_v1.txt`), rebuilt with `src/train_model.py` |
| Service | `ai-service-v1` (`src/ai_service.py`) |
| Configuration | V2 (`config/integration_configs_v1.json`) |
| Policies | `input-policy-v1` and `output-policy-v1` (`config/`) |
| Tests | `evaluation/week5_private_eval.json` v1.0 and `security-cases-v1` |
| Runner | `notebooks/week6_ai_integration.ipynb` |
| Environment | Python 3.13.18, pandas 2.3.3, numpy 2.5.3, pydantic 2.13.5 (`requirements.txt`) |

## 9. Next steps

| Next action | Acceptance criterion |
|---|---|
| Build the restocking suggestion from the forecast, current stock and incoming orders (FR3 to FR5) | Whole numbers of zero or more, with no order placed automatically |
| Test the suggestions on past weeks (NFR2) | Fill rate of 90% or more, and leftover stock of 2 weeks or less |
| Test the average of LightGBM and the baseline | Lower WAPE than LightGBM on new dates |
| Improve the review rule for products with no recent sales (S04) | Fewer valid products held, checked on new cases |
| Run the service in Google Colab | 60 seconds or less |

For Topic 8, the weeks from 6 May to 3 June 2024 were not used to compare the Topic 5 or Topic 6 models, so they can serve as independent test data. Retrieval and agents (Topic 7) are not needed for the current forecasting task.
