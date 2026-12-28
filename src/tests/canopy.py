import sys
from pathlib import Path
import numpy as np
import json
sys.path[:0]=['src']
from scene import qmat
base=Path(sys.argv[1]);m=json.loads((base/'scene.json').read_text())
meshes={k:np.concatenate([np.load(base/r['file'])['p'] for r in records]) for k,records in m['library'].items()}
boxes=[(-37.94,37.94,55.32,66.04,.01,8.03,'north'),(-37.94,-12.53,47.60,55.34,.02,8.47,'west'),(12.53,37.94,47.60,55.34,.02,8.47,'east'),(3.87,7.19,.39,4.475,0.,3.69,'lodge'),(-45.23,-42.01,36.79,42.04,0.,2.83,'store'),(-2.08,2.08,.34,35.46,.1,2.01,'path')]
for idx,a in enumerate(m['plants']):
 if abs(a['p'][0])>54 or a['p'][1]>75 or a['p'][1]< -6:continue
 p=meshes[a['id']]*np.array(a['scale'])@qmat(a['q']).T+np.array(a['p'])
 for x0,x1,y0,y1,z0,z1,tag in boxes:
  sel=(p[:,0]>x0)&(p[:,1]>y0)&(p[:,2]>z0)&(p[:,0]<x1)&(p[:,1]<y1)&(p[:,2]<z1)
  if sel.sum():print(idx,tag,a['id'],np.round(a['p'],2),'hits',sum(sel),'limits',p[sel].min(axis=0).round(2),p[sel].max(axis=0).round(2))
