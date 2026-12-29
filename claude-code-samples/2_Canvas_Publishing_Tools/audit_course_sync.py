#!/usr/bin/env python3
"""
audit_course_sync.py
====================
READ-ONLY audit: does the OneDrive archive for a course match what is live in Canvas?

It never writes to Canvas (GET requests only) and never changes an existing
archive file. Everything it produces goes into ONE new folder:

    <archive>/_canvas_snapshot_<YYYY-MM-DD_HHMM>/
        report.md              human-readable differences (start here)
        course_structure.json  modules and every item in order, with ids/settings
        modules.csv            same structure, one row per module item
        pages/                 live HTML body of every Page
        assignments/           live description of every Assignment (+ settings in json)
        discussions/           live body of every Discussion
        announcements/         live body of every Announcement (incl. scheduled)
        quizzes/               classic quiz descriptions
        syllabus.html          course syllabus body
        files.csv              every file uploaded to the course

Usage (from HR-Canvas-Pipeline/canvas-import/):

    python3 audit_course_sync.py --course-id 5138 \
        --archive ../CoursePM-Project-Management

Config: same ~/.hr-canvas/.env as the other scripts (CANVAS_BASE_URL, CANVAS_API_TOKEN).
"""

import argparse, csv, datetime, html, json, os, re, sys, urllib.parse
from html.parser import HTMLParser
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Missing dependency 'requests'. Run:  pip install -r requirements.txt")
try:
    from dotenv import load_dotenv
    for p in [os.getenv("HR_CANVAS_ENV"), Path.home() / ".hr-canvas" / ".env",
              Path(__file__).with_name(".env")]:
        if p and Path(p).expanduser().is_file():
            load_dotenv(Path(p).expanduser()); break
except ImportError:
    pass


# ---------------------------------------------------------------- helpers
class _Text(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []
    def handle_data(self, d):
        self.parts.append(d)

def visible_text(markup):
    p = _Text()
    try:
        p.feed(markup or "")
    except Exception:
        return re.sub(r"\s+", " ", markup or "").strip()
    return re.sub(r"\s+", " ", html.unescape(" ".join(p.parts))).strip()

def slugify(s, n=70):
    s = re.sub(r"[^A-Za-z0-9]+", "-", s or "").strip("-")
    return (s[:n] or "untitled")

def cell(s):
    return str(s if s is not None else "").replace("|", "\\|")

def norm_title(s):
    return re.sub(r"\s+", " ", (s or "").replace(" ", " ")).strip().lower()


class Canvas:
    def __init__(self, base, token, cid):
        self.base = base.rstrip("/"); self.cid = cid
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}"})

    def get(self, path, params=None, paged=True, ok404=False):
        url = f"{self.base}/api/v1/courses/{self.cid}{path}"
        params = dict(params or {});
        if paged: params.setdefault("per_page", 100)
        out = []
        while url:
            r = self.s.get(url, params=params, timeout=60)
            if r.status_code == 404 and ok404:
                return None
            if not r.ok:
                raise RuntimeError(f"GET {path} -> {r.status_code}: {r.text[:200]}")
            data = r.json()
            if not paged:
                return data
            out.extend(data if isinstance(data, list) else [data])
            url = r.links.get("next", {}).get("url"); params = {}
        return out


