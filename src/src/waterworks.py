"""Enamel drinking cups and water fittings. Local X right, Y away from operator."""
from math import sin,cos,pi

def beaker(s,key,p,rim='enameledBlue',yaw=0,handle=True):
 from interiors.common import profile
 with s.actor(key,'prop',p,rz=yaw,label='搪瓷水杯',mass=.138,friction=.49,restitution=.096,
              vessel=dict(radius=.037,height=.089,base=-.043,rim=.046,thickness=.0025)):
  profile(s,(0,0,0),[(.029,-.048),(.034,-.048),(.038,-.045),(.039,-.04),(.039,.043),
   (.04,.045),(.039,.046),(.037,.046),(.037,-.039),(.034,-.043),(.028,-.043)],'enamel',n=36)
  s.torus((0,0,.045),.039,.002,rim,n=36,m=7)
  for z in (-.031,.029):s.torus((0,0,z),.039,.00056,rim,n=36,m=5)
  if handle:
   pts=[(.036+.031*cos(j*pi/16),0,.002+.028*sin(j*pi/16)) for j in range(-8,9)]
   s.path(pts,.0049,'enamel',n=8)
   for j in (-1,1):s.rod((.037,0,.002+.028*j),(.042,0,.002+.028*j),.0065,rim,n=12)
  s.rod((0,0,-.0478),(0,0,-.044),.034,'enamel',n=26,hit='metal')
  # Ring of walls preserves the mouth for dropped objects.
  for j in range(10):
   a=j*pi/5
   s.collider((.036*cos(a),.036*sin(a),.001),(.004,.0243,.09),rz=a,surface='metal')
  if handle:s.collider((.061,0,0),(.012,.009,.042),surface='metal')

def fountain(s,level,j,x):
 mat='skyBlue' if j else 'hl_amber'
 with s.actor('valve_%d_%d'%(level,j),'valve',(x,-.236,.927),
              label='常温水' if j else '温水',water='grate',outlet=[0,0,0],bowl=[0,0,-.2125],radius=.0042,
              lpm=3.4,temperature=21 if j else 46):
  s.rod((0,.134,.045),(0,.001,.045),.018,'chrome',n=16)
  s.rod((0,0,.018),(0,0,.085),.022,'steel',n=20)
  s.rod((0,0,.001),(0,0,.025),.014,'chrome',n=16)
  s.rod((0,0,0),(0,0,.003),.009,'darkSteel',n=16)
  tap_detail(s,(0,0,0),.014)
  s.rod((0,0,.082),(0,0,.096),.021,mat,n=14)
  s.box((0,-.028,.09),(.036,.077,.012),mat,bevel=.005)
  s.collider((0,0,.044),(.042,.043,.091),surface='metal')
  s.collider((0,-.031,.09),(.036,.065,.012),surface='metal')

def tap_detail(s,p,r=.013,blue=True):
 # Washer, knurled metal collar, rim and aerator at the discharge face.
 x,y,z=p
 s.rod((x,y,z-.0006),(x,y,z+.0017),r*.78,'darkSteel',n=22,detail=1)
 s.torus((x,y,z+.0003),r*.92,r*.086,'chrome',n=28,m=6)
 s.torus((x,y,z+.0143),r*1.001,r*.048,'darkSteel',n=24,m=5,detail=1)
 for j in range(8):
  ang=j*pi/4
  u=x+cos(ang)*r*.44;v=y+sin(ang)*r*.44
  s.rod((u,v,z-.00082),(u,v,z),r*.119,'coal',n=7,detail=1)
 for j in range(32):
  a=j*pi/16;u=x+cos(a)*r;v=y+sin(a)*r
  s.rod((u,v,z+.003),(u,v,z+.012),r*.028,'chrome',n=5,detail=1)

def station_plate(s):
 from graphics import Image, ImageDraw, font, middle, save
 import numpy as np
 im=Image.new('RGB',(1536,958),'#dededa')
 d=ImageDraw.Draw(im)
 for j,co in enumerate(['#9c4c2e','#285e81']):
  x=413+j*709
  d.rounded_rectangle((x-153,81,x+153,184),16,fill=co)
  middle(d,(x,131),['温 水','常 温'][j],font(59,'bold'),'#fff9ee')
  for i in range(2):
   u=x+(-1 if i else 1)*186
   d.polygon([(u-14,120),(u+14,120),(u,144)],fill=co)
 middle(d,(768,474),'按 下 出 水',font(34,'sans'),'#667274')
 middle(d,(768,544),'节 约 用 水',font(34,'sans'),'#667274')
 rnd=np.random.default_rng(12768)
 for i in range(1842):
  x=int(rnd.uniform(18,1517));y=int(944-848*rnd.random()**5)
  r=rnd.uniform(.6,4.2)
  d.ellipse((x-r,y-r,x+r,y+1.68*r),fill='#c5c6c2',outline='#eff0e4')
 a=np.asarray(im).astype('f');a+=rnd.normal(0,3,(958,1536,1))+rnd.normal(0,3,(958,1,1))
 im=Image.fromarray(a.clip(0,255).astype('uint8'))
 face=save(s,'waterface',im,rough=.32,metal=.30)
 s.panel((-.124,-.1121,.873),.591,.392,face)
 for i in [-1,1]:
  for j in [-1,1]:
   x=-.124+.28*i;z=.874+.168*j
   s.rod((x,-.116,z),(x,-.112,z),.0046,'chrome',n=10)
   s.box((x,-.1161,z),(.006,.0008,.0009),'lead',rot=(0,.19*i,0),detail=1)

def soap_studio(s):
 # Drain grid, seams in the stainless laminate, water trap and rim.
 for i in (-1,1):
  s.box((i*.345,0,.781),(.007,.415,.004),'steel',bevel=.002)
  s.box((0,i*.203,.782),(.683,.007,.006),'steel',bevel=.002)
 for n in [12,7,1]:
  for j in range(n):
   a=2*pi*j/n
   x=.0021*n*cos(a);y=.0021*n*sin(a)
   s.rod((x,y,.781),(x,y,.7814),.003,'charcoal',n=9,detail=1)
 s.torus((0,0,.781),.035,.0018,'chrome',n=28,m=6)
 s.rod((-.12,.248,.821),(-.12,.248,.835),.033,'chrome',n=22)
 s.rod((-.12,.248,.834),(-.12,.248,.913),.021,'chrome',n=20)
 for i,co in zip([1,-1],['railBlue','maroon']):
  x=-.12+i*.065
  s.rod((x,.24,.884),(x,.24,.929),.015,'chrome',n=18)
  s.rod((x,.24,.924),(x,.24,.928),.0154,co,n=18)
  s.box((x+i*.018,.24,.935),(.071,.026,.012),'chrome',bevel=.004)
