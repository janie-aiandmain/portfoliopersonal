#!/usr/bin/env python3
"""
renumber_shifted_modules.py
===========================
Renumber the page and assignment titles of modules whose POSITION changed,
when those titles already carry a number.

Why this exists: renumber_module_titles.py finds a page by its title with the
number stripped off ("| Module Overview"). That only matches while the Canvas
titles are still unnumbered, so it works for the first numbering pass and fails
for a later renumber. This script instead computes the OLD title from the new
one and matches on that.

Use it when a module has moved position, e.g. inserting a new module 6 pushes
the old module 6 to 7 and the old module 7 to 8.

    --shift 7:6  means "module 7's items currently carry 6.x titles in Canvas"

Titles already at the target number are left alone, so it is safe to re-run.

SAFE BY DEFAULT: dry-run unless you pass --commit.

    python3 renumber_shifted_modules.py --course-id 5138 \
        --manifest ../CoursePM-Project-Management/manifest.csv \
        --assignments ../CoursePM-Project-Management/assignments_manifest.csv \
        --shift 7:6 --shift 8:7
    # then add --commit
"""
import argparse, csv, os, re, sys
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Missing dependency 'requests'. Run:  pip install -r requirements.txt")
try:
    from dotenv import load_dotenv
    for p in [os.getenv("HR_CANVAS_ENV"), Path.home()/".hr-canvas"/".env",
              Path(__file__).with_name(".env")]:
        if p and Path(p).expanduser().is_file():
            load_dotenv(Path(p).expanduser()); break
except ImportError:
    pass

NUM = re.compile(r"^(\d+)\.(\d+)(\s*.*)$", re.S)


class Canvas:
    def __init__(self, base, token):
        self.base = base.rstrip("/"); self.api = f"{self.base}/api/v1"
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}"})

    def _all(self, path, **kw):
        out, url, params = [], f"{self.api}{path}", kw.pop("params", {})
        params.setdefault("per_page", 100)
        while url:
            r = self.s.get(url, params=params, timeout=30)
            if not r.ok: sys.exit(f"Canvas API error {r.status_code}: {r.text[:200]}")
            out.extend(r.json()); url = r.links.get("next", {}).get("url"); params = {}
        return out

    def pages(self, cid):     return {p["title"].strip(): p for p in self._all(f"/courses/{cid}/pages")}
    def assignments(self, cid): return {a["name"].strip(): a for a in self._all(f"/courses/{cid}/assignments")}
    def modules(self, cid):   return self._all(f"/courses/{cid}/modules")
    def items(self, cid, mid): return self._all(f"/courses/{cid}/modules/{mid}/items")

    def set_page_title(self, cid, url, title):
        r = self.s.put(f"{self.api}/courses/{cid}/pages/{url}",
                       data={"wiki_page[title]": title}, timeout=30)
        if not r.ok: raise RuntimeError(f"{r.status_code}: {r.text[:140]}")

    def set_assignment_name(self, cid, aid, name):
        r = self.s.put(f"{self.api}/courses/{cid}/assignments/{aid}",
                       data={"assignment[name]": name}, timeout=30)
        if not r.ok: raise RuntimeError(f"{r.status_code}: {r.text[:140]}")

    def set_item_title(self, cid, mid, iid, title):
        r = self.s.put(f"{self.api}/courses/{cid}/modules/{mid}/items/{iid}",
                       data={"module_item[title]": title}, timeout=30)
        if not r.ok: raise RuntimeError(f"{r.status_code}: {r.text[:140]}")


