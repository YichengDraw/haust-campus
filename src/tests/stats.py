import sys
sys.path.insert(0,'src')
from build import *
from geometry import buildgroups,phys
from collections import Counter
import numpy as np
from PIL import Image
s=assemble()
import json
def stats(zipped):
 global total
 stats=Counter()
 for (zone,actor,d,name),p,n,uv,f in zipped:
  stats[(zone.split('_')[0] if actor<0 else 'actor',d)]+=len(f)
  total[zone.split('_')[0]]+=len(p)
 return stats
total=Counter()
print(stats(buildgroups(s,0)));print(total)
print('---')
tt=Counter();t=plants(s,0)
for k,v in t.items():
 s.mats.update(v.mats);s.assets.update(v.assets)
 tris=sum(stats(buildgroups(v,0)).values());tt[k]=[tris,sum(1 for i in s.plants if i['id']==k)]
print(tt);print(sum(a*b for a,b in tt.values()))
print(Counter(k for m in s.mats.values() for k in m))
print(Counter(a['sport'] for a in s.entities if 'sport' in a))
print([a for a in s.entities if 'sport' in a][:7])
print(Counter(h[5] for h in s.hits));print(Counter((h[0],h[1]!=-1) for h in s.hits))
print(Counter((a.get('role'),a.get('angle')) for a in s.entities if a['kind']=='hinge').most_common(30))
print('anchors',s.anchors)
files={m[k]:s.assets[m[k]] for m in s.mats.values() for k in ('tex','normal','roughMap','alphaMap') if k in m}; a=Counter()
for k,file in files.items():
 im=Image.open(file);key=k.split('/')[0]
 a[key]+=np.prod(im.size)/1.e6
print(len(files),a)
print(Counter((m['alpha'],m.get('transmission','')) for m in s.mats.values() if m.get('alpha',1)<1))
print(Counter(str(m['tex']).split('/')[1] if m['tex'].count('/')>=2 else 'misc' for m in s.mats.values() if 'tex' in m))
