# Build and push

The VS Code and Python process that turns reviewed HTML into a populated Canvas
course. Janie runs every command, because they need her Canvas token, which
stays on her machine and never comes into chat.

## Builder discipline

Wherever a builder exists, **the builder is the source of record.** Do not
hand-edit generated output. Edit the builder and re-run it, or the next rebuild
silently reverts the change. This has bitten the project three times, which is
why the orphan and link-integrity gates exist.

- `builders/html/build_m{N}_{a,b,c}.py` generate a module's pages: `_a` the
  overview and first lessons, `_b` the middle, `_c` the wrap-up and portfolio
  pages. Run all three to rebuild a module.
- `builders/docx/*.js` generate Word deliverables with docx-js, run with `node`.
- `builders/xlsx/*.py` generate spreadsheets with openpyxl.
- `builders/diagrams/make_*.py` generate SVG, rasterized by `diagrams/raster.py`.
- `builders/usf_palette.py` holds the palette and `ontext()`.

**When a builder goes stale**, rename it `STALE_DO-NOT-RUN_<name>.py` and say
why in `builders/README.md`. The name is the warning. Pages whose committed
HTML has moved ahead of their builder, and any file the SME has ruled on, are
edited directly from then on.

Before re-running a builder you have not touched in a while, check `git status`
immediately afterward. A page you did not intend to change showing as modified
means the builder is behind the committed version.

## One-time setup

1. Open the whole `HR-Canvas-Pipeline` folder in VS Code so `.vscode` tasks load.
2. `cd canvas-import && pip install -r requirements.txt`
3. Create a Canvas access token: Account ▸ Settings ▸ Approved Integrations ▸
   New Access Token. Give it a purpose and a short expiration. Canvas shows it
   once. Revoke it when the build wraps. Never paste it into a chat.
4. Store credentials outside OneDrive:

```bash
mkdir -p ~/.hr-canvas
nano ~/.hr-canvas/.env
```

```
CANVAS_BASE_URL=https://usfcorporatetraining.instructure.com
CANVAS_API_TOKEN=your-token-here
CANVAS_COURSE_ID=5138
```

**Use nano, not TextEdit.** TextEdit defaults to Rich Text and writes RTF
markup that python-dotenv reads as empty values, and Finder can append a hidden
`.txt`. If the scripts say `Set CANVAS_BASE_URL and CANVAS_API_TOKEN` even
though the file looks filled in, run `cat ~/.hr-canvas/.env` (three clean lines,
no RTF) and `ls -la ~/.hr-canvas/` (no `.env.txt`). This has cost the project
two debugging sessions.

## Before the push

Run the gates from the course folder:

```bash
python3 tools/gates.py          # static: tags, palette, links, orphans, US English
python3 tools/ovf.py            # runtime: horizontal overflow at 390 / 768 / 1200
python3 tools/audit_contrast.py # runtime: WCAG contrast
```

Then upload the course files to Canvas ▸ Files: everything in `Resources/`,
plus the shared icon set if the course shell does not already have it. Both
relink steps match by filename, so the files must exist in Canvas before the
tokens can resolve. Keep filenames exactly as they are.

## The push, in order

All commands run from `canvas-import/`. Every step has a preview that changes
nothing, and the preview is worth reading each time.

**1. Build the manifest** (only if the pages carry `CANVAS-PAGE` markers; some
courses were generated with a manifest directly and skip this)

```bash
python3 build_manifest.py --html-dir ../Course<N>-<Name> --out ../Course<N>-<Name>/manifest.csv
```

**2. Relink image tokens.** Rewrites `$IMS-CC-FILEBASE$` to real file URLs.

```bash
python3 relink_assets.py --html-dir ../Course<N>-<Name> --course-id <id>
python3 relink_assets.py --html-dir ../Course<N>-<Name> --course-id <id> --commit
```

Read the **UNMATCHED** list. Anything in it is a filename Canvas cannot find:
upload or rename it in the course, re-run the preview, and only commit when
UNMATCHED is empty.

**3. Relink resource download links.** Same rule, same UNMATCHED discipline.

```bash
python3 relink_resource_links.py --html-dir ../Course<N>-<Name> --course-id <id>
python3 relink_resource_links.py --html-dir ../Course<N>-<Name> --course-id <id> --commit
```

Steps 2 and 3 **rewrite the HTML on disk** and must both run before step 4. A
page pushed through the API carries whatever is in the file at push time; these
tokens never resolve server-side the way they would in a cartridge import.

**4. Push the pages.** Dry run, read the output, then commit.

```bash
python3 push_to_canvas.py --manifest ../Course<N>-<Name>/manifest.csv --html-dir ../Course<N>-<Name>
python3 push_to_canvas.py --manifest ../Course<N>-<Name>/manifest.csv --html-dir ../Course<N>-<Name> --commit
```

State the expected count in the runbook, for example "40 pages across 7
modules: 5, 5, 6, 6, 6, 6, 6", so the dry run can be checked rather than
skimmed.

**5. Push the assignments**, after the pages, so the modules already exist.

```bash
python3 push_assignments.py --manifest ../Course<N>-<Name>/assignments_manifest.csv --html-dir ../Course<N>-<Name> --course-id <id>
python3 push_assignments.py ... --commit
```

