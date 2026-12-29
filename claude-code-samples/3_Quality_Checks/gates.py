# -*- coding: utf-8 -*-
"""
Static gate battery for the Project Management Canvas build.

Run from the repo root:  python3 tools/gates.py
Exit code 0 = all gates pass. Non-zero = at least one gate failed.

These are the static gates. Two runtime gates live separately because they
need a browser:  tools/ovf.py (horizontal overflow) and
tools/audit_contrast.py (WCAG contrast).
"""
import glob, os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = sorted(glob.glob(os.path.join(ROOT, 'M*.html')))
RESDIR = os.path.join(ROOT, 'Resources')

fail = collections.OrderedDict()


def bad(gate, page, msg):
    fail.setdefault(gate, []).append('%s: %s' % (os.path.basename(page), msg))


# --------------------------------------------------------------------------
# G1  tag balance
# --------------------------------------------------------------------------
VOID = {'img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'col'}
TAGS = ['div', 'p', 'ul', 'ol', 'li', 'table', 'thead', 'tbody', 'tr', 'td',
        'th', 'caption', 'details', 'summary', 'span', 'strong', 'em', 'a',
        'h2', 'h3', 'h4', 'iframe', 'figure', 'figcaption']


def gate_tags(page, s):
    for t in TAGS:
        o = len(re.findall(r'<%s[\s>]' % t, s))
        c = len(re.findall(r'</%s>' % t, s))
        if o != c:
            bad('tag balance', page, '<%s> %d open vs %d close' % (t, o, c))


# --------------------------------------------------------------------------
# G2  exactly two dp-wrapper divs per page
# --------------------------------------------------------------------------
def gate_wrapper(page, s):
    n = s.count('dp-wrapper')
    if n != 2:
        bad('dp-wrapper count', page, 'found %d, expected 2' % n)


# --------------------------------------------------------------------------
# G3  no em or en dashes
# --------------------------------------------------------------------------
def gate_dashes(page, s):
    for ch, name in ((u'—', 'em dash'), (u'–', 'en dash')):
        if ch in s:
            i = s.index(ch)
            bad('dashes', page, '%s at offset %d: ...%s...'
                % (name, i, s[max(0, i - 40):i + 40].replace('\n', ' ')))


# --------------------------------------------------------------------------
# G4  US English
# --------------------------------------------------------------------------
BRITISH = [
    # -ise/-isation verb forms only; "specialist" and "organism" are correct US
    r'\b(?:organis|recognis|prioritis|mobilis|specialis|formalis|utilis|'
    r'centralis|standardis|maximis|minimis|emphasis(?=e|ed|es|ing)|'
    r'summaris|apologis|categoris|customis|optimis|realis)'
    r'(?:e|ed|es|ing|ation|ations)\b',
    r'\banalys(?:e|ed|es|ing)\b',
    r'\bfavour', r'\bbehaviour', r'\bcolour', r'\blabour', r'\bhonour',
    r'\bfortnight', r'\bnought\b', r'\bwhilst\b', r'\bamongst\b',
    r'\blicence\b', r'\bpractise\b', r'\bprogramme\b',
    r'\bcatalogue\b', r'\bjudgement\b', r'\bcancelled\b',
    r'\btravelling\b', r'\bmodelling\b', r'\blearnt\b', r'\bspelt\b',
    r'\bburnt\b', r'\benrolment\b', r'\bfulfil\b', r'\bdefence\b',
    r'\boffence\b', r'\bcheque\b', r'\bstorey\b', r'\bgrey\b',
]


def gate_us(page, s):
    txt = re.sub(r'<[^>]+>', ' ', s)
    for pat in BRITISH:
        for m in re.finditer(pat, txt, re.I):
            bad('US English', page, '"%s" in ...%s...'
                % (m.group(0), txt[max(0, m.start() - 35):m.start() + 35].strip()))


# --------------------------------------------------------------------------
# G5  palette literals
# --------------------------------------------------------------------------
USF = {'#006747', '#cfc493', '#ffffff', '#005432', '#edebd1', '#dbe442',
       '#9ccb3b', '#009374', '#80b0a6', '#006484', '#29afce', '#cad2d8',
       '#7e96a0', '#466069', '#303434'}
# Documented off-palette exceptions, semantic status only.
EXCEPT = {'#a4262c',   # at-risk red, 7.3:1 on white
          '#b15e00',   # on-hold amber, 4.7:1 on white
          '#fff7c7'}   # input-field fill


def gate_palette(page, s):
    for m in re.finditer(r'#[0-9a-fA-F]{6}\b', s):
        h = m.group(0).lower()
        if h not in USF and h not in EXCEPT:
            bad('palette', page, '%s not in the USF palette' % m.group(0))


# --------------------------------------------------------------------------
# G6  Canvas strips these
# --------------------------------------------------------------------------
def gate_stripped(page, s):
    for t in ('<style', '<script'):
        if t in s.lower():
            bad('style/script', page, '%s> present; Canvas strips it' % t)


# --------------------------------------------------------------------------
# G7  popover trigger <-> content pairing
# --------------------------------------------------------------------------
def gate_popover(page, s):
    trig = set(re.findall(r'dp-popover-trigger[^>]*?aria-describedby="([^"]+)"', s))
    trig |= set(re.findall(r'dp-popover-trigger[^>]*?href="#([^"]+)"', s))
    cont = set(re.findall(r'id="([^"]+)"[^>]*?dp-popover-content', s))
    cont |= set(re.findall(r'dp-popover-content[^>]*?id="([^"]+)"', s))
    for t in sorted(trig - cont):
        bad('popover', page, 'trigger "%s" has no matching content' % t)
    for c in sorted(cont - trig):
        bad('popover', page, 'content "%s" has no matching trigger' % c)


# --------------------------------------------------------------------------
# G8  link integrity
# --------------------------------------------------------------------------
def gate_links(page, s):
    for m in re.finditer(r'\$IMS-CC-FILEBASE\$/Resources/([^"\'>\s]+)', s):
        name = m.group(1)
        if not os.path.exists(os.path.join(RESDIR, name)):
            bad('link integrity', page, 'Resources/%s does not exist' % name)
    # Diagram PNGs live in the repo, so a token naming one can be verified here.
    # Brand icons live only in Canvas Files and are checked by relink_assets.py.
    for m in re.finditer(r'\$IMS-CC-FILEBASE\$/Icons/(M\d_[^"\'>\s]+\.png)', s):
        name = m.group(1)
        if not os.path.exists(os.path.join(ROOT, name)):
            bad('link integrity', page, 'diagram %s is referenced but not in the repo' % name)


# --------------------------------------------------------------------------
# G9  Canvas page marker
# --------------------------------------------------------------------------
MARKER_KEYS = ['course_id', 'module_name', 'module_position', 'item_title',
               'item_position', 'item_type', 'published']


def gate_marker(page, s):
    m = re.search(r'<!--\s*CANVAS-PAGE\s*\n(.*?)-->', s, re.S)
    if not m:
        bad('marker', page, 'no CANVAS-PAGE marker')
        return
    kv = {}
    for line in m.group(1).strip().splitlines():
        if ':' not in line:
            bad('marker', page, 'unparsable line %r' % line.strip())
            continue
        k, v = line.split(':', 1)
        kv[k.strip()] = v.strip()
    for k in MARKER_KEYS:
        if k not in kv:
            bad('marker', page, 'missing key "%s"' % k)
    for k in kv:
        if k not in MARKER_KEYS:
            bad('marker', page, 'unexpected key "%s"' % k)
    if kv.get('course_id') != '5138':
        bad('marker', page, 'course id is %s, expected 5138' % kv.get('course_id'))
    if kv.get('published') not in ('true', 'false'):
        bad('marker', page, 'published flag is "%s"' % kv.get('published'))
    # Canvas matches pages by title, so the N.P prefix is what keeps seven
    # "Module Overview" pages from overwriting each other on push.
    t = kv.get('item_title', '')
    m2 = re.match(r'^(\d+)\.(\d+) \| \S', t)
    if not m2:
        bad('title numbering', page,
            'item_title must start "N.P | ", got %r' % t[:60])
    else:
        mp, ip = kv.get('module_position'), kv.get('item_position')
        if mp and ip and ip.isdigit():
            want = '%s.%d' % (mp, int(ip) - 1)
            got = '%s.%s' % (m2.group(1), m2.group(2))
            if want != got:
                bad('title numbering', page,
                    'numbered %s but module_position/item_position say %s' % (got, want))
    if kv.get('item_type') not in ('Page', 'Assignment', 'Quiz', 'Discussion'):
        bad('marker', page, 'item_type is "%s"' % kv.get('item_type'))
    for k in ('module_position', 'item_position'):
        if not (kv.get(k) or '').isdigit():
            bad('marker', page, '%s is "%s", expected a number' % (k, kv.get(k)))


# --------------------------------------------------------------------------
# G11  SME ruling compliance
#
# Paul Capello's rulings of 2026-08-21 (see sme-review-returned/README.md).
# Two container rollbacks have silently reverted these once already, so they
# are enforced rather than trusted.
# --------------------------------------------------------------------------
def gate_rulings(page, s):
    txt = re.sub(r'<[^>]+>', ' ', s)

    # R1: crucial conversations dropped; escalation framing kept instead.
    for m in re.finditer(r'crucial conversation', txt, re.I):
        bad('SME rulings', page,
            'R1 dropped crucial conversations, but "%s" appears' % m.group(0))

    # C2: SPI and CPI taken out entirely.
    for pat in (r'schedule performance index', r'cost performance index',
                r'\bSPI\b', r'\bCPI\b', r'earned value management'):
        for m in re.finditer(pat, txt, re.I):
            bad('SME rulings', page,
                'C2 removed earned value, but "%s" appears' % m.group(0))

    # C4: Scrumban demoted to a note under Kanban, so it must not head a page
    # or a section. Body mentions are fine and expected.
    head = re.findall(r'<h[12][^>]*>(.*?)</h[12]>', s, re.S)
    head += re.findall(r'item_title:\s*(.+)', s)
    for h in head:
        if re.search(r'scrumban', h, re.I):
            bad('SME rulings', page,
                'C4 demoted Scrumban to a note, but it heads a section: "%s"'
                % re.sub(r'<[^>]+>', '', h).strip()[:70])

    # R2: confidential data dropped from the Module 6 objective. It may still
    # be taught in the body; it may not be promised as an objective.
    for m in re.finditer(r'Learning Objectives(.*?)</ul>', s, re.S | re.I):
        if re.search(r'confidential data', m.group(1), re.I):
            bad('SME rulings', page,
                'R2 narrowed the objective, but it still promises confidential data')


# --------------------------------------------------------------------------
# G10  orphaned resources (every file in Resources/ is linked somewhere)
# --------------------------------------------------------------------------
def gate_orphans(all_html):
    linked = set()
    for s in all_html.values():
        linked |= set(re.findall(r'\$IMS-CC-FILEBASE\$/Resources/([^"\'>\s]+)', s))
    if not os.path.isdir(RESDIR):
        return
    for f in sorted(os.listdir(RESDIR)):
        if f.startswith('.'):
            continue
        if f not in linked:
            fail.setdefault('orphaned resources', []).append(
                'Resources/%s is never linked from any page' % f)


# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
# G12  course-wide title uniqueness
#
# push_to_canvas.py matches pages by title and updates in place. Two pages
# sharing a title silently overwrite each other, so this is a push blocker
# rather than a tidiness check.
# --------------------------------------------------------------------------
def gate_unique_titles(all_html):
    seen = {}
    for page, s in all_html.items():
        m = re.search(r'item_title:\s*(.+)', s)
        if not m:
            continue
        seen.setdefault(m.group(1).strip(), []).append(os.path.basename(page))
    for title, pages in sorted(seen.items()):
        if len(pages) > 1:
            fail.setdefault('duplicate titles', []).append(
                '%r used by %d pages: %s' % (title, len(pages), ', '.join(sorted(pages))))


# --------------------------------------------------------------------------
# G13  banner title box must be anchored with a percentage offset, never
#      a fixed pixel offset (margin or position)
#
# The header banner's title box sits over the banner image, which renders
# at a variable height (height:auto, responsive width). Two things do NOT
# work reliably in Canvas for anchoring the box to that image:
#
#   1. A fixed negative margin (margin-top: -95px) to pull the box up from
#      document flow. On any viewport where the image renders shorter than
#      the offset, this drags the box up past the top of the image and the
#      wrapper's overflow:hidden clips it -- the title collides with
#      Canvas's own page title above (seen live on 7.2 | The One-Page
#      Executive Summary, Sept 2026).
#   2. position:absolute with a fixed pixel offset (e.g. bottom: 10px).
#      This was also tried and caused other problems in Canvas's rendering.
#
# What actually works, confirmed against a course already live in
# production (Yellow Belt Certification, course 4918): position:absolute
# with a PERCENTAGE offset (e.g. top: 10%) inside a position:relative
# wrapper. A percentage of the image's own rendered height is never
# negative and never overshoots, so the box can't get clipped or collide
# with content above it, at any viewport. vw-based / clamp() font sizing
# on the title text is fine and does not need to change -- it was never
# the cause.
# --------------------------------------------------------------------------
def gate_banner_overlay(page, s):
    m = re.search(r'<div style="[^"]*overflow: hidden;"><img[^>]*>\s*\n'
                  r'<div style="([^"]*background:\s*rgba\(0,\s*84,\s*50[^"]*)"', s)
    if not m:
        return
    box_style = m.group(1)
    if re.search(r'margin:\s*-\d+px', box_style):
        bad('banner overlay', page,
            'banner title box uses a fixed negative margin to overlay the header image -- '
            'use position:absolute with a percentage top offset (e.g. top: 10%) inside a '
            'position:relative wrapper instead')
        return
    if 'position: absolute' in box_style or 'position:absolute' in box_style:
        if not re.search(r'(top|bottom):\s*\d+(\.\d+)?%', box_style):
            bad('banner overlay', page,
                'banner title box uses position:absolute with a fixed pixel offset -- use a '
                'percentage offset (e.g. top: 10%) instead, which cannot overshoot the image '
                'at any viewport height')


def main():
    if not PAGES:
        print('no pages found under %s' % ROOT)
        return 1
    all_html = {}
    for page in PAGES:
        with open(page, encoding='utf-8') as fh:
            s = fh.read()
        all_html[page] = s
        for g in (gate_tags, gate_wrapper, gate_dashes, gate_us, gate_palette,
                  gate_stripped, gate_popover, gate_links, gate_marker,
                  gate_rulings, gate_banner_overlay):
            g(page, s)
    gate_orphans(all_html)
    gate_unique_titles(all_html)

    print('%d pages checked\n' % len(PAGES))
    if not fail:
        print('PASS: all static gates clean')
        return 0
    for gate, items in fail.items():
        print('FAIL [%s] %d issue(s)' % (gate, len(items)))
        for it in items[:12]:
            print('   ', it)
        if len(items) > 12:
            print('    ... and %d more' % (len(items) - 12))
        print()
    return 1


if __name__ == '__main__':
    sys.exit(main())
