# Sales Forecasting and Restocking Decision Support for Retail Store

## Current scope — VN2 dataset (from Topic 5 onwards)

The project forecasts weekly sales for each store–product pair and uses the forecast to support restocking decisions. Restocking stays a human-reviewed suggestion, not automatic ordering. Customer reviews and sentiment analysis are out of scope.

From Topic 5, the project uses the **VN2 inventory dataset** (Vandeput, 2025, SupChains, CC BY 4.0): 599 store–product pairs, 67 stores, 297 products, 165 weeks. The earlier monthly dataset (`retail_store_inventory.csv`) is kept below for history only. The VN2 versions of the Topic 2–4 evidence were added so that Topic 5 is traceable.

| Topic | Evidence (VN2) |
|---|---|
| Topic 2 — Requirements | [docs/week2_requirements_vn2.md](docs/week2_requirements_vn2.md) |
| Topic 3 — Data pipeline | [notebooks/week3_pipeline_vn2.ipynb](notebooks/week3_pipeline_vn2.ipynb), [data/week3_vn2_manifest.json](data/week3_vn2_manifest.json), `data/processed/vn2_prepared.csv` |
| Topic 4 — Data quality gate | [docs/week4_data_quality_report_vn2.md](docs/week4_data_quality_report_vn2.md) — GO WITH CONDITIONS |
| Topic 5 — Model selection | [docs/week5_model_selection_decision_record.md](docs/week5_model_selection_decision_record.md) ([PDF](docs/week5_model_selection_decision_record.pdf)), [notebooks/week5_model_selection.ipynb](notebooks/week5_model_selection.ipynb), [evaluation/](evaluation/) |
| Topic 6 — AI integration | [docs/week6_integration_report.md](docs/week6_integration_report.md) ([PDF](docs/week6_integration_report.pdf)), [notebooks/week6_ai_integration.ipynb](notebooks/week6_ai_integration.ipynb), [src/ai_service.py](src/ai_service.py) |
| Topic 7 — AI enhancement (V2) | [docs/week7_v2_report.md](docs/week7_v2_report.md) ([PDF](docs/week7_v2_report.pdf)), [notebooks/week7_ai_enhancement.ipynb](notebooks/week7_ai_enhancement.ipynb), [src/ai_service_v2.py](src/ai_service_v2.py) |

Raw VN2 files are in `data/raw/vn2/` with their licence (`LICENSE-DATA`) and citation (`CITATION.cff`).

## Topic 7 — AI enhancement (V2)

- **Enhancement:** restocking suggestion. V2 estimates the stock left when a new order arrives, then suggests an order quantity with a safety buffer of 8 days (FR3 to FR5). The manager approves every order.
- **Service:** [src/ai_service_v2.py](src/ai_service_v2.py), called with `integrated_service_v2(payload)`. V1 is unchanged.
- **Evidence:** [functional tests](evaluation/week7_enhancement_checks.csv) (11 of 11 passed), [V1 and V2 results](evaluation/week7_v2_results.csv) (S01 to S09: 8 of 9 passed), [buffer comparison](evaluation/week7_buffer_comparison.csv), [version record](config/week7_v2_bundle.json)
- **Result:** WAPE is unchanged at 24.6% on the 10 items. In the 43-week stock simulation, the fill rate is 90.7% and leftover stock is 1.99 weeks.
- **Status:** Provisional. Ready for further development, not for production.
- **Unresolved:** NFR2 is not met in every month (peak season, and January to April), S04, and the Google Colab run time.
- **Next milestone:** formal evaluation (Topic 8) on the unused weeks from 6 May to 3 June 2024.

**Re-run:** `pip install -r requirements.txt`, then run `notebooks/week7_ai_enhancement.ipynb`. To repeat the simulation, run `python -m src.week7_stock_simulation`.

## Topic 6 — AI integration

