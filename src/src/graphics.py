"""Original on-site graphic design, wayfinding and schoolwork graphics. No pasted photographs."""
from pathlib import Path
from functools import lru_cache
import random,math,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scene import ASSETS,ROOT
from math import sin,cos,pi

INK='#1b313e'
RED='#b8242e'
BLUE='#1f658c'
CREAM='#f7f6ed'
DIR=ASSETS/'graphics'
def _path(name):
 DIR.mkdir(parents=True,exist_ok=True)
 return DIR/(name+'.png')
@lru_cache(None)
def font(size,style='sans'):
 common='/usr/share/fonts/opentype/noto/Noto'
 files={'sans':(common+'SansCJK-Regular.ttc',2),'bold':(common+'SansCJK-Bold.ttc',2),
 'serif':(common+'SerifCJK-Bold.ttc',2),'brush':(str(ROOT/'cc'/'MaShanZheng.ttf'),0),
 'kai':('/usr/share/fonts/truetype/arphic-gkai00mp/gkai00mp.ttf',0),
 'number':('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',0)}
 p,ix=files[style];return ImageFont.truetype(p,int(round(size)),index=ix)
def middle(d,xy,text,ft,fill,**kwargs):
 b=d.textbbox((0,0),text,font=ft)
 d.text((round(xy[0]-(b[0]+b[2])*.5),round(xy[1]-(b[1]+b[3])*.5)),text,fill,font=ft,**kwargs)
def spaced(d,x,y,text,size,fill,style='bold',pitch=None):
 for i,c in enumerate(text):
  middle(d,(x+(i-(len(text)-1)/2)*(pitch or size),y),c,font(size,style),fill)
def vertical(d,x,y,text,size,fill,style='brush',pitch=None):
 for i,c in enumerate(text):
  middle(d,(x,y+(i-(len(text)-1)/2)*(pitch or size)),c,font(size,style),fill)
def save(s,id,im,rough=.56,cutout=False,**kwargs):
 file=_path(id)
 if not file.exists() or os.environ.get('REFRESH_SIGNS'):
  im.save(file,compress_level=3)
 if cutout:kwargs['cutoff']=kwargs.get('cutoff',.38)
 return s.mat('sign_'+id,'#ffffff',rough,tex=file,**kwargs)
