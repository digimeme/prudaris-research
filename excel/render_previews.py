"""Render real worksheet regions in a private, read-only native Excel session."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageChops, ImageOps
from verify_excel import WORKBOOK, excel_book


PREVIEWS = {
    "workbook-overview": ("Overview", "B2:D12"),
    "workbook-logistic": ("Results", "B2:G13"),
    "workbook-trees": ("Tree paths", "B2:H13"),
}
AUDIT_VIEWS = {
    "overview-guide": ("Overview", "B2:D23"),
    "inputs": ("Inputs", "B2:G13"),
    "parameters": ("Parameters", "B2:E15"),
    "bins": ("Bins", "B2:F16"),
    "nodes": ("Nodes", "B2:I16"),
    "scorecard": ("Scorecard", "B2:N13"),
    "leaf-weights": ("Leaf weights", "B2:H13"),
}


def render(sheet, cell_range, destination, folder):
    setup = sheet.PageSetup
    setup.PrintArea = cell_range
    setup.Orientation = 2  # xlLandscape
    setup.Zoom = False
    setup.FitToPagesWide = 1
    setup.FitToPagesTall = 1
    setup.PrintTitleRows = ""
    setup.PrintTitleColumns = ""
    setup.LeftHeader = setup.CenterHeader = setup.RightHeader = ""
    setup.LeftFooter = setup.CenterFooter = setup.RightFooter = ""
    pdf = folder / "sheet.pdf"
    sheet.ExportAsFixedFormat(0, str(pdf), IncludeDocProperties=False)
    subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-singlefile", "-r", "190",
                    "-png", str(pdf), str(folder / "render")], check=True, capture_output=True)
    with Image.open(folder / "render.png") as image:
        rgb = image.convert("RGB")
        bounds = ImageChops.difference(rgb, Image.new("RGB", rgb.size, "white")).getbbox()
        if not bounds:
            raise RuntimeError(f"Empty rendering for {sheet.Name} {cell_range}")
        preview = ImageOps.expand(rgb.crop(bounds), border=15, fill="white")
        preview.save(destination, optimize=True)
        return list(preview.size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--audit", action="store_true", help="Include every worksheet in local QA evidence.")
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    checks = {}
    regions = {**PREVIEWS, **(AUDIT_VIEWS if args.audit else {})}
    with excel_book(read_only=True) as (app, book), tempfile.TemporaryDirectory() as temp:
        app.CalculateFullRebuild()
        for name, (sheet, region) in regions.items():
            image = args.output / f"{name}.png"
            size = render(book.Worksheets(sheet), region, image, Path(temp))
            checks[name] = {"worksheet": sheet, "range": region, "pixels": size,
                            "png_sha256": sha256(image.read_bytes()).hexdigest()}
        version = str(app.Version)
    receipt = {"workbook_sha256": sha256(WORKBOOK.read_bytes()).hexdigest(),
               "excel_version": version, "previews": checks}
    if args.receipt:
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    print(f"Rendered {len(checks)} worksheet ranges in Excel {version}.")


if __name__ == "__main__":
    main()
