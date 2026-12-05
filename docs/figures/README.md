# Figure and workbook data

The charts use the study’s generated synthetic observations. Each loan has a single forecast date and a known twelve-month payment-failure outcome. [Methodology](../methodology.md) · [Chart generator](../../src/exhibits.py)

## Observed and forecast event rates

The observed event rate rises across later cohorts. Both models underestimate the test rate. The three estimates below are calculated on the same observations within each cohort. [Source table](../../outputs/metrics.csv)

| Cohort | Loans | Events | Observed | WoE logistic mean | XGBoost mean |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development | 9,600 | 801 | 8.34% | 8.34% | 8.40% |
| Validation | 3,600 | 377 | 10.47% | 9.45% | 9.48% |
| Test | 4,800 | 672 | 14.00% | 10.95% | 10.88% |

## Calibration by risk band

Each model uses its own fixed development score bands. In each occupied test band, compare the average forecast with the proportion of simulated failures. The diagonal marks equality. Band number alone does not identify the same loans across models. [Source with all cohort bands](../../outputs/calibration.csv)

| Model | Test band | Loans | Failures | Mean forecast | Observed |
| --- | ---: | ---: | ---: | ---: | ---: |
| WoE logistic | 1 | 245 | 1 | 0.66% | 0.41% |
| WoE logistic | 2 | 375 | 9 | 1.29% | 2.40% |
| WoE logistic | 3 | 388 | 16 | 1.96% | 4.12% |
| WoE logistic | 4 | 445 | 25 | 2.86% | 5.62% |
| WoE logistic | 5 | 416 | 23 | 3.85% | 5.53% |
| WoE logistic | 6 | 503 | 33 | 5.28% | 6.56% |
| WoE logistic | 7 | 526 | 46 | 7.34% | 8.75% |
| WoE logistic | 8 | 583 | 66 | 10.34% | 11.32% |
| WoE logistic | 9 | 563 | 116 | 16.43% | 20.60% |
| WoE logistic | 10 | 756 | 337 | 35.03% | 44.58% |
| XGBoost | 1 | 289 | 2 | 1.46% | 0.69% |
| XGBoost | 2 | 351 | 12 | 2.21% | 3.42% |
| XGBoost | 3 | 464 | 22 | 2.77% | 4.74% |
| XGBoost | 4 | 381 | 22 | 3.35% | 5.77% |
| XGBoost | 5 | 497 | 30 | 4.04% | 6.04% |
| XGBoost | 6 | 444 | 34 | 5.25% | 7.66% |
| XGBoost | 7 | 502 | 30 | 6.74% | 5.98% |
| XGBoost | 8 | 556 | 60 | 8.99% | 10.79% |
| XGBoost | 9 | 588 | 118 | 14.32% | 20.07% |
| XGBoost | 10 | 728 | 342 | 37.52% | 46.98% |

## XGBoost attribution

Mean absolute native TreeSHAP contribution to the fitted score margin across all 4,800 test loans. Absolute magnitude omits direction and has no causal interpretation. [Source table](../../outputs/shap_summary.csv)

| Predictor | Mean absolute contribution (log-odds) |
| --- | ---: |
| Payment Burden | 0.525373 |
| Arrears Count | 0.495729 |
| Equity Buffer | 0.484166 |
| Reserve Months | 0.321211 |

## Worksheet previews

The images show native Excel’s rendering of the distributed workbook. Overview covers 50 selected verification cases, including seven simulated failures. The workbook contains all 24 tree paths for each case. Displayed values are rounded for reading. [Download the formula workbook](../../excel/synthetic_verification.xlsx) · [Verification receipt](../../excel/verification.json)

| File | Worksheet cells | Contents |
| --- | --- | --- |
| [Overview](workbook-overview.png) | Overview!B2:D12 | Sample size, event count, observed rate, mean probability, Brier score and AUC. |
| [Scorecard results](workbook-logistic.png) | Results!B2:G13 | First seven selected cases with logistic margin, probability, points and grade. |
| [Tree paths](workbook-trees.png) | Tree paths!B2:H13 | Terminal node identifiers for the first six fitted trees of seven selected cases. |
