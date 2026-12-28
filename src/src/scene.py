"""A compact, shared scene description. All coordinates are right-handed, metres, Z up."""
from __future__ import annotations
from contextlib import contextmanager
from pathlib import Path
from math import sin,cos,sqrt,pi,acos
from numbers import Real
import json,os
import numpy as np

O=(0.,0.,0.)
I=(0.,0.,0.,1.)
Z=(0.,0.,1.)
TAU=2*pi
ROOT=Path(__file__).resolve().parents[1]
INTERIOR=Path(os.getenv('FX_INTERIORS',ROOT/'interiors')).resolve()
ASSETS=Path(os.getenv('FX_ASSETS',ROOT/'assets')).resolve()

def minus(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def plus(a,b):return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def times(a,t):return (a[0]*t,a[1]*t,a[2]*t)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def norm(a):return sqrt(dot(a,a))
def unit(a):
 d=norm(a);return times(a,1/d) if d>1e-12 else O
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def mul(a,b):
 x,y,z,w=a;i,j,k,t=b
 return (w*i+x*t+y*k-z*j,w*j-x*k+y*t+z*i,w*k+x*j-y*i+z*t,w*t-x*i-y*j-z*k)
def vf(q,p):
 x,y,z,w=q; i,j,k=p
 a,b,c=2*(y*k-z*j),2*(z*i-x*k),2*(x*j-y*i)
 return (i+a*w+y*c-z*b,j+b*w+z*a-x*c,k+c*w+x*b-y*a)
def quat(rz=0,rot=None):
 if rot is None:
  if isinstance(rz,(list,tuple,np.ndarray)):rot=rz
  else:return (0.,0.,sin(rz/2),cos(rz/2)) if rz else I
 if len(rot)==4:return tuple(rot)
 a,b,c=rot
 return mul(mul(quat(c),(0.,sin(b/2),0.,cos(b/2))),(sin(a/2),0.,0.,cos(a/2)))
def align(v):
 a,b,c=unit(v)
 if c<-.999999999:return (1.,0.,0.,0.)
 l=sqrt(2*(1+c));return (-b/l,a/l,0.,l/2)
def qmat(q):
 x,y,z,w=q
 return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]],dtype=np.float64)
def dumpable(v):
 if isinstance(v,np.ndarray):return v.tolist()
 if isinstance(v,np.generic):return v.item()
 if isinstance(v,Path):return str(v)
 raise TypeError(type(v).__name__)