def old_title(new_title, old_major):
    m = NUM.match(new_title.strip())
    if not m: return None
    return f"{old_major}.{m.group(2)}{m.group(3)}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--course-id", default=os.getenv("CANVAS_COURSE_ID"))
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--assignments", default=None)
    ap.add_argument("--shift", action="append", required=True,
                    help="new:old module position, e.g. 7:6. Repeatable.")
    ap.add_argument("--commit", action="store_true")
    args = ap.parse_args()

    shifts = {}
    for s in args.shift:
        new, old = s.split(":"); shifts[new.strip()] = old.strip()

    base, token = os.getenv("CANVAS_BASE_URL"), os.getenv("CANVAS_API_TOKEN")
    if not base or not token:
        sys.exit("Set CANVAS_BASE_URL and CANVAS_API_TOKEN (see ~/.hr-canvas/.env).")

    cv = Canvas(base, token); cid = args.course_id
    pages, asgs = cv.pages(cid), cv.assignments(cid)
    mods = {m["name"].strip(): m for m in cv.modules(cid)}
    item_cache = {}

    plan = []
    for path, kind in ((args.manifest, "page"), (args.assignments, "assignment")):
        if not path: continue
        for r in csv.DictReader(open(path, newline="", encoding="utf-8")):
            mp = r.get("module_position", "").strip()
            if mp not in shifts: continue
            desired = r["item_title"].strip()
            was = old_title(desired, shifts[mp])
            plan.append((int(mp), int(r.get("item_position", 0) or 0),
                         kind, r.get("module_name", "").strip(), was, desired))

    # Vacate the higher number before anything moves into it. Module 7's
    # "Wrap Up and Tools to Take Away" becomes 7.5, which module 8 still
    # holds until its own rename runs, so process modules top-down.
    plan.sort(key=lambda t: (-t[0], -t[1]))
    plan = [(k, m, w, d) for _, _, k, m, w, d in plan]

    print(f"Course {cid}: {len(plan)} titles to check "
          f"({'COMMIT' if args.commit else 'DRY-RUN'})\n")
    renamed = already = missing = items_done = 0
    for kind, modname, was, desired in plan:
        m = mods.get(modname)
        if not m:
            print(f"  !! module not in Canvas: {modname}"); missing += 1; continue
        if m["id"] not in item_cache:
            item_cache[m["id"]] = cv.items(cid, m["id"])
        items = item_cache[m["id"]]

        # Scope the match to THIS module's own items. Titles such as
        # "Wrap Up and Tools to Take Away" repeat across modules, so a
        # course-wide title lookup matches the wrong module's page.
        want = "assignment" if kind == "assignment" else "page"
        hit = None
        for it in items:
            if (it.get("type") or "").lower() != ("assignment" if want == "assignment" else "page"):
                continue
            t = (it.get("title") or "").strip()
            if t == desired or t == was:
                hit = it; break
        if not hit:
            print(f"  !! NOT FOUND in {modname}")
            print(f"       wanted  {was}  ->  {desired}")
            print("       this module's items: " + ", ".join(
                  repr((i.get("title") or "").strip()) for i in items))
            missing += 1; continue

        store = pages if kind == "page" else asgs
        obj = store.get(hit["title"].strip())
        if obj is None:
            for v in store.values():
                if kind == "page" and v.get("url") == hit.get("page_url"): obj = v; break
                if kind == "assignment" and str(v.get("id")) == str(hit.get("content_id")): obj = v; break
        if obj is None:
            print(f"  !! content not found behind item {hit.get('title')}"); missing += 1; continue

        current = (obj.get("title") or obj.get("name") or "").strip()
        if current == desired:
            print(f"  already  {desired}"); already += 1
        else:
            print(f"  rename   {current}   ->   {desired}")
            renamed += 1
            if args.commit:
                if kind == "page": cv.set_page_title(cid, obj["url"], desired)
                else: cv.set_assignment_name(cid, obj["id"], desired)
        if (hit.get("title") or "").strip() != desired:
            items_done += 1
            if args.commit:
                try: cv.set_item_title(cid, m["id"], hit["id"], desired)
                except RuntimeError as e: print(f"        (module item kept by Canvas: {e})")

    print(f"\n  to rename: {renamed}    already correct: {already}    "
          f"not found: {missing}    module items: {items_done}")
    if not args.commit:
        print("\nDry-run only. Re-run with --commit to apply.")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