Known display artifact: the dry run prints "CREATE module" for every module. On
`--commit` it reuses the modules step 4 made. `grading_type` is an optional
manifest column and falls back to `points`; completion-only assignments need it
set explicitly.

**6. Import quizzes by hand.** The scripts do not push quizzes. Canvas ▸
Settings ▸ Import Course Content ▸ **QTI .zip file**, ticking "Import existing
quizzes as New Quizzes."

**7. Before publishing.** Set any passing-score placeholder, close or disclose
outstanding gaps, then review and publish. Everything imports unpublished.

## Inserting or moving a module

Adding a module mid-course, or moving one, touches more than the new pages.
Work in this order, because two of these steps will silently destroy work if
taken out of sequence.

**1. Check filenames before authoring a single page.** New pages named on the
house pattern will collide with the module currently holding that number:
`M6-P0_Overview.html`, `M6-P5_Wrap-Up-and-Tools.html` and
`M6-P6_Assignment-Reflection-and-Portfolio-Builder.html` are identical strings
across every module, so writing a new module 6 overwrites the old one with no
warning. Author to a temporary prefix, or rename the displaced module first.
This has cost real files once. A page count per module prefix before and after
authoring catches it in one command.

**1b. Push the new content with a subset manifest, not the full one.**
`push_to_canvas.py` takes a whole manifest and has no per-page filter, so a full
push sends every local page, including any that is stale relative to Canvas.
Keep a `manifest-new-content.csv` holding only the rows being added and push
that. It also makes the dry-run readable.

**2. Rename the Canvas modules by hand.** Nothing scripted does this, and
`push_to_canvas.py` matches modules by name, so a manifest naming a module that
does not exist in Canvas creates a new empty one.

**3. Renumber the displaced page titles.** Which script depends on the starting
state, and picking the wrong one wastes a run:

| Situation | Script |
|---|---|
| Titles are unnumbered and need numbering for the first time | `renumber_module_titles.py` |
| Titles already carry a number and the module has shifted position | `renumber_shifted_modules.py --shift 7:6 --shift 8:7` |
| A page is inserted partway down a module, so the pages below it shift | `renumber_items_in_module.py --module-position 2 --shift 6:5 --shift 5:4` |

`renumber_module_titles.py` locates a page by its title with the number
stripped off, which only matches while titles are unnumbered. Against numbered
titles every lookup misses and it reports "page not found" for the whole set.

`renumber_shifted_modules.py` computes the old title from the new one, scopes
every lookup to that module's own items, and processes modules top-down so a
higher number is vacated before a lower one moves into it. All three matter:
titles like "Wrap Up and Tools to Take Away" repeat across modules, so a
course-wide title lookup silently matches the wrong module's page and reports
it as already correct.

**3b. Inserting a page inside an existing module is the same problem one level
down.** A new 2.4 pushes the old 2.4 to 2.5 and the old 2.5 to 2.6, and nothing
detects that on its own: the manifest will happily carry two rows titled 2.4 at
item_position 5, and the push creates a duplicate rather than renaming anything.
Fix the manifest titles and positions first, then run
`renumber_items_in_module.py`, which takes `new_minor:old_minor` pairs scoped to
one module and renames top-down. A module-2 row check after adding any page
catches the collision: no two rows should share an item_position.

**4. Only then merge the new module's rows into the manifests**, and push. A new
module's titles collide with the displaced module's until step 3 is done, and a
push before that updates the wrong pages rather than creating new ones.

**Watch for content that exists only in Canvas.** Assignments are never pulled
by `pull_pages.py`, so a capstone split into two parts in Canvas, or any
hand-built assignment, has no local file and no manifest row. Renumbering by
manifest will miss it. Check the module in Canvas against the manifest before
assuming the set is complete.

## Properties worth knowing

- **Both push scripts are idempotent.** They match by title and update rather
  than duplicate. Fix a file, re-run, it updates in place.
- **`push_to_canvas.py` makes Pages only.** Assignments are `push_assignments.py`.
  Quizzes are manual.
- **The token version stays in the repo.** After the relink steps the working
  folder holds real Canvas URLs while the repo holds `$IMS-CC-FILEBASE$`
  tokens, so the repo can regenerate for any course id.
- **Never push with `--commit` on a dirty dry run.** Copy the error, fix the
  script, re-run the dry run.

## Utility scripts

| Script | Does |
|---|---|
| `make_canvas_safe.py` | Strips what Canvas rejects from imported HTML |
| `pull_pages.py` | Pulls live pages back down from a course |
| `renumber_titles.py`, `renumber_module_titles.py` | Apply the `N.P \| Title` scheme in bulk |
| `resolve_tool_links.py` | Resolves `REPLACE_WITH_..._FILE_ID` toolkit tokens |
| `retrofit_page_header.py` | Converts inner pages to the responsive standard header; skips overviews and assignment-style headers; idempotent, previews by default, backs up on commit |
| `cleanup_<course>.py` | One-off cleanup for a specific course; read before running |

## The push runbook

Every course gets a `PUSH-RUNBOOK_<courseid>.md` in its folder: the exact
commands with the paths filled in, the expected counts, the files to upload
first, the known artifacts, and above all a plain-language section on what is
still open. Anything not closed at push time belongs where the person about to
publish will read it.
