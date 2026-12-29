"""Turn the course's Word and Excel starter files into workbook specs.

For each starter it returns:
  parts  - every file in the zip (text parts as text, binary as base64), with
           {{...}} placeholders where the learner's entries go
  spec   - what the browser renders (paragraphs, tables, sheets, inputs)

Placeholders
  docx:  {{P:<key>}} replaces a cell's paragraphs, {{R:name}} / {{R:date}} runs
  xlsx:  {{X:<sheet>:<ref>}} replaces a cell, {{ROWS:<sheet>}} adds learner rows
"""
import base64, re, zipfile
from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
S = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
NSW = {'w': W}
NSS = {'s': S}
INPUT_TEXT = {'', 'Type here.', 'Type your response here.', 'Write your briefing here.', 'Write here.'}


def is_input_text(t):
    return t in INPUT_TEXT or bool(re.fullmatch(r'Write (the|your) [a-z ]+ here\.', t))


def read_parts(path):
    z = zipfile.ZipFile(path)
    out = {}
    for n in z.namelist():
        b = z.read(n)
        if n.endswith(('.xml', '.rels')):
            out[n] = {'t': b.decode('utf-8')}
        else:
            out[n] = {'b': base64.b64encode(b).decode()}
    return out


def wtext(el):
    s = []
    for n in el.iter():
        tag = etree.QName(n).localname
        if tag == 't':
            s.append(n.text or '')
        elif tag in ('br', 'cr'):
            s.append('\n')
        elif tag == 'tab':
            s.append('\t')
    return ''.join(s)


def is_heading(p):
    """A paragraph is a heading when its first run is bold and USF green."""
    r = p.find('.//w:r', NSW)
    if r is None:
        return False
    rpr = r.find('w:rPr', NSW)
    if rpr is None:
        return False
    bold = rpr.find('w:b', NSW) is not None
    col = rpr.find('w:color', NSW)
    return bold and col is not None and col.get('{%s}val' % W, '').upper() == '006747'


def cell_fill(tc):
    shd = tc.find('w:tcPr/w:shd', NSW)
    return (shd.get('{%s}fill' % W) or '').upper() if shd is not None else ''


