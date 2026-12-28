"""Basin bed contact in world metres. Preserve volume by a constrained
normal adjustment on the upper side of an attached water film."""
import numpy as np
centres={'art':(37.303,64.724,4.789),'lab':(-36.647,52.15,4.721)}
def contact(p,f,kind,target,dense):
 c=np.array(centres[kind]);ring=np.linalg.norm(p[:,:2]-c[:2],axis=1)
 dz=p[:,2].astype('d')-c[2]-(.011 if kind=='lab' else .008)*np.maximum(0,ring-.024)
 outside=ring>(.032 if kind=='lab' else .037)
 # dV/dz equals 1/3 of the summed incident projected triangle areas.
 # Since x,y are fixed, the volume is exactly linear in vertex heights.
 n=np.zeros_like(p)
 for lo in range(0,len(f),250000):
  part=f[lo:lo+250000]
  a=np.cross(p[part[:,1]]-p[part[:,0]],p[part[:,2]]-p[part[:,0]])
  for j in range(3):np.add.at(n,part[:,j],a)
 proj=n[:,2].astype('d')/6.
 nz=n[:,2]/np.maximum(1.e-12,np.linalg.norm(n,axis=1))
 low=(dz<.00118)&(dz>-.00064)&outside
 amount=np.clip((-nz-.04)/.42,0,1)*np.clip((.00118-dz)/.00045,0,1)
 p[low,2]+=(-.000028-dz[low])*amount[low]*np.clip(dense[low]*2.5,0,1)
 w=np.clip((nz-.03)/.38,0,1)*np.clip((dz-.00011)/.00052,0,1)
 w*=np.clip((.0065-dz)/.0025,0,1)*outside*np.clip(dense*2.,0,1)
 def volume():return np.dot(proj,p[:,2].astype('d')-c[2])
 y=volume();g=np.dot(proj,w)
 if g>1.e-6:
  p[:,2]+=w*np.clip((target-y)/g,-.00029,.00029)
 return p,volume()
