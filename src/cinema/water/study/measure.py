"""Quantify the column cross-sections, support for detached drops, frame volume."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
def column(pts,faces,entry,step=.001):
 # The centroid cancels from the signed line integral of a closed section.
 # Intersect each triangle with horizontal planes; integrate x dy - y dx.
 hs=np.arange(.012,.100,step)
 p=pts.copy();p[:,2]*=-1
 mask=(p[:,2]>.004)&(p[:,2]<.108)&(np.linalg.norm(p[:,:2],axis=1)<.014)
 f=faces[mask[faces].all(1)]
 z=p[f,2];z0=z.min(axis=1);z1=z.max(axis=1)
 radii=[]
 for h in hs:
  tri=p[f[(z0<=h)&(z1>h)]]
  nxt=np.roll(tri,-1,axis=1)
  up=(tri[:,:,2]<=h)&(nxt[:,:,2]>h)
  down=(tri[:,:,2]>h)&(nxt[:,:,2]<=h)
  def cut(s):
   a=tri[s];b=nxt[s]
   return a[:,:2]+(b[:,:2]-a[:,:2])*((h-a[:,2])/(b[:,2]-a[:,2]))[:,None]
  a=cut(up);b=cut(down)
  area=abs(0.5*np.sum(a[:,0]*b[:,1]-a[:,1]*b[:,0]))
  radii.append(np.sqrt(area/np.pi))
 r=np.array(radii)
 r0={'hall/valve_1_1':.0042,'209/art_tap':.0056,'210/lab_faucetdemo':.0065}[entry['id']]
 q=entry['rate']
 speed=np.sqrt((q/(np.pi*r0*r0))**2+2*entry['gravity']*hs)
 expected=np.sqrt(q/(np.pi*speed))
 error=r-expected
 band=error-gaussian_filter1d(error,.004/step)
 return dict(radius_rmse_mm=1000*np.sqrt(np.mean(error**2)),short_waves_mm=1000*np.std(band),
             average_flux_error_pct=100*np.mean(np.pi*r*r*speed/q-1))
def summarize(path,entry,x):
 f=np.load(path)
 p=f['p'].astype('d')-entry['source']
 t=f['f']
 # Support for truly isolated particles. Ignore crown crests attached
 # to larger bodies when counting these spray samples.
 radius=entry['radius']
 d,_=cKDTree(x).query(x,k=2,workers=4)
 isolated=x[d[:,1]>4.2*radius]
 ratio=cKDTree(p).query(isolated,workers=3)[0]/radius
 out=dict(volume_pct=float(100*(f['volume']/f['target']-1)),triangles=int(len(t)),isolated=len(isolated),
          missing_iso=int(np.sum(ratio>1.68)),iso_radius_r=float(np.median(ratio)) if len(isolated) else 0.)
 if entry['rate']:out.update(column(p,t,entry))
 return {k:round(float(v),4) if isinstance(v,(float,np.floating)) else v for k,v in out.items()}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('source',type=Path);p.add_argument('--name')
 p.add_argument('frame',type=int);p.add_argument('folders',nargs='+')
 a=p.parse_args()
 entry=next(e for e in json.loads((a.source/'frames.json').read_text()) if e['frame']==a.frame)
 x=np.fromfile(a.source/entry['positionsFile'],'<f4').reshape(2,-1,3)[0].astype('d')-entry['source']
 for folder in a.folders:
  path=Path(folder)/(a.name or a.source.name)/f'{a.frame:05d}.npz'
  print(str(path),json.dumps(summarize(path,entry,x)))