class Scene:
 def __init__(self):
  self.p=O;self.q=I;self.namespace='';self.zone='court';self.active=None
  self.mats={};self.assets={};self.entities=[];self.nodes=[];self.hits=[];self.ids=set()
  self.anchors=[];self.rooms=[];self.lights=[];self.cameras=[];self.plants=[];self.extras={}
  self.shapes={};self._detail=0;self._surf='';self._obj=''
 def asset(self,path):
  if not path:return None
  name=str(path)
  if name in self.assets:return name
  p=Path(name)
  if not p.is_absolute():
   if name.startswith('cc/'):p=ROOT/name
   elif name.startswith('assets/'):p=ROOT/name
   elif name.startswith('interiors/'):p=INTERIOR/name[10:]
   elif (ASSETS/name).is_file():p=ASSETS/name
   else:p=INTERIOR/name
  for base,prefix in ((INTERIOR,'in/'),(ASSETS,'fx/'),(ROOT/'cc','cc/')):
   if p.is_relative_to(base):
    key=prefix+p.relative_to(base).as_posix();break
  else:key='other/'+p.parent.name+'/'+p.name
  self.assets[key]=p
  return key
 def mat(self,name,color,rough=.65,metal=0,tex=None,scale=1,normal=None,emit=0,alpha=1,**kw):
  if name in self.mats:return name
  if isinstance(color,(tuple,list)):color='#'+''.join('%02x'%int(min(255,max(0,t))) for t in color)
  if len(color)==4 and color.startswith('#'):color='#'+''.join(c+c for c in color[1:])
  d=dict(color=color,rough=rough,metal=metal,scale=scale,emit=emit,alpha=alpha,**kw)
  for k,path in [('tex',tex),('normal',normal),('roughMap',kw.get('roughMap')),('alphaMap',kw.get('alphaMap')),('heightMap',kw.get('heightMap'))]:
   if path:d[k]=self.asset(path)
  self.mats[name]=d;return name
 def wp(self,p):return plus(self.p,vf(self.q,p))
 def wq(self,rz=0,rot=None):return mul(self.q,quat(rz,rot))
 @contextmanager
 def group(self,p=O,rz=0,*,rot=None,name=''):
  old=self.p,self.q,self._obj
  self.p,self.q=self.wp(p),self.wq(rz,rot)
  if name:self._obj=name
  try:yield self
  finally:self.p,self.q,self._obj=old
 @contextmanager
 def section(self,zone,namespace=None,detail=None,surface=None):
  old=self.zone,self.namespace,self._detail,self._surf
  self.zone=zone
  if namespace is not None:self.namespace=namespace
  if detail is not None:self._detail=detail
  if surface is not None:self._surf=surface
  try:yield self
  finally:self.zone,self.namespace,self._detail,self._surf=old
 @contextmanager
 def actor(self,id,kind,p,rz=0,**params):
  if self.active is not None:raise ValueError('nested actor '+str(id))
  key=(self.namespace+'/' if self.namespace else '')+str(id)
  if key in self.ids:raise ValueError('duplicate actor '+key)
  self.ids.add(key)
  actor=dict(id=key,kind=kind,p=self.wp(p),q=self.wq(rz,params.pop('rot',None)),zone=self.zone,**params)
  self.active=len(self.entities);self.entities.append(actor)
  old=self.p,self.q,self._obj;self.p,self.q=O,I;self._obj=key
  try:yield self
  finally:self.active=None;self.p,self.q,self._obj=old
 def _node(self,kind,mat,p,q,a,detail=0):
  if isinstance(mat,str) and mat.startswith('#'):mat=self.mat('rgb_'+mat[1:],mat)
  self.nodes.append((kind,mat,self.zone,-1 if self.active is None else self.active,max(detail,self._detail),p,q,a,self._obj))
 def _hit(self,kind,p,q,size,hit=True,surface=''):
  if not hit:return
  self.hits.append((kind,-1 if self.active is None else self.active,p,q,size,hit if isinstance(hit,str) else (surface or self._surf),self.zone))
 def box(self,p,size,mat,rz=0,bevel=0,hit=False,*,rot=None,detail=0):
  p,q=self.wp(p),self.wq(rz,rot)
  if min(size)<=0:raise ValueError(f'nonpositive size {size} for {mat} in {self.zone}')
  self._node('b',mat,p,q,(*size,bevel),detail);self._hit('b',p,q,size,hit)
 def collider(self,p,size,rz=0,*,rot=None,surface=''):
  self._hit('b',self.wp(p),self.wq(rz,rot),size,True,surface)
 def rod(self,a,b,r,mat,hit=False,*,r2=None,n=12,detail=0):
  v=minus(b,a);l=norm(v)
  if l<1e-7:return
  p,q=self.wp(times(plus(a,b),.5)),mul(self.q,align(v))
  j=r if r2 is None else r2
  self._node('c',mat,p,q,(r,j,l,int(n)),detail);self._hit('c',p,q,((r+j)*.5,l),hit)
 def ball(self,p,r,mat,hit=False,*,n=16,rot=None,detail=0):
  p,q=self.wp(p),self.wq(0,rot)
  scale=(r,r,r) if isinstance(r,Real) else tuple(r)
  self._node('s',mat,p,q,(*scale,int(n)),detail);self._hit('s',p,q,scale,hit)
 def mesh(self,verts,faces,mat,uv=None,*,smooth=False,hit=False,detail=0):
  vv=np.asarray(verts,dtype='f4').reshape(-1,3)
  if not len(vv):return
  f=[]
  for face in faces:
   f.extend((face[0],face[i],face[i+1]) for i in range(1,len(face)-1))
  ff=np.asarray(f,dtype='i4').reshape(-1,3)
  if len(ff)==0:return
  uv=None if uv is None else np.asarray(uv,dtype='f4').reshape(-1,2)
  if uv is not None and len(vv)!=len(uv):raise ValueError('UV per vertex for '+str(mat))
  idx=len(self.shapes);self.shapes[idx]=(vv,ff,uv,smooth)
  self._node('m',mat,self.p,self.q,(idx,),detail);self._hit('m',self.p,self.q,(idx,),hit)
 def panel(self,p,w,h,mat,rz=0,*,rot=None,detail=0):
  self._node('p',mat,self.wp(p),self.wq(rz,rot),(w,h),detail)
 def path(self,points,r,mat,*,n=8,closed=False,detail=0):
  pts=np.asarray(points,dtype='f4').reshape(-1,3)
  if len(pts)<2:return
  if closed and np.linalg.norm(pts[0]-pts[-1])<1.e-6:pts=pts[:-1]
  if len(pts)==2:return self.rod(*pts,r,mat,n=n,detail=detail)
  idx=len(self.shapes);self.shapes[idx]=(pts,float(r),int(n),bool(closed))
  self._node('l',mat,self.p,self.q,(idx,),detail)
 def torus(self,p,R,r,mat,rot=None,*,n=32,m=8,detail=0):
  self._node('t',mat,self.wp(p),self.wq(0,rot),(R,r,int(n),int(m)),detail)
 def anchor(self,id,name,p,look,**kw):
  self.anchors.append(dict(id=id,name=name,p=self.wp(p),look=self.wp(look),**kw))
 def camera(self,id,p,look,lens=32,**kw):
  self.cameras.append(dict(id=id,p=self.wp(p),look=self.wp(look),lens=lens,**kw))
 def light(self,kind,p,**kw):
  self.lights.append(dict(kind=kind,p=self.wp(p),q=self.q,zone=self.zone,**kw))
 def plant(self,which,p,scale=1,rz=0,**kw):
  if isinstance(scale,Real):scale=(scale,)*3
  self.plants.append(dict(id=which,p=self.wp(p),q=self.wq(rz),scale=scale,zone=self.zone,**kw))
 def metadata(self):
  return dict(entities=self.entities,materials=self.mats,lights=self.lights,rooms=self.rooms,anchors=self.anchors,cameras=self.cameras,plants=self.plants,**self.extras)
 def validate(self):
  unknown=sorted({m for _,m,*_ in self.nodes if m not in self.mats})
  if unknown:raise ValueError('Undefined material '+str(unknown))
  missing=sorted([str(p) for p in self.assets.values() if not p.is_file()])
  if missing:raise FileNotFoundError('Missing assets '+str(missing[:12]))
  for ai,a in enumerate(self.entities):
   if a['kind']=='prop' and not any(h[1]==ai for h in self.hits):raise ValueError('Prop needs collider '+a['id'])
  json.dumps(self.metadata(),default=dumpable,allow_nan=False)
