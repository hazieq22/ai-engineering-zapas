# Topic 4 — Data Quality & Bias Report (VN2 version)

Sales Forecasting and Restocking Decision Support for Retail Store | Updated 15 December 2026

This report records the quality audit of the VN2 pipeline output after the project moved from `retail_store_inventory.csv` to the VN2 dataset. The earlier audit of the monthly dataset is kept in [week4_data_quality_report.md](week4_data_quality_report.md) for history. All findings below come from the executed notebook [week3_pipeline_vn2.ipynb](../notebooks/week3_pipeline_vn2.ipynb), section 7. Findings are labelled **Observed** (checked directly), **Inferred risk** (likely but not confirmed) or **N.V.** (not verified).

## 1. Audited output and traceability

| Item | Value |
|---|---|
| Source | VN2 Inventory Planning Challenge (Vandeput, 2025), https://github.com/SupChains/VN2, CC BY 4.0 |
| Raw files | `data/raw/vn2/` (five files, copied unchanged) |
| Audited output | `data/processed/vn2_prepared.csv` — 98,835 rows × 22 columns, one row per store, product and week |
| Manifest | `data/week3_vn2_manifest.json` — source, input hashes, steps and output hash |
| Hash check | Observed: the output hash and all five input hashes match the manifest |
| Repeat check | Observed: a second run on the same raw files produced an identical output file |

All checks were applied to the full output, not a sample.

## 2. Five-dimension quality scorecard

| Dimension | Check | Finding |
|---|---|---|
| Completeness | Keys, week and sales present in every row; target empty only in out-of-stock weeks | Observed: no missing store, product, week or sales values. The training target is empty in 10,517 rows, exactly the out-of-stock rows. Lag and rolling inputs are empty by design at the start of each series and after out-of-stock weeks. |
| Consistency | Every pair has the same 165 weekly dates; each pair has one store format | Observed: 599 of 599 pairs complete; 0 pairs with mixed store format |
| Accuracy | Prepared sales match the raw source; stock flags are plausible | Observed: prepared total 290,618 units = raw total; no negative sales. N.V.: all test-week stock flags show in stock (0.0%). This fits the recent trend (0.35% in the last 8 history weeks), but it cannot be confirmed that these flags were observed. |
| Timeliness | Latest observation compared with intended use | Observed: latest week 3 June 2024; suitable for historical development. Current data: N.V. |
| Uniqueness | No duplicate store–product–week rows | Observed: 0 duplicates |

## 3. Validation rules

| Rule | Requirement | Condition | Items tested | Result |
|---|---|---|---|---|
| V1 | FR2 | The training target is empty exactly when the week is out of stock | 98,835 rows | 0 fails |
| V2 | FR1, NFR4 | `lag_1` and `rolling_mean_4` match an independent recalculation from earlier weeks | 98,835 rows | 0 fails |

## 4. Coverage and anomalies

| Category | Observed coverage (history period) | Implication |
|---|---|---|
| StoreFormat 1 | 60 stores, 83 pairs; 11,939 usable training targets; 8.4% out of stock; 33.6% zero-sales weeks | Enough data, but far fewer examples than StoreFormat 2 |
| StoreFormat 2 | 5 stores, 513 pairs; 71,144 usable training targets; 11.7% out of stock; 44.8% zero-sales weeks | Dominates training; sales more irregular |
| StoreFormat 5 | 2 stores, 3 pairs; 443 usable training targets | Too few pairs for a separate accuracy estimate |
| History period | 157 weeks (12 April 2021 – 8 April 2024); 11.2% out of stock | Used for training and tuning |
| Test period | 8 weeks (15 April – 3 June 2024); 0.0% marked out of stock | Fits the trend; stock status treated as N.V. |
| Out-of-stock trend | 26.5% of weeks in 2021, 11.7% in 2022, 2.4% in 2023, 0.9% in 2024 (history weeks) | Older weeks reflect conditions that no longer apply |
| Anomalies | 239 weeks above a pair's mean + 5 standard deviations; total sales peak on 18 December 2023 | Retained as likely real seasonal demand; cause N.V. |

Store formats are anonymised codes. The data does not say which format is a large or small store.

## 5. Bias, privacy and data risks

| Risk | Effect | Mitigation |
|---|---|---|
| Hidden demand during stockouts | Model under-predicts products that often run out | Exclude out-of-stock weeks from training (FR2), already applied |
| Store format imbalance (513 of 599 pairs in StoreFormat 2) | Model may fit StoreFormat 2 better | Report accuracy separately for StoreFormat 1 and 2 (RAI2) |
| Short sales history for new products in future data | Less reliable predictions | Warning shown to the manager (RAI1) |
| Stock flags may sometimes be wrong | Some stockouts may be missed | The manager reviews all suggestions (RAI3) |
| Test-week stock flags cannot be verified | Test accuracy may include unflagged stockouts | Report test results with this limitation |
| Out-of-stock rate changed over time | Early weeks may mislead the model | Exclude out-of-stock weeks and check accuracy on recent periods |

No personal data is used; stores and products are anonymised. The CC BY 4.0 licence allows the data to be stored in this public repository with attribution, and the manifest records where it came from and how it was processed.

## 6. Quality-gate decision

**GO WITH CONDITIONS.** The audited output is complete, consistent and traceable to its source, and is suitable for model development and evaluation, provided that:

1. out-of-stock weeks are excluded from training and from accuracy scoring;
2. results are reported separately for StoreFormat 1 and StoreFormat 2;
3. test-week stock status is treated as not verified.

The decision will be reviewed when new data is added, when the source version or feature logic changes, or if accuracy differs between store formats beyond the RAI2 limit.
