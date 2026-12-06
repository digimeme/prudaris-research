# Prudaris Research

Vahan Simonyan’s independent research on mortgage servicing remains private. This repository contains his public synthetic modelling demonstration.

## Mortgage risk across time

Trace a logistic scorecard and XGBoost tree paths in Excel. Every mortgage in this demonstration is simulated. The workbook recalculates with ordinary Excel formulas.

[Download the Excel workbook](excel/synthetic_verification.xlsx?raw=1) · [Read the technical brochure](docs/technical-brochure.pdf) · [Explore the synthetic study](https://www.prudaris.com/synthetic-mortgage-study) · [Excel Model Replication Lab](https://www.prudaris.com/excel-model-replication-lab)

### Quick start in Excel

1. Open the [formula workbook](excel/synthetic_verification.xlsx) in desktop Excel. **Overview** compares the 50 deliberately selected reference cases. Choose an internal link to follow a case.
2. Inspect the four synthetic predictors in **Inputs**. Trace a logistic prediction through **Bins** and **Scorecard**, or follow all 24 fitted trees through **Nodes**, **Tree paths** and **Leaf weights**.
3. Compare probabilities and grades in **Results**. The workbook scores frozen parameters. The Python study generates the synthetic mortgages and fits both models. [Workbook instructions](excel/README.md) · [Native verification receipt](excel/verification.json)

### What happened in the held-out cohort?

The later cohort included 4,800 simulated mortgages. In the following twelve months, 672 had a simulated payment failure (14.00%). The mean probability was 10.95% for the weight-of-evidence logistic scorecard and 10.88% for XGBoost. Both underestimated the event rate despite similar ranking performance (ROC AUC 0.7991 and 0.8020).

![Cohort comparison. The observed twelve-month event rate rose from 8.34% through 10.47% to 14.00%, while both mean forecasts remained below 11% in the test cohort.](docs/figures/cohort-calibration.png)

[Figure descriptions and data tables](docs/figures/README.md) · [Full-cohort model metrics](outputs/metrics.csv)

### Quick start in Python

Use Python 3.12.9 in a clean environment. From the repository root, run

```sh
python -m pip install -r requirements.txt
python src/run_study.py --output synthetic-run --export-portfolio
python -m unittest discover -s tests -v
python tools/compare_run.py outputs synthetic-run
```

The generator reads no portfolio files. It creates 18,000 fictional observations with complete twelve-month follow-up and a single outcome per loan. The 50 selected workbook records illustrate implementation paths. Use the full test cohort to interpret model performance. The study supplies no evidence of performance on real credit portfolios.

| Resource | Contents |
| --- | --- |
| [Formula workbook](excel/synthetic_verification.xlsx) and [technical brochure](docs/technical-brochure.pdf) | Follow the fitted scoring arithmetic and read the illustrated study. |
| [Output files](outputs) and [synthetic study](https://www.prudaris.com/synthetic-mortgage-study) | Full model exports, interactive examples and research downloads. |
| [Methodology](docs/methodology.md) | Outcome law, chronology, missing values, WoE, model parameters, grading and TreeSHAP. |
| [Reproduction guide](docs/reproduction.md) | Pinned environment, numerical checks, file formats and exhibit generation. |
| [Reference cases](outputs/reference_cases.csv) | Fifty cases with scores, grades and terminal nodes. |
| [Verification](excel/verification.json) | Native Excel version, binary SHA-256, boundaries, score errors and cohort results. |
| [Release procedure](docs/release.md) and [changelog](CHANGELOG.md) | Versioning, artifact reconciliation and candidate changes. |

### Citation and permitted use

Cite Vahan Simonyan, *Mortgage risk across time*, Prudaris Research, with the exact Git commit or release identifier used. [Machine-readable citation](CITATION.cff)

The repository licence covers the original synthetic models, code, workbook and documentation published here. It permits local evaluation, teaching and independent verification. Contact Prudaris for commercial integration or other redistribution. Third-party software and fonts retain their own licences. [Demonstration terms](LICENSE.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
