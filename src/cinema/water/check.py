"""Inspect the 330-frame mesh cache or 4K image sequence. Read pixels on Ubuntu."""
import argparse,json
from pathlib import Path
import numpy as np
parser=argparse.ArgumentParser()
parser.add_argument('folder',type=Path)
parser.add_argument('mode',choices=('meshes','frames'))
parser.add_argument('--film',default='timeline.json')
a=parser.parse_args()
base=a.folder
plan=sorted(json.loads((base/a.film).read_text()),key=lambda s:s['index'])
if a.film=='timeline.json':
 assert len(plan)==330
 assert [s['id'] for s in plan]==[f'w{i:04d}' for i in range(len(plan))]
assert len(set(s['id'] for s in plan))==len(plan)
def audit_mesh(s):
 path=base/s['folder']/('%05d.npz'%s['frame'])
 with np.load(path) as z:
  if not z['target']>0:raise ValueError(path)
  return 100.*float(z['volume']/z['target']-1.)
def audit_frame(s):
 from PIL import Image
 path=base/'frames'/(s['id']+'.jpg')
 with Image.open(path) as im:
  assert im.size==(3840,1920),path
  im.draft('RGB',(480,240))
  arr=np.asarray(im.convert('L'))
  assert arr.std()>3.,path
  return arr.mean()
report={}
for group in dict.fromkeys(s['folder'] for s in plan):
 subset=[s for s in plan if s['folder']==group]
 if a.mode=='meshes':
  records={s['frame']:s for s in json.loads((base/group/'frames.json').read_text())}
  assert all(s['frame'] in records for s in subset),group
 func=audit_mesh if a.mode=='meshes' else audit_frame
 results=np.array([func(s) for s in subset])
 assert np.isfinite(results).all()
 worst=int(np.abs(results).argmax())
 summary=dict(count=len(results),mean=results.mean(),absolute_p95=np.percentile(abs(results),95),
              minimum=results.min(),maximum=results.max(),largest_abs_id=subset[worst]['id'])
 if a.mode=='frames' and len(results)>1:
  summary['largest_shift']=float(np.abs(np.diff(results)).max())
  summary['shift_start']=subset[int(np.abs(np.diff(results)).argmax())]['id']
 print(a.mode,group,' '.join(str(k)+'='+(f'{v:.3f}' if isinstance(v,float) else str(v)) for k,v in summary.items()))
 report[group]=summary
if a.mode=='frames' and a.film=='timeline.json':
 assert len(list((base/'frames').glob('w????.jpg')))==len(plan)
 assert not list((base/'frames').glob('*.partial.jpg'))
prefix='' if a.film=='timeline.json' else Path(a.film).stem+'-'
(base/(prefix+a.mode+'-audit.json')).write_text(json.dumps(report,indent=2))
