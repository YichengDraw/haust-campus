"""Offline, source-preserving comparisons on real particle frames.

Spatial support follows particle spacing at low resolution and capillary
length as resolution increases. Temporal support never crosses a shot.
"""
from pathlib import Path
import argparse,json,sys,time,os
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from reconstruct import fp,lib
lib.diffuse.argtypes=lib.smooth.argtypes
lib.diffuse.restype=None

def volume(p,f):
 # Local coordinates + double precision for very thin water films.
 a,b,c=(p[t].astype('d') for t in f.T)
 return np.einsum('ij,ij->',a,np.cross(b,c))/6
def ease(x):
 x=np.clip(x,0,1)
 return x*x*(3.-2*x)
def normalize(a):
 return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1.e-10)
def fit_stream(entry,x,v,field,o,step,level,particle):
 # Only the connected, approximately ballistic portion has a reliable
 # 1-D flux law. Close to the impact or a free end use surface particles.
 q=entry['rate']
 if q<=0:return np.zeros(len(field))
 r0={'hall/valve_1_1':.0042,'209/art_tap':.0056,'210/lab_faucetdemo':.0065}.get(entry['id'])
 if r0 is None:return np.zeros(len(field))
 g=entry['gravity'];s0=q/(np.pi*r0**2)
 zaxis=-step*(o[2]+np.arange(len(field)))
 h=-x[:,2];speed=np.sqrt(s0*s0+2*g*np.maximum(0,h))
 rho=np.linalg.norm(x[:,:2],axis=1)
 fall=np.exp(-((v[:,2]+speed)/(.11*speed+.025))**2)
 # Include only nearby particles falling with the jet. Count other
 # water around the impingement region to fade the fit before contact.
 region=(rho<r0*1.68)&(h>=-.001)
 h0=zaxis[-1];idx=np.rint((h[region]-h0)/step).astype(int)
 t=fall[region];u=x[region,0];w=x[region,1]
 sigma=.0044/step
 def integrate(a):
  return gaussian_filter1d(np.bincount(idx,a,minlength=len(zaxis)).astype('d'),sigma,mode='constant')[::-1]
 count=integrate(t)
 wet=integrate(1-t)
 total=np.maximum(count,1e-8)
 ux=integrate(t*u)/total;uy=integrate(t*w)/total
 # Symmetric, trace-free covariance component estimates mild ellipticity.
 xx=np.maximum(0,integrate(t*u*u)/total-ux*ux)
 yy=np.maximum(0,integrate(t*w*w)/total-uy*uy)
 xy=integrate(t*u*w)/total-ux*uy
 tr=np.maximum(1e-9,xx+yy)
 a=.29*np.clip((xx-yy)/tr,-.45,.45);b=.29*np.clip(2*xy/tr,-.45,.45)
 h=np.maximum(0,zaxis)
 # Bernoulli along a slender free jet. The radial Laplace pressure
 # sigma/r offsets a small part of the gravitational acceleration.
 # Retain observed eccentricity, centreline drift and coherent ripples.
 ballistic=s0*s0+2.*g*h
 expected_v=np.sqrt(ballistic)
 for _ in range(3):
  mean_radius=np.sqrt(q/(np.pi*expected_v))
  expected_v=np.sqrt(np.maximum(.01,ballistic+
   2*entry['tension']/entry['density']*(1/r0-1/mean_radius)))
 measured=integrate(-v[region,2]*t)/total
 speed=.32*np.clip(measured,.95*expected_v,1.05*expected_v)+.68*expected_v
 r=np.sqrt(q/(np.pi*speed))
 # Keep a weak, spatially coherent axial ripple measured in the fluid.
 r*=1+.019*np.tanh((np.sqrt(2*tr)/r-1)*5)*ease(h/.006)
 expected=step*q/(speed*particle)
 trust=ease((count/expected-.34)/.37)*ease((.48-wet/expected)/.44)
 trust*=ease((zaxis+.00055)/.0006)
 # Avoid painting a second surface after breakup or below the pool.
 good=(count>.24*expected)&(wet<.65*expected)
 valid=np.logical_and.accumulate(np.where(zaxis[::-1]<.003,True,good[::-1]))[::-1]
 trust*=valid
 if not np.any(trust>.85):return np.zeros(len(field))
 width=min(.00135,1.55*entry['radius'])
 # Density crossing for the measured, area-preserving transverse ellipse.
 xx=(np.arange(field.shape[2])+o[0])*step; yy=(np.arange(field.shape[1])+o[1])*step
 ix=np.flatnonzero(np.abs(xx)<r0*2.3)
 iy=np.flatnonzero(np.abs(yy)<r0*2.3)
 if not len(ix) or not len(iy):return np.zeros(len(field))
 xx=xx[ix][None,:];yy=yy[iy][:,None]
 for k in np.where(trust>.0001)[0]:
  dx=xx-ux[k];dy=yy-uy[k]
  det=1-a[k]**2-b[k]**2
  re=np.sqrt(((1-a[k])*dx*dx+(1+a[k])*dy*dy-2*b[k]*dx*dy)/np.sqrt(det))
  target=np.clip(level+(r[k]-re)*(.36/width),0,1)
  mix=trust[k]*ease((1.75*r[k]-re)/(.36*r[k]))
  slab=field[k,iy[0]:iy[-1]+1,ix[0]:ix[-1]+1]
  slab+=mix*(target-slab)
 return trust

