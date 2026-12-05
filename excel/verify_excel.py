"""Recalculate and test the illustrative workbook in a separate desktop Excel instance."""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import tempfile
from bisect import bisect_right
from datetime import datetime, timezone
from importlib.metadata import version
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import win32com.client
import xgboost as xgb
from sklearn.metrics import roc_auc_score, roc_curve

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "outputs"
WORKBOOK = HERE / "synthetic_verification.xlsx"
LIMITS = dict(logistic_margin=1e-10, logistic_pd=1e-12, score=1e-8, xgb_margin=3e-6, xgb_pd=8e-7)


def require(condition, message):
    if not condition:
        raise ValueError(message)


@contextmanager
def excel_book(read_only):
    excel = win32com.client.DispatchEx("Excel.Application")
    try:
        excel.Visible = False
        excel.DisplayAlerts = False
        excel.AskToUpdateLinks = False
        excel.AutomationSecurity = 3
        book = excel.Workbooks.Open(str(WORKBOOK), UpdateLinks=0, ReadOnly=read_only, AddToMru=False)
        try:
            yield excel, book
        finally:
            book.Close(SaveChanges=False)
    finally:
        excel.Quit()


def clean_metadata():
    """Remove machine-specific author and local save path that desktop Excel records."""
    with tempfile.TemporaryDirectory(dir=HERE) as directory:
        dest = Path(directory) / WORKBOOK.name
        with ZipFile(WORKBOOK) as source, ZipFile(dest, "w") as target:
            for part in source.infolist():
                # Excel embeds machine-specific printer drivers when it saves a print area.
                # Keep portable A4 settings and strip only the optional device settings.
                if part.filename.startswith("xl/printerSettings/"):
                    continue
                data = source.read(part)
                if part.filename.startswith("xl/worksheets/_rels/") and part.filename.endswith(".rels"):
                    data = re.sub(rb'<Relationship\b[^>]*Type="[^"]*/printerSettings"[^>]*/>', b"", data)
                    if b"<Relationship " not in data:
                        continue
                if part.filename.startswith("xl/worksheets/") and part.filename.endswith(".xml"):
                    data = re.sub(rb'(<pageSetup\b[^>]*?) r:id="[^"]+"', rb"\1", data)
                if part.filename == "[Content_Types].xml":
                    data = re.sub(rb'<Default\b[^>]*ContentType="[^"]*printerSettings"[^>]*/>', b"", data)
                if part.filename == "xl/workbook.xml":
                    data = re.sub(rb"<mc:AlternateContent[^>]*>(?:(?!</mc:AlternateContent>).)*?<\w+:absPath\s[^>]*?/>.*?</mc:AlternateContent>", b"", data, flags=re.S)
                    data = re.sub(rb"<\w+:absPath\s[^>]*?/>", b"", data)
                if part.filename == "docProps/core.xml":
                    for tag in [b"dc:creator", b"cp:lastModifiedBy"]:
                        data = re.sub(b"<"+tag+b">[^<]*</"+tag+b">", b"<"+tag+b">Prudaris Research</"+tag+b">", data)
                target.writestr(part, data)
        os.replace(dest, WORKBOOK)
    with ZipFile(WORKBOOK) as parts:
        require(parts.testzip() is None, "Bad workbook ZIP")
        for name in parts.namelist():
            require(not any(x in name.lower() for x in ["externalinks","externallinks","vba","connections","embedding","customxml","printersettings"]), "Unexpected part "+name)
            if name.endswith((".xml", ".rels")):
                data = parts.read(name)
                require(not re.search(rb"(?<![A-Za-z])[A-Za-z]:[\\/]|file:///|TargetMode=\"External\"|\\\\[^\s<]+\\", data), "External reference in "+name)


def native_predictions(model, native, records):
    """Reference continuous values and terminal node identifiers for fresh test inputs."""
    x = np.asarray([[np.nan if r[f] in (None, "") else float(r[f]) for f in model["features"]] for r in records])
    indices = np.empty(x.shape, dtype=int)
    weights = np.empty_like(x)
    for j, b in enumerate(model["bins"]):
        ids = np.searchsorted(b["cutpoints"], x[:, j], side="right")
        ids[np.isnan(x[:, j])] = -1
        weights[:, j] = np.array([*b["woe"], b["missing_woe"]])[ids]
        indices[:, j] = ids
    margin = model["intercept"] + weights @ [b["coefficient"] for b in model["bins"]]
    pd = 1 / (1 + np.exp(-margin))
    s = model["score"]
    points = s["points_at_reference"] + s["points_to_double_odds"] / math.log(2) * (-margin - math.log(s["reference_odds_good_bad"]))
    matrix = xgb.DMatrix(x, feature_names=model["features"], nthread=1)
    return indices, weights, margin, pd, points, native.predict(matrix, output_margin=True), native.predict(matrix), native.predict(matrix, pred_leaf=True)


