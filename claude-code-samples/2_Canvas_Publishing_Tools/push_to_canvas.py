#!/usr/bin/env python3
"""
push_to_canvas.py
=================
Push authored HTML pages into a Canvas LMS course.

Reads a manifest CSV + HTML files, then creates/updates Canvas *Pages* and
organizes them into *Modules* via the Canvas REST API.

SAFE BY DEFAULT: this script runs in --dry-run mode unless you pass --commit.
Dry-run prints exactly what it *would* do without changing your course.

Typical use
-----------
    # 1) Preview (no changes):
    python push_to_canvas.py

    # 2) Actually push to the course id in .env:
    python push_to_canvas.py --commit

    # 3) Override course + manifest location:
    python push_to_canvas.py --course-id 12345 \
        --manifest ../03_bulk_upload/manifest.csv \
        --html-dir ../03_bulk_upload --commit

Configuration  (canvas-import/.env  — copy from config.example.env)
-------------------------------------------------------------------
    CANVAS_BASE_URL    e.g. https://usflearn.instructure.com   (no trailing /api)
    CANVAS_API_TOKEN   a Canvas access token (Account > Settings > + New Access Token)
    CANVAS_COURSE_ID   optional default course id

Manifest columns (see manifest.template.csv)
---------------------------------------------
    module_name, module_position, item_title, item_position,
    item_type (Page|SubHeader|ExternalUrl), html_file, external_url,
    published (true/false), notes

Only `item_type = Page` uses an html_file. SubHeader/ExternalUrl are optional
organizers. Idempotent: re-running updates existing pages/modules instead of
creating duplicates (matched by title).
"""

import argparse
import csv
import os
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Missing dependency 'requests'. Run:  pip install -r requirements.txt")

def _load_env():
    """Load the token from the first .env found, preferring a LOCAL, non-synced
    location so the secret never touches OneDrive, git, or a Cowork session.

    Order:
      1. $HR_CANVAS_ENV            (explicit override, if set)
      2. ~/.hr-canvas/.env         (recommended: local + non-synced)
      3. <this folder>/.env        (fallback; git-ignored but syncs via OneDrive)
    Shell environment variables always work too and take final precedence.
    """
    try:
        from dotenv import load_dotenv
    except ImportError:
        return  # dotenv optional; shell env vars still work.
    candidates = []
    if os.getenv("HR_CANVAS_ENV"):
        candidates.append(Path(os.getenv("HR_CANVAS_ENV")).expanduser())
    candidates.append(Path.home() / ".hr-canvas" / ".env")
    candidates.append(Path(__file__).with_name(".env"))
    for c in candidates:
        if c.is_file():
            load_dotenv(c)
            print(f"(loaded credentials from {c})")
            return


_load_env()


