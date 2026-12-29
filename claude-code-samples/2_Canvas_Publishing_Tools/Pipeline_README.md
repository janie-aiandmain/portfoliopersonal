# HR Canvas Pipeline

A staged workflow that turns an **approved course outline** into **live Canvas
content**, with me (Claude) doing the authoring and conversion and you keeping
control at every handoff.

You trigger each stage by telling me **"go"** in chat. I don't watch the folder
in the background — the folders are where the work *lives*, and your message is
what moves it forward.

---

## The flow at a glance

```
 approve outline        content ready            reviewed HTML           you run the script
       │                     │                        │                        │
       ▼                     ▼                        ▼                        ▼
┌───────────────┐    ┌───────────────┐       ┌────────────────┐      ┌──────────────────┐
│00_outlines_   │ ─► │01_authored/   │  ─►   │02_html/        │ ─►   │03_bulk_upload/   │ ─► Canvas
│approved/      │    │(drop zone)    │       │(templated HTML)│      │(HTML + manifest) │
└───────────────┘    └───────────────┘       └────────────────┘      └──────────────────┘
   Step 1: I author     Step 3: I convert       Steps 4–5: place-       Steps 6–7: build
   the content          using your templates    holders + markers       manifest, push via API
```

## What happens at each step (your 7 steps)

1. **Approve → author.** You drop the approved outline in `00_outlines_approved/`
   and say *"author Course X."* I write the full module content into
   `01_authored/CourseX/`.
2. **Dropped → ready for HTML.** When authored content is in `01_authored/`
   (mine or yours) and you say *"convert Course X,"* that's the go-ahead.
3. **Convert with your templates.** I review the templates in `templates/`,
   pick the best-fit layout for each content block, **rotate layouts so pages
   aren't repetitive**, and write pages to `02_html/CourseX/`.
4. **Placeholders.** Where a video or interactive can't be built natively in
   Canvas, I insert a labeled **visual placeholder** (see
   `docs/placeholder-snippets.html`).
5. **File markers.** Each page gets a **CANVAS-PAGE marker** and **ASSET
   markers** (see `docs/file-markers.md`) that identify course, module, order,
   type, and every placeholder.
6. **Bulk upload + manifest.** Reviewed HTML moves to `03_bulk_upload/`, and
   `build_manifest.py` auto-fills **`manifest.csv`** from the markers + the
   course number you give me.
7. **Run the script.** In `canvas-import/` (VS Code), you run
   `push_to_canvas.py`, which reads the manifest and **auto-populates the Canvas
   course** via the API. Dry-run first; commit when ready.

## Who does what

| Step | Me (Claude, in chat) | You |
|------|----------------------|-----|
| 1 | Author content from the approved outline | Approve outline, say "go" |
| 3 | Convert to templated HTML | Say "convert", review output |
| 4–5 | Add placeholders + markers | — |
| 6 | Generate `manifest.csv` | Provide the course id |
| 7 | (Script does it) | Run the script in VS Code |

## Before the first real run — what I still need from you

1. **Your Canvas HTML templates** → put them in `templates/` (see its README).
2. **Your Canvas details** → `CANVAS_BASE_URL`, an API token, and a course id
   in `canvas-import/.env` (copy `config.example.env`).
3. **A sandbox/test course id** to trial the push safely.

## Folder map

```
HR-Canvas-Pipeline/
├─ 00_outlines_approved/   approved outlines (input)
├─ 01_authored/            authored content, per course (drop zone)
├─ 02_html/                generated Canvas HTML
├─ 03_bulk_upload/         final HTML + manifest.csv
├─ templates/              YOUR Canvas HTML templates
├─ canvas-import/          VS Code project: scripts + config
│  ├─ push_to_canvas.py    creates Pages/Modules via Canvas API
│  ├─ build_manifest.py    auto-fills manifest.csv from HTML markers
│  ├─ config.example.env   copy to .env and fill in
│  ├─ manifest.template.csv example manifest format
│  └─ requirements.txt
├─ docs/
│  ├─ file-markers.md         the marker spec (page + asset markers)
│  └─ placeholder-snippets.html  copy-paste video/interactive placeholders
└─ .vscode/                run tasks + debug configs
```

## Notes / honest limits
- **No background watching.** Triggers are your chat messages (this was your
  choice). If you later want hands-off polling, I can add a scheduled task that
  checks a folder on a cadence.
- **Nothing goes live automatically.** Pages import unpublished unless marked
  otherwise; you publish in Canvas.
- **Canvas has no native CSV-to-Pages import** — the CSV is a manifest that
  drives the API script. That's why Step 7 is "run the script," not "upload the
  CSV to Canvas."