def test_rows(excel, book, model, native, records, write_inputs=False, exported=False):
    bins, weights, margin, pd, points, xm, xp, leaves = native_predictions(model, native, records)
    last = 6 + len(records)
    if write_inputs:
        values = []
        for r in records:
            fields = [None if r[f] in (None, "") else float(r[f]) for f in model["features"]]
            values.append([r["case_id"], *fields, int(r["observed"])])
        book.Worksheets("Inputs").Range("B7:G"+str(last)).Value = values
        excel.Calculate()
    scores = book.Worksheets("Scorecard").Range("C7:J"+str(last)).Value2
    results = book.Worksheets("Results").Range("B7:J"+str(last)).Value2
    tree_sheet = book.Worksheets("Tree paths")
    path = tree_sheet.Range(tree_sheet.Cells(7, 3), tree_sheet.Cells(last, 2+leaves.shape[1])).Value2
    require(np.array_equal(path, leaves), f"Terminal node mismatch, Excel dimensions {np.shape(path)}, native {leaves.shape}")
    require(np.array_equal([row[:4] for row in scores], bins), "WoE bin mismatch")
    require(np.allclose([row[4:] for row in scores], weights, rtol=0, atol=1e-13), "WoE value mismatch")
    errors = {key: 0.0 for key in LIMITS}
    def grade(value):
        return model["grade_names"][bisect_right(model["grade_upper_pd"], value)]
    for i, (r, result) in enumerate(zip(records, results)):
        case, y, m, p, s, g, tx, tp, tg = result
        require(case == r["case_id"] and y == int(r["observed"]), "Case alignment mismatch")
        if exported:
            require(tuple(map(int, r["leaf_ids"].split())) == tuple(path[i]), "CSV leaf mismatch")
        for key, value, target in zip(LIMITS, [m,p,s,tx,tp], [margin[i], pd[i], points[i], xm[i], xp[i]]):
            err = abs(value - float(target))
            if exported:
                err = max(err, abs(value - float(r[key])))
            errors[key] = max(errors[key], err)
            require(err <= LIMITS[key], f"{case} {key} residual {err}")
        require(g == grade(pd[i]) and tg == grade(xp[i]), "Native grade mismatch for "+case)
        if exported:
            require(g == r["logistic_grade"] and tg == r["xgb_grade"], "CSV grade mismatch")
    return errors, np.array([(r[1], r[3], r[7]) for r in results], dtype=float)


def metrics(data):
    y = data[:, 0]
    output = {}
    for c, name in enumerate(["logistic","xgboost"], 1):
        p = data[:, c]
        fpr, tpr, _ = roc_curve(y, p, drop_intermediate=False)
        auc = float(roc_auc_score(y, p))
        output[name] = dict(count=len(y), events=int(y.sum()), observed_rate=float(y.mean()),
                            mean_pd=float(p.mean()), brier=float(np.mean((p-y)**2)),
                            auc=auc, gini=2*auc-1, ks=float(np.max(tpr-fpr)))
    return output


def boundary_cases(model):
    features = model["features"]
    base = dict(zip(features, [35, 19, 1, 7]))
    rows = []
    for b in model["bins"]:
        feature = b["feature"]
        thresholds = set(b["cutpoints"])
        for tree in model["booster"]["trees"]:
            thresholds.update(n["threshold"] for n in tree if n.get("feature") == feature)
        values = [None, *sorted({t+d for t in thresholds for d in [-0.25,0,0.25]})]
        for x in values:
            rows.append({**base, feature:x, "case_id":"PROBE-"+str(len(rows)+1), "observed":len(rows)%2})
    rows.append({**dict.fromkeys(features, None),"case_id":"PROBE-ALL-MISSING","observed":0})
    return rows


def batches(excel, book, model, native, records, size):
    errors = {k:0.0 for k in LIMITS}
    chunks = []
    for start in range(0, len(records), size):
        err, block = test_rows(excel, book, model, native, records[start:start+size], write_inputs=True)
        errors = {k:max(errors[k],err[k]) for k in errors}
        chunks.append(block)
    return errors, np.concatenate(chunks)


