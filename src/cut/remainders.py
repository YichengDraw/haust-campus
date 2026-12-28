"""Convert residual interpolation ranges to complete camera frames, in shot order."""
from pathlib import Path
import json
base=Path(__file__).resolve().parents[1]
plan=base/'lighting'
def data(p):return json.loads(p.read_text())
def seen(group):return set(a['frame'] for a in data(plan/(group+'.json')))
jobs={'canopy':('long','rise',['glide','green','highrun','slip','trees','behind'],[('threshold',437,634),('gate',239,436),('approach',41,238)]),
 'evening':('main','coda',[],[('return',2113,2280)]),
 'staffroom':('long','cross',[],[('lodging',793,870)]),
 'sharp':('long','cross',['cafewindow'],[('computer',1003,1098),('library',1099,1200),('meal',1201,1308),('office',1309,1398),('screen',1399,1500)]),
 'strings':('main','coda',[],[('music',1711,1812)]),
 'features':('main','coda',[],[('art',1609,1710),('lab',1435,1530)])}
s=0;manifest={}
for name,(kind,src,added,ranges) in jobs.items():
 shots=data(base/'farm'/(kind+'.json'))
 used=seen(src)
 for k in added:used.update(seen(k))
 todo=[]
 for k,i,j in ranges:
  f=[r for r in shots[i-1:j] if r['frame'] not in used]
  manifest[k]={'name':name,'ids':[e['id'] for e in f]}
  todo+=f
 print(name,len(todo),flush=True);s+=len(todo)
 (plan/(name+'.json')).write_text(json.dumps(todo))
assert s==999
(plan/'finalpass.json').write_text(json.dumps(manifest))
cmd=(base/'src/render.py').read_text()
cmd=cmd.replace('for frame in distribute(film,A.output,A.worker,A.jpeg):',"""for frame in distribute(film,A.output,A.worker,A.jpeg,batch=3):
  if time.time()>=float(os.environ.get('LAST_START','1e12')):
   print('Scheduled final frame reached',flush=True)
   break""")
(plan/'complete.py').write_text(cmd)
