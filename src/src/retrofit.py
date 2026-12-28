"""Observed classroom and entrance details, authored in local room coordinates."""
from scene import *
from math import cos,sin,pi
from rooms import W,FR,BK,C,A,B,BASE,PITCH
from random import Random
import graphics as gfx

def finishes(s):
 def waxed(tag,tint,gain):
  s.mat(tag,tint,.32,tex='assets/masonry/worn.jpg',normal='assets/masonry/worn_n.jpg',scale=4.44,world=True,
   roughMap='assets/masonry/worn_r.jpg',roughGain=gain*.845,nStrength=.547,clearcoat=.19)
 waxed('waxOld','#746a60',.928)
 waxed('waxLight','#a19788',.95)
 s.mat('entryRoad','#bcb7b1',.64,tex='assets/masonry/apron.jpg',normal='assets/masonry/apron_n.jpg',scale=(5.4,10.62),world=False,roughMap='assets/masonry/apron_r.jpg',nStrength=.705)
 s.mat('etched','#b9cac7',.26,tex='assets/masonry/etched.jpg',normal='assets/masonry/etched_n.jpg',scale=(.525,.51),nStrength=1.27,alpha=.826,twoside=True)
 s.mat('whiteDado','#f8f5ed',.275,tex='assets/masonry/square.jpg',normal='assets/masonry/square_n.jpg',scale=(1.5,1.5),world=True,gain=1.03,nStrength=.42)
 s.mat('stains','#ddd8d6',.845,tex='assets/masonry/stain.png',rgba=True,twoside=False)
 s.mat('railSatin','#aaaba8',.103,.987)
 s.mat('gateChrome','#878985',.085,.982)
 s.mat('acPlastic','#e1e2de',.31,.06,clearcoat=.056)
 s.mat('acOff','#b6bab9',.51)
 s.mat('acBlue','#24435b',.31,.2)
 s.mat('tinyLed','#99ffba',.23,emit=.75)
 s.mat('cable','#434340',.47)
 s.mat('paintStipple','#c8c4bd',.55)
 s.mat('sinkStone','#6a6a67',.59,tex='cc/terrazzo_tiles/Diffuse.jpg',normal='cc/terrazzo_tiles/nor_gl.jpg',scale=1.32,world=True,gain=2.35)
 s.mat('balconyChrome','#c8ccca',.226,.92)
 s.mat('miniBlack','#151c1c',.44,.38)
 s.mat('littleRed','#8f1a13',.32,.1)
 s.mat('chalkPlastic','#ede6d9',.43)
 # White trim against the photograph's slightly faded, chalk-scrubbed blue lower walls.
 s.mats['blueWall'].update(color='#3d91b8',rough=.513)
 s.mats['blueCorridor'].update(color='#3893bf',rough=.524)

def floral_leaf(part,b,h):
 part(0,b*.5,.524,.049,b,1.048,'door')
 part(0,b*.5,h-.045,.049,b,.09,'door')
 for y in (.044,b-.044):part(0,y,1.508,.049,.088,.932,'door')
 part(0,b*.5,1.512,.015,b-.163,.946,'etched')
 for sign in (-1,1):
  x=.025*sign
  for j in (-1,1):
   y=b*.5+j*.205
   part(x,y,.545,.009,.367,.792,'doorInset')
   part(x*1.12,y,.545,.008,.316,.731,'doorRim')
   part(x*1.18,y,.545,.007,.29,.704,'door')
   part(x,y,1.522+j*.454,.011,b-.166,.024,'doorRim')
   part(x,b*.5+j*(b*.5-.097),1.515,.011,.023,.916,'doorRim')
  for j in range(4):part(x,b*.5,.094+j*.026,.01,.315,.011,'doorRim',.002,1)
def class_ac(s,room):
 # The July classroom reference shows a unit near the outer windows at each end.
 d=room['d']
 for end in [0,1]:
  with s.group((.812,d if end else 0,2.478),0 if end else pi):
   s.box((0,-.028,0),(1.114,.047,.301),'acOff',bevel=.017)
   s.box((0,-.127,0),(1.094,.197,.322),'acPlastic',bevel=.046)
   s.box((0,-.199,-.006),(1.021,.046,.248),'doorWhite',bevel=.016)
   s.box((0,-.21,.037),(1.047,.056,.198),'acPlastic',bevel=.023)
   s.box((-.021,-.222,-.1),(.907,.027,.071),'miniBlack',bevel=.012)
   for i in range(14):
    s.box((-.409+.059*i,-.237,-.105),(.007,.022,.05),'acOff',rot=(0,0,.212),detail=1)
   s.box((-.021,-.231,-.128),(.907,.058,.016),'chalkPlastic',bevel=.004,rot=(-.407,0,0))
   s.box((.037,-.24,.029),(.085,.006,.016),'acOff',bevel=.001,detail=1)
   s.box((.396,-.239,-.011),(.046,.006,.021),'acBlue',bevel=.002)
   for i in range(4):s.box((.391+i*.008,-.242,-.011),(.003,.003,.007),'tinyLed',detail=1)
   for j in range(7):s.box((0,-.064-j*.016,.161),(.863,.008,.004),'acOff',detail=1)
   sg=-1 if end else 1
   s.path([(.48*sg,-.076,.027),(.590*sg,-.074,.012),(.651*sg,-.064,-.043),(.71*sg,-.055,-.079),(.963*sg,-.053,-.119)],.041,'pvc',n=11)
   s.path([(.52*sg,-.067,-.097),(.622*sg,-.059,-.201),(.684*sg,-.056,-.26),(.712*sg,-.057,-.258),(.727*sg,-.059,-.191),(.697*sg,-.049,-.126)],.011,'pvc',n=7)
   s.rod((.638*sg,-.019,-.171),(.638*sg,-.019,.924),.013,'doorRim',n=8)
   s.box((.628*sg,-.021,-.13),(.103,.047,.105),'chalkPlastic',bevel=.006)
   s.box((.648*sg,-.051,-.133),(.033,.015,.038),'doorRim',bevel=.005)
   for h in (-.109,.14,.66):
    s.box((.637*sg,-.025,h),(.049,.023,.024),'acOff',detail=1)
   for i in range(2):
    x=-.064+.048*i
    s.rod((sg*x,-.044,.169),(sg*x,-.044,.953),.011,'putty',n=8,detail=1)
