import asyncio, glob, os, json
from playwright.async_api import async_playwright
DIR='/home/claude/CoursePM-Project-Management'
JS = r"""
() => {
  const lum = (r,g,b) => { const f=c=>{c/=255; return c<=0.03928?c/12.92:Math.pow((c+0.055)/1.055,2.4)};
    return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b); };
  const parse = s => { const m=s.match(/rgba?\(([^)]+)\)/); if(!m) return null;
    const p=m[1].split(',').map(x=>parseFloat(x)); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
  // composite every semi-transparent layer up the ancestor chain onto Canvas white
  const effBg = el => { const stack=[]; let n=el;
    while(n && n.nodeType===1){ const c=parse(getComputedStyle(n).backgroundColor);
      if(c && c.a>0){ stack.push(c); if(c.a>=0.999) break; } n=n.parentElement; }
    let out={r:255,g:255,b:255};   // Canvas page background
    for(let i=stack.length-1;i>=0;i--){ const c=stack[i];
      out={r:c.a*c.r+(1-c.a)*out.r, g:c.a*c.g+(1-c.a)*out.g, b:c.a*c.b+(1-c.a)*out.b}; }
    return out; };
  // an ancestor painting a background image (or an abs-positioned cover <img>) means
  // contrast cannot be computed from CSS colors; report separately for visual review
  const imgBacked = el => { let n=el;
    while(n && n.nodeType===1){
      const cs=getComputedStyle(n);
      if(cs.backgroundImage && cs.backgroundImage!=='none') return true;
      if(Array.from(n.children||[]).some(c=>c.tagName==='IMG' &&
          getComputedStyle(c).position==='absolute')) return true;
      n=n.parentElement; }
    return false; };
  const out=[]; const imgcases=[];
  document.querySelectorAll('*').forEach(el=>{
    const txt=Array.from(el.childNodes).filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).join('');
    if(txt.length<2) return;
    const cs=getComputedStyle(el);
    const fg=parse(cs.color); if(!fg) return;
    const bg=effBg(el);
    const L1=lum(fg.r,fg.g,fg.b), L2=lum(bg.r,bg.g,bg.b);
    const ratio=(Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
    const px=parseFloat(cs.fontSize), w=parseInt(cs.fontWeight)||400;
    const large = px>=24 || (px>=18.66 && w>=700);
    const need = large?3.0:4.5;
    if(ratio < need - 0.005){
      if(imgBacked(el)){ imgcases.push({txt:txt.slice(0,44), fg:cs.color}); return; }
      out.push({ratio:Math.round(ratio*100)/100, need, fg:cs.color, bg:`rgb(${Math.round(bg.r)}, ${Math.round(bg.g)}, ${Math.round(bg.b)})`,
                px:Math.round(px*10)/10, w, tag:el.tagName.toLowerCase(), txt:txt.slice(0,58)});
    }
  });
  return {fails:out, imgBacked:imgcases.length};
}
"""
async def main():
    files=sorted(glob.glob(f'{DIR}/M[1-7]-P*.html'))
    total=0; imgtot=0
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/opt/pw-browsers/chromium')
        pg=await b.new_page(viewport={'width':1100,'height':900})
        for f in files:
            await pg.goto('file://'+f); await pg.wait_for_timeout(120)
            res=await pg.evaluate(JS)
            bad=res['fails']
            if res['imgBacked']: imgtot+=res['imgBacked']
            if bad:
                print(f'\n### {os.path.basename(f)}')
                seen=set()
                for x in bad:
                    k=(x['fg'],x['bg'],x['need'])
                    if k in seen: continue
                    seen.add(k)
                    print(f"   {x['ratio']:>5}:1 (need {x['need']}) {x['fg']} on {x['bg']}  {x['px']}px/{x['w']} <{x['tag']}>  \"{x['txt']}\"")
                total+=len(bad)
        await b.close()
    print(f"\n{'PASS: zero computable contrast failures' if total==0 else f'TOTAL FAILING ELEMENTS: {total}'}")
    print(f"{imgtot} text nodes sit on a background image and need visual review (contrast is not computable from CSS)")
asyncio.run(main())
