"""Small hand-made details in the gate lodge."""
from math import pi, sin, cos
import calendar
from random import Random
from PIL import Image,ImageDraw
import graphics as g

def calendar_sheet(s):
 w,h=600,868
 im=Image.new('RGB',(w,h),'#fffaf0');d=ImageDraw.Draw(im)
 d.rectangle((0,0,w,316),'#d0dee0')
 d.ellipse((426,35,519,128),'#f4ca9d')
 rng=Random(15160)
 for i,c in enumerate(('#96acb1','#799c9c','#446e76')):
  v=[(j,116+43*i+35*sin(j/70+i*4)+rng.uniform(-9,9)) for j in range(0,619,15)]
  d.polygon([(0,308)]+v+[(619,310)],fill=c)
 d.rectangle((0,254,600,319),'#b6c5ba')
 for j in range(73):
  x=rng.randrange(w);y=rng.randrange(256,313)
  d.line((x,y,x+rng.randint(4,45),y),'#d0d4c7',2)
 for i in range(6):
  x=i*106-9
  d.arc((x,236,x+109,299),180,360,'#ede6cb',10)
  for j in range(4):
   d.line((x+j*27,215,x+j*27,239),'#e2dac4',6)
  d.line((x,235,x+107,235),'#ddd5c0',9)
  d.line((x,219,x+107,219),'#dfdac1',3)
 g.spaced(d,116,76,'洛水春晓',34,'#304e5b','brush',39)
 g.middle(d,(116,395),'05',g.font(89,'number'),'#b0252c')
 g.middle(d,(278,382),'二〇二五',g.font(28,'serif'),'#3a525d')
 g.middle(d,(278,420),'乙 巳 · 五 月',g.font(22),'#98724e')
 g.middle(d,(474,402),'立夏  ｜  小满',g.font(23),'#715042')
 d.rectangle((26,464,574,504),'#a2292a')
 for i,t in enumerate('一二三四五六日'):
  g.middle(d,(66+i*78,484),t,g.font(24),'#f7f3e6')
 for j,week in enumerate(calendar.monthcalendar(2025,5)):
  for i,k in enumerate(week):
   if k:g.middle(d,(66+i*78,543+j*62),str(k),g.font(33,'number'),'#ab2a2d' if i>4 else '#2c4449')
 d.line((26,831,574,831),'#b03430',2)
 return g.save(s,'lodge_calendar',im,.875)
def duty(s):
 # Calendar, a two-pin socket strip, a lamp switch and a small hand-thrown flowerpot.
 with s.group((7.028,1.291,1.742),-pi/2):
  s.box((0,-.008,0),(.401,.011,.579),'paper',bevel=.003)
  s.panel((0,-.014,0),.401,.579,calendar_sheet(s))
  s.rod((-.206,-.014,.287),(.206,-.014,.287),.007,'maroon')
  for sg in (-1,1):
   s.rod((sg*.102,-.014,.291),(0,-.021,.357),.0019,'rope',n=6)
  s.rod((0,0,.357),(0,-.028,.357),.005,'steel',n=8)
  s.box((.18,-.013,-.625),(.19,.025,.089),'sash',bevel=.008)
  for i in (-1,1):
   for j in (-1,1):s.box((.18+.044*i+.009*j,-.027,-.621),(.003,.003,.013),'coal')
 with s.group((4.053,2.69,1.18),pi/2):
  s.box((0,-.015,0),(.09,.028,.089),'pearl',bevel=.006)
  with s.actor('lodgeSwitch','toggle',(0,-.029,.002),link='lodge',mode='light',label='值班室灯',on=True):
   s.box((0,0,0),(.067,.018,.057),'sash',bevel=.004,rot=(.198,0,0))
   s.box((0,-.009,-.013),(.024,.002,.003),'tinyLed',detail=1)
 with s.group((4.473,.897,.872)):
  s.rod((0,0,0),(0,0,.019),.109,'maroon',n=22)
  s.rod((0,0,.012),(0,0,.147),.076,'clayPot',r2=.108,n=30)
  s.torus((0,0,.141),.108,.007,'clayPot',n=30,m=5)
  s.rod((0,0,.143),(0,0,.145),.099,'dirt',n=24)
  rng=Random(26272)
  for j in range(45):
   a=pi*2*j*.382; l=rng.uniform(.151,.32);f=rng.uniform(.08,.244);dx=cos(a);dy=sin(a)
   v=[];uv=[];faces=[]
   for k in range(10):
    t=k/9;w=.0107*(sin(pi*t)**.62+.044)
    for u in (-1,0,1):
     r=.011+l*t*.75
     v.append((r*dx-w*u*dy,r*dy+w*u*dx,.145+f*sin(t*(2.04+f*5.7))+w*(1-abs(u))*.39))
     uv.append((.5+u*.5,t))
     i=len(v)-1
     if k and u!=-1:faces.append((i-4,i-3,i,i-1))
   s.mesh(v,faces,('#467443','#72963d','#32653e','#649244')[j%4],uv,smooth=True)