- **Model / configuration:** LightGBM 4.7.0 (`lightgbm-4.7.0-vn2-v1`, Provisional) with configuration V2
- **Service:** [src/ai_service.py](src/ai_service.py), called with `integrated_service(payload)`
- **Report:** [Integration report](docs/week6_integration_report.md)
- **Evidence:** [configuration comparison](evaluation/week6_configuration_comparison.csv), [security tests](evaluation/week6_security_tests.csv), [integrated results](evaluation/week6_integration_results.csv), [backtest](evaluation/week6_backtest.csv), [version bundle](config/integration_bundle_v1.json)
- **Status:** 16 of 17 integrated cases passed. Accepted for further development, not for production.
- **Unresolved:** S04 (a valid product with no recent sales was held for review), Provisional model status, and the Google Colab run time.
- **Next milestone:** restocking suggestion (FR3 to FR5), completed in Topic 7.

**Re-run:** `pip install -r requirements.txt`, then run `notebooks/week6_ai_integration.ipynb`. To rebuild the model, run `python -m src.train_model`.

## Topic 5 — Model selection (summary)

Four candidates were compared on a 10-item private evaluation (3-week sales total per pair, origin 8 April 2024):

| Candidate | Route | WAPE (10 items) | WAPE (all 599 pairs) |
|---|---|---|---|
| A — LightGBM 4.7.0 | Build | 24.6% | 35.1% |
| B — statsforecast 2.1.1 CrostonOptimized | Adopt | 35.4% | 38.5% |
| C — Rule-based baseline (seasonal moving average, from the VN2 benchmark) | Rule-based | 26.8% | 36.6% |
| D — Chronos-Bolt (Small), pretrained, zero-shot | Adopt | 40.3% | 40.2% |

Decision: **PROVISIONAL — A selected**, with C kept as the fallback. Chronos-Bolt was tested on a laptop with `notebooks/week5_chronos.ipynb`. See the MSDR for the details and limitations.

**Re-run:** from the repository root, run `pip install lightgbm statsforecast`, then run `notebooks/week5_model_selection.ipynb` (about 1 minute on CPU). No API keys are needed.

---

## Topic 3 (earlier monthly dataset) — retained for history

Zapas now prepares monthly sales by Store ID and Product ID across all stores/categories. All original rows and attributes remain available. Current scope is forecasting and restocking data preparation.

- [Executed pipeline notebook](notebooks/week3_pipeline.ipynb)
- [Data inventory](docs/week3_data_inventory.md)
- [Pipeline diagram](docs/week3_pipeline_diagram.png)
- [Decisions and stage contracts](docs/week3_pipeline_decisions.md)
- [Part B lineage](data/week3_manifest.json)
- [Part C pipeline](data/pipeline_v1/timeseries/)
- [Validation evidence](docs/test_report.json)

Local execution: 73,100 daily rows retained; 2,500 monthly records; 100 partial January 2024 records retained and excluded as full-month targets. Same-input reruns match. Historical features use only prior complete months within each series. This lab does not train or evaluate a forecasting model.

