"""Compare all numerical release outputs across pinned Python environments."""
import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path

FILES = ("booster.json", "calibration.csv", "metrics.csv", "model.json", "reference_cases.csv",
         "shap_summary.csv", "stability.csv", "summary.json", "woe.csv")
INTEGER = re.compile(r"-?\d+\Z")


def compare(expected, actual, location):
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or expected.keys() != actual.keys():
            raise ValueError(f"Different fields at {location}")
        for key in expected:
            compare(expected[key], actual[key], f"{location}/{key}")
        return
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) != len(actual):
            raise ValueError(f"Different record counts at {location}")
        for index, (left, right) in enumerate(zip(expected, actual)):
            compare(left, right, f"{location}/{index}")
        return
    if expected == actual:
        return
    # Preserve identifiers, cut/node indices, counts, missing fields and categorical labels.
    if type(expected) in (float, str) and not INTEGER.fullmatch(str(expected)):
        try:
            # Small differences in floating-point libraries are expected across platforms.
            if math.isclose(float(expected), float(actual), rel_tol=1e-7, abs_tol=1e-8):
                return
        except (TypeError, ValueError):
            pass
    raise ValueError(f"Different values at {location}: {expected!r}, {actual!r}")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix == ".csv":
            return list(csv.DictReader(stream))
        return json.load(stream)


def check(reference, candidate, require_bytes=False):
    report = {}
    for name in FILES:
        left, right = reference / name, candidate / name
        compare(read(left), read(right), name)
        digest = hashlib.sha256(right.read_bytes()).hexdigest()
        identical = left.read_bytes() == right.read_bytes()
        if require_bytes and not identical:
            raise ValueError(f"Byte mismatch for {name}")
        report[name] = {"semantic_match": True, "identical_bytes": identical, "sha256": digest}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--byte-identical", action="store_true")
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    result = json.dumps(check(args.reference, args.candidate, args.byte_identical), indent=2)
    if args.receipt:
        args.receipt.write_text(result + "\n", encoding="utf-8")
    print(result)
