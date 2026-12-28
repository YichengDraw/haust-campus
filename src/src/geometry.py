"""Tessellation shared by Cycles, WebGL and the indirect light baker."""
from __future__ import annotations
import os,sys,math,json,time,shutil
from pathlib import Path
from collections import defaultdict,Counter
from functools import lru_cache
import numpy as np
from scene import qmat,dumpable,ROOT

F=np.float32;U=np.uint32; TAU=np.pi*2
def normalize(v,axis=-1):
 return v/np.maximum(np.linalg.norm(v,axis=axis,keepdims=True),1.e-10)
def matrices(q):
 x,y,z,w=q.T
 return np.stack((1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)),axis=1).reshape(-1,3,3)
@lru_cache(None)
def grid(w,h):
 start=np.arange((w-1)*h,dtype='i4').reshape(-1,h)[:,:-1].ravel()
 return (start[:,None]+np.array([0,1,h+1,0,h+1,h],dtype='i4')).reshape(-1,3)
@lru_cache(None)
def disk(n,up):
 f=np.array([[0,i,i+1] for i in range(1,n-1)],dtype='i4')
 return f if up else f[:,::-1]
def mk_uv(v,t):
 u,w=np.meshgrid(v,t)
 return np.stack((u.ravel(),w.ravel()),-1).astype(F)
@lru_cache(None)
def lin(n):return np.linspace(0,1,n+1,dtype=F)
@lru_cache(None)
def ring(n):
 t=lin(n)*TAU
 return np.column_stack([np.cos(t),np.sin(t)]).astype(F)
def apply(v,R):return v@R.transpose(0,2,1)
def transform(p,n,r,t):
 return apply(p,r)+t[:,None,:],apply(n,r)
def cuboids(t,R,a,bevel,world,fit=False):
 size=a[:,:3]
 half=size*.5
 m=len(t);g=4 if bevel else 2
 radius=np.minimum(a[:,3],np.min(half,axis=1)*.92) if bevel else None
 faces=[];point=[];norms=[];coords=[]
 for k,(ax,x,ay,y,az,z) in enumerate(((0,1,2,1,1,-1),(0,-1,2,1,1,1),(1,1,2,1,0,1),(1,-1,2,1,0,-1),(0,1,1,1,2,1),(0,-1,1,1,2,-1))):
  p=np.empty((m,g*g,3),dtype=F)
  if bevel:
   su=half[:,ax,None];sv=half[:,ay,None]; d=radius[:,None]
   u=np.hstack([-su,-su+d,su-d,su]);v=np.hstack([-sv,-sv+d,sv-d,sv])
   p[:,:,ax]=x*np.tile(u,(1,g));p[:,:,ay]=y*np.repeat(v,g,axis=1)
  else:
   p[:,:,ax]=half[:,ax,None]*(np.array([-1,1,-1,1],dtype=F)*x)
   p[:,:,ay]=half[:,ay,None]*(np.array([-1,-1,1,1],dtype=F)*y)
  p[:,:,az]=z*half[:,az,None]
  if bevel:
   inner=half-radius[:,None]
   cp=np.clip(p,-inner[:,None,:],inner[:,None,:])
   n=normalize(p-cp);p=cp+n*radius[:,None,None]
  else:
   n=np.zeros_like(p);n[:,:,az]=z
  uv=np.stack([x*p[:,:,ax],y*p[:,:,ay]],-1)
  if world:
   loc=np.einsum('mi,mij->mj',t,R)
   uv+=np.column_stack((x*loc[:,ax],y*loc[:,ay]))[:,None,:]
  elif fit:uv=uv/size[:,None,[ax,ay]]+.5
  else:uv+=half[:,None,[ax,ay]]
  point.append(p);norms.append(n);coords.append(uv);faces.append(grid(g,g)+k*g*g)
 return np.concatenate(point,1),np.concatenate(norms,1),np.concatenate(coords,1),np.concatenate(faces)
