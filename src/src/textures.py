"""Build repeat-safe material atlases for a self-contained WebGL 2 viewer."""
from pathlib import Path
import sys,time,json,os,math
import cv2,numpy as np
from PIL import Image
from collections import Counter
from geometry import writejson
from scene import ROOT

def tile_dim(img,cap):
 w,h=img
 scale=min(1.,cap/max(w,h))
 return np.maximum(4,np.round(np.array([w,h])*scale/4)*4).astype('i4')
def optimize(groups,edge,pad,count=1,up=1.31):
 # Deterministic descending-height shelves. All copies get the same repeat margin.
 import bisect
 sizes=np.array([s for k,s in groups],dtype='i4')
 minimum,maximum=.13,up
 best=None
 for it in range(12):
  scale=(minimum+maximum)*.5
  sz=np.maximum(4,np.round(sizes*scale/4)*4).astype('i4')
  rows=[];order=np.lexsort((-sz[:,0],-sz[:,1]))
  levels=np.zeros(count,dtype='i4');placements=[None]*len(groups)
  for j in order:
   w,h=map(int,sz[j]+pad*2)
   b=bisect.bisect_left(rows,(w,-1,-1))
   if b==len(rows):
    k=int(np.argmin(levels))
    if levels[k]+h>edge or w>edge:break
    x,y=0,int(levels[k]);levels[k]+=h
   else:
    remain,k,y=rows.pop(b);x=edge-remain
   if edge-x-w>=2*pad+4:bisect.insort(rows,(edge-x-w,k,y))
   placements[j]=(k,x+pad,y+pad,w-2*pad,h-2*pad)
  else:
   best=placements;minimum=scale;continue
  maximum=scale
 if best is None:raise ValueError('texture sheets too small')
 print(f'  {count} x {edge}px, factor {minimum:.3f}, {len(groups)} tiles',flush=True)
 return best

def cap(key):
 b=key.split('/')[-1]
 if 'graphics/' in key and 'door_' in key:return 454
 if 'graphics/' in key and 'word_' in key:return 210
 if 'graphics/identity' in key:return 1692
 if 'graphics/semester' in key:return 1440
 if 'fx/hall' in key:return 512
 if 'fx/sport' in key:return 1088
 if 'homes/' in key:return 918 if 'window' in key else 680
 if 'masonry/' in key:return 1296 if b in ('wear.jpg','cement.jpg','worn.jpg','apron.jpg','ceramic.jpg') else 946
 if 'cc/' in key:return 880
 if 'chalk' in key or 'screen' in key or 'slides' in key:return 1072
 if 'floor' in key:return 1200
 if 'book' in key or 'desk' in key:return 782
 if 'art' in key or 'lab' in key:return 790
 if 'poster' in key or 'work' in key:return 818
 return 838

def sky(folder):
 items=[]
 for i,k in enumerate(['kloofendal_38d_partly_cloudy','kloofendal_overcast','qwantani_late_afternoon','qwantani_dusk_2']):
  name=ROOT/'cc'/(k+'_puresky.hdr');a=cv2.imread(str(name),cv2.IMREAD_UNCHANGED)
  a=cv2.resize(a,(2048,1024),interpolation=cv2.INTER_AREA)[:560,:,::-1]
  v,u=np.unravel_index(np.argmax(a.sum(axis=-1)),a.shape[:2])
  if i==3:u=1288
  a=np.roll(a,1024-u,axis=1)
  e=.90 if i in (1,3) else 1.45
  # A reversible log curve avoids clipping the solar halo.
  a=np.log2(1+e*a*6.)/5.0
  sky_file=f'sky{i}.jpg'
  Image.fromarray(np.clip(255*a,0,255).astype('uint8')).save(folder/sky_file,quality=93,subsampling=0)
  items.append([sky_file,round(float(v)/1024,5)])
 return items

def atlases(folder,quick=False):
 cv2.setNumThreads(4);folder=Path(folder)
 proto=json.loads((folder/'proto.json').read_text())
 mats=proto['materials'];src=proto['sources'];files=[]
 images={};normals={};cutouts=[]
 for k,m in mats.items():
  path=m.get('tex')
  if path:
   if path not in images:images[path]=Image.open(src[path])
   if (m.get('cutoff') or m.get('leaf') or m.get('rgba') or images[path].mode in ('RGBA','LA') and images[path].getextrema()[-1][0]<232) and path not in cutouts:cutouts.append(path)
  npth=m.get('normal')
  if npth and npth not in normals:normals[npth]=m.get('roughMap')
 groups=[(path,tile_dim(img.size,cap(path))) for path,img in images.items() if path not in cutouts]
 alpha=[(path,tile_dim(images[path].size,1730 if 'flora' in path else 1536 if 'greenfence' in path else cap(path))) for path in cutouts]
 detail=[(path,tile_dim(Image.open(src[path]).size,850 if 'masonry' in path else 680)) for path in normals]
 info={};ninfo={}
 for j,data in enumerate((groups,alpha,detail)):
  count=3 if j==0 else 1
  size=(2048 if quick else 4096) if j==0 else (2048 if quick else 3584)
  pad=8 if quick else 12
  boxes=optimize(data,size,pad,count)
  base=len(files)
  for z in range(count):
   channels=4 if j==1 else 3
   atlas=np.zeros((size,size,channels),'u1')
   for (key,shape),(t,x,y,w,h) in zip(data,boxes):
    if t!=z:continue
    if j!=2:
     im=images[key].convert('RGBA' if j==1 else 'RGB')
     im=im.resize((w,h),Image.Resampling.LANCZOS);a=np.asarray(im)
     # Transparent pixels are filled at the boundary to keep foliage edges saturated.
     if channels==4:
      a=np.array(a)
      mask=a[:,:,3]==0
      for i in range(4):
       if not mask.any():break
       grows=cv2.dilate(a,None,iterations=1)
       select=mask & (grows[:,:,3]>0)
       a[select,:3]=grows[select,:3];mask&=~select
     info[key]=[z+base,x/size,y/size,w/size,h/size]
    else:
     a=np.array(Image.open(src[key]).convert('RGB').resize((w,h),Image.Resampling.LANCZOS))
     rp=normals[key]
     a[:,:,2]=np.array(Image.open(src[rp]).convert('L').resize((w,h),Image.Resampling.LANCZOS)) if rp else 255
     ninfo[key]=[int(bool(rp)),x/size,y/size,w/size,h/size]
    atlas[y-pad:y+h+pad,x-pad:x+w+pad]=np.pad(a,((pad,pad),(pad,pad),(0,0)),mode='wrap')
   name='layer'+str(len(files))+('.webp' if j==1 else '.jpg')
   im=Image.fromarray(atlas)
   if j==1:im.save(folder/name,quality=89,method=4,exact=True)
   else:im.save(folder/name,quality=93 if j==0 else 91,subsampling=0)
   files.append(name)
   del atlas,im
 desc={'atlases':files,'colorTiles':info,'normalTiles':ninfo,'sky':sky(folder)}
 writejson(folder/'sheets.json',desc)
 print('  Total atlas %.1f MB'%(sum((folder/f).stat().st_size for f in files)*1.e-6),flush=True)
def lighting(folder):
 p=Path(folder);im=Image.open(p/'lighting.png')
 im.save(p/'ambient.webp',quality=94,method=4)
if __name__=='__main__':
 t=time.time()
 args=sys.argv[1:]
 if '--light-only' not in args:atlases(args[0],'--quick' in args)
 if (Path(args[0])/'lighting.png').exists():lighting(args[0])
 print(f'  textures {time.time()-t:.2f}s',flush=True)