def mural(s):
 # A staggered pair of rows on the blank tiled return, as in the yard activity photograph.
 for side in [-1,1]:
  x=side*(C-.057)
  for i in range(7):
   mid=49.037+.882*i
   for j in (0,1):
    if i in (0,6) and j:continue
    ix=(i*2+j+(5 if side>0 else 0))%12
    w,h=(.496,.328) if i in (0,1,6) else (.346,.478)
    y=mid+(.058 if j else -.068)
    z=(2.392 if j else 1.763) if i not in (0,6) else 2.046
    co=('#ebe5cb','#d7d1b2','#dae4d5','#cdc398')[(i+3*j)%4]
    with s.group((x,y,z),-side*pi/2):
     s.box((0,0,0),(w+.013,.014,h+.013),co,bevel=.005)
     pic=s.mat('courtyardprint'+str(ix),'#d9dac9',.67,tex=f'assets/hall/work_{ix:02}.jpg')
     s.panel((0,-.0074,.015),w-.018,min(.675*w,h-.034),pic)
     for u in [-1,1]:
      for v in [-1,1]:s.ball((u*(w*.5-.012),-.008,v*(h*.5-.012)),.005,'alum',n=7,detail=1)
     if h>w:
      for t in range(3):s.box((0,-.0077,-.143-t*.019),(.236-.043*t,.0008,.005),'ironGray',detail=1)
 for sg in [-1,1]:
  # Continuous low cement skirt and aging on the rain-facing return.
  s.box((sg*(C-.08),(FR+A)/2,.146),(.235,A-FR,.302),'terrazzoGray',hit='stone')
  s.box((sg*(C-.086),(FR+A)/2,.310),(.276,A-FR,.033),'tileTrim',bevel=.005)
  with s.group((sg*(C-.044),51.47,1.0),-sg*pi/2):
   for j in range(2):s.panel((-1.87+3.81*j,-.0015,.02),3.79,1.385,'stains',rot=(pi,0,0),detail=1)
 for i in range(8):
  s.panel(((i-3.5)*3.15,A-.1885,BASE+PITCH+.828),3.133,.555,'stains',detail=1)
 # Amply spaced white columns and a thin rain-darkened bottom edge.
 for i in range(9):
  x=-C+i*3.15
  s.panel((x,A-.1994,BASE+.332),.319,.481,'stains',rot=(0,pi,0),detail=1)

def gateaccents(s):
 # Pole and two shallow drapes visible in the upper silhouette of the archive gate image.
 for x,y in [(-5.676,-.152),(8.89,.01)]:
  s.rod((x,y,0),(x,y,7.41),.073,'lead',r2=.055,n=12,hit='metal')
  s.box((x,y,7.18),(.11,.76,.076),'galv')
 for j in range(1):
  points=[]
  for k in range(30):
   t=k/29
   points.append((-5.676+14.566*t,-.152+.162*t+.396*j,7.214-.75*4*t*(1-t)))
  s.path(points,.016 if j else .011,'cable',n=6)
 # Hinges and a thin threshold strip on the fixed section of railing.
 for z in (.221,1.45):
  s.rod((2.414,-.106,z),(2.414,-.106,z+.131),.032,'darkSteel')
  s.box((2.388,-.108,z+.062),(.084,.088,.043),'alum',bevel=.004)
 s.box((3.066,-.117,.022),(1.35,.092,.028),'steel',bevel=.004)
 for sg in (-1,1):
  s.box((2.072+sg*.291,-.26,.062),(.013,.021,.114),'signGray',bevel=.003)
 for i in range(5):
  s.rod((1.98+i*.045,-.32,2.434),(2.061+i*.004,-.304,2.492),.0018,'darkSteel',n=5,detail=1)
 # Utility chair next to the booth and ceramic cleaning pail behind the side railing.
 s.rod((3.05,.203,.084),(3.05,.203,.482),.138,'railBlue',r2=.165,n=20)
 s.rod((3.05,.203,.474),(3.05,.203,.503),.174,'sash',n=20)
 s.rod((3.05,.203,.503),(3.05,.203,.506),.154,'lead',n=20)
 s.path([(3.05+.171*cos(t*pi/14),.202,.472+.17*sin(t*pi/14)) for t in range(15)],.0065,'chrome',n=6)
 s.collider((3.05,.203,.307),(.342,.342,.411),surface='metal')
 with s.group((3.47,.632,.009),.197):
  for y in (-.166,.166):
   for x in (-.212,.212):s.rod((x,y,0),(x*.914,y,.94 if y>0 else .46),.017,'darkSteel',n=8)
  s.box((0,0,.462),(.433,.419,.045),'oak',bevel=.011,hit='wood')
  for k in range(2):s.box((0,.169,.741+.115*k),(.392,.025,.102),'oak',bevel=.008,hit='wood')