# --------------------------------------------------------------------------- #
# Canvas API client
# --------------------------------------------------------------------------- #
class Canvas:
    def __init__(self, base_url: str, token: str, dry_run: bool = True):
        self.base = base_url.rstrip("/")
        self.api = f"{self.base}/api/v1"
        self.dry = dry_run
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}"})

    # -- low level ---------------------------------------------------------- #
    def _req(self, method, path, **kw):
        url = path if path.startswith("http") else f"{self.api}{path}"
        for attempt in range(5):
            r = self.s.request(method, url, timeout=30, **kw)
            # Canvas signals throttling with 403 + a specific body.
            if r.status_code == 403 and "Rate Limit" in r.text:
                wait = 2 ** attempt
                print(f"   … rate-limited, waiting {wait}s")
                time.sleep(wait)
                continue
            if not r.ok:
                raise RuntimeError(f"{method} {url} -> {r.status_code}: {r.text[:300]}")
            return r
        raise RuntimeError(f"Gave up after rate-limit retries: {method} {url}")

    def get_all(self, path, **kw):
        """GET with Canvas link-header pagination."""
        out, url = [], f"{self.api}{path}"
        params = kw.pop("params", {})
        params.setdefault("per_page", 100)
        while url:
            r = self._req("GET", url, params=params, **kw)
            out.extend(r.json())
            url, params = r.links.get("next", {}).get("url"), {}
        return out

    # -- modules ------------------------------------------------------------ #
    def list_modules(self, course_id):
        return self.get_all(f"/courses/{course_id}/modules")

    def create_module(self, course_id, name, position):
        if self.dry:
            print(f"   [dry-run] CREATE module '{name}' (pos {position})")
            return {"id": f"DRY-{name}", "name": name}
        r = self._req("POST", f"/courses/{course_id}/modules",
                      data={"module[name]": name, "module[position]": position,
                            "module[published]": "true"})
        return r.json()

    def list_module_items(self, course_id, module_id):
        if str(module_id).startswith("DRY-"):
            return []
        return self.get_all(f"/courses/{course_id}/modules/{module_id}/items")

    def create_module_item(self, course_id, module_id, item):
        if self.dry:
            print(f"      [dry-run] ADD {item.get('module_item[type]')} "
                  f"'{item.get('module_item[title]')}' to module")
            return
        self._req("POST", f"/courses/{course_id}/modules/{module_id}/items", data=item)

    # -- pages -------------------------------------------------------------- #
    def find_page(self, course_id, title):
        pages = self.get_all(f"/courses/{course_id}/pages",
                             params={"search_term": title})
        for p in pages:
            if p.get("title", "").strip().lower() == title.strip().lower():
                return p
        return None

    def upsert_page(self, course_id, title, body, published):
        # Always check for an existing page (GET-only, never writes) so
        # dry-run reports CREATE vs UPDATE accurately instead of always
        # saying CREATE regardless of what's actually live in Canvas.
        existing = self.find_page(course_id, title)
        data = {"wiki_page[title]": title, "wiki_page[body]": body,
                "wiki_page[published]": "true" if published else "false"}
        if existing:
            if self.dry:
                print(f"   [dry-run] UPDATE page '{title}'")
                return existing
            r = self._req("PUT", f"/courses/{course_id}/pages/{existing['url']}", data=data)
            return r.json()
        if self.dry:
            print(f"   [dry-run] CREATE page '{title}' ({len(body)} chars HTML)")
            return {"url": _slug(title), "title": title}
        r = self._req("POST", f"/courses/{course_id}/pages", data=data)
        return r.json()


def _slug(title):
    return "".join(c.lower() if c.isalnum() else "-" for c in title).strip("-")


# --------------------------------------------------------------------------- #
# Manifest handling
# --------------------------------------------------------------------------- #
REQUIRED_COLS = {"module_name", "module_position", "item_title",
                 "item_position", "item_type", "html_file"}


