"""Extract a closed water surface directly from FLIP positions and velocities."""
import argparse,ctypes as ct,json,time,os
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

lib=ct.CDLL(str(Path(__file__).with_name('kernels.so')))
pointer=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
lib.neighbors.argtypes=[ct.c_int,pointer,ct.c_float,pointer,pointer,pointer]
lib.splat.argtypes=[ct.c_int,pointer,pointer,pointer,pointer,ct.c_int,ct.c_int,ct.c_int,pointer]
lib.smooth.argtypes=[ct.c_int,ct.c_int,np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS'),pointer,ct.c_int]
for fn in [lib.neighbors,lib.splat,lib.smooth]:fn.restype=None

def fp(a):return np.ascontiguousarray(a,dtype='f')
def volume(p,f):
 a,b,c=(p[t] for t in f.T)
 return np.einsum('ij,ij->',a,np.cross(b,c),dtype='d')/6

def reconstruct(entry,folder,dest,spacing,loops,velocity):
 tic=time.perf_counter()
 x,v=np.fromfile(folder/entry['positionsFile'],'<f4').reshape(2,-1,3)
 n=len(x)
 assert n==entry['count']
 r=entry['radius']
 base=np.array(entry['source'],np.float32)
 x-=base
 if not n:
  np.savez(dest,p=x,f=np.empty((0,3),'i'),v=v)
  return
 particle=4*np.pi/3*r**3
 # PCA of the weighted neighbours. Regularization limits ill-conditioned
 # covariances in thin sheets, jets and isolated spray.
 mean=np.empty_like(x);cov=np.empty((n,3,3),'f');w=np.empty(n,'f')
 lib.neighbors(n,x,5.35*r,mean,cov,w)
 val,vec=np.linalg.eigh(cov)
 joint=np.clip((w-1.3)/5.,0,1)
 scale=np.sqrt(np.maximum(0,val)+(.57*r)**2)
 scale/=np.cbrt(np.prod(scale,axis=1,keepdims=True))
 scale=np.clip(scale,.58,1.84)
 scale/=np.cbrt(np.prod(scale,axis=1,keepdims=True))
 scale=1+(scale-1)*np.minimum(1,1.8*joint[:,None])
 width=(1.87+1.85*joint)*r
 axes=scale*width[:,None]
 # For a moving fluid strip adjacent samples are scarcer in the direction
 # of flow. A mild coherent contraction avoids a scalloped silhouette.
 centers=x+mean*(.12+.24*joint[:,None])
 extent=fp(np.sqrt(np.sum((vec*axes[:,None,:])**2,axis=2))/spacing)
 inv=fp((vec*(spacing/axes[:,None,:])**2)@vec.transpose(0,2,1))
 mass=fp((315./(64.*np.pi))*particle/np.prod(axes,axis=1))
 # Keep the grid anchored in source coordinates as the particle AABB changes.
 grid0=np.floor(np.min(centers/spacing-extent,axis=0)).astype('f')-2
 coords=fp(centers/spacing-grid0)
 shape=np.ceil(np.max(coords+extent,axis=0)).astype(int)+3
 data=np.zeros(tuple(shape[::-1]),'f')
 lib.splat(n,coords,inv,extent,mass,*map(int,shape),data)
 kernel=time.perf_counter()-tic
 # Pick the density level by the simulated liquid volume, keeping the level
 # within the range where the core and detached droplets remain well-defined.
 valid=data[data>.095]
 target_voxels=int(round(particle*n/spacing**3))
 rank=int(np.clip(len(valid)-target_voxels,0,len(valid)-1))
 valid.partition(rank)
 level=np.clip(valid[rank],.16,.58)
 verts,faces,_,_=marching_cubes(data,level,gradient_direction='descent',allow_degenerate=False)
 del valid,data
 p=fp((verts[:,::-1]+grid0)*spacing)
 f=np.ascontiguousarray(faces,dtype='i')
 if volume(p,f)<0:f=np.ascontiguousarray(f[:,::-1])
 lib.smooth(len(p),len(f),f,p,loops)
 meshvol=volume(p,f)
 if velocity:
  dist,idx=cKDTree(x).query(p,k=min(6,n),workers=3)
  if n==1:speed=np.broadcast_to(v[0],p.shape)
  else:
   weight=1./(dist**2+(.4*r)**2)
   weight/=np.sum(weight,axis=1,keepdims=True)
   speed=fp(np.einsum('ij,ijk->ik',weight,v[idx]))
 else:speed=np.empty((0,3),'f')
 np.savez(dest,p=fp(p+base),f=f,v=speed,volume=meshvol,target=n*particle)
 print('%04d n=%d size=%s verts=%d level=%.3f mL=%.2f/%.2f dV=%+.2f%% kernel=%.2fs all=%.2fs'%
       (entry['frame'],n,'x'.join(map(str,shape)),len(p),level,meshvol*1e6,n*particle*1e6,100*(meshvol/(n*particle)-1),kernel,time.perf_counter()-tic),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('input',type=Path);p.add_argument('output',type=Path)
 p.add_argument('--frames',default='all');p.add_argument('--mm',type=float,default=.62)
 p.add_argument('--smooth',type=int,default=5);p.add_argument('--velocity',action='store_true')
 p.add_argument('--force',action='store_true')
 a=p.parse_args();a.output.mkdir(exist_ok=True,parents=True)
 entries=json.loads((a.input/'frames.json').read_text())
 selected=None if a.frames=='all' else set(map(int,a.frames.split(',')))
 for entry in entries:
  frame=entry['frame']
  if selected is not None and frame not in selected:continue
  dest=a.output/f'{frame:05d}.npz'
  if not a.force and dest.exists():continue
  tmp=dest.with_suffix('.part.npz')
  reconstruct(entry,a.input,tmp,a.mm*.001,a.smooth,a.velocity)
  os.replace(tmp,dest)
 (a.output/'frames.json').write_text(json.dumps(entries))
