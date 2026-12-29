"""Turn a course exhibit PDF into accessible HTML for a workbook dropdown.

The text and tables come straight from the PDF (pdfplumber), not retyped.
Repeated page headers and footers are dropped. Bold, larger lines become
headings. Drawings are not converted: link to the PDF instead.

SYNC RULE: each dropdown is a copy of its PDF. If either one changes, change
the other and rebuild the workbook. The source map is written next to each
week's config as reference_sources.json.
"""
import re, html, collections
import pdfplumber

FOOT_RE = re.compile(r'(Palmetto Ridge is a fictional project|page \d+ of \d+|^Page \d+$)', re.I)


def _lines(words):
    rows = collections.OrderedDict()
    for w in sorted(words, key=lambda w: (round(w['top']), w['x0'])):
        key = round(w['top'] / 3)
        rows.setdefault(key, []).append(w)
    out = []
    for ws in rows.values():
        ws.sort(key=lambda w: w['x0'])
        # split into cells where there is a big horizontal gap
        segs, cur = [], [ws[0]]
        for a, b in zip(ws, ws[1:]):
            if b['x0'] - a['x1'] > 18:
                segs.append(cur); cur = [b]
            else:
                cur.append(b)
        segs.append(cur)
        text_segs = [' '.join(w['text'] for w in s) for s in segs]
        seg_x = [s[0]['x0'] for s in segs]
        size = max(w.get('size', 10) for w in ws)
        bold = all('Bold' in (w.get('fontname') or '') for w in ws)
        out.append({'top': ws[0]['top'], 'segs': text_segs, 'segx': seg_x, 'size': size, 'bold': bold})
    return out


def page_image(path, pi, alt):
    import subprocess, tempfile, os, base64
    from PIL import Image, ImageChops
    d = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-r', '110', '-png', '-f', str(pi + 1), '-l', str(pi + 1), path, d + '/pg'], check=True)
    f = [x for x in os.listdir(d) if x.endswith('.png')][0]
    im = Image.open(os.path.join(d, f)).convert('RGB')
    # leave out the page footer (bottom 6%) when finding the drawing's extent
    im = im.crop((0, 0, im.width, int(im.height * 0.94)))
    bg = Image.new('RGB', im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).getbbox()
    if box:
        im = im.crop((max(0, box[0] - 12), max(0, box[1] - 12), min(im.width, box[2] + 12), min(im.height, box[3] + 12)))
    q = im.convert('P', palette=Image.ADAPTIVE, colors=64)
    out = os.path.join(d, 'q.png'); q.save(out, optimize=True)
    b = base64.b64encode(open(out, 'rb').read()).decode()
    return '<figure class="refimg"><img src="data:image/png;base64,%s" alt="%s"><figcaption>%s</figcaption></figure>' % (b, html.escape(alt), html.escape(alt))


DEFAULT_DROP = (r'^Exhibit\. Use this document', r'^Course team only')


def pdf_to_html(path, drop_lines=(), image_pages=None):
    image_pages = image_pages or {}
    drop_lines = tuple(drop_lines) + DEFAULT_DROP
    blocks = []
    with pdfplumber.open(path) as pdf:
        # lines that repeat on every page (letterhead) are dropped after page 1
        first_lines = None
        for pi, page in enumerate(pdf.pages):
            if pi in image_pages:
                blocks.append({'type': 'img', 'html': page_image(path, pi, image_pages[pi])})
                continue
            tables = page.find_tables()
            tboxes = [t.bbox for t in tables]
            words = page.extract_words(extra_attrs=['size', 'fontname'], keep_blank_chars=False, use_text_flow=False)
            def inside(w):
                return any(b[0] - 1 <= w['x0'] and w['x1'] <= b[2] + 1 and b[1] - 1 <= w['top'] and w['bottom'] <= b[3] + 1 for b in tboxes)
            free = [w for w in words if not inside(w)]
            lines = _lines(free) if free else []
            HDR = 100
            hdr = [l for l in lines if l['top'] < HDR]
            # A later page has a header band only if it carries a letterhead (an all-caps line);
            # otherwise the top of the page is body text that continues from the page before.
            if pi > 0 and not any(re.fullmatch(r"[A-Z0-9 &'\u2019.,\u00b7()/-]{8,}", seg.strip()) for l in hdr for seg in l['segs']):
                hdr = []
            lines = [l for l in lines if l not in hdr]
            left, right = [], []
            for l in hdr:
                for t, x in zip(l['segs'], l['segx']):
                    (left if x < page.width / 2 else right).append(t)
            ltxt, rtxt = ' '.join(left).strip(), ' '.join(right).strip()
            if pi == 0:
                first_lines = (ltxt, rtxt)
                if rtxt:
                    blocks.append({'type': 'title', 'text': rtxt})
                if ltxt:
                    blocks.append({'type': 'sub', 'text': ltxt})
            else:
                if rtxt and rtxt != first_lines[1] and not re.search(r'page \d+$', rtxt, re.I):
                    blocks.append({'type': 'title', 'text': (ltxt + ' ' + rtxt).strip() if ltxt and ltxt != first_lines[0] else rtxt})
            items = [('line', l['top'], l) for l in lines]
            for t in tables:
                items.append(('table', t.bbox[1], t.extract()))
            items.sort(key=lambda x: x[1])
            for kind, top, obj in items:
                if kind == 'line':
                    t = ' '.join(obj['segs']).strip()
                    if not t or FOOT_RE.search(t):
                        continue
                    if any(re.search(d, t) for d in drop_lines):
                        continue
                    blocks.append({'type': 'line', 'segs': obj['segs'], 'size': obj['size'], 'bold': obj['bold']})
                else:
                    rows = [[(c or '').replace('\n', ' ').strip() for c in r] for r in obj if r and any((c or '').strip() for c in r)]
                    if rows:
                        blocks.append({'type': 'table', 'rows': rows})
    # merge wrapped paragraph lines and render
    sizes = [b['size'] for b in blocks if b['type'] == 'line']
    body = collections.Counter(round(s) for s in sizes).most_common(1)[0][0] if sizes else 10
    out, para = [], []
    def flush():
        if para:
            out.append('<p>' + html.escape(' '.join(para)) + '</p>')
            para.clear()
    for b in blocks:
        if b['type'] == 'img':
            flush(); out.append(b['html']); continue
        if b['type'] == 'title':
            flush(); out.append('<h4>' + html.escape(b['text']) + '</h4>'); continue
        if b['type'] == 'sub':
            flush(); out.append('<p class="src">' + html.escape(b['text']) + '</p>'); continue
        if b['type'] == 'table':
            flush()
            rows = b['rows']
            h = '<div class="scroll"><table class="grid">'
            for ri, r in enumerate(rows):
                tag = 'th' if ri == 0 and len(rows) > 1 else 'td'
                h += '<tr>' + ''.join('<%s>%s</%s>' % (tag, html.escape(c), tag) for c in r) + '</tr>'
            out.append(h + '</table></div>')
            continue
        segs = b['segs']
        text = ' '.join(segs)
        if len(text) < 70 and (b['bold'] or round(b['size']) > body + 1):
            flush()
            out.append('<h4>' + html.escape(text) + '</h4>')
        elif len(segs) >= 2 and len(segs) <= 6 and not text.endswith('.'):
            flush()
            out.append('<div class="kv">' + ''.join('<span>%s</span>' % html.escape(s) for s in segs) + '</div>')
        else:
            para.append(text)
            if text.endswith(('.', ':', '?')):
                flush()
    flush()
    return '\n'.join(out)
