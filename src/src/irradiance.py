"""Offline indirect light and visibility cache. Supports movements and varying directions of direct sun."""
from pathlib import Path
from scene import *
import sys,os,subprocess,time,ctypes as ct
from collections import Counter
from geometry import *
from PIL import Image
import math
D=ct.c_void_p;I=ct.c_int
def ptr(a):
 if not a.flags.c_contiguous:raise ValueError('contiguity')
 return D(a.ctypes.data)
def library():
 import embreex
 loc=Path(embreex.__file__).parent.parent/'embreex.libs'
 lib=next(loc.glob('libembree4-*.so*'));tbb=next(loc.glob('libtbb-*.so*'))
 cpp=Path(__file__).with_name('radiance.cpp')
 so=ROOT/'tmp'/'radiance.so'
 if not so.exists() or so.stat().st_mtime<cpp.stat().st_mtime:
  tmp=so.with_suffix('.'+str(os.getpid())+'.so')
  subprocess.check_call(['g++',str(cpp),'-o',str(tmp),'-shared','-fPIC','-std=c++17','-O3','-ffast-math','-fopenmp','-march=native',str(lib),'-Wl,-rpath,'+str(loc),'-Wl,-rpath-link,'+str(loc)])
  tmp.rename(so)
 ct.CDLL(str(tbb),mode=ct.RTLD_GLOBAL)
 k=ct.CDLL(str(so));k.prepare.argtypes=[D,I,D,I,I];k.points.argtypes=[D,D,D,I,I,I];k.fillCharts.argtypes=[D,I,D,I,I,I];k.cleanCharts.argtypes=[D,I,D,D,I,I]
 return k
def initialize(k,p,f):
 p=np.ascontiguousarray(p,'f4');f=np.ascontiguousarray(f,'i4')
 err=k.prepare(ptr(p),len(p),ptr(f),len(f),int(os.getenv('RAY_THREADS',12)))
 if err:raise RuntimeError('Embree build error '+str(err))
def pointvis(k,p,n,samples=12,bounce=1):
 p=np.ascontiguousarray(p,'f4');n=np.ascontiguousarray(n,'f4')
 out=np.empty(p.shape,'u1');k.points(ptr(p),ptr(n),ptr(out),len(out),samples,bounce)
 return out
def test():
 k=library();t=time.time()
 initialize(k,np.array([[-50,-50,1],[50,-50,1],[-50,50,1],[50,50,1]]),np.array([[0,1,2],[2,1,3]]))
 p=np.zeros((100000,3),'f4');p[::2,2]=1.25
 v=pointvis(k,p,np.broadcast_to([0.,0.,1.],p.shape),24,1)
 print('Above',v[::2].mean(0),'below',v[1::2].mean(0),'seconds',time.time()-t)
 assert v[::2,1].mean()>230 and v[1::2,1].mean()<26
 k.releaseScene()
if __name__=='__main__':test()

def pack_shelves(sizes,size,pad):
 # Best-fit reversible shelves, padded on all sides. Return (x,y,rotated) or None.
 import bisect
 wh=np.sort(np.asarray(sizes,'i4'),axis=1)[:,::-1]+2*pad
 order=np.lexsort((-wh[:,0],-wh[:,1]))
 shelves=[];co=np.empty((len(wh),3),'i4');y=0
 for j in order:
  w,h=map(int,wh[j])
  if w>size:return
  i=bisect.bisect_left(shelves,(w,-1))
  if i==len(shelves):
   if y+h>size:return
   v=y;u=0;y+=h
  else:
   avail,v=shelves.pop(i);u=size-avail
  if size-u-w>2*pad+1:bisect.insort(shelves,(size-u-w,v))
  co[j]=u+pad,v+pad,int(sizes[j,0]<sizes[j,1])
 return co

def quads(mesh):
 # Four consecutive, planar rectangular corners. The material stream tags boxes at construction.
 m=mesh['rect']
 if not len(m):return np.empty((0,9),'f4'),np.empty(0,'i4')
 p=mesh['p'];start=p[m];v1=p[m+1]-start;v2=p[m+2]-start
 return np.c_[start,v1,v2],m

