"""Voxelise the same campus shell, walls, housing and trees used by the renderer.
The solid mask is shared by leaf-on and leaf-off runs. Positive material codes
represent the local momentum sink coefficient in lattice units.
"""
from pathlib import Path
import numpy as np,json,sys
from scipy.ndimage import gaussian_filter
from scipy.spatial.transform import Rotation
root=Path('tmp/whole10')
out=Path('output/delivery/wind')
out.mkdir(parents=True,exist_ok=True)
scene=json.loads((root/'scene.json').read_text())
geometry=json.loads(Path('tmp/web4/model.json').read_text())
dx=.625
n=np.array([384,352,80])
lo=np.array([-125,-86.25,0.])
solid=np.zeros(tuple(n[::-1]),'u1')
dormant=np.zeros_like(solid,'f4')
foliage=np.zeros_like(dormant)
def box(x0,x1,y0,y1,z0,z1):
 a=np.array([x0,y0,z0])
 b=np.array([x1,y1,z1])
 p,q=np.ceil((np.array([a,b])-lo)/dx-.5).astype('i4')
 w=(p==q)&(a<b)
 p[w]=np.floor(((a+b)*.5-lo)/dx)[w].astype('i4')
 q[w]=p[w]+1
 p=np.maximum(0,p);q=np.minimum(q,n)
 if (q<=p).any():return
 solid[p[2]:q[2],p[1]:q[1],p[0]:q[0]]=255
def walls():
 for kind,i,pos,quat,size,srf,zone in geometry['shapes']:
  if i!=-1 or kind!='b':continue
  if zone=='campus_wall' and min(size[:2])<.11:continue
  if zone=='housing' and size[2]<1.3:continue
  if zone=='shell_structure':
   if min(size[:2])<.26 or size[2]<.2:continue
  elif zone not in ['entrance','campus_wall','housing','yard_props']:continue
  if size[2]<.32:continue
  ext=np.abs(Rotation.from_quat(quat).as_matrix())@np.array(size)*.5
  if (np.array(pos)-ext)[2]>27:continue
  a,b=np.array(pos)-ext,np.array(pos)+ext
  box(a[0],b[0],a[1],b[1],a[2],b[2])
 for x0,x1 in [(-37.8,-12.6),(12.6,37.8)]:
  box(x0,x1,47.7,55.4,0,7.66)
  box(x0,x1,55.3,58.1,3.84,4.01)
 for sign in (-1,1):box(sign*14.7-2.17,sign*14.7+2.17,47.6,55.6,0,8.83)
 box(-37.8,37.8,58.1,65.9,0,7.66)
 box(-37.8,37.8,55.4,58.2,7.43,7.66)
 box(-12.6,12.6,55.35,58.1,3.84,4.01)
 box(-12.6,12.6,55.25,55.48,4.01,5.11)
 box(3.7,7.22,.27,4.6,0,3.19)
 box(-45.3,-42,36.65,42.2,0,2.75)
 # The roof edges of five-storey apartment buildings are higher than their facade boxes.
 for x,y,w,d in [(-67,22,38,12),(-30,-11.5,54,11),(29,-11.5,52,11),(48.5,34.5,11,67),(-67,49.5,38,11)]:
  for inset in range(3):
   u,v=w*.5-.1-inset*1.13,d*.5-.10-inset*1.13
   box(x-u,x+u,y-v,y+v,14.68,15.5+inset*.56)
 # The architectural model uses a sparse skyline. Only resolved neighbourhood
 # blocks are used as wind obstacles. Farther towers have no closed geometry.
 solid[:,:7]=0;solid[:,-7:]=0;solid[:,:,:7]=0;solid[:,:,-7:]=0
def trees():
 lib={}
 for key,items in scene['library'].items():
  clouds=[]
  for item in items:
   a=np.load(root/item['file'])
   mats=np.array([('spray'in s or 'blade'in s or 'leav'in s) for s in item['slot']])
   f=a['f'][mats[a['m'].ravel()]]
   if not len(f):continue
   xyz=a['p'][f.reshape(-1,3)]
   area=.5*np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
   xyz=xyz.mean(axis=1)
   clouds.append(np.column_stack([xyz,area]))
  if clouds:lib[key]=np.concatenate(clouds)
 count=0
 for tree in scene['plants']:
  center=np.array(tree['p'])
  if tree['id'] not in lib or tree['family'] not in ['plane','willow','cypress','hedge','boxwood']:continue
  if np.any(center[:2]<lo[:2]-5) or np.any(center[:2]>lo[:2]+dx*n[:2]+5):continue
  samples=lib[tree['id']]
  scale=np.array(tree['scale']);r=Rotation.from_quat(tree['q']).as_matrix()
  xyz=(samples[:,:3]*scale)@r.T+center
  pts=np.floor((xyz-lo)/dx).astype('i4')
  ok=((pts>=0)&(pts<n)).all(axis=1)
  x,y,z=pts[ok].T
  if not len(x):continue
  # The two-sided leaf cards and explicit leaves imply different area factors.
  # Use artist geometry for the distribution, and a target LAI per projected crown.
  width,height=np.ptp(xyz,axis=0)[:2]
  fam=tree['family']
  lai={'willow':3.2,'plane':3.4,'cypress':4.9,'hedge':3.1,'boxwood':3.1}[fam]
  leaf=width*height*np.pi*.25*lai
  density=samples[ok,3].astype('f8')*(leaf/(dx**3*max(1e-5,samples[:,3].sum())))
  evergreen=fam in ['cypress','hedge','boxwood']
  np.add.at(dormant,(z,y,x),density*(1. if evergreen else .135))
  if not evergreen:np.add.at(foliage,(z,y,x),density*.865)
  count+=1
 return count
walls()
nt=trees()
for season,a in [('winter',dormant),('summer',dormant+foliage)]:
 field=gaussian_filter(a,sigma=.88,truncate=2.8,mode='constant')
 # Implicit quadratic drag |du| = C_d * LAD * dx * |u|^2. 255 is a wall.
 field=np.clip(np.rint(field*dx*.183*192),0,235).astype('u1')
 field[solid==255]=255
 field.tofile(out/(season+'.u8'))
 print(season,'trees',nt,'walls',np.count_nonzero(solid),'canopy cells',np.count_nonzero((field>0)&(field<255)))
info=dict(nx=int(n[0]),ny=int(n[1]),nz=int(n[2]),origin=lo.tolist(),dx=dx,trees=nt,heading=18.25)
(out/'grid.json').write_text(json.dumps(info))