def surface(entry,src,dest,step,large):
 tic=time.monotonic()
 base=np.asarray(entry['source'],'f')
 x,v=np.fromfile(src/entry['positionsFile'],'<f4').reshape(2,-1,3)
 x-=base;n=len(x);r=entry['radius']
 particle=4*np.pi/3*r**3
 dx=particle**(1/3.)
 capillary=np.sqrt(entry['tension']/(entry['density']*entry['gravity']))
 # Sample support decays with particle spacing. The capillary scale
 # limits the reduction so physical waves remain comparable across dx.
 halfwidth=1.24*dx+1.14*capillary
 if large:halfwidth*=1.24
 h=max(halfwidth*1.12,4.1*dx)
 centre=np.empty_like(x);cov=np.empty((n,3,3),'f');wt=np.empty(n,'f')
 lib.neighbors(n,x,h,centre,cov,wt)
 lam,u=np.linalg.eigh(cov)
 # Normalise the support count for a continuum at the current dx.
 norm=(32*np.pi/105)*(h/dx)**3
 frac=np.maximum(wt-1,0)/norm
 # Small detached drops use the original single-particle support.
 many=ease(np.minimum((wt-1.6)/8,(frac-.026)/.202))
 tree=cKDTree(x)
 separation=tree.query(x,k=2,workers=4)[0][:,1]
 solitary=ease((separation/r-2.65)/1.27).astype('f')
 many*=1-solitary
 scale=np.sqrt(np.maximum(lam,0)+(.66*dx)**2)
 scale/=np.cbrt(np.prod(scale,axis=1,keepdims=True))
 scale=scale**.75
 scale=np.clip(scale,.65,1.52)
 scale/=np.cbrt(np.prod(scale,axis=1,keepdims=True))
 shape=1+(scale-1)*many[:,None]
 axes=shape*(1.87*r+(halfwidth-1.87*r)*many[:,None])
 centres=x+centre*((.08+.12*many)*(1-solitary))[:,None]
 ext=fp(np.sqrt(np.sum((u*axes[:,None,:])**2,axis=2))/step)
 inv=fp((u*(step/axes[:,None,:])**2)@u.transpose(0,2,1))
 mass=fp((315./(64.*np.pi))*particle/np.prod(axes,axis=1))
 grid0=np.floor(np.min(centres/step-ext,axis=0)).astype('f')-2
 coords=fp(centres/step-grid0)
 dims=np.ceil(np.max(coords+ext,axis=0)).astype(int)+3
 if np.prod(dims)>350_000_000:
  from tiles import raster
  p,f,normal,level,stream,zpoints=raster(lib,fit_stream,entry,x,v,centres,inv,ext,mass,solitary,step,particle,r)
 else:
  data=np.zeros(tuple(dims[::-1]),dtype='f')
  lib.splat(n,coords,inv,ext,mass,*map(int,dims),data)
  valid=data[data>.095]
  rank=int(np.clip(len(valid)-round(n*particle/step**3),0,len(valid)-1))
  valid.partition(rank)
  level=float(np.clip(valid[rank],.155,.77 if entry['kind']=='grate' and r<.0005 else .58));del valid
  # Restore sub-resolution drop support after choosing the global iso-level.
  # The single-particle equation W(R) = iso fixes its optical radius.
  mask=solitary>0
  if mask.any():
   corrected=np.sqrt(r*r+.78*step*step)
   iso_weight=level/(1-(corrected/(1.87*r))**2)**3
   extra=fp(solitary[mask]*(iso_weight-mass[mask]))
   lib.splat(len(extra),coords[mask],inv[mask],ext[mask],extra,*map(int,dims),data)
  stream=fit_stream(entry,x,v,data,grid0,step,level,particle)
  verts,faces,normals,_=marching_cubes(data,level,gradient_direction='descent',allow_degenerate=False)
  del data
  p=fp((verts[:,::-1]+grid0)*step)
  normal=fp(normals[:,::-1])
  f=np.ascontiguousarray(faces,dtype='i')
  zpoints=verts[:,0]
 fitted=int(np.count_nonzero(stream>.5))
 if volume(p,f)<0:f=np.ascontiguousarray(f[:,::-1])
 lib.smooth(len(p),len(f),f,p,5)
 vol=volume(p,f)
 # Interpolated velocity for the short shutter and confidence weights.
 dist,ids=tree.query(p,k=min(6,n),workers=4)
 w=1/(dist**2+(.4*r)**2);w/=np.sum(w,axis=1,keepdims=True)
 vel=fp(np.einsum('ij,ijk->ik',w,v[ids]))
 dense=fp(np.sum(w*many[ids],axis=1))
 # Do not time-filter the cross-section a second time on the stable
 # ballistic part. Vary the confidence smoothly in the impact region.
 band=np.interp(zpoints,np.arange(len(stream)),stream)
 dense*=1-band*ease((.013-np.linalg.norm(p[:,:2],axis=1))/.004)
 out=dest/('%05d.npz'%entry['frame'])
 np.savez(out,p=fp(p+base),f=f,v=vel,normal=normal,dense=dense,volume=vol,target=n*particle)
 print('%s/%s: level=%.3f n=%d step=%.3fmm h=%.3fmm fit=%.1fmm dV=%+.2f%% dt=%.2fs'%
       (dest.name,out.name,level,len(p),step*1e3,halfwidth*1e3,step*fitted*1e3,100*(vol/(particle*n)-1),time.monotonic()-tic),flush=True)

