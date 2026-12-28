"""Deterministic world-space cameras and correspondence to 24 Hz solver frames."""
import json,argparse
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('folder',type=Path);p.add_argument('out',type=Path)
mode=p.add_mutually_exclusive_group()
mode.add_argument('--pilot',action='store_true')
mode.add_argument('--heroes',action='store_true')
a=p.parse_args()
plan=[('art25',0,84),('fill25',0,102),('pour25',8,60),('lab25',0,84)]
proof={'art25':[12,57],'lab25':[12,57],'pour25':[8,22,27,31,41,54,66],'fill25':[0,45,68,96]}
frames=[]
def blend(x,y,t):return np.array(x)*(1-t)+np.array(y)*t
def ease(x):
 x=max(0,min(1,x))
 return x*x*(3-2*x)
def view(name,t,j):
 f=.29*t+.71*ease(t)
 if name=='art25':
  return (blend([36.752,64.602,5.241],[37.009,64.716,4.981],f),
          blend([37.363,64.821,4.903],[37.365,64.823,4.815],f),
          45+14*f,12.6,1.28)
 if name=='fill25':
  return (blend([18.30,56.097,1.364],[18.18,56.052,1.362],f),
          blend([18.042,55.754,1.168],[18.052,55.758,1.164],f),
          57.+8.*f,14.,1.02)
 if name=='pour25':
  u=ease((j-17)/27)
  pan=ease((j-10)/18)
  end=ease((j-47)/21)
  return (blend([18.415,56.005,1.256],[18.53,56.058,1.201],u),
          blend([18.207+.031*pan,55.767,1.222],[18.246-.026*end,55.767,1.122],u),
          103-31.*u+7*end,16.,1.08)
 if name=='lab25':
  return (blend([-36.158,52.527,5.346],[-36.453,52.314,5.012],f),
          blend([-36.692,52.166,4.859],[-36.693,52.137,4.745],f),
          34.5+31.5*f,13.,1.15)
def focus(name,eye,target,j):
 # The optical centre is framed above the sink, but the focal plane
 # stays close to the stream's impact point as the camera advances.
 d=np.linalg.norm(eye-target)
 if name in ('art25','lab25'):
  impact=np.array([37.384,64.844,4.797] if name=='art25' else [-36.703,52.15,4.737])
  alpha=.84*ease(j/16.)
  return d+alpha*np.dot(impact-target,(target-eye)/d)
 if name=='fill25':
  return d-.009
 # Follow the upper bead on the cup, then the falling sheet.
 return d-.008-.009*ease((j-25)/10)+.021*ease((j-37)/15)
idx=0
for name,base,count in plan:
 present={e['frame'] for e in json.loads((a.folder/name/'frames.json').read_text())}
 for i in range(count):
  j=base+i
  eye,target,lens,aperture,ev=view(name,i/(count-1),j)
  if (not a.pilot or j in proof[name]) and (not a.heroes or idx in (57,152,219,303)):
   if j not in present:raise ValueError(f'Missing source frame {name}/{j}')
   frames.append(dict(id='w%04d'%idx,index=idx,time=idx/24,folder=name,frame=j,
        p=eye.tolist(),look=target.tolist(),lens=lens,aperture=aperture,ev=ev,
        focus=float(focus(name,eye,target,j))))
  idx+=1
a.out.write_text(json.dumps(frames,separators=(',',':')))