def docx_form(path, fid, skip_cols_re=None, keep_save_text=False):
    """Every empty cell (or 'Type here.') in a body table becomes an input."""
    parts = read_parts(path)
    root = etree.fromstring(parts['word/document.xml']['t'].encode())
    body = root.find('w:body', NSW)
    blocks, keys = [], []
    ti = -1
    for child in list(body):
        tag = etree.QName(child).localname
        if tag == 'p':
            t = wtext(child).strip()
            if not t:
                continue
            if re.match(r'^Name:\s*_+', t):
                # name (and date) line
                for r in list(child):
                    if etree.QName(r).localname == 'r' and re.fullmatch(r'_+\s*', wtext(r) or 'x'):
                        child.replace(r, etree.fromstring('<PH xmlns="urn:x">R:name</PH>'))
                        break
                if 'Date:' in t:
                    rs = [r for r in child if etree.QName(r).localname == 'r' and re.fullmatch(r'_+\s*', wtext(r) or 'x')]
                    if rs:
                        child.replace(rs[-1], etree.fromstring('<PH xmlns="urn:x">R:date</PH>'))
                continue
            if not keep_save_text:
                t = re.sub(r'\s*Save (this file )?as [^.]*?\.(docx|xlsx)( and upload it with your other Week \d+ files)?\.', '', t).strip()
            if t:
                blocks.append({'type': 'h' if is_heading(child) else 'p', 'text': t})
        elif tag == 'tbl':
            ti += 1
            rows = child.findall('w:tr', NSW)
            # banner table: one row, one cell, dark fill -> skip
            if len(rows) == 1 and len(rows[0].findall('w:tc', NSW)) == 1 and cell_fill(rows[0].find('w:tc', NSW)) in ('006747', '00563D', '1F4E3D'):
                continue
            header = None
            trows = []
            # a first column with no text in any body row is an entry column (e.g. 'Day and time')
            col0_entry = all(not wtext(tr.findall('w:tc', NSW)[0]).strip() for tr in rows[1:] if tr.findall('w:tc', NSW))
            for ri, tr in enumerate(rows):
                tcs = tr.findall('w:tc', NSW)
                hdr = ri == 0 and all(cell_fill(tc) == '006747' for tc in tcs) and len(tcs) > 1
                if hdr:
                    header = [wtext(tc).strip() for tc in tcs]
                    trows.append({'header': True, 'cells': [{'text': h} for h in header]})
                    continue
                cells = []
                label = wtext(tcs[0]).strip() if tcs else ''
                for ci, tc in enumerate(tcs):
                    txt = wtext(tc).strip()
                    colname = header[ci] if header and ci < len(header) else ''
                    skip = skip_cols_re and re.search(skip_cols_re, colname or '')
                    if is_input_text(txt) and not skip and not (ci == 0 and len(tcs) > 1 and header and not col0_entry):
                        key = '%s.t%dr%dc%d' % (fid, ti, ri, ci)
                        keys.append(key)
                        # replace paragraphs, keep tcPr
                        for p in tc.findall('w:p', NSW):
                            tc.remove(p)
                        tc.append(etree.fromstring('<PH xmlns="urn:x">P:%s</PH>' % key))
                        big = len(tcs) == 1
                        cells.append({'input': key, 'label': ((label + ', ') if label and ci else '') + (colname or label or 'Your entry'), 'big': big})
                    else:
                        cells.append({'text': txt})
                trows.append({'cells': cells})
            blocks.append({'type': 'table', 'ti': ti, 'rows': trows})
    xml = etree.tostring(root, encoding='unicode')
    xml = re.sub(r'<PH xmlns="urn:x">([^<]+)</PH>', lambda m: '{{%s}}' % m.group(1), xml)
    xml = xml.replace('<PH xmlns:ns0="urn:x">', '')
    if not xml.startswith('<?xml'):
        xml = '<?xml version=\'1.0\' encoding=\'UTF-8\' standalone=\'yes\'?>\n' + xml
    parts['word/document.xml']['t'] = xml
    return parts, {'kind': 'docx', 'fid': fid, 'blocks': blocks, 'keys': keys}


# Course starters use either yellow for learner entries.
YELLOWS = ('FFF3B0', 'FFF7D6', 'FFF4C2')


def col2n(c):
    n = 0
    for ch in c:
        n = n * 26 + ord(ch) - 64
    return n


