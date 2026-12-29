import json,sys
def build(cfg_path,spec_path,tpl_path,out_path,refs_path=None):
    cfg=json.load(open(cfg_path));specs=json.load(open(spec_path))
    for k,v in cfg.get('sigs',{}).items(): specs[k]['sig']=v
    h=open('/home/claude/wb/engine/engine_template.html').read()
    rep={'__TITLE__':cfg['title'],'__STYLE__':open('/home/claude/wb/engine/_style.css.txt').read(),
         '__CONFIG__':json.dumps(cfg),'__SPECS__':json.dumps(specs),'__TEMPLATES__':open(tpl_path).read().strip(),
         '__REFS__':open(refs_path).read() if refs_path else '{}','__UNZIP__':open('/home/claude/wb/engine/_unzip.js.txt').read(),'__ZIP__':open('/home/claude/wb/engine/_zip.js.txt').read()}
    for a,b in rep.items(): h=h.replace(a,b)
    open(out_path,'w').write(h);print(out_path,len(h))
if __name__=='__main__': build(*sys.argv[1:6])
