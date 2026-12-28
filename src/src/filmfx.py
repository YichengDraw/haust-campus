"""Moving geometry for the film. Position in metres and time in seconds.
No optical flow or image-space wobble is applied to the rendered frames.
"""
from pathlib import Path
import numpy as np, bpy
from mathutils import Quaternion
from math import sin,cos,pi
def read(mesh):
 p=np.empty((len(mesh.vertices),3),'f')
 mesh.vertices.foreach_get('co',p.ravel())
 return p
def write(mesh,p):
 mesh.vertices.foreach_set('co',np.ascontiguousarray(p,'f').ravel())
 mesh.update()
def ramp(t):
 t=max(0,min(1,t));return (6*t*t-15*t+10)*t*t*t
def unit(p):return p/np.maximum(np.linalg.norm(p,axis=2)[:,:,None],1.e-8)
def fabric_norms(mesh,p):
 a=p.reshape(27,49,3)
 dx,dy=np.gradient(a,axis=(1,0))
 # The flag normals point from the back row down the local -Y axis.
 n=unit(np.cross(dy,dx)).reshape(-1,3)
 mesh.normals_split_custom_set_from_vertices(n.tolist())
def plan(mesh,family,seed):
 rng=np.random.default_rng(seed+1)
 p=read(mesh)
 x,y,z=p.T
 f=.334 if family=='willow' else .18 if family=='plane' else .076
 base=.131 if family=='willow' else .103 if family=='plane' else .029
 height=6.95 if family in ('plane','willow') else .99
 a=rng.uniform(0,6.28)
 # The fixed root and the thick lower trunk see little movement. Thin
 # hanging sprays couple to both the main branch and a faster gust.
 frac=np.clip(z/height,0,1)
 mask=(frac*frac*(3-2*frac))
 crown=mask
 if family=='willow':
  crown=np.maximum(mask,np.clip(np.hypot(x,y)/2.7,0,1)*np.clip(z/.85,0,1))
 A=base*mask;B=f*crown*.20
 if family=='plane':B*=.49
 S=.62*x-.16*y+.71*z+a
 C=x*1.9+y*1.27+z*2.35+a*.62
 # Precompute a four-mode elastic response once per linked specimen.
 v0=np.stack((A,A*.21,-A*.041*x),1)
 v1=np.stack((B*np.sin(S),B*.78*np.cos(S),B*.33*np.sin(C)),1)
 v2=np.stack((B*np.cos(S),-B*.78*np.sin(S),B*.33*np.cos(C)),1)
 v3=np.stack((B*.18*np.sin(C),B*.097*np.cos(C),B*.14*np.sin(C)),1)
 return mesh,p,v0,v1,v2,v3,a
