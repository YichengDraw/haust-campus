"""Reduce each unsteady 3D field to a mean and an RMS turbulence response.
The viewer samples the crop trilinearly plus linear interpolation in bearing
and leaf cover. The original full grid stays intact on the analysis host.
"""
import json, numpy as np, time, gzip, sys, subprocess, os, re
from pathlib import Path
base=Path('output/delivery/wind')
info=json.loads((base/'grid.json').read_text())
shape=(info['nz'],info['ny'],info['nx'])
start=np.array([112,120,0])
width=np.array([80,72,14])
unit=info['dx']
world=np.array(info['origin'])+unit*start
sites={'upper_air':(-3.4,37.,16.2),'banner':(-.13,46.15,9.4),'path':(-.1,16.,1.6),'eave':(-1.9,56.25,1.62),'grove':(-3.4,12.,4.7),'court':(17.,14.,1.65),'pitch':(-22.,14.,1.65),'fountain':(18.05,56.38,1.45),'awning':(1,55.92,5.46),'open':(-11.,38.,2.1),'inlet':(2.,-71.,10.1)}
def material(season):
 return np.memmap(base/(season+'.u8'),dtype='u1',mode='r',shape=shape)
def path(key):return base/(key+'.f32')
def read(key):return np.memmap(path(key),dtype='<f4',mode='r',shape=shape+(4,))
def sample(f):
 x,y,z=start;w,h,d=2*width
 crop=f[z:z+d,y:y+h,x:x+w]
 return crop.reshape(d//2,2,h//2,2,w//2,2,4).mean(axis=(1,3,5))
def quantify(key):
 f=read(key)
 fld=sample(f)
 season=re.match('[a-z]+',key)[0]
 mask=material(season)
 assert np.isfinite(fld).all(), 'invalid data'
 speed=np.linalg.norm(fld[:,:,:,:3],axis=-1)
 mom=f[4:-4:2,26:-26:3,26:-26:3,:3]
 vel=np.linalg.norm(mom,axis=-1)
 mx=float(vel.max())
 # Centreline response, including reverse flow and vertical speed.
 wind={}
 for k,xyz in sites.items():
  x,y,z=np.floor((np.array(xyz)-info['origin'])/unit).astype(int)
  r=f[max(z-1,0):z+2,y-1:y+2,x-1:x+2].mean(axis=(0,1,2))
  wind[k]=[round(float(t),4) for t in [*r[:3],np.linalg.norm(r[:3]),r[3]]]
 metrics={'sites':wind,'range':np.percentile(speed,[25,50,85,98,100]).round(5).tolist(),'maximum':mx,
          'p99Fluctuation':float(np.percentile(fld[:,:,:,3],99)),
          'solid':float(np.abs(f[:28][mask[:28]==255,:3]).max())}
 assert mx<3.75 and mx>.45 and metrics['solid']==0,metrics
 (base/(key+'.json')).write_text(json.dumps(metrics,indent=2))
 return metrics
def quant(fld):
 t=(fld*np.array([46,46,46,192])+[128,128,128,0]).round().clip(0,255).astype('u1')
 return t
def pack(n):
 rows=[];refs=[]
 for season in ['winter','summer']:
  for j in range(n):
   name=f'{season}{j:02}'
   refs.append(name)
   output=quant(sample(read(name)))
   rows.append(output)
 out=np.stack(rows).reshape(-1,4)
 delta=out.copy()
 delta[1:]-=out[:-1]
 buf=delta.tobytes()
 info={'nx':int(width[0]),'ny':int(width[1]),'nz':int(width[2]),'spacing':2*unit,'low':world.tolist(),'n':n,'directions':360/n,'heading':18.25,'slot':int(np.prod(width)*4)}
 (base/'fan.json').write_text(json.dumps(info,indent=2))
 (base/'fan.gz').write_bytes(gzip.compress(buf,compresslevel=7,mtime=0))
 print(info,'MB',len(buf)/1e6,(base/'fan.gz').stat().st_size/1e6)
def stats(label):
 q=quantify(label)
 print('normalised speed quartiles',q['range'],'peak',q['maximum'],'rms99',q['p99Fluctuation'],'solid',q['solid'])
 for k,v in q['sites'].items():print(k,v)
if __name__=='__main__':
 if sys.argv[1]=='pack':pack(int(sys.argv[2]))
 else:stats(sys.argv[1])

