# Third-party dependencies

The Python workflow imports separately installed software. The versions below identify the distributions used for the published synthetic run. Each dependency retains its upstream copyright, licence and notices. Dependencies are installed separately. The research figures and publications also use the font files listed below.

| Project | Reference version | Upstream licence |
| --- | --- | --- |
| Python | 3.12.9 | [Python Software Foundation licence](https://docs.python.org/3.12/license.html) |
| NumPy | 2.2.2 | [BSD 3-Clause and bundled component notices](https://github.com/numpy/numpy/blob/v2.2.2/LICENSE.txt) |
| pandas | 2.2.3 | [BSD 3-Clause](https://github.com/pandas-dev/pandas/blob/v2.2.3/LICENSE) |
| SciPy | 1.15.1 | [BSD 3-Clause and bundled component notices](https://github.com/scipy/scipy/blob/v1.15.1/LICENSE.txt) |
| scikit-learn | 1.6.1 | [BSD 3-Clause](https://github.com/scikit-learn/scikit-learn/blob/1.6.1/COPYING) |
| XGBoost | 3.0.5 | [Apache License 2.0](https://github.com/dmlc/xgboost/blob/v3.0.5/LICENSE) |
| Matplotlib | 3.10.1 | [Matplotlib licence](https://matplotlib.org/stable/project/license.html) |
| Pillow | 11.1.0 | [MIT-CMU licence and accompanying notices](https://pillow.readthedocs.io/en/stable/about.html#license) |

The native tree model in this repository contains fitted values from the synthetic study. Feature contributions are calculated by XGBoost's built-in TreeSHAP implementation. Installed dependency distributions carry the licences for any components they bundle, including platform-specific numerical libraries.

The workbook uses ordinary Excel formulas. The optional build script requires a separately installed Node.js runtime and authorized access to `@oai/artifact-tool` 2.8.206. The native verification script uses Microsoft Excel 16.x for Windows under the user's Microsoft licence and pywin32 309 for COM automation. Each tool remains subject to its own terms. [Node.js licence and component notices](https://github.com/nodejs/node/blob/main/LICENSE) · [pywin32 309 and PSF licence classification](https://pypi.org/project/pywin32/309/) · [Microsoft licence terms](https://www.microsoft.com/en-us/useterms)

## Fonts and publication production

The bundled Source Sans 3 and Source Serif 4 font files are distributed under the SIL Open Font License 1.1. The unmodified font files retain their upstream copyright and reserved names. Font licences apply independently of the Prudaris demonstration terms. The workbook requests Aptos from the installed Office environment. [Source Sans licence](design/fonts/source-sans-OFL.txt) · [Source Serif licence](design/fonts/source-serif-OFL.txt) · [Pinned upstream files and Git blob identifiers](design/font-sources.json)

The worksheet preview generator optionally calls Poppler’s separately installed `pdftoppm` utility to rasterise native Excel print output. [Poppler project](https://poppler.freedesktop.org/) The technical brochure generator uses a separately installed ReportLab package. [ReportLab licensing](https://www.reportlab.com/dev/about/)