def temporal(entry,spatial,dest,fps,dtframes):
 # Symmetric, short-window material-space surface alignment. The two
 # candidate forward models are uniform translation and ballistic fall.
 # Use neighbour velocities to reject moving contacts and rolling fronts.
 tic=time.monotonic();frame=entry['frame']
 now=np.load(spatial/('%05d.npz'%frame))
 p=now['p'];v=now['v'];f=now['f'];normal=now['normal']
 r=entry['radius'];d=now['dense'];cap=np.sqrt(entry['tension']/(entry['density']*entry['gravity']))
 trust=np.zeros(len(p),'f');residual=np.zeros(len(p),'f')
 for sign in [-1,1]:
  tau=sign*dtframes/fps
  path=spatial/('%05d.npz'%(frame+sign*dtframes))
  if not path.exists():continue
  other=np.load(path);q=other['p'];m=other['normal'];w=other['v']
  tree=cKDTree(q)
  best=np.zeros(len(p),'f');err=np.zeros(len(p),'f')
  for g in (0.,entry['gravity']):
   delta=np.array((0.,0.,-g*tau),dtype='f')
   pred=p+tau*(v+.5*delta)
   dist,idx=tree.query(pred,workers=4,distance_upper_bound=1.7*cap)
   mask=idx<len(q)
   idx[~mask]=0
   dn=np.sum(normal*m[idx],axis=1)
   dv=np.linalg.norm(v+delta-w[idx],axis=1)
   surface_dist=np.sum((q[idx]-pred)*normal,axis=1)
   # A midpoint trajectory is more accurate in smoothly accelerating flow.
   correction=.25*tau*np.sum((v+delta-w[idx])*normal,axis=1)
   discrepancy=surface_dist+np.clip(correction,-.00036,.00036)
   confidence=ease((dn-.31)/.52)*np.exp(-.54*((dist/(.77*cap))**2+(dv/.11)**2))
   accept=mask&(confidence>best)
   best[accept]=confidence[accept];err[accept]=discrepancy[accept]
  trust+=best;residual+=best*err
 # A symmetric temporal step suppresses unresolved ripples without
 # accumulating drift from previously filtered meshes.
 move=fp(normal*(d*residual/(2.1+trust))[:,None])
 # Diffuse the offset, not the surface, over a physical neighbourhood.
 lib.diffuse(len(p),len(f),f,move,int(np.clip(round(9*(.000775/r)**.7),6,18)))
 # Project the motion correction onto the tangent plane of the
 # constant-volume constraint. Its gradient at each vertex is one
 # third of the area-weighted sum of incident triangle normals.
 grad=np.zeros_like(p)
 area=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])/6.
 for j in range(3):np.add.at(grad,f[:,j],area)
 direction=normalize(grad)*(d*ease(trust/.95))[:,None]
 slope=np.sum(grad*direction,dtype='d')
 origin=np.asarray(entry['source'],'f')
 p2=p+move
 vol=volume(p2-origin,f)
 if slope>1e-9:
  p2-=direction*np.clip((vol-now['volume'])/slope,-.00015,.00015)
  vol=volume(p2-origin,f)
 np.savez(dest/('%05d.npz'%frame),p=p2,f=f,v=v,volume=vol,target=now['target'])
 print('%s/%d: mean trust=%.3f p95=%.3fmm dV=%+.2f%% dt=%.2fs'%
        (dest.name,frame,trust.mean(),1e3*np.percentile(np.linalg.norm(move,axis=1),95),100*(vol/now['target']-1),time.monotonic()-tic),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('folder',type=Path)
 p.add_argument('frames',help='Source indices, comma-separated')
 p.add_argument('--output',type=Path,default=Path('optics'))
 p.add_argument('--as-name',default='')
 p.add_argument('--mm',type=float,default=.36)
 p.add_argument('--fps',type=float,default=24.)
 p.add_argument('--window',type=int,default=1)
 p.add_argument('--large',action='store_true')
 p.add_argument('--force',action='store_true')
 a=p.parse_args();name=a.as_name or a.folder.name
 series=json.loads((a.folder/'frames.json').read_text())
 table={s['frame']:s for s in series}
 target=list(map(int,a.frames.split(',')))
 spatial=a.output/('large' if a.large else 'spatial')/name
 temporal_dir=a.output/('combined_large' if a.large else 'combined')/name
 for d in (spatial,temporal_dir):
  d.mkdir(parents=True,exist_ok=True);(d/'frames.json').write_text(json.dumps(series))
 for i in sorted({j+t*a.window for j in target for t in (-1,0,1)}):
  if i in table and (a.force or not (spatial/('%05d.npz'%i)).exists()):
   surface(table[i],a.folder,spatial,a.mm*.001,a.large)
 for i in target:
  if a.window:temporal(table[i],spatial,temporal_dir,a.fps,a.window)
