"""Measured geometric variation at the same physical scales and tracked positions."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

def load(folder,frame,entry):
 a=np.load(Path(folder)/(f'{frame:05d}.npz'))
 x=a['p'].astype('d')-entry['source'];v=a['v'];f=a['f']
 n=np.zeros_like(x)
 area=np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
 for j in range(3):np.add.at(n,f[:,j],area)
 w=np.linalg.norm(n,axis=1)
 n/=np.maximum(w[:,None],1.e-14)
 return x,v,n,w

def angle(n,m):
 return np.rad2deg(np.arccos(np.clip(np.einsum('ij,ij->i',n,m),-1,1)))
def metrics(folder,frame,entry,fps=24):
 x,v,n,w=load(folder,frame,entry)
 if entry['rate']:
  center=np.array(entry['vessel']['p'])-entry['source']
  rad=np.linalg.norm(x[:,:2]-center[:2],axis=1)
  valid=(x[:,2]>center[2]+.032)&(x[:,2]<center[2]+.056)&(rad>.008)&(rad<.034)&(n[:,2]>.25)
 else:
  valid=(x[:,2]<-.13)&(x[:,2]>-.195)&(v[:,2]<-.25)
 rng=np.random.default_rng(301)
 weights=w*valid
 i=rng.choice(len(x),size=26000,p=weights/weights.sum())
 p=x[i];speed=v[i];norm=n[i]
 tree=cKDTree(x)
 tangent=np.cross(norm,rng.standard_normal(p.shape));tangent/=np.linalg.norm(tangent,axis=1)[:,None]
 result={}
 for mm in (.8,5):
  d,idx=tree.query(p+mm*.001*tangent,workers=3)
  sep=np.linalg.norm(p-x[idx],axis=1)
  keep=(sep>mm*.0007)&(sep<mm*.0013)&(d<mm*.00065)
  bend=angle(norm[keep],n[idx[keep]])
  result[f'normal_change_deg_{mm}mm']=[round(float(z),3) for z in np.percentile(bend,[50,90])]
 # A constant velocity for the pool, plus free fall for the pouring sheet.
 # Measure consistency for nearby matching points only. The matched fraction
 # is included because different surfaces can have different inlier sets.
 heights=[];common=np.ones(len(i),bool)
 for sign in (-1,1):
  t=sign/fps
  g=np.array([0.,0.,0. if entry['rate'] else -entry['gravity']])
  predicted=p+t*(speed+.5*t*g)
  q,u,m,_=load(folder,frame+sign,entry)
  dist,idx=cKDTree(q).query(predicted,workers=3)
  dv=np.linalg.norm(speed+t*g-u[idx],axis=1)
  err=np.sum((q[idx]-predicted)*norm,axis=1)
  common&=(dist<.003)&(dv<.21)&(np.sum(norm*m[idx],axis=1)>.2)
  heights.append(err)
 residual=abs(heights[0][common]+heights[1][common])*1000
 result['matched_fraction']=round(common.mean(),3)
 result['two_sided_residual_mm']=[round(float(z),3) for z in np.percentile(residual,[50,90])]
 return result

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('frame',type=int)
 p.add_argument('variants',nargs='+')
 a=p.parse_args()
 e=next(e for e in json.loads((a.folder/'frames.json').read_text()) if e['frame']==a.frame)
 for path in a.variants:
  full=Path(path)/a.folder.name
  print(full,json.dumps(metrics(full,a.frame,e)),flush=True)