def configure_print(book):
    """Set a finite print area, with repeatable identifiers on wide model sheets."""
    pages_wide = {"Scorecard": 3, "Tree paths": 4, "Leaf weights": 4, "Results": 2}
    for sheet in book.Worksheets:
        # Search formulas and values. Formatted but unused cells do not extend the printout.
        last_row = sheet.Cells.Find("*", LookIn=-4123, SearchOrder=1, SearchDirection=2).Row
        last_col = sheet.Cells.Find("*", LookIn=-4123, SearchOrder=2, SearchDirection=2).Column
        setup = sheet.PageSetup
        setup.PrintArea = sheet.Range(sheet.Cells(2, 2), sheet.Cells(last_row, last_col)).Address
        setup.Orientation = 2
        setup.PaperSize = 9  # xlPaperA4
        setup.Zoom = False
        setup.FitToPagesWide = pages_wide.get(sheet.Name, 1)
        setup.FitToPagesTall = False
        setup.PrintTitleRows = "$6:$6" if sheet.Name != "Overview" else ""
        setup.PrintTitleColumns = "$B:$B" if sheet.Name in pages_wide else ""
        setup.LeftFooter = "Prudaris Research  |  Synthetic mortgages"
        setup.RightFooter = "&A  |  &P / &N"


def verify(full, refresh):
    model = json.loads((OUT / "model.json").read_text(encoding="utf-8"))
    with (OUT / "reference_cases.csv").open(newline="", encoding="utf-8") as stream:
        records = list(csv.DictReader(stream))
    native = xgb.Booster(params={"nthread":1})
    native.load_model(OUT / "booster.json")
    if refresh:
        with excel_book(False) as (excel, book):
            excel.CalculateFullRebuild()
            configure_print(book)
            book.Worksheets("Overview").Activate()
            book.Save()
        clean_metadata()
    with excel_book(True) as (excel, book):
        excel.Calculation = -4135  # xlCalculationManual for batched in-memory inputs
        excel.CalculateFullRebuild()
        errors, cases = test_rows(excel, book, model, native, records, exported=True)
        overview = book.Worksheets("Overview").Range("C7:D12").Value2
        expected = metrics(cases)
        for c, name in enumerate(["logistic","xgboost"]):
            for i, key in enumerate(["count","events","observed_rate","mean_pd","brier","auc"]):
                require(abs(overview[i][c]-expected[name][key]) < 1e-10, "Overview "+key+" mismatch")
        probes = boundary_cases(model)
        boundary_errors, _ = batches(excel, book, model, native, probes, len(records))
        receipt = dict(scope="Illustrative synthetic mortgage verification", excel_version=str(excel.Version),
                       excel_build=str(excel.Build), verified_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       runtime={k: version(k) for k in ("numpy","pandas","scikit-learn","xgboost","pywin32")},
                       python=sys.version.split()[0],
                       workbook_sha256=hashlib.sha256(WORKBOOK.read_bytes()).hexdigest(), trees=len(model["booster"]["trees"]),
                       reference_cases=len(records), reference_leaf_comparisons=len(records)*len(model["booster"]["trees"]),
                       tolerances=LIMITS, reference_max_absolute_error=errors, reference_metrics=expected,
                       boundary_cases=len(probes), boundary_max_absolute_error=boundary_errors,
                       exact_checks=["case and outcome","WoE bin","terminal node","logistic grade","XGBoost grade"])
        if full:
            sys.path.insert(0, str(HERE.parent / "src"))
            from simulate import simulate
            data = simulate().rename(columns={"synthetic_id":"case_id"})
            with (OUT / "metrics.csv").open(newline="", encoding="utf-8") as stream:
                reference = {(r["cohort"],r["model"]):r for r in csv.DictReader(stream)}
            receipt["cohorts"] = {}
            # Absolute rank-statistic differences can arise from single-precision booster ties.
            tolerances = dict(count=0, events=0, observed_rate=1e-14, mean_pd=8e-7, brier=8e-7,
                              auc=1e-5, gini=2e-5, ks=1e-3)
            receipt["cohort_metric_tolerances"] = tolerances
            for cohort, frame in data.groupby("cohort", sort=False):
                rows = frame.astype(object).where(frame.notnull(), None).to_dict("records")
                err, predictions = batches(excel,book,model,native,rows,len(records))
                values = metrics(predictions)
                for name, calculated in values.items():
                    for key, value in calculated.items():
                        residual = abs(value-float(reference[(cohort,name)][key]))
                        require(residual<=tolerances[key], f"{cohort} {name} {key} residual {residual}")
                receipt["cohorts"][cohort] = dict(max_absolute_error=err, metrics=values)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Persist recalculated formula caches and sanitize Office metadata.")
    parser.add_argument("--full", action="store_true", help="Score the complete regenerated synthetic portfolio in read-only sessions.")
    parser.add_argument("--receipt", type=Path, help="Write the verification results as JSON.")
    args = parser.parse_args()
    result = json.dumps(verify(args.full, args.refresh), indent=2, allow_nan=False)
    if args.receipt:
        args.receipt.write_bytes((result+"\n").encode("utf-8"))
    print(result)
