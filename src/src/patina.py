"""Tileable material studies: burnished concrete, damp asphalt apron, etched stipple glass and rain streaks."""
from pathlib import Path
import numpy as np, cv2
from PIL import Image
import fabricate as f
out=f.OUT
def init(size=2048):
 global x,y,N,rng,grain
 f.N=N=size;rng=np.random.default_rng(261227);f.rng=rng
 f.y,f.x=np.mgrid[:N,:N].astype('f4')/N;x,y=f.x,f.y
 grain=rng.standard_normal((N,N),dtype='f4')
def ramp(im,t,b):return np.clip((im-t)/(b-t),0,1)
def rough(id,values):Image.fromarray(np.clip(values*255,0,255).astype('uint8')).save(out/(id+'_r.jpg'),quality=92)
def surface():
 # Old floor wax variegated by traffic, aggregate, pitting, chalk, scuffs from chair legs.
 u=f.noise;big=u(6)+.47*u(15);m=u(51)+.47*u(117);g=u(334)+.64*grain
 p=ramp(u(589)+.2*g,1.82,2.4)
 dust=ramp(u(247)+.26*g,2.1,2.55)
 scratches=np.zeros((N,N),'f4')
 for i in range(1368):
  a,b=rng.uniform(0,N,2);angle=rng.normal(.82,.98);dist=rng.lognormal(2.26,1.02)
  x0,y0=int(a),int(b)
  end=(int(a+dist*np.cos(angle)),int(b+dist*np.sin(angle)))
  cv2.line(scratches,(x0,y0),end,rng.uniform(-.95,1.33),int(rng.choice((1,1,1,1,2,3))))
 nicks=scratches*.7+cv2.GaussianBlur(scratches,(7,7),1.6)*.34
 col=.855+.041*big+.04*m+.028*g-.104*p+.19*dust+.144*nicks
 f.maps('worn',col,.09*big+.036*m+.022*g-.063*p-.071*nicks,.57)
 rough('worn',.296+.05*big+.052*m+.023*g+.12*dust+.064*p+.055*nicks)
def apron():
 u=f.noise;cloud=u(7)+u(13)*.6+u(45)*.34+u(196)*.2;fine=u(900)*.52+.48*grain;stone=u(321)
 pitting=ramp(u(554)+.2*cloud+.7*fine,1.44,2.01)
 veins=np.zeros((N,N),'f4');specks=np.zeros_like(veins)
 def split(x0,y0,angle,length,steps,width,depth):
  for k in range(steps):
   angle+=rng.uniform(-.6,.6)
   s=rng.uniform(.49,1.34)*length/steps
   x1=x0+s*np.cos(angle);y1=y0+s*np.sin(angle)
   cv2.line(veins,(int(x0),int(y0)),(int(x1),int(y1)),min(1.,(1.-k/steps)*1.45),max(1,round(width*(1-k/steps))))
   if depth>0 and rng.random()<.128:
    split(x1,y1,angle+rng.choice((-1,1))*rng.uniform(.45,1.4),length*.24,8,width*.62,depth-1)
   x0,y0=x1,y1
 for i in range(6):
  split(*rng.uniform(0,N,2),rng.uniform(0,6.28),rng.uniform(121,593),int(rng.integers(23,49)),rng.uniform(1,3),2)
 for i in range(8745):
  a,b=rng.integers(0,N,2)
  cv2.ellipse(specks,(int(a),int(b)),(int(1+rng.pareto(3.3)),int(1+1.51*rng.pareto(3.6))),int(rng.integers(180)),0,360,rng.uniform(-.28,.13),-1)
 stain=cv2.GaussianBlur(veins,(45,45),10)*.723
 edge=ramp(abs((x-.5)*2)+.054*cloud+.008*stone,.669,.985)
 damp=ramp(-.051-cloud*.047+edge, .18,.50)
 # Embedded soil, irregular patches around the seam and worn parallel tracks.
 aged=1.-ramp(y-.012*cloud-.02*u(7)-.008*u(47),.011,.047)
 aged*=ramp(abs(x-.642)-.049*cloud-.03*stone,.03,.22)
 marks=np.maximum(0,1-abs((np.abs(x-.514+.012*np.sin(12*y))-.139)*28))
 marks=marks**1.5*ramp(u(6,69)+.21*stone,-.64,1.)
 col=.867+.076*cloud+.088*fine+.042*stone-.152*pitting-.267*veins-stain+specks-.233*damp-.226*aged-.097*marks
 f.maps('apron',col,.15*stone+.115*fine-.20*pitting-.31*veins+.116*specks,.54)
 rough('apron',.608+.024*stone+.029*cloud+.04*fine-.412*damp-.249*aged)
def cast_glass():
 init(768)
 u=f.noise;nx=x*9;ny=y*9
 a=np.minimum(nx%1,1-nx%1);b=np.minimum(ny%1,1-ny%1)
 d=np.sqrt((a-.25)**2+(b-.25)**2);z=(np.cos(d*42)+1)*.3+np.cos(np.minimum(a,b)*65)*.34
 z+=.6*np.cos((a-b)*13.)+.097*grain+.1*u(56)
 f.maps('etched',.40+.085*z+.05*grain,z,.82)
def water_stains():
 init(1024)
 u=f.noise
 streaks=u(118,4)*.39+u(37,3)*.35+u(18,8)*.56+grain*.21+u(354,69)*.22+u(4)*.48
 c=ramp(streaks+.3,-.51,1.56)
 a=np.clip(.49*c*(1.-y)**2+.33*c*(1.-y)**6,0,1)
 col=np.stack([.218+.137*c,.191+.131*c,.146+.14*c,a],axis=-1)
 Image.fromarray(np.clip(col*255,0,255).astype('uint8')).save(out/'stain.png',compress_level=3)
if __name__=='__main__':
 cv2.setNumThreads(3);init()
 for fun in (surface,apron,cast_glass,water_stains):fun();print(fun.__name__,flush=True)
