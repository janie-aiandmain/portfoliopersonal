#!/usr/bin/env python3
"""
create_synthesia_videos.py
===========================
Create Synthesia avatar videos from a script (one at a time, or a batch via a
CSV manifest), poll until each render finishes, and download the finished MP4.

Modeled on the same conventions as the Canvas import scripts in
Automations/HR-Canvas-Pipeline: safe-by-default (dry-run unless --commit),
credentials loaded from a local, non-synced .env, never printed.

SAFE BY DEFAULT: prints exactly what it would send to Synthesia and makes no
network calls unless you pass --commit. A --commit run without --test also
uses your paid video quota (Synthesia's own "test" videos are free but carry
a watermark) -- see the --test flag below.

Typical use
-----------
    # 1) Single test video, preview only (no API call, no quota used):
    python create_synthesia_videos.py --title "Module 4 Close" \\
        --script-text "Great work finishing Module 4." \\
        --avatar-id AVATAR_ID_HERE --space-id SPACE_ID_HERE --test

    # 2) Same, but actually create it (still a free/watermarked test video):
    python create_synthesia_videos.py --title "Module 4 Close" \\
        --script-text "Great work finishing Module 4." \\
        --avatar-id AVATAR_ID_HERE --space-id SPACE_ID_HERE --test --commit

    # 3) Batch from a manifest CSV, preview only:
    python create_synthesia_videos.py --manifest videos_manifest.csv

    # 4) Batch, for real:
    python create_synthesia_videos.py --manifest videos_manifest.csv --commit

Custom/personal avatars need a Template, not a direct avatar id
------------------------------------------------------------------
Synthesia's plain "create a video" endpoint only documents stock avatars by
ID. A custom/personal avatar (e.g. an org's own instructor avatar) must be
used through a Synthesia Template instead -- build the template once in
Synthesia Studio (Templates section, not just a saved video), then:

    # See exactly what variable names this template expects:
    python create_synthesia_videos.py --inspect-template TEMPLATE_ID_HERE

    # Preview a video from that template:
    python create_synthesia_videos.py --title "Module 4 Close" \\
        --template-id TEMPLATE_ID_HERE \\
        --template-data-json '{"script": "Great work finishing Module 4."}' --test

    # For real:
    python create_synthesia_videos.py --title "Module 4 Close" \\
        --template-id TEMPLATE_ID_HERE \\
        --template-data-json '{"script": "Great work finishing Module 4."}' --test --commit

--inspect-template makes a real (read-only, GET) API call even without
--commit, since looking up a template's variables changes nothing.

Manifest columns (videos_manifest.csv)
---------------------------------------
For a template-based row, give exactly: title, template_id, template_data_json
(a JSON object matching the variable names --inspect-template shows you),
test, output_file.

For a direct-avatar row (stock avatars only), give:
    title           Video title shown on the Synthesia share page.
    script_text     Inline narration text.        )  give exactly one of
    script_file     Path to a .txt file with it.   )  these two per row.
    avatar_id       Synthesia avatar id.
    voice_id        OPTIONAL. Synthesia voice id.
    space_id        OPTIONAL. See the note below -- not yet confirmed against
                    a live account, so it's passed through as given rather
                    than assumed.
    background      OPTIONAL. Defaults to "green_screen" if blank.
    test            true/false. true = free, watermarked test video (good
                    for the first few runs while we confirm this all works).
    output_file     Where to save the downloaded MP4 once it's done.

A row with a non-empty template_id is treated as template-based; otherwise
it's treated as direct-avatar. Rows of both kinds can be mixed in one CSV.

A note on "space_id"
---------------------
Synthesia's public API reference (docs.synthesia.io) documents `folderId` as
the field for filing a video under a folder, but does not document a
`spaceId` / `workspaceId` field on the video-creation request itself in the
version I could read. Since you said you'd be providing Space IDs, this
script sends whatever you give it as a top-level `spaceId` field -- but this
is UNVERIFIED against your actual account. If Synthesia's API rejects it or
silently ignores it, tell me the exact error (or whether the video lands in
the wrong Space) on the very first --commit test and I'll adjust the field
name/placement rather than guessing further.

Configuration
-------------
Same pattern as the Canvas scripts. Checked in this order:
    1. $HR_SYNTHESIA_ENV          (explicit override, if set)
    2. ~/.synthesia/.env         (recommended: local + non-synced)
    3. <this folder>/.env        (fallback)
Needs: SYNTHESIA_API_KEY, and optionally SYNTHESIA_BASE_URL (defaults to
https://api.synthesia.io/v2 if not set).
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
    sys.exit("Missing dependency 'requests'. Run:  pip install requests")


def _load_env():
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    candidates = []
    if os.getenv("HR_SYNTHESIA_ENV"):
        candidates.append(Path(os.getenv("HR_SYNTHESIA_ENV")).expanduser())
    candidates.append(Path.home() / ".synthesia" / ".env")
    candidates.append(Path(__file__).with_name(".env"))
    for c in candidates:
        if c.is_file():
            load_dotenv(c)
            print(f"(loaded credentials from {c})")
            return


_load_env()


# --------------------------------------------------------------------------- #
# Synthesia API client
# --------------------------------------------------------------------------- #
class Synthesia:
    def __init__(self, base_url: str, api_key: str, dry_run: bool = True):
        self.base = base_url.rstrip("/")
        self.dry = dry_run
        self.s = requests.Session()
        # Synthesia expects the raw key in the Authorization header --
        # no "Bearer " prefix (unlike Canvas).
        self.s.headers.update({"Authorization": api_key,
                               "Content-Type": "application/json"})

    def _req(self, method, path, **kw):
        url = f"{self.base}{path}"
        for attempt in range(5):
            r = self.s.request(method, url, timeout=60, **kw)
            if r.status_code == 429:
                wait = 2 ** attempt
                print(f"   … rate-limited, waiting {wait}s")
                time.sleep(wait)
                continue
            if not r.ok:
                raise RuntimeError(f"{method} {url} -> {r.status_code}: {r.text[:500]}")
            return r
        raise RuntimeError(f"Gave up after rate-limit retries: {method} {url}")

    def create_video(self, payload):
        if self.dry:
            print(f"   [dry-run] POST /videos  {payload}")
            return {"id": "DRY-RUN-NO-ID", "status": "in_progress"}
        r = self._req("POST", "/videos", json=payload)
        return r.json()

    def create_video_from_template(self, payload):
        if self.dry:
            print(f"   [dry-run] POST /videos/fromTemplate  {payload}")
            return {"id": "DRY-RUN-NO-ID", "status": "in_progress"}
        r = self._req("POST", "/videos/fromTemplate", json=payload)
        return r.json()

    def get_template(self, template_id):
        # Read-only (GET) -- always makes the real call, even without
        # --commit, since inspecting a template changes nothing.
        r = self._req("GET", f"/templates/{template_id}")
        return r.json()

    def get_video(self, video_id):
        r = self._req("GET", f"/videos/{video_id}")
        return r.json()

    def wait_for_completion(self, video_id, poll_seconds=15, timeout_minutes=30):
        if self.dry:
            print("   [dry-run] would poll GET /videos/{id} until complete")
            return {"id": video_id, "status": "complete (dry-run, not real)"}
        deadline = time.time() + timeout_minutes * 60
        while time.time() < deadline:
            data = self.get_video(video_id)
            status = data.get("status")
            print(f"   … status: {status}")
            if status == "complete":
                return data
            if status in ("error", "rejected", "deleted"):
                raise RuntimeError(f"Video {video_id} ended with status '{status}': {data}")
            time.sleep(poll_seconds)
        raise TimeoutError(f"Video {video_id} did not complete within {timeout_minutes} minutes")

    def download(self, url, dest: Path):
        if self.dry:
            print(f"   [dry-run] would download {url} -> {dest}")
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        with self.s.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in r.iter_content(chunk_size=1 << 20):
                    f.write(chunk)
        print(f"   Saved: {dest}")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def truthy(v):
    return str(v).strip().lower() in {"1", "true", "yes", "y"}


def build_payload(title, script_text, avatar_id, space_id, background, test, voice_id=None):
    clip = {
        "avatar": avatar_id,
        "background": background or "green_screen",
        "scriptText": script_text,
    }
    if voice_id:
        # Per Synthesia's documented schema, voice selection lives inside
        # avatarSettings, not as a top-level/clip-level "voice" field. Once
        # avatarSettings is present at all, Synthesia requires "style" too
        # (it won't fall back to its own default) -- "rectangular" is the
        # standard full-body presentation.
        clip["avatarSettings"] = {"voice": voice_id, "style": "rectangular"}
    payload = {
        "test": bool(test),
        "title": title,
        "input": [clip],
    }
    if space_id:
        # UNVERIFIED field name -- see the module docstring's note on
        # "space_id" above. Sent as given; adjust here if Synthesia's API
        # tells us the real field name/placement on your first --commit run.
        payload["spaceId"] = space_id
    return payload


def build_template_payload(title, template_id, template_data, test):
    return {
        "templateId": template_id,
        "templateData": template_data,
        "title": title,
        "test": bool(test),
    }


def read_manifest(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit(f"Manifest {path} has no rows.")
    required = {"title", "avatar_id"}
    missing = required - set(rows[0].keys())
    if missing:
        sys.exit(f"Manifest missing columns: {', '.join(sorted(missing))}")
    return rows


def resolve_script_text(row, manifest_dir: Path):
    text = (row.get("script_text") or "").strip()
    if text:
        return text
    script_file = (row.get("script_file") or "").strip()
    if script_file:
        fpath = (manifest_dir / script_file)
        if not fpath.exists():
            sys.exit(f"script_file not found: {fpath}")
        return fpath.read_text(encoding="utf-8").strip()
    sys.exit(f"Row for '{row.get('title')}' has neither script_text nor script_file.")


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Create Synthesia videos from a script (single or batch).")
    ap.add_argument("--manifest", help="CSV manifest for a batch run (see module docstring for columns).")
    ap.add_argument("--title", help="Single-video mode: video title.")
    ap.add_argument("--script-text", help="Single-video mode: inline narration text.")
    ap.add_argument("--script-file", help="Single-video mode: path to a .txt file with the narration.")
    ap.add_argument("--avatar-id", help="Single-video mode: Synthesia avatar id.")
    ap.add_argument("--voice-id", help="Single-video mode: Synthesia voice id (optional).")
    ap.add_argument("--space-id", help="Single-video mode: Synthesia space id (see docstring note).")
    ap.add_argument("--background", default="green_screen", help="Default: green_screen.")
    ap.add_argument("--template-id", help="Use a Synthesia Template instead of a direct avatar/voice "
                    "(required for custom/personal avatars -- see docstring). Combine with "
                    "--template-data-json.")
    ap.add_argument("--template-data-json", help='JSON object of template variable values, e.g. '
                    '\'{"script": "Hello there"}\'. Run --inspect-template first to see the exact '
                    "variable names this template expects.")
    ap.add_argument("--inspect-template", metavar="TEMPLATE_ID",
                    help="Read-only: print this template's variables and exit. Always makes a real "
                    "(GET-only) API call, even without --commit, since nothing is created.")
    ap.add_argument("--output-dir", default="./synthesia_output", help="Where downloaded MP4s are saved.")
    ap.add_argument("--test", action="store_true", help="Create a free, watermarked test video.")
    ap.add_argument("--no-wait", action="store_true", help="Create only; don't poll/download. Prints the video id.")
    ap.add_argument("--commit", action="store_true", help="Actually call the Synthesia API. Without this, dry-run only.")
    args = ap.parse_args()

    base_url = os.getenv("SYNTHESIA_BASE_URL", "https://api.synthesia.io/v2")
    api_key = os.getenv("SYNTHESIA_API_KEY")
    if not api_key:
        sys.exit("Set SYNTHESIA_API_KEY (see ~/.synthesia/.env).")

    dry = not args.commit
    mode = "DRY-RUN (no changes, no API calls)" if dry else "COMMIT (calling Synthesia)"
    print(f"\nSynthesia video creation — {mode}")
    print(f"  Base: {base_url}\n")

    client = Synthesia(base_url, api_key, dry_run=dry)
    output_dir = Path(args.output_dir)

    if args.inspect_template:
        # Read-only lookup -- always a real GET, regardless of --commit.
        data = client.get_template(args.inspect_template)
        print(f"Template: {data.get('title', '(untitled)')}  (id: {args.inspect_template})")
        variables = data.get("variables") or []
        if not variables:
            print("No 'variables' field returned -- printing the full response instead:")
            print(data)
        else:
            print("Variables this template expects (use these exact names in --template-data-json):")
            for v in variables:
                print(f"  - {v}")
        return

    import json as _json

    # Build the list of jobs. Two shapes: template-based (template_id +
    # template_data) for custom/personal avatars, or direct avatar/voice
    # (avatar_id/voice_id/script_text) for stock avatars.
    jobs = []
    if args.manifest:
        manifest_path = Path(args.manifest).resolve()
        rows = read_manifest(manifest_path)
        for r in rows:
            title = r["title"].strip()
            template_id = (r.get("template_id") or "").strip()
            if template_id:
                raw_td = (r.get("template_data_json") or "").strip()
                template_data = _json.loads(raw_td) if raw_td else {}
                jobs.append({
                    "title": title,
                    "mode": "template",
                    "template_id": template_id,
                    "template_data": template_data,
                    "test": truthy(r.get("test")) if r.get("test") not in (None, "") else args.test,
                    "output_file": (r.get("output_file") or "").strip() or f"{title}.mp4",
                })
                continue
            script_text = resolve_script_text(r, manifest_path.parent)
            jobs.append({
                "title": title,
                "mode": "avatar",
                "script_text": script_text,
                "avatar_id": r["avatar_id"].strip(),
                "voice_id": (r.get("voice_id") or "").strip(),
                "space_id": (r.get("space_id") or "").strip(),
                "background": (r.get("background") or "").strip() or args.background,
                "test": truthy(r.get("test")) if r.get("test") not in (None, "") else args.test,
                "output_file": (r.get("output_file") or "").strip() or f"{title}.mp4",
            })
    elif args.template_id:
        if not args.title:
            sys.exit("Template mode needs --title (plus --template-id and --template-data-json).")
        template_data = _json.loads(args.template_data_json) if args.template_data_json else {}
        jobs.append({
            "title": args.title,
            "mode": "template",
            "template_id": args.template_id,
            "template_data": template_data,
            "test": args.test,
            "output_file": f"{args.title}.mp4",
        })
    else:
        if not (args.title and args.avatar_id and (args.script_text or args.script_file)):
            sys.exit("Single-video mode needs --title, --avatar-id, and --script-text or --script-file "
                     "(or use --template-id/--template-data-json, or --manifest for a batch run).")
        script_text = args.script_text
        if not script_text:
            script_text = Path(args.script_file).read_text(encoding="utf-8").strip()
        jobs.append({
            "title": args.title,
            "mode": "avatar",
            "script_text": script_text,
            "avatar_id": args.avatar_id,
            "voice_id": args.voice_id or "",
            "space_id": args.space_id or "",
            "background": args.background,
            "test": args.test,
            "output_file": f"{args.title}.mp4",
        })

    print(f"{len(jobs)} video(s) to process.\n")

    for job in jobs:
        print(f"=== {job['title']} ===")
        if job["mode"] == "template":
            payload = build_template_payload(job["title"], job["template_id"],
                                             job["template_data"], job["test"])
            created = client.create_video_from_template(payload)
        else:
            payload = build_payload(job["title"], job["script_text"], job["avatar_id"],
                                    job["space_id"], job["background"], job["test"],
                                    job.get("voice_id"))
            created = client.create_video(payload)
        video_id = created.get("id")
        print(f"   video id: {video_id}  (test={job['test']})")

        if args.no_wait:
            print("   --no-wait set: not polling for completion.\n")
            continue

        final = client.wait_for_completion(video_id)
        download_url = final.get("download")
        if download_url:
            client.download(download_url, output_dir / job["output_file"])
        else:
            print("   (dry-run or no download URL yet)")
        print()

    print("This was a DRY-RUN. Re-run with --commit to actually call Synthesia." if dry
          else "Done.")


if __name__ == "__main__":
    main()