def read_manifest(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit(f"Manifest {path} has no rows.")
    missing = REQUIRED_COLS - set(rows[0].keys())
    if missing:
        sys.exit(f"Manifest missing columns: {', '.join(sorted(missing))}")
    return rows


def to_int(v, default=0):
    try:
        return int(str(v).strip())
    except (ValueError, TypeError):
        return default


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Push authored HTML into a Canvas course.")
    ap.add_argument("--manifest", required=True, help="Path to the pages manifest CSV (required — no default; a wrong/missing value used to silently fall back to another course's folder)")
    ap.add_argument("--html-dir", required=True, help="Directory containing the page HTML files (required — see above)")
    ap.add_argument("--course-id", default=os.getenv("CANVAS_COURSE_ID"),
                    help="Canvas course id (overrides CANVAS_COURSE_ID in .env).")
    ap.add_argument("--commit", action="store_true",
                    help="Actually write to Canvas. Without this flag, runs a dry-run.")
    args = ap.parse_args()

    base = os.getenv("CANVAS_BASE_URL")
    token = os.getenv("CANVAS_API_TOKEN")
    if not base or not token:
        sys.exit("Set CANVAS_BASE_URL and CANVAS_API_TOKEN in canvas-import/.env "
                 "(copy config.example.env to .env).")
    if not args.course_id:
        sys.exit("No course id. Pass --course-id or set CANVAS_COURSE_ID in .env.")

    manifest_path = Path(args.manifest).resolve()
    html_dir = Path(args.html_dir).resolve()
    rows = read_manifest(manifest_path)

    dry = not args.commit
    mode = "DRY-RUN (no changes)" if dry else "COMMIT (writing to Canvas)"
    print(f"\nCanvas import — {mode}")
    print(f"  Base:     {base}")
    print(f"  Course:   {args.course_id}")
    print(f"  Manifest: {manifest_path}  ({len(rows)} rows)")
    print(f"  HTML dir: {html_dir}\n")

    canvas = Canvas(base, token, dry_run=dry)

    # Cache existing modules by name. Always fetched (GET-only, safe in
    # dry-run too) so dry-run output accurately reports CREATE vs UPDATE.
    module_cache = {}
    for m in canvas.list_modules(args.course_id):
        module_cache[m["name"].strip().lower()] = m

    # Group rows by module, ordered by module_position then item_position.
    rows.sort(key=lambda r: (to_int(r["module_position"]), to_int(r["item_position"])))

    created_pages = updated_pages = added_items = 0
    for r in rows:
        mod_name = r["module_name"].strip()
        key = mod_name.lower()
        module = module_cache.get(key)
        if not module:
            module = canvas.create_module(args.course_id, mod_name,
                                          to_int(r["module_position"], 1))
            module_cache[key] = module
        mod_id = module["id"]

        itype = (r.get("item_type") or "Page").strip()
        title = r["item_title"].strip()

        if itype == "Page":
            html_file = (r.get("html_file") or "").strip()
            fpath = html_dir / html_file
            if not fpath.exists():
                print(f"   !! MISSING HTML: {fpath} (skipping '{title}')")
                continue
            body = fpath.read_text(encoding="utf-8")
            page = canvas.upsert_page(args.course_id, title, body,
                                      _truthy(r.get("published")))
            # was it an update or create? (dry-run can't know; count as created)
            created_pages += 1
            # Add as a module item if not already present.
            existing_items = {i["title"].strip().lower()
                              for i in canvas.list_module_items(args.course_id, mod_id)}
            if title.lower() not in existing_items:
                canvas.create_module_item(args.course_id, mod_id, {
                    "module_item[title]": title,
                    "module_item[type]": "Page",
                    "module_item[page_url]": page.get("url", _slug(title)),
                    "module_item[position]": to_int(r["item_position"], 1),
                })
                added_items += 1

        elif itype == "SubHeader":
            canvas.create_module_item(args.course_id, mod_id, {
                "module_item[title]": title,
                "module_item[type]": "SubHeader",
                "module_item[position]": to_int(r["item_position"], 1),
            })
            added_items += 1

        elif itype == "ExternalUrl":
            canvas.create_module_item(args.course_id, mod_id, {
                "module_item[title]": title,
                "module_item[type]": "ExternalUrl",
                "module_item[external_url]": (r.get("external_url") or "").strip(),
                "module_item[new_tab]": "true",
                "module_item[position]": to_int(r["item_position"], 1),
            })
            added_items += 1
        else:
            print(f"   ?? Unknown item_type '{itype}' for '{title}' (skipping)")

    print("\nSummary")
    print(f"  Pages processed:     {created_pages}")
    print(f"  Module items added:  {added_items}")
    if dry:
        print("\nThis was a DRY-RUN. Re-run with --commit to apply.\n")
    else:
        print("\nDone. Review the course in Canvas and publish when ready.\n")


def _truthy(v):
    return str(v).strip().lower() in {"1", "true", "yes", "y", "published"}


if __name__ == "__main__":
    main()
