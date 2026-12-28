"""Binary geometry packing, shared object batching, no external requests in the resulting app."""
from scene import *
from geometry import *
from collections import defaultdict
import time,os,json,subprocess
import numpy as np

def batches(s,meta,library):
 mats=meta['materials'];ix={name:i for i,name in enumerate(mats)}
 # One opaque mesh for each actor/zone plus a thin alpha pass where needed.
 def make(m,plant):
  queues=defaultdict(lambda:defaultdict(list))
  for row in m.nodes:
   k,name,z,ai,d=row[:5]
   if d>=2:continue
   if plant:z='@'+plant
   material=mats[name];ma=material.get('alpha',1)
   blend=ma<.998 or (material.get('rgba') and not material.get('cutoff'))
   cutout=(material.get('cutoff',0)>0 or material.get('leaf',False))
   if name=='sign_greenfence':cutout=True
   # Split the large exterior into a few visible chunks. Actor meshes remain local.
   cell=''
   if not plant and ai<0 and z in ('housing','distant','green','yard_props','sports','shell_structure','shell_accents','campus_wall','hall_life'):
    p=row[5];spacing=46 if z in ('housing','distant') else 20
    cell=f'{int(p[0]//spacing)}.{int(p[1]//spacing)}'
   queues[(z,ai,d,blend,cutout,cell)][name].append(row)
  for (z,ai,d,blend,cutout,cell),rows in queues.items():
   v=[];norm=[];coord=[];fm=[];ids=[];rect=[];off=0
   for name,data in rows.items():
    if ai==-1 and not plant:
     # Collect the non-beveled rectangular faces first, to unwrap the lightmap without seams.
     b=[];other=[]
     for a in data:
      if a[0]=='b' and not (a[7][3]>=.008 and min(a[7][:3])>=.022 and max(a[7][:3])<3.5):b.append(a)
      else:other.append(a)
    else:b=[];other=data
    for inp,box in ((b,True),(other,False)):
     if not inp:continue
     p,n,uv,f=meshgroup(inp,m,0,mats[name])
     if box:
      assert len(p)==24*len(inp)
      rect.append(np.arange(off,off+len(p),4,dtype='i4'))
     v.append(p);norm.append(n);coord.append(uv);fm.append(f+off);ids.append(np.full(len(p),ix[name],'u2'));off+=len(p)
   p=np.concatenate(v).astype('f4',copy=False);f=np.concatenate(fm).astype('i4',copy=False)
   if not len(f):continue
   if not np.all(np.isfinite(p)) or f.min()<0 or f.max()>=len(p):raise ValueError(z)
   n=np.concatenate(norm).astype('f4',copy=False)
   n[np.sum(n*n,axis=1)<.5]=[0.,0.,1.]
   yield dict(zone=z,actor=ai,detail=d,blend=bool(blend),cutout=bool(cutout),p=p,n=n,
      uv=np.concatenate(coord).astype('f4',copy=False),id=np.concatenate(ids),f=f,
      rect=np.concatenate(rect) if rect else np.empty(0,'i4'))
 yield from make(s,None)
 for id,tree in library.items():yield from make(tree,id)

def octencode(n):
 v=n/np.maximum(np.sum(abs(n),axis=1,keepdims=True),.00001)
 a=np.where(v[:,2:3]<0,(1-np.abs(v[:,1::-1]))*np.where(v[:,:2]<0,-1.,1.),v[:,:2])
 return np.clip(np.rint(127.5*(a+1)),0,255).astype('u1')

def raw(folder,meshes):
 info=[]
 with open(folder/'raw.bin','wb') as dst:
  for g in meshes:
   count=len(g['p']);b=np.zeros((count,32),'u1')
   b.view('<i4')[:,:3]=np.rint(g['p']*8192).astype('i4')
   b.view('<i4')[:,3:5]=np.rint(g['uv']*16384).astype('i4')
   b[:,20:22]=octencode(g['n']);b.view('<u2')[:,11]=g['id'];b.view('<u2')[:,12:14]=g['lm'];b[:,28:31]=g['lit']
   rec={k:g[k] for k in ('zone','actor','detail','blend','cutout')}
   rec.update(offset=dst.tell(),nv=count,ni=g['f'].size,lo=g['p'].min(axis=0),hi=g['p'].max(axis=0))
   info.append(rec);dst.write(b.tobytes());dst.write(g['f'].tobytes())
  print(f'  World meshes {len(info)}, {sum(i["nv"] for i in info):,}v, {sum(i["ni"] for i in info)//3:,}t, raw {dst.tell()/1e6:.2f}MB',flush=True)
 writejson(folder/'mesh.json',info)

def pack(s,folder,meta,lib,quick):
 from irradiance import bake
 meshes=list(batches(s,meta,lib))
 bake(meshes,s,folder/'lighting.png',quick)
 raw(folder,meshes)
 del meshes
 subprocess.check_call(['node',str(ROOT/'web/encode.mjs'),str(folder)])
 meta['chunks']=json.loads((folder/'chunks.json').read_text())
