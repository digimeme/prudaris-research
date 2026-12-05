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

The release checks regenerated all ten model and exhibit files in a fresh output directory from a different working directory. Their bytes matched the reference files in the tested environment. The optional complete portfolio contained 18,000 invented records. The unit checks reproduced the split and event counts, bin and grade boundaries, score scaling, reference case margins, grades and leaf assignments, test-cohort SHAP additivity and test Brier score. Floating-point and rendering libraries can produce small differences on other platforms.