def cylinders(t,R,a,n,fit=False):
 m=len(t);bot,top,h=a.T[:3]
 b=ring(n);rs=np.stack((bot,top),1)
 sides=np.empty((m,2,n+1,3),dtype=F)
 sides[:,:,:,:2]=rs[:,:,None,None]*b[None,None,:,:]
 sides[:,:,:,2]=h[:,None,None]*np.array([-.5,.5],F)[None,:,None]
 sn=np.empty((m,n+1,3),dtype=F);sn[:,:,:2]=b;sn[:,:,2]=((bot-top)/h)[:,None]
 sn=np.tile(normalize(sn),(1,2,1))
 caps=sides[:,:,:-1,:].reshape(m,-1,3)
 cn=np.zeros_like(caps);cn[:,:n,2]=-1;cn[:,n:,2]=1
 uv=np.broadcast_to(mk_uv(lin(n),[0,1])[None],(m,2*(n+1),2)).copy()
 if not fit:uv*=np.stack(((bot+top)*math.pi,h),axis=1)[:,None,:]
 cuv=caps[:,:,:2].copy()
 if fit:cuv=cuv/np.maximum(np.repeat(rs,n,1)[:,:,None]*2,1e-6)+.5
 fc=np.concatenate((grid(2,n+1),disk(n,False)+2*(n+1),disk(n,True)+2*(n+1)+n))
 return np.concatenate((sides.reshape(m,-1,3),caps),1),np.concatenate((sn,cn),1),np.concatenate((uv,cuv),1),fc
