"""Tight XY columns with shared boundary planes. All samples use the same
integer grid origin and one common iso level; no particles are truncated."""
import numpy as np
from skimage.measure import marching_cubes

def raster(lib,fit,entry,x,v,centres,inv,ext,mass,solitary,step,particle,r,span=.096):
 # Quantise lattice coordinates at a fraction of one micrometre. This
 # makes arithmetic on an overlapping voxel plane identical on each side.
 pos=np.rint(centres/step*4096).astype('f')/4096.
 lower=np.floor(pos-ext).astype('i')-2
 upper=np.ceil(pos+ext).astype('i')+2
 lo=lower.min(0);hi=upper.max(0)
 width=2*round(.5*span/step)
 def planes(i):
  first=int(np.floor((lo[i]+width//2)/width))
  last=int(np.floor((hi[i]+width//2)/width))
  return [(k*width-width//2,k*width+width//2) for k in range(first,last+1)]
 blocks=[];ranks=[]
 for xl,xh in planes(0):
  slice_x=(lower[:,0]<=xh)&(upper[:,0]>=xl)
  for yl,yh in planes(1):
   ix=np.flatnonzero(slice_x&(lower[:,1]<=yh)&(upper[:,1]>=yl))
   if not len(ix):continue
   origin=lower[ix].min(0);end=upper[ix].max(0)
   origin[:2]=np.maximum(origin[:2],[xl,yl]);end[:2]=np.minimum(end[:2],[xh,yh])
   centre=xl<0<xh and yl<0<yh
   if centre:
    origin[2]=lo[2];end[2]=hi[2]
   dims=end-origin+1
   if dims.min()<2:continue
   data=np.zeros(tuple(dims[::-1]),'f')
   local=(pos[ix]-origin.astype('f')).astype('f')
   lib.splat(len(ix),local,inv[ix],ext[ix],mass[ix],*map(int,dims),data)
   # Shared planes are only counted once in the volume quantile.
   core=data[:,:-1,:-1]
   ranks.append(core[core>.095])
   blocks.append((ix,origin,end,dims,local,data,centre))
 valid=np.concatenate(ranks);del ranks
 rank=int(np.clip(len(valid)-round(len(x)*particle/step**3),0,len(valid)-1))
 valid.partition(rank);level=float(np.clip(valid[rank],.155,.77 if entry['kind']=='grate' and r<.0005 else .58));del valid
 count=0;pv=[];pf=[];pn=[];seams=[]
 vol=0;stream=np.zeros(hi[2]-lo[2]+1)
 for ix,origin,end,dims,local,data,centre in blocks:
  vol+=data.size
  mask=solitary[ix]>0
  if mask.any():
   corrected=np.sqrt(r*r+.78*step*step)
   iw=level/(1-(corrected/(1.87*r))**2)**3
   rows=ix[mask]
   extra=np.ascontiguousarray(solitary[rows]*(iw-mass[rows]),dtype='f')
   lib.splat(len(rows),local[mask],inv[rows],ext[rows],extra,*map(int,dims),data)
  if centre:stream=fit(entry,x,v,data,origin,step,level,particle)
  if data.max()<=level:continue
  vert,face,norm,_=marching_cubes(data,level,gradient_direction='descent',allow_degenerate=False)
  vert=vert[:,::-1]
  border=np.any((vert[:,:2]==0)|(vert[:,:2]==dims[:2]-1),axis=1)
  seams.append(count+np.flatnonzero(border))
  pv.append((vert+origin).astype('f'))
  pf.append((face+count).astype('i'))
  pn.append(norm[:,::-1]);count+=len(vert)
 print('tiles',len(blocks),'voxels',vol,'dense grid',np.prod((hi-lo+1).astype('int64')),flush=True)
 p=np.concatenate(pv);f=np.concatenate(pf);normal=np.concatenate(pn)
 del blocks,pv,pf,pn
 edge=np.concatenate(seams)
 if len(edge):
  key=np.rint(p[edge]*2048.).astype('i')
  _,first,groups=np.unique(key,axis=0,return_index=True,return_inverse=True)
  keep=np.ones(len(p),bool);keep[edge]=False;keep[edge[first]]=True
  new_id=np.cumsum(keep,dtype='i')-1
  new_id[edge]=new_id[edge[first]][groups]
  p=p[keep];normal=normal[keep];f=new_id[f]
  f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0])]
 # Recompute continuous vertex normals at every seam after welding.
 normals=np.zeros_like(p)
 triangles=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
 for j in range(3):np.add.at(normals,f[:,j],triangles)
 normals/=np.maximum(1.e-9,np.linalg.norm(normals,axis=1,keepdims=True))
 return p*step,f,normals,level,stream,p[:,2]-lo[2]
