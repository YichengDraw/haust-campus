"""Build tileable ceramic, concrete, terrazzo, wall paint and oak grain materials."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import cv2,sys
OUT=Path(__file__).resolve().parents[1]/'assets'/'masonry';OUT.mkdir(exist_ok=True,parents=True)
rng=np.random.default_rng(261226)
N=1536
def noise(div,v=None):
 v=v or div;a=rng.standard_normal((v,div),dtype=np.float32)
 # A periodic interpolation domain preserves matching slopes on all boundaries.
 return cv2.remap(a,x*div-.5,y*v-.5,cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)
def maps(id,arr,height,n=.3):
 if arr.ndim==2:arr=np.repeat(arr[:,:,None],3,axis=2)
 Image.fromarray(np.clip(arr*255,0,255).astype('uint8')).save(OUT/(id+'.jpg'),quality=93,subsampling=0,optimize=False)
 nx=np.roll(height,1,axis=1)-np.roll(height,-1,axis=1);ny=np.roll(height,-1,axis=0)-np.roll(height,1,axis=0)
 g=np.stack([nx*n,ny*n,np.ones_like(height)],2)
 g/=np.maximum(np.linalg.norm(g,axis=2,keepdims=True),.001)
 Image.fromarray(np.clip((g+1)*127.5,0,255).astype('uint8')).save(OUT/(id+'_n.jpg'),quality=94,subsampling=0,optimize=False)
 print(id,flush=True)
def tiles(id,u,v,j,kind=0):
 ix=(x*u).astype(int);iy=(y*v).astype(int)
 X=x*u%1;Y=y*v%1
 gaps=np.minimum(np.minimum(X,1-X)/u,np.minimum(Y,1-Y)/v)*N
 edge=np.clip((gaps-j+.19*grain+noise(200)*.12)/(.87+kind*.66),0,1)
 choice=rng.normal(.945,.03 if not kind else .015,(v,u))[iy,ix]
 base=choice+.013*mid+.012*low+.008*grain
 cement=.57+.037*grain+.043*mid+.02*low
 maps(id,base*edge+cement*(1-edge),edge+.025*grain+.04*mid+.11*low,.59)
def chips():
 arr=np.zeros((N,N),np.float32)+.935
 for i in range(37500):
  a,b=rng.integers(0,N,2);w,h=rng.uniform(.6,4.4,2);r=rng.random()
  th=rng.random(5)*6.283;th.sort()
  X=np.stack([np.cos(th)*w+a,np.sin(th)*h+b],1).astype('int32')
  cv2.fillConvexPoly(arr,X,(.37+.62*r**.43) if r<.74 else 1.065)
 maps('chips',arr+.026*grain+.015*low+.006*mid,.29*arr+.13*grain,.42)
def wall():
 rind=noise(83,41)*.15+noise(170,169)*.24+noise(45,38)*.19
 base=.963+.019*low+.012*mid+.011*grain+.017*rind
 maps('paint',base,.27*rind+.115*grain,.42)
 scratch=np.zeros((N,N),np.float32)
 for _ in range(135):
  a,b=rng.integers(0,N,2);k=rng.uniform(2,30)
  cv2.line(scratch,(a,b),(int(a+k),int(b+rng.normal(0,5))),rng.uniform(.15,2.),int(rng.integers(1,4)),cv2.LINE_AA)
 spots=low*.63+noise(52)*.85+noise(183)*.8+noise(270)*.45+grain*.19+scratch
 wear=np.clip((spots-3.04)*1.9,0,1)
 t=.915+.028*mid+.036*low+.016*grain-.14*np.clip(spots-2,0,.8)
 color=t[:,:,None]*np.ones(3,np.float32)+wear[:,:,None]*np.array([1.5,.24,-.07],np.float32)
 maps('wear',color,-wear+.082*grain+.078*mid,.46)
 maps('cement',.877+.031*mid+.052*low+.031*grain+.013*noise(6)+.023*noise(40)-.17*wear,.16*grain+noise(80)*.18+low*.13-.39*wear,.61)
def parquet():
 lines=24;segs=4
 yy=y*lines;row=np.int32(yy)
 v=yy%1;xx=x*segs+(row%4)*.375;u=xx%1
 k=(xx.astype(int)%segs)
 warp=noise(4,85)*.013+noise(14,150)*.009
 knots=noise(17,326)*.038+noise(8,780)*.037+.013*noise(91,504)
 grain2=np.sin(np.pi*2*(yy+warp)*7)*.013
 c=rng.uniform(.804,1.01,size=(lines,segs))[row,k]+grain2+knots+.005*grain
 dist=np.minimum(np.minimum(u,1-u)/segs,np.minimum(v,1-v)/lines)*N
 f=np.clip((dist-.22)*1.5,0,1)
 maps('parquet',(.5+.5*f)*c,f+.65*knots,.32)
if __name__=='__main__':
 cv2.setNumThreads(3)
 y,x=np.mgrid[:N,:N].astype('f4')/N
 low=noise(8);mid=noise(148);grain=rng.standard_normal((N,N),dtype='f4')
 tiles('ceramic',24,48,1.07)
 tiles('square',6,6,.8,1)
 wall();chips();parquet()
