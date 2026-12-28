"""Recover frame provenance from the actual timeline and the take replacement receipts."""
from edit import *
from collections import Counter
import csv
def frameids(g):
 p=Path('lighting')/(g+'.json')
 return set(int(v['frame']) for v in json.loads(p.read_text()))
def survey():
 entries=[];counts=Counter()
 for q in seq:
  k=q['id'];src=q['src'];native=None
  inputs=set();inserts=set()
  marker=prod/(k+'.upgrade')
  record=json.loads(marker.read_text())['version'] if marker.exists() else None
  if isinstance(record,str):src=record
  if src in ('rise','coda','cross'):
   inputs=frameids(src)
   if isinstance(record,list):
    for tag in record:inserts.update(frameids(tag))
   last=d/'recovery'/(k+'.json')
   if last.exists():inserts.update(json.loads(last.read_text()))
  elif src.startswith('main') or src in ['water','weather','native']:native=True
  else:raise ValueError(src)
  if not final(q).exists():raise FileNotFoundError(str(final(q)))
  missing=[];count=Counter()
  for j in range(q['a'],q['b']+1):
   method='native4k' if native else 'render2k' if j in inputs or j in inserts else 'rife'
   if method=='rife':missing.append(j)
   count[method]+=1;counts[method]+=1
  entries.append(dict(id=k,title=q['title'],first=q['offset'],seconds=q['offset']/24,frames=q['n'],camera=src,sourceFirst=q['a'],sourceLast=q['b'],native4k=count['native4k'],render2k=count['render2k'],rife=count['rife'],interpolatedSourceFrames=missing))
 assert sum(counts.values())==4092
 return dict(fps=24,duration=170.5,width=3840,height=1920,frames=4092,counts=dict(counts),units=entries)
def save(root):
 s=survey();root.mkdir(exist_ok=True)
 (root/'frames.json').write_text(json.dumps(s,indent=1,ensure_ascii=False))
 with (root/'shots.csv').open('w',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['镜次','镜头','入点（秒）','出点（秒）','总帧数','3840×1920 逐帧','2048×1024 逐帧','插值'])
  for j,c in enumerate(rounds):
   first=c['offset'];n=c['frames']
   chunk=[x for x in s['units'] if first<=x['first']<first+n]
   assert sum(x['frames'] for x in chunk)==n
   w.writerow([j+1,c['title'],round(first/24,5),round((first+n)/24,5),n,*[sum(x[k] for x in chunk) for k in ('native4k','render2k','rife')]])
 print(s['counts'],flush=True)
 return s
if __name__=='__main__':
 if len(sys.argv)>1:save(d/sys.argv[1])
 else:
  s=survey()
  print(s['counts'],'awaiting',[(r['id'],r['rife']) for r in s['units'] if r['rife']])

