"""Portrait ledger for the four archived stills, independent of film length."""
from pathlib import Path
import json,re,datetime
base=Path('edition2')
heroes={'w0057':'10-美术室清洗池.jpg','w0125':'08-饮水处.jpg','w0212':'09-倾倒.jpg','w0303':'15-实验水槽.jpg'}
timings={}
for log in (base/'log').glob('*.log'):
 for id,t in re.findall(r'FINISH (w\d{4}) ([\d.]+)s',log.read_text(errors='replace')):
  if id in heroes:timings[id]=float(t)
frames={s['id']:s for s in json.loads((base/'timeline.json').read_text())}
items=json.load(open(base/'stills/inspected.json'))
output=[]
for item in items:
 id=item['shot']
 if id not in heroes:continue
 image=base/'frames'/(id+'.jpg')
 scene=base/'stills'/item['file']
 data=dict(album=heroes[id],camera=frames[id],shot=id,render_s=timings[id],width=3840,height=1920,
           jpg_bytes=image.stat().st_size,blend_bytes=scene.stat().st_size,blend=str(scene.relative_to(base)),
           renderer='Cycles OptiX' if id in ('w0057','w0303') else 'Cycles CPU',
           verification=item)
 print(id,heroes[id],round(scene.stat().st_size/2**20,2),'MiB',timings[id],'s')
 output.append(data)
assert len(output)==4
(base/'photos.json').write_text(json.dumps(sorted(output,key=lambda m:m['album']),ensure_ascii=False,indent=2))