def bake(meshes,s,file,quick=False):
 t=time.time()
 nc=0;points=[];indices=[];patch=[];maps=[];world=[];target=[];faces=[];offset=0
 for g in meshes:
  v=g['p'];n=g['n'];f=g['f'];d=g['detail'];actor=g['actor'];zone=g['zone']
  g['lit']=np.full((len(v),3),[218,203,206],'u1');g['lm']=np.zeros((len(v),2),'u2')
  if zone.startswith('@'):
   # Sun visibility on plants is handled by the real-time depth pass.
   continue
  if zone.startswith('distant'):continue
  if g['blend']:continue
  if actor>=0:
   a=s.entities[actor]
   if a['kind'] in ('prop','fan','net','flag','foldgate'):continue
   r=qmat(a['q']).astype('f4')
   v=v@r.T+np.asarray(a['p'],'f4');n=n@r.T
  # Omit moving actors from occlusion; their shadows are evaluated at runtime.
  if actor<0 and d==0 and not g['cutout']:
   world.append(v);faces.append(f+offset);offset+=len(v)
  mask=np.ones(len(v),bool)
  if actor<0 and d==0:
   q,base=quads(g);width=np.linalg.norm(q[:,3:6],axis=1);height=np.linalg.norm(q[:,6:],axis=1)
   center=q[:,:3]+.5*(q[:,3:6]+q[:,6:9]);norm=n[base]
   ok=(width*height>.058)&(np.minimum(width,height)>.048)&(np.maximum(width,height)<(120 if zone=="ground" else 92))&(center[:,2]>-.002)
   if zone.startswith('housing'):ok&=(norm[:,2]<.55)&(center[:,2]<12.)&(np.abs(center[:,0])<58)&(np.abs(center[:,1]-24)<72)
   if zone=='ground':
    ok&=norm[:,2]>.75
   if g['zone'].startswith('room'):ok&=width*height>.098
   if np.any(ok):
    density=(26 if zone.startswith(('room_','shell_','hall_','entrance','yard_props')) else 5 if zone.startswith('housing') else 16)
    density=np.where((norm[:,2]<-.98)&(center[:,2]>.002),density*.60,density)
    delta=np.c_[width*density,height*density]
    ids=base[ok];mask[(ids[:,None]+np.arange(4)).ravel()]=False
    patch.append(np.c_[q[ok],norm[ok],delta[ok]])
    maps.append((g,ids));nc+=len(ids)
  if d==1 and quick:continue
  if zone.startswith('housing'):mask&=v[:,2]<25
  if actor<0:mask&=v[:,2]>-.021
  if not mask.any():continue
  # Move face corners slightly inward; suppress self-occlusion at flush joints.
  pp=v.copy()
  z=g['rect']
  if len(z):
   qm=z[:,None]+np.arange(4)
   center=v[qm].mean(axis=1)
   dif=center[:,None,:]-pp[qm];dl=np.linalg.norm(dif,axis=-1)
   pp[qm]+=dif*np.minimum(.13,.0058/np.maximum(.001,dl))[...,None]
  points.append(pp[mask]);target.append(n[mask]);indices.append((g,mask))
 print('  Indirect cache',nc,'quads;',sum(map(len,points)),'vertex samples;',sum(map(len,faces)),'triangles',flush=True)
 k=library()
 initialize(k,np.concatenate(world),np.concatenate(faces))
 del world,faces
 sizes=np.concatenate(patch);pad=2;sz=2048 if quick else 4096
 scale=(sz-8)/math.sqrt(np.prod(sizes[:,12:]+2*pad,axis=1).sum())*.955
 scale=min(1.36,scale)
 while True:
  wh=np.maximum(2,np.rint(sizes[:,12:]*scale).astype('i4'))
  packed=pack_shelves(wh,sz,pad)
  if packed is not None:break
  scale*=.932
 swap=packed[:,2].astype(bool);xy=packed[:,:2]
 wh[swap]=wh[swap,::-1]
 charts=np.empty((len(sizes),16),'f4')
 charts[:,:12]=sizes[:,:12];charts[swap,3:6]=sizes[swap,6:9];charts[swap,6:9]=sizes[swap,3:6]
 charts.view('i4')[:,12:14]=xy;charts.view('i4')[:,14:]=wh
 sc=0
 for g,rows in maps:
  end=sc+len(rows);r=slice(sc,end)
  offsets=np.array([[0,0],[1,0],[0,1],[1,1]],'f4')
  uv=xy[r,None,:]+np.where(swap[r,None,None],offsets[None,:,::-1],offsets[None,:,:])*wh[r,None,:]
  g['lm'][rows[:,None]+np.arange(4)]=np.rint(uv*(65535./sz)).astype('u2');sc=end
 print(f'  Atlas {sz}px, {scale:.3f} x density, {np.prod(wh,axis=1).sum():,} samples · scene ready {time.time()-t:.1f}s',flush=True)
 src=np.zeros((sz,sz,3),'u1');out=np.zeros_like(src)
 s0=time.time()
 k.fillCharts(ptr(charts),len(charts),ptr(src),sz,6 if quick else int(os.getenv('CHART_SAMPLES',36)),int(not quick))
 k.cleanCharts(ptr(charts),len(charts),ptr(src),ptr(out),sz,pad)
 print(f'  Surface transport {time.time()-s0:.1f}s',flush=True)
 # A PNG keeps each room chart entirely separate. We use a single channel triplet sRGB-independent.
 Image.fromarray(out).save(file,compress_level=2)
 del src,out
 s0=time.time();pix=pointvis(k,np.concatenate(points),np.concatenate(target),5 if quick else int(os.getenv('VERT_SAMPLES',20)),int(not quick))
 sc=0
 for (g,mask),pp in zip(indices,points):
  end=sc+len(pp);g['lit'][mask]=pix[sc:end];sc=end
 k.releaseScene()
 print(f'  Vertex transport {time.time()-s0:.1f}s; total {time.time()-t:.1f}s',flush=True)
