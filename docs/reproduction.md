# Reproducing the synthetic study

The worked example runs offline after the Python dependencies are installed. Python 3.12.9 was used for the reference calculation. From the repository root, run the following commands in a Python environment containing the versions in the requirements file.

~~~sh
python -m pip install -r requirements.txt
python src/run_study.py
python -m unittest discover -s tests -v
~~~

The simulator reads no portfolio files and accepts no external data source. To regenerate the complete 18,000-row invented portfolio and a fresh set of model outputs in a separate directory, run

~~~sh
python src/run_study.py --output synthetic-run --export-portfolio
~~~

## Reference files

| File in outputs | Meaning |
| --- | --- |
| model.json | Ordered predictor definitions, fitted WoE weights and cutoffs, coefficients and intercept, continuous score scaling, grade bands, tree paths, missing directions, leaves and starting margin. |
| booster.json | Native XGBoost serialisation for the separately fitted synthetic challenger. |
| reference_cases.csv | Fifty invented test loans covering observed grades and records with missing inputs, with formula reference results and 24 leaf identifiers per loan. Blank predictor cells represent missing input. The case selection is for verification. |
| woe.csv | Development events and non-events per bin, fitted WoE values and information-value contributions. |
| metrics.csv and summary.json | Whole-cohort discrimination, probability error, predicted and simulated event rates, and stability. |
| calibration.csv | Mean forecast and simulated event rate per occupied fixed development band. |
| stability.csv | Smoothed development and evaluation band shares and each band's PSI contribution. |
| shap_summary.csv | Test-cohort mean absolute native SHAP margin contributions by predictor. |
| validation.png | Test calibration and mean absolute margin contributions for the illustrative portfolio. |

## Independent verification

The pinned study references are in `outputs/`. From the repository root, run the following to compare all nine numerical output files and regenerate the three public charts. Source tables, labels and held-out interpretations are documented in the [figure register](figures/README.md).

```sh
python tools/compare_run.py outputs synthetic-run
python src/exhibits.py --source synthetic-run --output synthetic-run/figures
```

Use the comparison option `--byte-identical` on the pinned reference platform. Other platforms use exact identifiers, counts and text, plus explicit floating-point tolerances (1e-8 absolute or 1e-7 relative). The chart file bytes changed in the design edition. A fresh render with the same fonts and pinned numerical/plotting environment reproduces the new exhibits.

The unit checks cover the chronological split, event counts, bin and grade boundaries, scale, reference margins, leaf assignments, SHAP additivity and Brier score. The separate [native Excel procedure](../excel/README.md) verifies Excel-specific numerical tolerances, every cohort and the final XLSX checksum. The published formula workbook supports offline scoring. Training, SHAP and population monitoring run in Python. Use the optional portfolio-export flag to write the full 18,000 simulated observations locally. The runnable research source is a Python script.


## Optional publication build

The [brochure generator](../src/build_brochure.py) uses separately installed ReportLab, the shared fonts, the published model tables and the matching final workbook verification receipt. Install `requirements-publication.txt` and run `python src/build_brochure.py` after completing workbook verification. Review the resulting A4 PDF before staging it for distribution. The core simulation does not import ReportLab.
