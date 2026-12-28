"""Assemble the offline release from 8K captures. If necessary, lower WebP quality
on the largest outdoor shots first. Every re-encode starts from the lossless PNG.
"""
import argparse,subprocess,sys,json
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser()
p.add_argument('output',type=Path)
p.add_argument('jobs',nargs='+')
p.add_argument('--target-mb',type=float,default=325)
p.add_argument('--nodes',default='album',choices=['nodes','album'])
p.add_argument('--dry',action='store_true')
a=p.parse_args()
here=Path(__file__).resolve().parent;root=here.parent
nodes=json.loads((here/(a.nodes+'.json')).read_text())
desired={entry['id']:n for n in nodes for entry in [n,*n.get('alt',[])]}
out=a.output;dest=out.parent/(out.stem+'_webp')
files={}
for name,n in desired.items():
    job=next((k for k in a.jobs if (root/(k+'a')/'assets'/(name+'.webp')).is_file()),None)
    if job is None:raise FileNotFoundError(name)
    source=root/(job+'a');full=source/'assets'/(name+'.webp');thumb=source/'thumbs'/(name+'.webp')
    raw=root/'pano'/job/(name+'.png')
    with Image.open(full) as img:assert img.size==(8192,4096),(name,img.size)
    files[name]=dict(name=name,job=job,quality=92 if n['tier']==2 else 90,source=full,raw=raw,thumb=thumb,bytes=full.stat().st_size)
target=int(a.target_mb*1_000_000)
def projected():
    thumb_bytes=sum(files[n['id']]['thumb'].stat().st_size for n in nodes)
    return round((sum(x['bytes'] for x in files.values())+thumb_bytes)*4/3)+250000
print(len(files),'panoramas. Estimated size before adjustments',projected(),flush=True)
if a.dry:sys.exit()
out.parent.mkdir(parents=True,exist_ok=True)
for d in ['assets','thumbs']:(dest/d).mkdir(parents=True,exist_ok=True)
for f in files.values():
    for d,k in [('assets','source'),('thumbs','thumb')]:
        leaf=dest/d/f[k].name
        if leaf.exists() or leaf.is_symlink():leaf.unlink()
        leaf.symlink_to(f[k])
if projected()>target:
    import cv2
    from project import save,stitch
    for q in [88,85,82,79]:
        for f in sorted(files.values(),key=lambda f:-f['bytes']):
            if projected()<=target:break
            if f['bytes']<2_500_000 and q>=85:continue
            path=dest/'assets'/f['source'].name
            edited=path.with_name(path.stem+'.tmp.webp')
            save(edited,stitch(cv2.imread(str(f['raw']),cv2.IMREAD_COLOR)),q)
            if edited.stat().st_size<f['bytes']:
                edited.replace(path)
                f.update(quality=q,bytes=path.stat().st_size)
                print(f['name'],q,'projected',projected(),flush=True)
            else:edited.unlink()
        if projected()<=target:break
report={n:{k:v for k,v in f.items() if k in ['quality','job','bytes']} for n,f in files.items()}
out.with_suffix('.quality.json').write_text(json.dumps(report,indent=1))
subprocess.run([sys.executable,str(here/'pack.py'),str(out),str(dest),'--start','willow','--game','Campus.html','--nodes',str(here/(a.nodes+'.json')),'--stats',str(out.with_suffix('.stats.json'))],check=True)
