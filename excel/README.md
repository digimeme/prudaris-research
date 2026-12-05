# Synthetic mortgage prediction verification

[Open the workbook](synthetic_verification.xlsx) to trace the illustrative predictions from four synthetic inputs to their final grades. The workbook contains ordinary Excel formulas, fitted parameters from the public simulation and 50 synthetic reference observations. Excel can recalculate it without macros, external links, Python or an add-in.

## Reading a prediction

1. Find a synthetic case in **Inputs**. Columns C through F contain payment burden, equity buffer, arrears count and reserve months in model order. Payment burden and equity use whole percentages (35 denotes 35%). Arrears are counts and reserves are months of mortgage payments. A blank input represents missing information. Zero is a numeric value.
2. **Bins** and **Scorecard** map each numeric input to the interval beginning at its lower bound. Bin zero is open below the first cut. The worksheet uses the index −1 for the missing bin. It estimates the logistic margin from the intercept and four weighted evidence terms, then converts the margin to a probability. The score increases by the stated points-to-double-odds factor each time the good-to-bad odds double.
3. **Nodes**, **Tree paths** and **Leaf weights** show the 24-tree calculation. At a numeric split a value below the threshold goes to the yes child. Equality goes to the no child. A blank follows the recorded missing child. Each prediction adds the 24 selected leaf weights to the exported native base margin and applies the logistic transformation.
4. **Results** contains predictions, continuous scorecard points and risk grades. Both models assign equality at a grade cutoff to the higher-risk grade. **Overview** calculates the reference-case event rate, mean forecast, Brier score and AUC. The reference cases include deliberately selected grades and missing values. The full cohort metrics are in [the model validation tables](../outputs/metrics.csv).

## Repeating the checks

On Windows with desktop Microsoft Excel and the study’s Python dependencies, install `pywin32==309`. From the repository root, run

```powershell
python -B excel/verify_excel.py --full
```

The verifier opens its own hidden, read-only Excel session. It compares bins, weights, individual tree paths, margins, probabilities, scores and grades with the published reference cases and the native XGBoost model. It also exercises each WoE or tree cut at the boundary and a quarter-unit to either side, tests missing features and checks the workbook’s reference-case validation formulas. With `--full` it regenerates the entire synthetic portfolio in memory, scores batches through Excel, and calculates cohort validation metrics from those Excel predictions for comparison with the published table. The workbook retains its original 50 reference cases. [Verification receipt](verification.json)

The [builder](build_workbook.mjs) recreates the formula workbook from the public model and reference-case exports. A Node.js environment with authorized access to `@oai/artifact-tool` 2.8.206 is required for this optional step. Run `node excel/build_workbook.mjs`, followed by `python -B excel/verify_excel.py --refresh --full --receipt excel/verification.json`. The refresh command saves native Excel formula caches, clears the local save path and normalizes Office author metadata before reopening the workbook for verification.

Excel sums its numeric inputs in double precision. Native XGBoost accumulates the boosting margin in single precision, so small numerical differences are expected. The receipt gives absolute tolerances and observed maximum errors. Grade, bin and terminal-node comparisons use exact equality. Checks on the regenerated cohorts cover counts, positive counts, observed and predicted event rates, AUC, Gini, KS and Brier score. Stability bands, SHAP attribution and model training are documented in the synthetic Python study.

## Workbook editions and previews

The Overview links jump to the inputs, scorecard, tree paths and results. Fixed parameter sheets retain their fitted values. Shaded input cells hold the four editable synthetic predictors. Each worksheet has a finite print area. On wide sheets the case column repeats so individual records can be traced across pages.

The [preview script](render_previews.py) opens the saved workbook read-only in a separate Windows Excel process and captures named print regions using Poppler and Pillow. It strips page headers, footers, screen chrome and filesystem metadata from the images. Displayed separators vary with the native Excel locale.

```powershell
python -B excel/render_previews.py docs/figures --receipt workbook-previews.json
```