# ---------------------------------------------------------------- archive side
def read_csv(path):
    if not path.is_file():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def archive_index(archive):
    """title -> local html file, from every manifest in the archive folder."""
    idx, rows = {}, []
    for name in ["manifest.csv", "assignments_manifest.csv"]:
        for r in read_csv(archive / name):
            r["_source"] = name
            rows.append(r)
            t, f = r.get("item_title", "").strip(), r.get("html_file", "").strip()
            if t and f:
                idx[norm_title(t)] = f
    return idx, rows


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Read-only Canvas vs archive audit.")
    ap.add_argument("--course-id", required=True)
    ap.add_argument("--archive", required=True, help="Local OneDrive course folder")
    args = ap.parse_args()

    base, token = os.getenv("CANVAS_BASE_URL"), os.getenv("CANVAS_API_TOKEN")
    if not base or not token:
        sys.exit("Set CANVAS_BASE_URL and CANVAS_API_TOKEN in ~/.hr-canvas/.env")
    archive = Path(args.archive).expanduser().resolve()
    if not archive.is_dir():
        sys.exit(f"Archive folder not found: {archive}")

    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    out = archive / f"_canvas_snapshot_{stamp}"
    for sub in ["pages", "assignments", "discussions", "announcements", "quizzes"]:
        (out / sub).mkdir(parents=True, exist_ok=True)

    cv = Canvas(base, token, args.course_id)
    print(f"Reading course {args.course_id} (read-only)...")

    course = cv.get("", {"include[]": "syllabus_body"}, paged=False)
    (out / "syllabus.html").write_text(course.get("syllabus_body") or "", encoding="utf-8")
    front = cv.get("/front_page", paged=False, ok404=True)

    modules = cv.get("/modules", {"include[]": ["items", "content_details"]})
    for m in modules:
        if m.get("items") is None:  # large modules omit items; fetch them
            m["items"] = cv.get(f"/modules/{m['id']}/items", {"include[]": "content_details"})
    print(f"  {len(modules)} modules")

    pages = cv.get("/pages")
    print(f"  {len(pages)} pages")
    page_rows = []
    for p in pages:
        full = cv.get(f"/pages/{urllib.parse.quote(p['url'])}", paged=False)
        fname = f"{slugify(p['title'])}.html"
        (out / "pages" / fname).write_text(full.get("body") or "", encoding="utf-8")
        page_rows.append({"title": p["title"], "url": p["url"], "published": p.get("published"),
                          "front_page": p.get("front_page"), "updated_at": p.get("updated_at"),
                          "snapshot_file": f"pages/{fname}", "body": full.get("body") or ""})

    assignments = cv.get("/assignments", {"include[]": "all_dates"})
    print(f"  {len(assignments)} assignments")
    asg_meta = []
    for a in assignments:
        fname = f"{a['id']}_{slugify(a['name'])}.html"
        (out / "assignments" / fname).write_text(a.get("description") or "", encoding="utf-8")
        asg_meta.append({k: a.get(k) for k in [
            "id", "name", "published", "points_possible", "grading_type", "submission_types",
            "due_at", "unlock_at", "lock_at", "assignment_group_id", "is_quiz_assignment",
            "quiz_id", "discussion_topic", "omit_from_final_grade", "html_url"]}
            | {"snapshot_file": f"assignments/{fname}"})
    (out / "assignments" / "_settings.json").write_text(json.dumps(asg_meta, indent=2, default=str), encoding="utf-8")

    discussions = cv.get("/discussion_topics")
    for d in discussions:
        (out / "discussions" / f"{d['id']}_{slugify(d['title'])}.html").write_text(d.get("message") or "", encoding="utf-8")
    announcements = cv.get("/discussion_topics", {"only_announcements": "true"})
    for d in announcements:
        (out / "announcements" / f"{d['id']}_{slugify(d['title'])}.html").write_text(d.get("message") or "", encoding="utf-8")
    print(f"  {len(discussions)} discussions, {len(announcements)} announcements")

    try:
        quizzes = cv.get("/quizzes")
    except RuntimeError:
        quizzes = []
    for q in quizzes:
        (out / "quizzes" / f"{q['id']}_{slugify(q['title'])}.html").write_text(q.get("description") or "", encoding="utf-8")

    try:
        files = cv.get("/files")
    except RuntimeError as e:
        files = []; print(f"  (files not readable: {e})")
    with open(out / "files.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["display_name", "filename", "size", "updated_at", "folder_id", "id"])
        for x in files:
            w.writerow([x.get("display_name"), x.get("filename"), x.get("size"), x.get("updated_at"), x.get("folder_id"), x.get("id")])
    print(f"  {len(files)} files")

    # structure exports
    with open(out / "modules.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["module_position", "module_name", "module_published", "item_position", "item_title",
                    "item_type", "item_published", "indent", "content_id", "page_url", "external_url"])
        for m in modules:
            for it in m.get("items") or []:
                w.writerow([m.get("position"), m.get("name"), m.get("published"), it.get("position"),
                            it.get("title"), it.get("type"), it.get("published"), it.get("indent"),
                            it.get("content_id"), it.get("page_url"), it.get("external_url")])
    (out / "course_structure.json").write_text(json.dumps({
        "course": {k: course.get(k) for k in ["id", "name", "course_code", "start_at", "end_at", "default_view"]},
        "front_page": front.get("url") if front else None,
        "modules": modules}, indent=2, default=str), encoding="utf-8")

    # ------------------------------------------------------------ compare
    idx, man_rows = archive_index(archive)
    lines = [f"# Canvas vs archive audit: course {args.course_id}", "",
             f"Run {stamp}. Canvas is read-only here; no archive file was changed.", "",
             f"Course: {course.get('name')}  |  Front page: {front.get('title') if front else 'none (modules or other home view)'}", ""]

    # pages + assignment descriptions
    def compare(title, live_body, kind):
        f = idx.get(norm_title(title))
        if not f:
            return ("NO LOCAL FILE", None)
        lp = archive / f
        if not lp.is_file():
            return ("LOCAL FILE MISSING", f)
        local = lp.read_text(encoding="utf-8", errors="replace")
        if local == live_body:
            return ("same", f)
        if visible_text(local) == visible_text(live_body):
            return ("markup only (text identical)", f)
        return ("TEXT DIFFERS", f)

    buckets = {}
    results = []
    for p in page_rows:
        state, f = compare(p["title"], p["body"], "page")
        results.append(("Page", p["title"], state, f, p["snapshot_file"]))
    for a in asg_meta:
        body = (out / a["snapshot_file"]).read_text(encoding="utf-8")
        state, f = compare(a["name"], body, "assignment")
        results.append(("Assignment", a["name"], state, f, a["snapshot_file"]))
    for r in results:
        buckets.setdefault(r[2], []).append(r)

    lines += ["## Summary", ""]
    for k in ["TEXT DIFFERS", "NO LOCAL FILE", "LOCAL FILE MISSING", "markup only (text identical)", "same"]:
        lines.append(f"- {k}: {len(buckets.get(k, []))}")
    lines.append("")
    for k in ["TEXT DIFFERS", "NO LOCAL FILE", "LOCAL FILE MISSING", "markup only (text identical)"]:
        if buckets.get(k):
            lines += [f"## {k}", "", "| Type | Canvas title | Local file | Snapshot |", "|---|---|---|---|"]
            for t, title, _, f, snap in buckets[k]:
                lines.append(f"| {t} | {cell(title)} | {cell(f)} | {snap} |")
            lines.append("")

    # manifest rows missing from Canvas
    live_titles = {norm_title(p["title"]) for p in page_rows} | {norm_title(a["name"]) for a in asg_meta}
    missing = [r for r in man_rows if r.get("item_title") and norm_title(r["item_title"]) not in live_titles
               and (r.get("item_type", "Assignment") or "Assignment").lower() in ("page", "assignment")]
    if missing:
        lines += ["## In the archive manifests but not found in Canvas (renamed or deleted?)", ""]
        for r in missing:
            lines.append(f"- {r['item_title']}  ({r['_source']}, {r.get('html_file','')})")
        lines.append("")

    # module structure vs manifest
    man_by_mod = {}
    for r in man_rows:
        man_by_mod.setdefault(norm_title(r.get("module_name")), set()).add(norm_title(r.get("item_title")))
    lines += ["## Module structure in Canvas", "",
              "Items marked NEW are in Canvas but not in any archive manifest.", ""]
    for m in modules:
        lines.append(f"### {m.get('position')}. {m.get('name')}  ({'published' if m.get('published') else 'UNPUBLISHED'})")
        known = man_by_mod.get(norm_title(m.get("name")), set())
        for it in m.get("items") or []:
            flag = "" if norm_title(it.get("title")) in known or it.get("type") == "SubHeader" else "  **NEW**"
            pub = "" if it.get("published", True) else " (unpublished)"
            lines.append(f"- {it.get('position')}. [{it.get('type')}] {it.get('title')}{pub}{flag}")
        lines.append("")
    canvas_mods = {norm_title(m.get("name")) for m in modules}
    gone = [k for k in man_by_mod if k and k not in canvas_mods]
    if gone:
        lines += ["Archive module names with no Canvas module of that name:", ""] + [f"- {g}" for g in gone] + [""]

    # assignments settings
    lines += ["## Assignment settings in Canvas", "", "| Name | Published | Points | Grading | Submission types | Due |", "|---|---|---|---|---|---|"]
    for a in asg_meta:
        lines.append(f"| {cell(a['name'])} | {a['published']} | {a['points_possible']} | {a['grading_type']} | "
                     f"{', '.join(a['submission_types'] or [])} | {a['due_at'] or 'none'} |")
    lines.append("")

    # discussions / announcements / quizzes
    lines += ["## Discussions", ""] + [f"- {d['title']} (published={d.get('published')})" for d in discussions] + [""]
    lines += ["## Announcements (incl. scheduled)", ""] + [
        f"- {d['title']}  posted={d.get('posted_at')} delayed_post_at={d.get('delayed_post_at')}" for d in announcements] + [""]
    lines += ["## Classic quizzes", ""] + [f"- {q['title']} (published={q.get('published')})" for q in quizzes] + [""]

    # files vs local resources
    local_names = {p.name.lower() for p in archive.rglob("*") if p.is_file() and "_canvas_snapshot_" not in str(p)}
    not_local = [x for x in files if (x.get("display_name") or "").lower() not in local_names
                 and (x.get("filename") or "").lower() not in local_names]
    lines += [f"## Canvas files with no same-named file in the archive ({len(not_local)} of {len(files)})", ""]
    lines += [f"- {x.get('display_name')}  ({x.get('size')} bytes, updated {x.get('updated_at')})" for x in not_local] + [""]

    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\nDone. Report: {out / 'report.md'}")
    print("Nothing in Canvas or in the existing archive files was changed.")


if __name__ == "__main__":
    main()