Submission files are stored in the linked repository paths above. See [commit history](https://github.com/hazieq22/ai-engineering-zapas/commits/main/) for publication history. Source licence and equivalence to the suffixed chat uploads remain unverified; see the provenance record.


---

## Earlier proposal — retained for history

# Zapas — AI-Based Inventory Demand Forecasting and Customer Review Analysis for Restocking Decision Support

Zapas is an AI-powered decision support system that helps retail businesses forecast product demand, analyse customer reviews, and make better restocking and product improvement decisions.

## Problem Statement

Retail businesses may face difficulties in making effective restocking decisions when relying only on historical sales and current inventory levels without considering customer feedback. Products with high sales may still receive negative reviews related to quality, which can lead to repeated customer dissatisfaction if the same products are restocked without improvement.

Zapas aims to integrate AI-based demand forecasting and customer review analysis to help businesses predict inventory needs, identify common product issues, and provide recommendations for better restocking and product improvement decisions.

## Evidence of the Problem

- **Retail Demand Forecasting:** Fildes et al. (2022) highlighted the challenges of retail demand forecasting, including variations in customer demand and product-level sales patterns.
- **Customer Review Analysis:** Zhang et al. (2022) demonstrated how online customer reviews can be analysed to identify customer needs and support product improvement strategies.

## Initial Related Work / Existing Approaches

1. **Makridakis et al. (2022) — Retail Sales Forecasting:** Investigated forecasting methods through the M5 competition. However, the study focused on forecasting accuracy rather than integrating customer complaints into product improvement and restocking decisions.
2. **Zhang et al. (2022) — Customer Review Analysis:** Proposed an approach for identifying customer requirements through sentiment analysis. However, the study did not integrate inventory demand forecasting.
3. **Fan et al. (2017) — Sales Forecasting Using Customer Reviews:** Combined historical sales data and online customer sentiment for sales forecasting. However, the study did not focus on integrated recommendations for inventory replenishment and product quality improvement.

## Engineering Gap / Limitation

Existing approaches often focus on inventory demand forecasting or customer review analysis separately. Although some studies integrate sales data and sentiment analysis, they do not necessarily provide combined recommendations for restocking and product quality improvement.

Zapas aims to address this gap by integrating demand forecasting, customer sentiment analysis, and complaint identification into a single decision support system.

## Project Objectives

- **O1:** To design an AI-based decision support system that integrates inventory demand forecasting and customer review analysis for retail businesses.
- **O2:** To develop the system using machine learning to predict product demand and natural language processing to identify customer sentiment and common product complaints, providing recommendations for restocking and product improvement.
- **O3:** To evaluate the system's performance in terms of demand forecasting accuracy, sentiment classification performance, complaint identification accuracy, and the relevance of generated recommendations.

## Target Users

- **Retail Business Owners:** Make informed inventory and product improvement decisions.
- **Inventory Managers:** Monitor stock levels and plan restocking based on predicted demand.
- **Product Management Teams:** Identify customer complaints and areas for product improvement.

## Data Sources

**Source 1: Fashion Retail Sales Dataset (GitHub)**

https://github.com/Ishita95-AIML/-Fashion-Retail-Sales-Dataset

A publicly available fashion retail dataset intended for historical sales analysis and demand forecasting.

**Source 2: Women's E-Commerce Clothing Reviews Dataset (Kaggle)**

https://www.kaggle.com/datasets/nicapotato/womens-ecommerce-clothing-reviews

A publicly available customer review dataset intended for developing and evaluating sentiment analysis.

**Synthetic Data**

Synthetic customer reviews may be used when suitable real customer reviews are unavailable. These reviews will be linked to products in the sales dataset to demonstrate how Zapas performs sentiment analysis, identifies common product complaints, and provides restocking and product improvement recommendations.

## Responsible AI Risks

- **Inaccurate Forecasting:** Incorrect predictions may lead to overstocking or understocking.
- **Sentiment Misclassification:** The NLP model may incorrectly interpret customer feedback and produce misleading recommendations.
- **Synthetic Data Bias:** Generated reviews may not accurately represent real customer opinions, affecting recommendation reliability.


## References

- Fan, Z.-P., Che, Y.-J., & Chen, Z.-Y. (2017). Product sales forecasting using online reviews and historical sales data: A method combining the Bass model and sentiment analysis. *Journal of Business Research, 74*, 90–100. https://doi.org/10.1016/j.jbusres.2017.01.010
- Fildes, R., Ma, S., & Kolassa, S. (2022). Retail forecasting: Research and practice. *International Journal of Forecasting, 38*(4), 1283–1318. https://doi.org/10.1016/j.ijforecast.2019.06.004
- Makridakis, S., Spiliotis, E., & Assimakopoulos, V. (2022). M5 accuracy competition: Results, findings, and conclusions. *International Journal of Forecasting, 38*(4), 1346–1364. https://doi.org/10.1016/j.ijforecast.2021.11.013
- Zhang, M., Sun, L., Wang, G. A., Li, Y., & He, S. (2022). Using neutral sentiment reviews to improve customer requirement identification and product design strategies. *International Journal of Production Economics, 254*, 108641. https://doi.org/10.1016/j.ijpe.2022.108641

## Topic 4 - Data quality and responsible data practices

- [Data Quality & Bias Report](docs/week4_data_quality_report.md)
- **GO WITH CONDITIONS** for historical coursework evaluation, subject to permission for that use.
- **Outstanding actions** — verify the exact dataset release and sharing rights, review existing data exposure, then obtain recent authorised sales and dated stock records and retest validation and warnings before any live trial.