def n2col(n):
    s = ''
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def xlsx_form(path, fid, text_cells=None, row_sheets=None, ref_sheets=None):
    """Yellow-filled cells become inputs. text_cells: {sheetIndex: ['A4']} extra
    big text inputs. row_sheets: {sheetIndex: {'header': 4, 'cols': 'A..J', 'min': 5}}"""
    import openpyxl
    text_cells = text_cells or {}
    row_sheets = row_sheets or {}
    ref_sheets = ref_sheets or []
    parts = read_parts(path)
    wb = openpyxl.load_workbook(path)
    # sheet order -> file
    wbx = etree.fromstring(parts['xl/workbook.xml']['t'].encode())
    rels = etree.fromstring(parts['xl/_rels/workbook.xml.rels']['t'].encode())
    rid2t = {r.get('Id'): r.get('Target') for r in rels}
    sheets = []
    for si, sh in enumerate(wbx.find('s:sheets', NSS)):
        rid = sh.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
        tgt = rid2t[rid]
        tgt = tgt.lstrip('/')
        tgt = tgt if tgt.startswith('xl/') else 'xl/' + tgt
        sheets.append((si, sh.get('name'), tgt))
    yellow_style = None
    spec_sheets = []
    for si, name, f in sheets:
        ws = wb[name]
        xml = parts[f]['t']
        inputs = []
        for row in ws.iter_rows():
            for c in row:
                fill = c.fill.fgColor.rgb if c.fill and c.fill.fill_type else ''
                if isinstance(fill, str) and fill.upper()[-6:] in YELLOWS:
                    inputs.append(c.coordinate)
        inputs += text_cells.get(si, [])
        merged = {str(m): m for m in ws.merged_cells.ranges}
        for ref in inputs:
            m = re.search(r'<c r="%s"([^>]*?)(/>|>(.*?)</c>)' % ref, xml)
            if not m:
                # cell absent: add an empty one later is complex; skip
                continue
            st = re.search(r's="(\d+)"', m.group(1))
            if yellow_style is None and st and ref not in text_cells.get(si, []):
                yellow_style = st.group(1)
            xml = xml[:m.start()] + '{{X:%d:%s:%s}}' % (si, ref, st.group(1) if st else '0') + xml[m.end():]
        rowcfg = row_sheets.get(si)
        if rowcfg:
            xml = xml.replace('</sheetData>', '{{ROWS:%d}}</sheetData>' % si)
            xml = xml.replace('<sheetData/>', '<sheetData>{{ROWS:%d}}</sheetData>' % si)
        parts[f]['t'] = xml
        # render grid
        maxr, maxc = ws.max_row, ws.max_column
        title = ws['A1'].value
        note = ws['A2'].value if ws['A2'].value and any(str(m).startswith('A2:') for m in merged) else None
        start = 3 if note else 2
        grid = []
        for r in range(start, maxr + 1):
            cells = []
            empty = True
            for cc in range(1, maxc + 1):
                ref = '%s%d' % (n2col(cc), r)
                v = ws[ref].value
                fill = ws[ref].fill.fgColor.rgb if ws[ref].fill and ws[ref].fill.fill_type else ''
                hdr = isinstance(fill, str) and fill.upper().endswith('006747')
                if ref in inputs:
                    big = ref in text_cells.get(si, [])
                    cells.append({'input': '%s.%d.%s' % (fid, si, ref), 'ref': ref, 'big': big})
                    empty = False
                else:
                    if v is not None:
                        empty = False
                    cell = {'text': '' if v is None else str(v), 'header': hdr}
                    if isinstance(v, str) and v.startswith('='):
                        cell['f'] = True      # formula: the workbook shows the live result
                    cells.append(cell)
            if not empty:
                # horizontal merges: the first cell spans, the covered cells are skipped
                for m in ws.merged_cells.ranges:
                    if m.min_row == r and m.max_row == r and m.max_col > m.min_col:
                        cells[m.min_col - 1]['span'] = m.max_col - m.min_col + 1
                        for cc in range(m.min_col + 1, m.max_col + 1):
                            cells[cc - 1]['skip'] = True
                grid.append({'r': r, 'cells': cells})
        spec = {'si': si, 'name': name, 'title': title, 'note': note, 'grid': grid,
                'ref': si in ref_sheets}
        if rowcfg:
            a, b = rowcfg['cols'].split('..')
            cols = [n2col(i) for i in range(col2n(a), col2n(b) + 1)]
            heads = [str(ws['%s%d' % (c, rowcfg['header'])].value or '') for c in cols]
            spec['rows'] = {'cols': cols, 'heads': heads, 'start': rowcfg['header'] + 1, 'min': rowcfg.get('min', 4)}
            spec['grid'] = [g for g in grid if g['r'] < rowcfg['header']]
        spec_sheets.append(spec)
    return parts, {'kind': 'xlsx', 'fid': fid, 'sheets': spec_sheets, 'files': {si: f for si, _, f in sheets},
                   'yellow': yellow_style or '0'}


