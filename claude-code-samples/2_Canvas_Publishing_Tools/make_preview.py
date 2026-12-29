#!/usr/bin/env python3
"""Wrap authored Canvas pages in a DesignPLUS-approximate shell so they can be
previewed in a plain browser before they are pushed to Canvas.

    python3 make_preview.py <page.html> [more.html ...]
    python3 make_preview.py *.html

Writes <name>_preview.html next to the source. Preview files are throwaway:
never upload them to Canvas, and never commit them to the pipeline.

Why this exists: DesignPLUS components (Quick Check, tabs, flip cards, sort)
are inert markup on their own. The answers under a Gauge Your Learning question
are hidden by the Bootstrap class d-none and revealed by DesignPLUS JavaScript,
neither of which exists when you open the raw file. Without this wrapper every
answer looks permanently exposed, which is a preview artifact and not a defect
in the page.
"""
import sys, os, io, re

SHELL = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PREVIEW &mdash; %(title)s</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css">
<style>
 body{max-width:1100px;margin:0 auto;padding:0 10px 60px;font-family:Arial,Helvetica,sans-serif;color:#2b2b2b}
 .pv-note{background:#fff4d6;border-left:6px solid #cfc493;padding:10px 14px;margin:10px 0 18px;font-size:13px}
 .d-none{display:none !important}
 /* --- Quick Check --- */
 .dp-qc{border:1px solid #cfc493;border-radius:8px;padding:14px 16px;margin:14px 0;background:#fff}
 .dp-qc-answers{margin:10px 0 0;padding:0}
 dt.dp-qc-answer{padding:9px 12px;border:1px solid #d5d5d5;border-radius:5px;margin:8px 0;
   background:#fafafa;cursor:pointer}
 dt.dp-qc-answer:hover{background:#eef5f1;border-color:#009374}
 dt.dp-qc-answer.pv-picked{border-color:#006747;background:#eaf3ee}
 dd.dp-qc-response{margin:0 0 12px 14px;padding:8px 12px;border-left:4px solid #b0407e;background:#fdf3f8}
 dd.dp-qc-response.dp-qc-correct{border-left-color:#009374;background:#eaf6f1}
 .dp-qc-correct-flag{font-weight:bold}
 /* --- Tabs --- */
 .dp-panels-wrapper{border:1px solid #ddd;border-radius:6px;overflow:hidden;margin:14px 0}
 .dp-panel-heading{margin:0;padding:10px 14px;background:#cfc493;color:#0b3d2e;cursor:pointer;
   font-size:1rem;border-bottom:1px solid #fff}
 .dp-panel-heading.pv-active{background:#006747;color:#fff}
 .dp-panel-content{padding:12px 16px;background:#fff;border-bottom:1px solid #eee}
 /* --- Flip cards --- */
 .dp-flip-card{position:relative;min-height:170px;margin-bottom:12px;cursor:pointer;perspective:900px}
 .dp-flip-card-inner{position:relative;width:100%%;height:100%%;min-height:170px;
   transition:transform .4s;transform-style:preserve-3d}
 .dp-flip-card.pv-flipped .dp-flip-card-inner{transform:rotateY(180deg)}
 .dp-front-card,.dp-back-card{position:absolute;inset:0;backface-visibility:hidden;
   border-radius:8px;display:flex;align-items:center;justify-content:center;padding:16px;text-align:center}
 .dp-back-card{transform:rotateY(180deg)}
 .cp-bg-dp-accent{background:#cfc493;color:#0b3d2e}
 .cp-bg-dp-primary{background:#006747;color:#fff}
 .dp-card,.card{border:0;background:transparent;width:100%%}
 .row{display:flex;flex-wrap:wrap;gap:14px}
 .col-md-6{flex:1 1 calc(50%% - 14px);min-width:260px}
 .col-md-4{flex:1 1 calc(33%% - 14px);min-width:220px}
 /* --- Sort --- */
 .dp-si-sort-pool{border:1px solid #ccc;border-radius:8px;padding:14px;margin:14px 0;background:#fff}
 .dp-si-sort-bucket-content{border-radius:6px;padding:12px;min-height:70px}
 .dp-si-sort-bucket-header{font-size:1rem;margin:0 0 8px}
 .dp-si-sort-bucket{flex:1 1 calc(50%% - 14px);min-width:250px}
 .dp-si-sort-content{display:flex;flex-wrap:wrap;gap:14px}
 /* --- popovers: show inline in preview so the text is checkable --- */
 .dp-popover-trigger{color:#006747;text-decoration:underline dotted}
 .dp-popover-content{margin:8px 0 14px}
 img[src^="/courses"],img[src^="$IMS"]{outline:1px dashed #c9c9c9;background:#f0f0f0;min-width:20px;min-height:20px}
</style></head><body>
<div class="pv-note"><strong>Local preview.</strong> DesignPLUS styling here is approximate, not exact.
Click an answer to reveal its feedback, click a tab heading to open it, click a flip card to turn it.
Glossary pop-overs are shown inline so you can read them. Do not upload this file to Canvas.</div>
%(body)s
<script>
document.querySelectorAll('dt.dp-qc-answer').forEach(function(dt){
  dt.addEventListener('click', function(){
    var dd = dt.nextElementSibling;
    if(dd && dd.classList.contains('dp-qc-response')){
      dd.classList.toggle('d-none');
      dt.classList.toggle('pv-picked');
    }
  });
});
document.querySelectorAll('.dp-panels-wrapper').forEach(function(w){
  var groups = w.querySelectorAll('.dp-panel-group');
  groups.forEach(function(g,i){
    var h = g.querySelector('.dp-panel-heading'), c = g.querySelector('.dp-panel-content');
    if(!h||!c) return;
    if(i>0){ c.style.display='none'; } else { h.classList.add('pv-active'); }
    h.addEventListener('click', function(){
      groups.forEach(function(o){
        var oh=o.querySelector('.dp-panel-heading'), oc=o.querySelector('.dp-panel-content');
        if(oc) oc.style.display='none';
        if(oh) oh.classList.remove('pv-active');
      });
      c.style.display=''; h.classList.add('pv-active');
    });
  });
});
document.querySelectorAll('.dp-flip-card').forEach(function(c){
  c.addEventListener('click', function(){ c.classList.toggle('pv-flipped'); });
});
</script>
</body></html>
"""

def build(path):
    src = io.open(path, encoding='utf-8').read()
    m = re.search(r'item_title:\s*(.+)', src)
    title = m.group(1).strip() if m else os.path.basename(path)
    out = os.path.splitext(path)[0] + '_preview.html'
    io.open(out, 'w', encoding='utf-8').write(SHELL % {'title': title, 'body': src})
    return out

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.endswith('_preview.html')]
    if not args:
        print(__doc__); sys.exit(1)
    for a in args:
        print('wrote', build(a))
