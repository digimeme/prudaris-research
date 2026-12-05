# Prudaris Research · Synthetic mortgage scorecards

This reproducible study asks how a conventional weight-of-evidence logistic scorecard and boosted trees perform when a fictional mortgage portfolio changes over time. A purpose-built generator creates every predictor and outcome from explicit, invented assumptions. All coefficients, tree structures, grades, explanations and charts are fitted to or calculated from these simulated loans. The results are illustrative.

Across 4,800 fictional test loans the simulated twelve-month payment failure rate reached 14.00%. Mean predicted probabilities were 10.95% for logistic regression and 10.88% for XGBoost. The models retained similar discrimination, with ROC AUCs of 0.7991 and 0.8020. Both underestimated event frequency in the shifted portfolio.

| Resource | What it contains |
| --- | --- |
| [Technical brochure](docs/technical-brochure.pdf) | Research design, principal findings and their limitations. |
| [Methodology](docs/methodology.md) | Generating distributions and outcome law, cohort windows, missing-value rules, score scaling, TreeSHAP and validation measures. |
| [Reproduction guide](docs/reproduction.md) | Python environment, fit, output specifications, checks and regeneration of the complete synthetic portfolio. |
| [Reference cases](outputs/reference_cases.csv) | Fifty invented cases with model forecasts, scores, grades and tree paths. |
| [Excel prediction verification](excel/README.md) | Formula workbook, native Excel verification and instructions for checking predictions. |
| [Prudaris Research](https://www.prudaris.com/research) | Interactive synthetic examples, downloads and enquiries. |

The simulation assigns one observation per fictional loan and provides complete follow-up for its twelve-month target. It models neither application screening nor loss to follow-up. Its performance statistics describe this experiment alone.

See [public demonstration terms](LICENSE.md) for permissions and [third-party notices](THIRD_PARTY_NOTICES.md) for external dependencies.
