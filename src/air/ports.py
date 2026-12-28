"""Open air pressure at each window and door, sampled on the fluid side.
Coordinates are read from leaf colliders. The data can be loaded directly
in the room pressure balance without a full-resolution 3D pressure grid.
"""
import json,math
import numpy as np
from pathlib import Path
def opening_table(web='tmp/web5/model.json'):
 model=json.loads(Path(web).read_text())
 rows=[];seen=set()
 for typ,idx,pos,rot,size,srf,zone in model['shapes']:
  if idx<0 or typ!='b' or idx in seen:continue
  e=model['entities'][idx]
  if e.get('role') not in ('window','door') or not e.get('zone','').startswith('shell_'):continue
  room_id=e['zone'][6:];room=next(r for r in model['rooms'] if r['id']==room_id)
  seen.add(idx)
  r=room['rz'];c,s=math.cos(r),math.sin(r)
  x=e['p'][0]+c*pos[0]-s*pos[1];y=e['p'][1]+s*pos[0]+c*pos[1]
  z=e['p'][2]+pos[2]
  door=e['role']=='door'
  w=size[1] if door else abs(e['delta'][1])
  normal=1 if y>(51.55 if room['south'] else 62.) else -1
  rows.append(dict(id=e['id'],room=room_id,door=door,x=round(x,5),y=round(y,5),z=round(z,5),w=w,h=size[2],ny=normal,slide=-round(s)))
 assert len(seen)==216
 return rows
def sample_ports(rows,grid,material):
 nz,ny,nx=material.shape
 dx=grid['dx'];origin=np.array(grid['origin'])
 # Four vertical pressure data points per opening. A small, one-sided
 # Gaussian footprint avoids counting interior solid cells as zero pressure.
 I=[];W=[]
 for r in rows:
  for s in [.125,.375,.625,.875]:
   p=np.array([r['x'],r['y']+.788*r['ny'],r['z']+(s-.5)*r['h']])
   a,b,c=np.floor((p-origin)/dx).astype(int)
   z,y,x=np.mgrid[max(c-1,0):c+2,b-2:b+3,a-2:a+3].reshape(3,-1)
   xyz=(np.column_stack([x,y,z])+.5)*dx+origin
   keep=(material[z,y,x]!=255)&((xyz[:,1]-r['y'])*r['ny']>.03)
   w=np.exp(-.5*np.sum(((p-xyz)/[.398,.397,.253])**2,axis=1))*keep
   if w.sum()<1e-8:raise ValueError(r)
   I.append(np.ravel_multi_index((z,y,x),(nz,ny,nx)))
   W.append(w/w.sum())
 ids=np.concatenate(I);weights=np.concatenate(W)
 first=np.cumsum([0]+[len(w) for w in W[:-1]])
 def take(cp):
  return np.add.reduceat(cp.ravel()[ids]*weights,first).reshape(len(rows),4)
 return take