def label(s,id,text,fg=INK,bg=CREAM,w=1024,h=256,size=None,style='bold',stroke=0,vert=False,border=False,**kw):
 mid='sign_'+id
 if mid in s.mats:return mid
 img=Image.new('RGBA' if bg is None else 'RGB',(w,h),bg or (0,0,0,0))
 d=ImageDraw.Draw(img)
 if border:
  d.rounded_rectangle((6,6,w-7,h-7),radius=9,outline=fg,width=max(3,min(w,h)//50))
 if vert:
  size=size or min(.78*w,h/(len(text)+.6))
  vertical(d,w*.5,h*.5,text,size,fg,style,h/(len(text)+1.))
 else:
  size=size or min(.72*h,w/(len(text)+.75))
  spaced(d,w*.5,h*.5,text,size,fg,style,min(size*1.24,w/(len(text)+.25)))
 return save(s,id,img,cutout=(bg is None),**kw)
def placard(s,room):
 id=room['id'];name=room['name']
 im=Image.new('RGB',(672,240),'#f4f4ec');d=ImageDraw.Draw(im)
 d.rectangle((0,0,667,234),outline='#165a82',width=6)
 d.rectangle((0,0,154,240),fill='#1e6185')
 middle(d,(77,96),id,font(62,'number'),'white')
 middle(d,(77,159),'西 苑',font(28,'sans'),'#d8eef6')
 spaced(d,407,121,name,min(84,461/len(name)),'#1c3443',pitch=min(97,465/len(name)))
 return save(s,'door_'+id,im,.38)
def board(s,k):
 id='work'+str(k)
 if 'sign_'+id in s.mats:return 'sign_'+id
 rng=random.Random(k+386)
 palettes=[('#237065','#d0844a','#e9eed9'),('#2e6078','#e5874c','#e8edee'),('#ba4432','#32677c','#fff2da'),('#3e5a8d','#cc7649','#e2edf7')]
 a,b,base=palettes[k%4];title=['春天的校园','我们爱科学','走进古都洛阳','一周阅读角','绿荫下的观察','我的小发明','洛河的四季','校园运动会'][k%8]
 im=Image.new('RGB',(1120,740),base);d=ImageDraw.Draw(im)
 d.rectangle((18,17,1102,721),outline=a,width=4)
 d.rectangle((36,34,1084,147),fill=a)
 spaced(d,555,90,title,69,CREAM,'brush',85)
 captions=['种子的旅行','叶脉拓印','看云识天气','校园拾趣','小小观察员','我的家乡','读书笔记','课间十分钟','夏日长卷','来自春天的信','一封家书','科学日记']
 for i in range(3):
  x=63+344*i;y=181
  d.rectangle((x+5,y+5,x+306,y+501),fill='#b7b4a5')
  d.rectangle((x,y,x+300,y+495),fill='#fffdf6')
  d.ellipse((x+144,y+6,x+157,y+19),b)
  middle(d,(x+150,y+65),captions[(k*3+i)%len(captions)],font(32,'kai'),a)
  d.rectangle((x+24,y+108,x+276,y+291),fill='#b3d9e2')
  d.ellipse((x+198,y+125,x+235,y+162),fill='#ffcc66')
  for j in range(4):
   dx=65*j+rng.uniform(4,28);dy=rng.uniform(128,208)
   d.polygon([(x+24,y+291),(x+dx+20,y+dy),(x+276,y+291)],fill=rng.choice(['#85b086','#409782','#6ba58e','#91b992']))
  if (i+k)%2:
   d.rectangle((x+85,y+226,x+192,y+282),fill='#eed3a3')
   d.polygon([(x+70,y+228),(x+135,y+177),(x+207,y+228)],fill='#c56b42')
   d.rectangle((x+118,y+248,x+148,y+282),fill='#834c38')
  else:
   d.rectangle((x+116,y+162,x+126,y+286),fill='#774831')
   for u,v in [(114,163),(116,195),(146,196),(92,189)]:
    d.ellipse((x+u-28,y+v-32,x+u+28,y+v+32),fill='#477d49')
  f=font(20,'kai')
  text=['清晨推开教室的窗，阳光落在','树梢上。经过操场时，我听见','叶子沙沙作响。一天的故事，','从这里开始。'] if i==0 else ['小小的实验里也有许多惊喜。','我们看一看，画一画，再记下','每一天的变化，终于弄懂了它','长大的秘密。'] if i==1 else ['我把喜欢的颜色放进画里，有','天空的蓝，树叶的绿，还有一','点明亮的红。你在我们的校园','里也能找到它。']
  for j,line in enumerate(text):d.text((x+22,y+315+j*35),line,fill='#465463',font=f)
 return save(s,id,im)
def flag(s):
 if 'sign_cnflag' in s.mats:return 'sign_cnflag'
 im=Image.new('RGB',(1536,1024),'#e32225');d=ImageDraw.Draw(im)
 def star(x,y,rad,angle):
  pts=[]
  for j in range(10):
   a=angle+j*pi/5;t=rad*(.381966 if j%2 else 1)
   pts.append(((x+cos(a)*t)*51.2,(y+sin(a)*t)*51.2))
  d.polygon(pts,fill='#ffdf43')
 star(5,5,3,-pi/2)
 for x,y in [(10,2),(12,4),(12,7),(10,9)]:star(x,y,1,math.atan2(5-y,5-x))
 return save(s,'cnflag',im,rough=.87,twoside=True)
def wet_mop(s):
 return label(s,'wet_mop','小心地滑',fg='#312b25',bg='#f7ce48',w=384,h=580,size=77,vert=True)
def panel_phrase(s,id,chars,size=128,style='kai',fg='#ad261c'):
 return label(s,'word_'+id,chars,w=len(chars)*size+16,h=size+16,bg=None,fg=fg,size=size*.92,style=style)