class FilmDynamics:
 def __init__(self,meta,root,basedir):
  self.cache=np.memmap(Path(basedir)/'cluster/cloth.f32',dtype='f4',mode='r').reshape(-1,49*27,3)
  self.flag=bpy.data.objects['flag'].data
  self.fans=[]
  for rec in meta['objects']:
   if 'sign_semester' in rec['slot']:
    self.banner=bpy.data.objects[rec['zone']].data
    with np.load(root/rec['file']) as f:
     self.vertices=f['p'];idx=rec['slot'].index('sign_semester')
     self.active=np.unique(f['f'][f['m']==idx])
     self.uv=f['uv'][self.active]
   if rec['actor']<0:continue
   r=meta['entities'][rec['actor']];id=r['id']
   if r['kind']=='fan' and id[:3] not in ('101','111','112','205','211'):
    ob=bpy.data.objects[id]
    self.fans.append((ob,ob.rotation_quaternion.copy(),r.get('speed',7.15)*.827+sin(rec['actor'])*.27))
   if r['kind']=='foldgate':
    self.door=bpy.data.objects[id].data
    p=np.load(root/rec['file'])['p']
    self.gate=p
    dx=r['span']/r['steps'];x,y,z=p.T
    self.driver=np.where(x>r['span']-.232,r['span'],np.clip(np.round(x/dx)*dx,0,r['span']))
    self.scissor=(x<r['span']-.23)&(np.abs(np.abs(z-.758)-.487)<.049)&(np.abs(y)>.131)
    self.dx=dx
  self.door_k=None
  self.wind=[]
  for i,key in enumerate(meta['library']):
   for tag in ('willow','plane','rose','peony'):
    if key.startswith(tag):
     self.wind.append((tag,plan(bpy.data.meshes[key],tag,i)))
  self.plants=[]
  for idx,r in enumerate(meta['plants']):
   key=r['id']
   if not key.startswith(('willow','plane','peony','rose','cypress')):continue
   obj=bpy.data.objects.get(f'{key} · {idx:03}')
   if obj:self.plants.append((obj,obj.rotation_quaternion.copy(),r['p'][0]*.247+r['p'][1]*.423,key))
  self.last=None
  self.rewind=set()
 def apply(self,info):
  t=info['secs']
  shot=int(info.get('foliage',info['shot'][:2]))
  gate=info.get('gate',.772-(.772-.353)*ramp((t-.69)/4.58))
  if gate!=self.door_k:
   self.door_k=gate
   a=self.gate.copy()
   a[:,0]+=self.driver*(gate-1.)
   h=(.487**2+self.dx**2*(1.-gate**2))**.5
   a[self.scissor,2]+=np.sign(a[self.scissor,2]-.758)*(h-.487)
   write(self.door,a)
  if len(self.active):
   a=self.vertices.copy()
   u,v=self.uv.T
   w=np.sin(pi*u)
   a[self.active,1]+=w*(.05*np.sin(5*t-7.6*u-.62*v)+.019*np.sin(9.1*t-21*u+2.36*v))
   a[self.active,2]+=w*(.032*np.cos(4.4*t-9*u+v))*(1.35-.41*v)
   write(self.banner,a)
  if self.flag:
   c=self.cache[info['frame']-1]
   write(self.flag,c);fabric_norms(self.flag,c)
  for ob,q,speed in self.fans:
   ob.rotation_quaternion=q@Quaternion((0,0,1),speed*t)
  # Update the foliage visible in this lens. Large-scale sway on individual
  # transforms keeps phases distinct across instances of the same species.
  if __import__('os').environ.get('LY_FAST') and shot not in (2,7):return
  for kind,(mesh,p,A,B,C,D,a) in self.wind:
   if ((kind in ('rose','peony') and shot not in (6,7,8,21)) or
       (kind=='plane' and shot in (2,7,8,11,12,13,16,19)) or
       (kind=='willow' and shot in (7,8,10,11,12,13,15,16,17,18,19))):
    if mesh.name in self.rewind:write(mesh,p);self.rewind.remove(mesh.name)
    continue
   self.rewind.add(mesh.name)
   w=1.63*t+a
   phase=t*3.146+a*1.7
   out=p+A*(.69*sin(w)+.35*sin(1.84*w+.354))+B*sin(phase)+C*cos(phase)+D*cos(t*7.12+a)
   write(mesh,out)
  for ob,q,a,key in self.plants:
   amount=.0082 if key.startswith('willow') else .0062
   angle=amount*(.65*sin(t*1.653+a)+.39*cos(t*2.61-1.73*a))
   ob.rotation_quaternion=Quaternion((-.24,.971,0),angle)@q
  self.last=shot

def distribute(frames,output,worker,jpeg,batch=10):
 """One short, locally locked group at a time. A concurrent worker may exit
 once all remaining groups have an owner. Exits release locks in the kernel."""
 if not worker:yield from frames;return
 import fcntl,os
 status=Path(output)/'state';status.mkdir(exist_ok=True)
 parts=[]
 for fr in frames:
  if not parts or len(parts[-1])>=batch or parts[-1][0]['shot']!=fr['shot']:parts.append([])
  parts[-1].append(fr)
 def required(part):
  return [x for x in part if not (output/(x['id']+('.jpg' if jpeg else '.png'))).is_file()]
 for group in parts:
  if not required(group):continue
  lockpath=status/(group[0]['id']+'.lck')
  with open(lockpath,'a+') as lock:
   try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:continue
   todo=required(group)
   if todo:
    lock.seek(0);lock.truncate()
    lock.write(f'{os.getpid()} {worker} {group[0]["shot"]}\n');lock.flush()
    for fr in todo:
     print('START',fr['id'],fr['shot'],worker,flush=True)
     yield fr
   lock.seek(0);lock.truncate()
def shutter(sc,cam,aim,info,catalog,fx,amount=.46):
 # Symmetric sub-frame velocities, limited to the current shot. Cycles samples
 # the moving camera and moving fan transforms over the actual open shutter.
 sc.render.use_motion_blur=True
 sc.render.motion_blur_shutter=amount
 f=info['frame']
 start=None
 for offset in (-1,0,1):
  nbr=catalog.get(f+offset,info)
  if nbr['shot']!=info['shot']:nbr=info
  if offset:sc.frame_set(2+offset)
  aim(cam,nbr)
  q=cam.rotation_quaternion
  if start is not None and start.dot(q)<0:q.negate()
  start=q.copy()
  for path in ('location','rotation_quaternion'):cam.keyframe_insert(data_path=path,frame=2+offset)
  if fx:
   for ob,orientation,speed in fx.fans:
    ob.rotation_quaternion=orientation@Quaternion((0,0,1),speed*(info['secs']+offset/24))
    ob.keyframe_insert(data_path='rotation_quaternion',frame=2+offset)
 sc.frame_set(2)
 aim(cam,info)
