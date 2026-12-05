# Research releases

Use one semantic version for the approved research source and the files served by Prudaris. Reserve a new minor version for revised model assumptions or results accompanied by a methodological record. Increment the patch version for documentation or presentation corrections with the same analytical content. Incompatible file schemas require a major version.

## Candidate checks

1. Start from an exact public commit. Run the pinned Python environment, tests, numerical comparison and native Excel gates documented in the [reproduction guide](reproduction.md) and [workbook guide](../excel/README.md).
2. Regenerate the figures and brochure, render the worksheets, inspect every page and verify rights to each file. Work exclusively with this synthetic study and its approved resources.
3. Keep a release manifest with the exact reviewed source commit, intended tag, file paths, SHA-256 digests, byte sizes, cohort counts, model specifications and verification receipts. Version against signed-off artifacts. A manifest that describes its own commit must be produced after that commit.
4. Stage the same workbook, brochure, curated study archive, charts and source tables in the website build. Compare the bytes with the source and the corresponding archive entries, then test the existing HTTP download paths in a preview.
5. Obtain separate owner authorisation before creating a public tag or GitHub Release, and before production deployment. On approval, release the reviewed commit and archive the cross-site manifest with the approval record.

To roll back, restore the bytes and manifest of the last approved version and the matching website build. Retain prior release identifiers and checksums.

## Execution boundaries

GitHub Actions covers the dependency-pinned Python reproduction and regression comparisons. Native Excel verification requires licensed Windows desktop Excel and the documented COM environment. Rebuilding the XLSX also requires authorised access to the existing optional builder. Neither tool is installed by the public workflow. The distributed workbook recalculates using ordinary Excel formulas.
