const {chromium}=require('playwright');const path=require('path');
(async()=>{const [,,file,outdir]=process.argv;const W='file://'+path.resolve(file);const b=await chromium.launch();const errs=[];
 const p=await (await b.newContext({acceptDownloads:true,viewport:{width:1200,height:900}})).newPage();p.on('pageerror',e=>errs.push('p '+e.message));await p.goto(W);
 const set=async(sel,v)=>p.evaluate(([s,v])=>{const el=document.querySelector(s);el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}));},[sel,v]);
 await set('#firstName','Pat');await set('#lastName','Lee');
 // add a row to every rows table, then fill every field
 await p.evaluate(()=>document.querySelectorAll('[data-addrow]').forEach(b=>b.click()));
 const keys=await p.evaluate(()=>[...document.querySelectorAll('[data-k]')].map(e=>[e.getAttribute('data-k'),e.type]));
 let i=0;for(const [k,t] of keys){if(k.startsWith('who.'))continue;i++;let v=t==='date'?'2027-03-01':(i%5===0?String(1000*i):'Entry '+i+(i%7===0?'\nsecond line & <x>':''));if(t==='select-one')v=await p.evaluate(([k,i])=>{const o=document.querySelector('[data-k="'+k+'"]').options;return o[1+(i%(o.length-1))].value;},[k,i]);await set('[data-k="'+k+'"]',v);}
 const tabs=await p.evaluate(()=>[...document.querySelectorAll('[role=tab]')].map(t=>t.id));
 for(const t of tabs){await p.click('#'+t);await p.screenshot({path:outdir+'/'+t+'.png',fullPage:true});}
 console.log('fields',keys.length,'counts',await p.evaluate(()=>[...document.querySelectorAll('[data-count]')].map(x=>x.dataset.count+':'+x.textContent).join(' ')));
 const fids=await p.evaluate(()=>[...document.querySelectorAll('#fileList [data-dl]')].map(b=>b.getAttribute('data-dl')));const names=[];
 for(const f of fids){const [d]=await Promise.all([p.waitForEvent('download'),p.click('#fileList [data-dl="'+f+'"]')]);await d.saveAs(outdir+'/'+d.suggestedFilename());names.push(outdir+'/'+d.suggestedFilename());}
 console.log(names);
 const [sv]=await Promise.all([p.waitForEvent('download'),p.click('#saveProgress')]);await sv.saveAs(outdir+'/saved.html');
 const before=await p.evaluate(()=>Object.fromEntries([...document.querySelectorAll('[data-k]')].map(e=>[e.getAttribute('data-k'),e.value])));
 const cmp=async(q,label)=>{const after=await q.evaluate(()=>Object.fromEntries([...document.querySelectorAll('[data-k]')].map(e=>[e.getAttribute('data-k'),e.value])));const bad=Object.keys(before).filter(k=>(after[k]||'').replace(/\s+/g,' ').trim()!==(before[k]||'').replace(/\s+/g,' ').trim());console.log(label,'mismatches',bad.length,bad.slice(0,6).map(k=>k+' ['+(after[k]||'')+'] vs ['+before[k]+']'));};
 const q=await (await b.newContext()).newPage();q.on('pageerror',e=>errs.push('q '+e.message));await q.goto(W);await q.setInputFiles('#loadProgress',names);await q.waitForTimeout(1200);console.log(await q.textContent('#saveStatus'));await cmp(q,'office import');
 const r=await (await b.newContext()).newPage();r.on('pageerror',e=>errs.push('r '+e.message));await r.goto('file://'+path.resolve(outdir+'/saved.html'));await r.waitForTimeout(300);await cmp(r,'saved copy');
 console.log('errors',errs);await b.close();})();
