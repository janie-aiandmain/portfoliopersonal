# Portfolio workbook engine

Builds each week's interactive workbook from that week's Word and Excel starter files.

- `prep_office.py`: turns a Word starter (empty table cells and "Type here." boxes) or an Excel starter (yellow cells, add-a-row tables, big text cells) into workbook tabs and export templates.
- `pdf2ref.py`: turns an exhibit PDF into the dropdown reference text and tables (drawing pages become page images with a description).
- `engine_template.html` + `assemble.py`: the workbook page, built from a week's `config.json`, `specs.json`, `tpl.b64` and `refs.json`.
- `test_generic.js`: fills every field, downloads every file, reads them back, and checks the saved workbook.

## SYNC RULE: reference dropdowns and their PDFs (Janie, 12/10)

Each reference dropdown in a workbook is a copy of an exhibit PDF. **An update to either one must trigger the same update in the other.**

1. If you change an exhibit PDF: rebuild that week's `refs.json` (run the week's prep script), reassemble the workbook, and re-upload it to Canvas (rename the previous upload `old_...`).
2. If you change a dropdown's content: make the same change in the PDF (and its source), re-upload the PDF to Canvas, and rebuild the workbook.
3. Each week folder has `reference_sources.json`, listing every dropdown, its source PDF in OneDrive and its Canvas file id.

Drawings (for example Sheet S-401) are not converted; they stay as PDF links.
