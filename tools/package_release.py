"""Stage an immutable public research commit for owner review. No upload or tag."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
LIST = "tools/public-release-files.txt"
ARCHIVE = "synthetic-mortgage-study.zip"
BOOK = "excel/synthetic_verification.xlsx"
GUIDE = "docs/technical-brochure.pdf"
RECEIPT = "excel/verification.json"

def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args])

def inspect_workbook(data):
    with ZipFile(io.BytesIO(data)) as book:
        sheets = [n for n in book.namelist() if re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml",n)]
        if len(sheets) != 9 or book.testzip() is not None:
            raise ValueError("Invalid nine-sheet workbook package")
        for path in book.namelist():
            if re.search(r"externalLinks|embeddings/|connections\.xml|vbaProject|customXml/|pivotCache/",path,re.I):
                raise ValueError("Unexpected workbook part: "+path)
            if path.endswith(".rels"):
                for link in ElementTree.fromstring(book.read(path)):
                    if link.get("TargetMode") == "External":
                        raise ValueError("Unexpected external workbook relationship: "+path)

def pack(ref,destination):
    rev=git("rev-parse","--verify",ref+"^{commit}").decode().strip()
    names=git("show",rev+":"+LIST).decode().splitlines()
    if len(names)!=len(set(names)) or any(not re.fullmatch(r"[A-Za-z0-9_./-]+",n) or ".." in n.split("/") or n.startswith("/") for n in names):
        raise ValueError("Review the explicit public distribution list")
    if {BOOK,GUIDE,RECEIPT,LIST,"LICENSE.md","THIRD_PARTY_NOTICES.md"}-set(names):
        raise ValueError("Mandatory research release files missing")
    files={n:git("show",rev+":"+n) for n in sorted(names)}
    # Use the committed copies. The model can be run offline from an unpacked archive.
    rows={n:{"bytes":len(b),"sha256":sha256(b).hexdigest()} for n,b in files.items()}
    verification=json.loads(files[RECEIPT])
    if rows[BOOK]["sha256"] != verification["workbook_sha256"]:
        raise ValueError("Native Excel verification receipt belongs to another file")
    inspect_workbook(files[BOOK])
    source=json.loads(files["outputs/summary.json"])
    model=json.loads(files["outputs/model.json"])
    destination.mkdir(parents=True,exist_ok=True)
    archive=destination/ARCHIVE
    temp=archive.with_suffix(".pending")
    with ZipFile(temp,"w") as output:
        for n,b in files.items():
            item=ZipInfo(n, (2026,12,5,0,0,0))
            # Keep the existing Windows ZIP format reproducible from Unix builders.
            item.create_system=0
            item.external_attr=0o100644<<16
            output.writestr(item,b,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(temp) as output:
        if output.testzip() or set(output.namelist())!=files.keys() or any(output.read(n)!=b for n,b in files.items()):
            raise ValueError("Archive content verification failed")
    temp.replace(archive)
    archive_bytes=archive.read_bytes()
    manifest={"edition":"v1.0.0 candidate","source_commit":rev,
              "repository":"https://github.com/digimeme/prudaris-research",
              "data":"Independently simulated mortgages with complete 12-month follow-up",
              "simulation_seed":source["seed"],"loans":source["generated_loans"],
              "models":{"logistic":"Four fixed-bin WoE predictors; coefficients and score scaling in outputs/model.json",
                        "xgboost":{"trees":source["trees"],"max_depth":model["booster"]["training_parameters"]["max_depth"],"parameters_file":"outputs/model.json"}},
              "verification":{"receipt":RECEIPT,"verified_utc":verification.get("verified_utc"),
                              "runtime":verification["excel_version"],"reference_cases":verification["reference_cases"],
                              "boundaries":verification["boundary_cases"],"trees":verification["trees"],
                              "full_cohort":sum(c["metrics"]["logistic"]["count"] for c in verification["cohorts"].values()),
                              "tolerances":verification["tolerances"]},
              "archive":{"name":ARCHIVE,"bytes":len(archive_bytes),"sha256":sha256(archive_bytes).hexdigest()},
              "files":rows}
    (destination/"manifest.json").write_bytes((json.dumps(manifest,indent=2)+"\n").encode())
    print(rev, len(rows), manifest["archive"]["sha256"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ref",required=True,help="Local reviewed commit containing all allowlisted inputs")
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    pack(a.ref,a.out.resolve())
