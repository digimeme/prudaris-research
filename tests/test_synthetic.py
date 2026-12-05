"""Regression checks for the synthetic study's generation, transformations and saved models."""

import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np
import xgboost as xgb


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from run_study import assign_bins, grade, score
from simulate import FEATURES, simulate


class SyntheticStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((ROOT / "outputs/model.json").read_text(encoding="utf-8"))
        cls.data = simulate()
        cls.summary = json.loads((ROOT / "outputs/summary.json").read_text(encoding="utf-8"))

    def test_temporal_separation_and_event_controls(self):
        self.assertTrue(self.data.synthetic_id.is_unique)
        splits = [self.data[self.data.cohort == name] for name in ("development", "validation", "test")]
        self.assertEqual([(len(d), d.observed.sum()) for d in splits], [(9600, 801), (3600, 377), (4800, 672)])
        for earlier, later in zip(splits, splits[1:]):
            self.assertLess(earlier.outcome_window_end.max(), later.origin.min())

    def test_bin_edges_and_score_scale(self):
        indices = assign_bins(np.array([3.99, 4, 8, np.nan]), [4, 8])
        np.testing.assert_array_equal(indices, [0, 1, 2, 3])
        np.testing.assert_array_equal(grade([0.0449999, 0.045, 0.10, 0.22, 0.40]), list("ABCDE"))
        self.assertAlmostEqual(score(-np.log(12)), 510)
        self.assertAlmostEqual(score(-np.log(24)), 542)

    def test_synthetic_examples_replay_from_exported_parameters(self):
        with (ROOT / "outputs/reference_cases.csv").open(newline="", encoding="utf-8") as handle:
            cases = list(csv.DictReader(handle))
        self.assertEqual(len(cases), self.summary["test_reference_cases"])
        for row in cases:
            margin = self.model["intercept"]
            for term in self.model["bins"]:
                raw = row[term["feature"]]
                weight = term["missing_woe"] if not raw else term["woe"][sum(float(raw) >= c for c in term["cutpoints"])]
                margin += weight * term["coefficient"]
            self.assertAlmostEqual(float(row["logistic_margin"]), margin, places=12)
            self.assertAlmostEqual(float(row["score"]), score(margin), places=9)
            self.assertAlmostEqual(float(row["logistic_pd"]), 1 / (1 + np.exp(-margin)), places=12)
            self.assertEqual(row["logistic_grade"], grade(float(row["logistic_pd"])))

            tree_margin = np.float32(self.model["booster"]["base_margin"])
            actual_leaves = []
            for tree in self.model["booster"]["trees"]:
                node = tree[0]
                while "leaf" not in node:
                    value = row[node["feature"]]
                    if value == "":
                        child = node["missing"]
                    else:
                        child = node["yes"] if float(value) < node["threshold"] else node["no"]
                    node = tree[child]
                tree_margin += np.float32(node["leaf"])
                actual_leaves.append(node["node"])
            self.assertEqual([int(x) for x in row["leaf_ids"].split()], actual_leaves)
            self.assertAlmostEqual(float(row["xgb_margin"]), float(tree_margin), places=5)
            self.assertAlmostEqual(float(row["xgb_pd"]), 1 / (1 + np.exp(-float(tree_margin))), places=6)
            self.assertEqual(row["xgb_grade"], grade(float(row["xgb_pd"])))

    def test_native_shap_additivity_and_frozen_test_brier(self):
        tree = xgb.Booster(params={"nthread": 1})
        tree.load_model(ROOT / "outputs/booster.json")
        sample = self.data[self.data.cohort == "test"]
        matrix = xgb.DMatrix(sample[FEATURES], nthread=1)
        np.testing.assert_allclose(tree.predict(matrix, pred_contribs=True).sum(axis=1),
                                   tree.predict(matrix, output_margin=True), rtol=0, atol=1e-5)
        pd_values = tree.predict(matrix).astype(float)
        self.assertAlmostEqual(np.mean((sample.observed - pd_values) ** 2), 0.09566814194708727, places=10)


if __name__ == "__main__":
    unittest.main()
