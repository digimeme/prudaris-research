"""Fit and validate two classifiers on an independently simulated mortgage portfolio."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score, roc_curve
import xgboost as xgb

from simulate import FEATURES, simulate


REPOSITORY = Path(__file__).resolve().parents[1]
DESCRIPTION = "Illustrative results from independently generated synthetic mortgages."
SEED = 48713
CUTS = {
    "payment_burden": [24, 34, 44, 54],
    "equity_buffer": [0, 12, 25, 38],
    "arrears_count": [1, 2, 3],
    "reserve_months": [2, 5, 9, 13],
}
GRADE_UPPER = [0.045, 0.10, 0.22, 0.40]
GRADE_NAMES = ["A", "B", "C", "D", "E"]
SCORE = {"points_at_reference": 510, "reference_odds_good_bad": 12, "points_to_double_odds": 32}


def assign_bins(values, cuts):
    # Numeric intervals start at each cut. The last element of the weight vector is for missing values.
    return np.where(np.isnan(values), len(cuts) + 1, np.searchsorted(cuts, values, side="right"))


def fit_scorecard(data, development):
    terms, evidence = [], []
    transformed = np.empty((len(data), len(FEATURES)))
    outcomes = data.loc[development, "observed"].to_numpy()
    for column, feature in enumerate(FEATURES):
        cuts = CUTS[feature]
        bins = assign_bins(data[feature].to_numpy(), cuts)
        count = len(cuts) + 2
        fitted_bins = bins[development]
        positive = np.bincount(fitted_bins[outcomes == 1], minlength=count)
        negative = np.bincount(fitted_bins[outcomes == 0], minlength=count)
        dist1 = (positive + 0.5) / (positive.sum() + 0.5 * count)
        dist0 = (negative + 0.5) / (negative.sum() + 0.5 * count)
        weights = np.log(dist1 / dist0)
        transformed[:, column] = weights[bins]
        iv = (dist1 - dist0) * weights
        for j in range(count):
            evidence.append({"feature": feature, "bin": j, "missing": j == count - 1,
                             "events": int(positive[j]), "non_events": int(negative[j]),
                             "woe": weights[j], "iv_contribution": iv[j]})
        terms.append({"feature": feature, "cutpoints": cuts, "woe": weights[:-1].tolist(),
                      "missing_woe": float(weights[-1]), "information_value": float(iv.sum())})
    logistic = LogisticRegression(C=1.0, solver="lbfgs", tol=1e-11, max_iter=500)
    logistic.fit(transformed[development], outcomes)
    for term, coefficient in zip(terms, logistic.coef_[0]):
        term["coefficient"] = float(coefficient)
    return terms, float(logistic.intercept_[0]), logistic.decision_function(transformed), evidence


def export_trees(native):
    trees = []
    for tree in native["learner"]["gradient_booster"]["model"]["trees"]:
        nodes = []
        for i, left in enumerate(tree["left_children"]):
            value = float(np.float32(tree["split_conditions"][i]))
            if left == -1:
                nodes.append({"node": i, "leaf": value})
            else:
                right = tree["right_children"][i]
                nodes.append({"node": i, "feature": FEATURES[tree["split_indices"][i]],
                              "threshold": value, "yes": left, "no": right,
                              "missing": left if tree["default_left"][i] else right})
        trees.append(nodes)
    return trees


def probabilities(margins):
    return 1 / (1 + np.exp(-np.asarray(margins, dtype=float)))


def grade(p):
    return np.array(GRADE_NAMES)[np.searchsorted(GRADE_UPPER, p, side="right")]


def score(margin):
    factor = SCORE["points_to_double_odds"] / np.log(2)
    return SCORE["points_at_reference"] + factor * (-margin - np.log(SCORE["reference_odds_good_bad"]))


def validation_tables(data, predictions):
    metrics, calibration, stability = [], [], []
    for model, probabilities_ in predictions.items():
        p = np.asarray(probabilities_, dtype=float)
        dev = data["cohort"].eq("development").to_numpy()
        edges = np.unique(np.quantile(p[dev], np.arange(1, 10) / 10))
        bins = np.searchsorted(edges, p, side="right")
        size = len(edges) + 1
        baseline = np.bincount(bins[dev], minlength=size)
        dev_share = (baseline + 0.5) / (baseline.sum() + 0.5 * size)
        for name in ["development", "validation", "test"]:
            selected = data["cohort"].eq(name).to_numpy()
            y = data.loc[selected, "observed"].to_numpy()
            pred, grouped = p[selected], bins[selected]
            fpr, tpr, _ = roc_curve(y, pred, drop_intermediate=False)
            auc = roc_auc_score(y, pred)
            counts = np.bincount(grouped, minlength=size)
            share = (counts + 0.5) / (len(y) + 0.5 * size)
            terms = (share - dev_share) * np.log(share / dev_share)
            for i in range(size):
                group = grouped == i
                stability.append({"model": model, "cohort": name, "band": i + 1,
                                  "development_count": int(baseline[i]), "count": int(counts[i]),
                                  "development_share_smoothed": dev_share[i], "share_smoothed": share[i],
                                  "psi_contribution": terms[i]})
                if group.any():
                    calibration.append({"model": model, "cohort": name, "band": i + 1,
                                        "count": int(group.sum()), "events": int(y[group].sum()),
                                        "mean_pd": float(pred[group].mean()),
                                        "observed_rate": float(y[group].mean())})
            metrics.append({"model": model, "cohort": name, "count": len(y), "events": int(y.sum()),
                            "observed_rate": float(y.mean()), "mean_pd": float(pred.mean()), "auc": float(auc),
                            "gini": float(2 * auc - 1), "ks": float(np.max(tpr - fpr)),
                            "brier": float(brier_score_loss(y, pred)), "psi_vs_development": float(terms.sum())})
    return metrics, calibration, stability


def validation_figure(calibration, importance, output):
    fig, (ax, drivers) = plt.subplots(1, 2, figsize=(9.2, 3.9), constrained_layout=True)
    colors = {"logistic": "#755723", "xgboost": "#006c67"}
    for name, label in [("logistic", "WoE logistic"), ("xgboost", "XGBoost")]:
        groups = [r for r in calibration if r["model"] == name and r["cohort"] == "test"]
        ax.plot([100 * r["mean_pd"] for r in groups], [100 * r["observed_rate"] for r in groups],
                "o-" if name == "xgboost" else "s--", color=colors[name], label=label, markersize=4)
    limit = max(ax.get_xlim()[1], ax.get_ylim()[1])
    ax.plot([0, limit], [0, limit], ":", color="#75838b", label="Equality")
    ax.set(xlim=(0, limit), ylim=(0, limit), xlabel="Mean forecast (%)", ylabel="Realised event rate (%)",
           title="Calibration in the synthetic test cohort")
    ax.legend(frameon=False, fontsize=8)
    ranked = sorted(importance, key=lambda r: r["mean_abs_contribution"])
    drivers.barh([r["feature"].replace("_", " ") for r in ranked],
                 [r["mean_abs_contribution"] for r in ranked], color="#176b70")
    drivers.set(xlabel="Mean absolute contribution (log-odds)", title="What drives the synthetic tree score?")
    for plot in (ax, drivers):
        plot.spines[["top", "right"]].set_visible(False)
    fig.savefig(output / "validation.png", dpi=180)
    plt.close(fig)


def run(output, export_portfolio):
    output.mkdir(exist_ok=True, parents=True)
    data = simulate(SEED)
    assert data.synthetic_id.is_unique
    cohorts = [data[data.cohort == name] for name in ("development", "validation", "test")]
    assert all(a.outcome_window_end.max() < b.origin.min() for a, b in zip(cohorts, cohorts[1:]))
    dev = data.cohort.eq("development").to_numpy()
    test = data.cohort.eq("test").to_numpy()
    terms, intercept, margins, evidence = fit_scorecard(data, dev)
    logistic_pd = probabilities(margins)
    parameters = {"objective": "binary:logistic", "base_score": 0.12, "max_depth": 3, "eta": 0.18,
                  "min_child_weight": 10, "subsample": 1.0, "colsample_bytree": 1.0, "lambda": 2.0,
                  "tree_method": "hist", "nthread": 1, "seed": SEED}
    train = xgb.DMatrix(data.loc[dev, FEATURES], label=data.loc[dev, "observed"], nthread=1)
    tree = xgb.train(parameters, train, num_boost_round=24)
    matrix = xgb.DMatrix(data[FEATURES], nthread=1)
    tree_margin = tree.predict(matrix, output_margin=True)
    tree_pd = tree.predict(matrix)
    tree.save_model(output / "booster.json")
    native = json.loads((output / "booster.json").read_text(encoding="utf-8"))
    base_p = float(np.float32(parameters["base_score"]))
    # XGBoost's logistic objective converts the initial probability using float32 log arithmetic.
    base_margin = float(-np.log(np.float32(1.0) / np.float32(base_p) - np.float32(1.0)))
    booster = {"objective": parameters["objective"], "base_score": base_p, "base_margin": base_margin,
               "rounds": 24, "training_parameters": parameters, "trees": export_trees(native)}
    model = {"scope": DESCRIPTION, "features": FEATURES, "bins": terms, "intercept": intercept, "score": SCORE,
             "grade_names": GRADE_NAMES, "grade_upper_pd": GRADE_UPPER, "booster": booster}
    (output / "model.json").write_text(json.dumps(model, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    metrics, calibration, stability = validation_tables(data, {"logistic": logistic_pd, "xgboost": tree_pd})
    for name, rows in [("metrics", metrics), ("calibration", calibration), ("stability", stability), ("woe", evidence)]:
        pd.DataFrame(rows).to_csv(output / (name + ".csv"), index=False)

    test_matrix = xgb.DMatrix(data.loc[test, FEATURES], nthread=1)
    contributions = tree.predict(test_matrix, pred_contribs=True)
    error = np.max(np.abs(contributions.sum(axis=1) - tree_margin[test]))
    assert error <= 1e-5
    importance = [{"feature": f, "mean_abs_contribution": float(np.abs(contributions[:, i]).mean())}
                  for i, f in enumerate(FEATURES)]
    pd.DataFrame(importance).to_csv(output / "shap_summary.csv", index=False)
    validation_figure(calibration, importance, output)

    lgrade, xgrade = grade(logistic_pd), grade(tree_pd)
    selected = list(np.flatnonzero(test)[::125])
    for values in (lgrade, xgrade):
        selected.extend(np.flatnonzero(test & (values == g))[0] for g in np.unique(values[test]))
    for f in FEATURES:
        selected.append(np.flatnonzero(test & data[f].isna().to_numpy())[0])
    rows = sorted(set(selected))
    cases = data.loc[rows, ["synthetic_id", *FEATURES, "observed"]].rename(columns={"synthetic_id": "case_id"}).copy()
    for col, values in [("logistic_margin", margins), ("logistic_pd", logistic_pd), ("score", score(margins)),
                        ("logistic_grade", lgrade), ("xgb_margin", tree_margin.astype(float)),
                        ("xgb_pd", tree_pd.astype(float)), ("xgb_grade", xgrade)]:
        cases[col] = values[rows]
    leaf_ids = tree.predict(xgb.DMatrix(data.loc[rows, FEATURES], nthread=1), pred_leaf=True)
    cases["leaf_ids"] = [" ".join(map(str, line)) for line in leaf_ids.astype(int)]
    cases.to_csv(output / "reference_cases.csv", index=False)
    summary = {"scope": DESCRIPTION, "seed": SEED, "generated_loans": len(data), "trees": 24,
               "test_reference_cases": len(cases), "test_shap_cases": int(test.sum()),
               "max_abs_shap_margin_residual": float(error), "metrics": metrics}
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    if export_portfolio:
        data.to_csv(output / "synthetic_portfolio.csv", index=False)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=REPOSITORY / "outputs")
    parser.add_argument("--export-portfolio", action="store_true", help="Write all invented records alongside the results.")
    args = parser.parse_args()
    results = run(args.output, args.export_portfolio)
    print(f"Illustrative synthetic study: {results['generated_loans']} invented loans, {results['trees']} trees.")