def spheres(t,R,a,n):
 m=len(t);scale=a[:,:3];g=max(4,n//2)
 uv=mk_uv(lin(n),lin(g));t0=uv[:,0]*TAU;z0=(uv[:,1]-.5)*np.pi
 sh=np.stack((np.cos(t0)*np.cos(z0),np.sin(t0)*np.cos(z0),np.sin(z0)),axis=1)
 pos=sh[None]*scale[:,None,:];normal=normalize(sh[None]/np.maximum(scale[:,None,:],.00001))
 f=grid(g+1,n+1).copy().reshape(g,n,2,3)
 f=np.concatenate([f[0,:,1],f[1:-1].reshape(-1,3),f[-1,:,0]])
 return pos,normal,np.broadcast_to(uv,(m,len(uv),2)),f
def rings(t,R,a,n,j):
 m=len(t);uv=mk_uv(lin(n),lin(j))
 u,v=uv.T*TAU
 axis=np.stack((np.cos(u),np.sin(u),np.zeros_like(u)),1)
 normal=axis*np.cos(v[:,None]);normal[:,2]=np.sin(v)
 pos=axis[None]*a[:,0,None,None]+normal[None]*a[:,1,None,None]
 return pos,np.broadcast_to(normal,pos.shape),np.broadcast_to(uv,(m,len(uv),2)),grid(j+1,n+1)
def panels(t,R,a):
 m=len(t);uv=mk_uv([0,1],[0,1])
 pos=np.zeros((m,4,3),F);pos[:,:,[0,2]]=(uv[None]-.5)*a[:,None,:2]
 normal=np.zeros_like(pos);normal[:,:,1]=-1
 return pos,normal,np.broadcast_to(uv,(m,4,2)),grid(2,2)
def tubing(pts,r,n,closed):
 # Quaternion-free parallel transport along the centre line.
 if closed:pts=np.vstack([pts,pts[:1]])
 delta=np.diff(pts,axis=0);d=normalize(delta)
 tang=normalize(np.vstack((d[0],normalize(d[1:]+d[:-1]),d[-1])))
 if closed:tang[0]=tang[-1]=normalize(d[0]+d[-1])
 b=np.zeros_like(tang)
 b[0]=normalize(np.cross(tang[0],np.eye(3,dtype=F)[np.argmin(abs(tang[0]))]))
 for i in range(1,len(b)):
  v=b[i-1]-np.dot(b[i-1],tang[i])*tang[i]
  b[i]=v/max(.000001,np.linalg.norm(v))
 if closed:b[-1]=b[0]
 a=np.cross(tang,b)
 circ=ring(n);normal=b[:,None]*circ[None,:,0:1]+a[:,None]*circ[None,:,1:]
 point=pts[:,None]+r*normal
 uv=mk_uv(lin(n),np.r_[0,np.cumsum(np.linalg.norm(delta,axis=1))])
 return point.reshape(-1,3),normal.reshape(-1,3),uv,grid(len(pts),n+1)
def custom(shape):
 vs,f,uv,smooth=shape
 if uv is None:uv=vs[:,[0,2]]
 tri=vs[f];fn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
 if smooth:
  normal=np.zeros_like(vs)
  for i in range(3):np.add.at(normal,f[:,i],fn)
  normal=normalize(normal)
 else:
  vs=tri.reshape(-1,3);uv=uv[f].reshape(-1,2);normal=np.repeat(normalize(fn),3,axis=0)
  f=np.arange(len(vs),dtype='i4').reshape(-1,3)
 return vs,normal,uv,f
def batch_rows(rows,kind,opt,s,level,mat):
 texscale=mat.get('scale',1);adjust=np.asarray(texscale,dtype=F)
 world=mat.get('world',False);fit=mat.get('fit',False)
 if kind in ('l','m'):
  for row in rows:
   p,q,x=row[5:8];shape=s.shapes[x[0]]
   pv,nv,uv,f=custom(shape) if kind=='m' else tubing(shape[0],shape[1],min(shape[2],6) if not level else shape[2],shape[3])
   r=qmat(q).astype(F).T
   yield pv@r+np.asarray(p,F),nv@r,uv if kind=='m' else uv/adjust,f
  return
 for lo in range(0,len(rows),4096):
  r=rows[lo:lo+4096]
  t=np.array([b[5] for b in r],F);R=matrices(np.array([b[6] for b in r],F))
  a=np.array([b[7] for b in r],F)
  if kind=='b':pv,nv,uv,f=cuboids(t,R,a,opt,world,fit)
  elif kind=='c':pv,nv,uv,f=cylinders(t,R,a,opt,fit)
  elif kind=='s':pv,nv,uv,f=spheres(t,R,a,opt)
  elif kind=='p':pv,nv,uv,f=panels(t,R,a)
  elif kind=='t':pv,nv,uv,f=rings(t,R,a,*opt)
  else:raise KeyError(kind)
  if kind in ('b','c') and not fit:uv=uv/adjust
  p,n=transform(pv,nv,R,t)
  f=(np.arange(len(t),dtype='i4')[:,None,None]*pv.shape[1]+f[None]).reshape(-1,3)
  yield p.reshape(-1,3),n.reshape(-1,3),uv.reshape(-1,2),f

def meshgroup(rows,s,level,mat):
 by=defaultdict(list)
 for row in rows:
  kind=row[0];a=row[7];opt=None
  if kind=='b':
   opt=bool(a[3]>0 and (level>0 or (a[3]>=.008 and min(a[:3])>=.022 and max(a[:3])<3.5)))
  elif kind=='c':
   n=a[3]
   if not level:n=min(n,6 if a[0]<.025 else 10 if a[0]<.075 else 16 if a[0]<.25 else 32)
   opt=max(3,n)
  elif kind=='s':
   n=a[3]
   if not level:n=min(n,8 if max(a[:3])<.045 else 16 if max(a[:3])<.11 else 28)
   opt=max(n,4)
  elif kind=='t':opt=(a[2],a[3]) if level else (min(a[2],28),min(a[3],6))
  by[(kind,opt)].append(row)
 parts=[];base=0
 for (k,o),rs in by.items():
  for p,n,uv,f in batch_rows(rs,k,o,s,level,mat):
   parts.append((p,n,uv,f+base));base+=len(p)
 if len(parts)==1:return parts[0]
 return tuple(np.concatenate(a) for a in zip(*parts))

def buildgroups(s,level=1,only=None):
 zones=defaultdict(lambda:defaultdict(list))
 for row in s.nodes:
  k,m,z,i,d=row[:5]
  if (level==0 and d>=2) or (only and z not in only):continue
  if m not in s.mats:raise KeyError(f'{m} in {z} missing material')
  zones[(z,i,d if not level else 0)][m].append(row)
 for (z,i,d),g in zones.items():
  for name,rows in g.items():
   p,n,uv,f=meshgroup(rows,s,level,s.mats[name])
   yield (z,i,d,name),p,n,uv,f

def batch_mesh(parts):
 vtx=[];norms=[];uvs=[];tris=[];mats=[];start=0;names=[]
 for name,p,n,uv,f in parts:
  vtx.append(p);norms.append(n);uvs.append(uv);tris.append(f+start);mats.append(np.full(len(f),len(names),dtype='i4'))
  names.append(name);start+=len(p)
 return names,dict(p=np.concatenate(vtx).astype(F,copy=False),n=np.concatenate(norms).astype(F,copy=False),
    uv=np.concatenate(uvs).astype(F,copy=False),f=np.concatenate(tris).astype('i4',copy=False),m=np.concatenate(mats))
def compact(x):
 if isinstance(x,dict):return {k:compact(v) for k,v in x.items()}
 if isinstance(x,(tuple,list)):return [compact(v) for v in x]
 if isinstance(x,np.ndarray):return compact(x.tolist())
 if isinstance(x,(float,np.floating)):return round(float(x),6)
 return x
def writejson(p,data):
 Path(p).write_text(json.dumps(compact(data),default=dumpable,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
def cycles_geometry(s,folder,only=None,level=1,prefix='obj',start=0):
 folder=Path(folder);folder.mkdir(exist_ok=True,parents=True)
 info=[];last=None;batch=[];total=0
 def flush():
  nonlocal total
  if not batch:return
  z,i,d=last
  file=f'{prefix}{start+len(info):04}.npz';names,data=batch_mesh(batch)
  if not np.isfinite(data['p']).all():raise ValueError(f'Non-finite geometry {z}/{i}')
  if len(data['f']) and data['f'].max()>=len(data['p']):raise ValueError(f'Invalid index {z}/{i}')
  np.savez(folder/file,**data);info.append(dict(zone=z,actor=i,slot=names,file=file,tri=len(data['f'])))
  total+=len(data['f']);batch.clear()
 for (z,i,d,name),p,n,uv,f in buildgroups(s,level,only):
  if last!=(z,i,d):flush();last=(z,i,d)
  batch.append((name,p,n,uv,f))
 flush()
 return info,total
def phys(s):
 hits=[]
 for kind,index,p,q,size,surf,zone in s.hits:
  if kind=='m':
   v,f,_,_=s.shapes[size[0]];size=(v.ravel().tolist(),f.ravel().tolist())
  hits.append([kind,index,p,q,size,surf,zone])
 return hits
def export_cycles(s,folder,only=None,level=1,trees=None):
 t=time.time();s.validate()
 folder=Path(folder).resolve();folder.mkdir(parents=True,exist_ok=True)
 meta=s.metadata()
 objects,total=cycles_geometry(s,folder,only,level)
 meta['objects']=objects;meta['library']={}
 if trees:
  for j,(id,tree) in enumerate(trees.items()):
   tree.validate();s.assets.update(tree.assets);s.mats.update(tree.mats)
   info,count=cycles_geometry(tree,folder,level=level,prefix=f'lib{j:02}_')
   meta['library'][id]=info;total+=count
 meta['assets']={key:str(p.resolve()) for key,p in s.assets.items()}
 writejson(folder/'scene.json',meta)
 print(f'  Cycles {len(s.nodes):,} primitives · {len(objects):,} batches · {total:,} faces · {len(s.assets)} assets · {time.time()-t:.2f}s',flush=True)
 return meta