def reflection_form(path, fid, banner_title=None, extras_heading=None, extras_note=None, extras=None,
                    keep=('Reflect',), own_prompt=None, file_example=None):
    """Week 4 style reflection: optional extra section of labelled boxes first,
    then the kept prompts, then an optional own-work prompt."""
    parts = read_parts(path)
    x = parts['word/document.xml']['t']
    if banner_title:
        x = x.replace('<w:t>Reflection</w:t>', '<w:t>%s</w:t>' % banner_title, 1)
    x = x.replace('<w:t xml:space="preserve">__________________________________    </w:t></w:r>',
                  '<w:t xml:space="preserve"></w:t></w:r>{{R:name}}<w:r><w:t xml:space="preserve">    </w:t></w:r>', 1)
    x = x.replace('<w:r><w:t>________________</w:t></w:r></w:p>', '{{R:date}}</w:p>', 1)
    if file_example:
        x = re.sub(r'LastnameFirstname_\d\d_Reflection_v1\.docx', file_example, x)
    hstart_re = r'<w:p><w:pPr><w:spacing w:before="240"/></w:pPr><w:r><w:rPr><w:b/><w:color w:val="006747"/><w:sz w:val="(\d+)"/></w:rPr><w:t>([^<]+)</w:t></w:r></w:p>'
    heads = list(re.finditer(hstart_re, x))
    assert heads, 'no prompt headings'
    # split into prompt blocks: heading .. end of its table
    blocks = []
    for i, h in enumerate(heads):
        end = x.find('</w:tbl>', h.start()) + len('</w:tbl>')
        blocks.append((h.group(2), h.start(), end, h.group(0)))
    first, last = blocks[0][1], blocks[-1][2]
    ref_block = blocks[0]
    reflect_xml = x[ref_block[1]:ref_block[2]]
    tbl = reflect_xml[reflect_xml.find('<w:tbl>'):]
    tbl_box = re.sub(r'<w:tc>(<w:tcPr>.*?</w:tcPr>).*?</w:tc>', lambda m: '<w:tc>' + m.group(1) + '{{BOX}}</w:tc>', tbl, flags=re.S)
    def box(key):
        return tbl_box.replace('{{BOX}}', '{{P:%s}}' % key)
    def lab(text):
        return '<w:p><w:pPr><w:spacing w:before="160"/></w:pPr><w:r><w:rPr><w:b/></w:rPr><w:t>%s</w:t></w:r></w:p>' % text
    def esc(t):
        return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    out = ''
    spec = []
    if extras:
        out += ref_block[3].replace('>%s<' % ref_block[0], '>%s<' % esc(extras_heading), 1)
        if extras_note:
            out += '<w:p><w:r><w:t>%s</w:t></w:r></w:p>' % esc(extras_note)
        for key, label in extras:
            out += lab(esc(label)) + box('%s.%s' % (fid, key))
            spec.append({'key': '%s.%s' % (fid, key), 'label': label, 'section': extras_heading})
    for name, s, e, hx in blocks:
        if name in keep:
            seg = x[s:e]
            prompt = re.search(r'</w:p><w:p><w:r><w:t>(.*?)</w:t></w:r></w:p><w:tbl>', seg)
            seg_tbl = seg[seg.find('<w:tbl>'):]
            seg = seg[:seg.find('<w:tbl>')] + box('%s.%s' % (fid, name.lower()))
            out += seg
            spec.append({'key': '%s.%s' % (fid, name.lower()), 'label': name, 'prompt': prompt.group(1) if prompt else '', 'section': 'Reflect'})
    if own_prompt:
        heading = 'From your own work (optional)'
        out += hstart_like(heading) + '<w:p><w:r><w:t>%s</w:t></w:r></w:p>' % esc(own_prompt) + box('%s.own' % fid)
        spec.append({'key': '%s.own' % fid, 'label': heading, 'prompt': own_prompt, 'section': 'Reflect'})
    x = x[:first] + out + x[last:]
    parts['word/document.xml']['t'] = x
    return parts, {'kind': 'reflection', 'fid': fid, 'fields': spec, 'extras_heading': extras_heading}


def hstart_like(text):
    return ('<w:p><w:pPr><w:spacing w:before="240"/></w:pPr><w:r><w:rPr><w:b/><w:color w:val="006747"/>'
            '<w:sz w:val="22"/></w:rPr><w:t>%s</w:t></w:r></w:p>' % text)


def fix_cert(parts):
    for n, p in parts.items():
        if 't' in p:
            p['t'] = p['t'].replace('Construction Project Management Certificate', 'Construction Management Certificate')
            p['t'] = p['t'].replace('Prepared by (project manager)', 'Prepared by (construction manager)')
    return parts
