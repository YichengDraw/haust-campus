import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'src'))
from scene import *
from geometry import *
s=Scene()
for k in range(2):
 with s.group((k*2.,0,.5),rz=.3*k):
  for i in range(4):
   mt=s.mat('cube'+str(i),'#999999');s.box((0,i*2.,1.),(1,1,1),mt,rot=(.5,0,0),bevel=[.05,0,.08,.4][i])
  s.rod((0,0,0),(1,2,3),.5,s.mat('tube','#333333'),r2=.3)
  s.ball((0,.5,2),.4,s.mat('sphere','#777777'))
  s.panel((1,0,1),2,2,s.mat('image','#dddddd'))
  s.torus((.5,.5,.5),.5,.12,s.mat('rim','#999999'))
  s.path([(0,1,0),(0,1,1),(1,1,1)],.1,s.mat('wire','#999999'))
for level in [0,1]:
 for key,p,n,uv,f in buildgroups(s,level=level):
  assert len(p)==len(n)==len(uv) and f.max()<len(p)
  tri=p[f];N=normalize(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
  score=(N*n[f].mean(1)).sum(1)
  assert score.min()>0,(key,score.min())
  assert np.abs(np.linalg.norm(n,axis=1)-1).max()<1e-5
 print('Geometry checks passed',level,len(s.nodes))
