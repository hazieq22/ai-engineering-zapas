# Topic 2 — Requirements and Evaluation Criteria (VN2 version)

Sales Forecasting and Restocking Decision Support for Retail Store | Updated 15 December 2026

This document replaces the earlier requirement set in [week2_requirements.md](week2_requirements.md) and [week2_evaluation_criteria.md](week2_evaluation_criteria.md) for all work from Topic 5 onwards. The project scope changed from monthly forecasting with customer review analysis on `retail_store_inventory.csv` to weekly sales forecasting and restocking suggestions on the VN2 Inventory Planning Challenge dataset (Vandeput, 2025). Review and sentiment analysis are no longer in scope. The requirements below are the ones stated in the project proposal report.

## Project summary

- **Task:** predict upcoming sales for each store–product pair and suggest a restock quantity. The store manager approves or edits each suggestion.
- **Users:** store managers and inventory planners.
- **Data:** VN2, real weekly sales from one anonymous retail chain, April 2021 to June 2024; 599 store–product pairs, 67 stores, 297 products; in-stock flags, store format codes, current stock and orders in transit. Orders arrive two weeks after they are placed.

## Functional requirements

| ID | The system SHALL | The system SHALL NOT |
|---|---|---|
| FR1 | Predict upcoming sales for each store–product pair, covering the time until a new order would arrive. | Guarantee that predicted sales will match actual sales. |
| FR2 | Identify out-of-stock periods in the sales history. | Treat out-of-stock periods as zero customer demand. |
| FR3 | Estimate future stock using current stock, incoming orders and predicted sales. | Ignore orders that are already on the way. |
| FR4 | Suggest a restock quantity that covers predicted demand plus a safety buffer. | Place orders automatically. |
| FR5 | Provide suggested quantities as whole numbers of zero or more for each store–product pair. | Suggest negative or fractional quantities. |

## Non-functional requirements

| ID | Quality attribute | Requirement | Measurement method | Metric | Threshold |
|---|---|---|---|---|---|
| NFR1 | Correctness | Predictions shall be accurate enough for planning. | Compare predicted and actual sales on a held-out period, excluding out-of-stock periods. | WAPE | ≤ 50% |
| NFR2 | Effectiveness | Suggestions shall meet most demand without excess stock. | Replay past periods using the suggested quantities. | Fill rate; average leftover stock | ≥ 90%; ≤ 2 weeks of sales |
| NFR3 | Performance | Predictions and suggestions shall be generated quickly for all store–product pairs. | Time a full run on Google Colab (CPU), averaged over 5 runs. | Run time | ≤ 60 seconds |
| NFR4 | Reliability | The same input data shall always produce the same output. | Run twice with the same data and random seed, then compare outputs. | Output match rate | 100% |

WAPE (Weighted Absolute Percentage Error) is the total absolute prediction error divided by total actual sales. It is used instead of MAPE because many periods have zero sales.

## Responsible AI requirements

| ID | Risk | Requirement | Measurement method | Metric | Threshold |
|---|---|---|---|---|---|
| RAI1 | Inaccurate demand forecasting | The system shall clearly indicate when predictions are based on insufficient sales history, to prevent misleading restocking suggestions. | Shorten the sales history of sample products to less than one year and verify that warnings are shown. | Warning detection rate | 100% |
| RAI2 | Fairness | Prediction accuracy shall not differ beyond the agreed tolerance between store formats. | Compare WAPE across the store formats in the data. | WAPE gap between store formats | ≤ 10 percentage points |
| RAI3 | Human oversight | Suggestions shall be presented as recommendations for the manager to decide on, not as final orders. | Check the output for any order placed without manager action. | Orders placed without manager action | 0 |

**Correction from the proposal:** the proposal described RAI2 as a comparison between "small and large stores". VN2 gives only anonymised store format codes (1, 2 and 5) and does not label store size. RAI2 therefore compares store formats. StoreFormat 2 has 5 stores but 513 of the 599 pairs (about 100 products per store); StoreFormat 1 has 60 stores and 83 pairs; StoreFormat 5 has 2 stores and 3 pairs, too few for a separate accuracy estimate.

## Evaluation criteria

| Objective / Req. ID | Criterion | Measurement method | Metric | Threshold |
|---|---|---|---|---|
| O3 / FR1 / NFR1 | Prediction accuracy | Compare predicted and actual sales on a held-out period, excluding out-of-stock periods | WAPE | ≤ 50% |
| O3 / FR4 / NFR2 | Restock suggestion quality | Replay past periods with the suggested quantities | Fill rate; leftover stock | ≥ 90%; ≤ 2 weeks |
| O2 / FR2 | Out-of-stock handling | Check training data against in-stock records | Out-of-stock periods used as zero demand | 0% |
| O1 / RAI1 | Short-history warning | Shorten sample products' history to less than one year | Warning detection rate | 100% |
| O3 / RAI2 | Fairness across store formats | Compare WAPE for StoreFormat 1 and StoreFormat 2 | WAPE gap | ≤ 10 percentage points |
| O1 / FR5 / RAI3 | Valid, reviewable suggestions | Check suggestions are whole numbers ≥ 0 and none are ordered without approval | Valid rate; orders without approval | 100%; 0 |
| O3 / NFR3 | Run time | Time a full run on Google Colab (CPU), 5 runs | Run time | ≤ 60 seconds |

**Threshold notes.** A simple average of recent sales reaches about 54% WAPE on this data, so 50% is realistic for a trained model. The data is split by time: the earlier 157 weeks are used for training and tuning, and the most recent 8 weeks are held out for testing.

## Reference

Vandeput, N. (2025) *VN2 Inventory Planning Challenge* [Data set]. SupChains. Available at: https://github.com/SupChains/VN2 (CC BY 4.0).
