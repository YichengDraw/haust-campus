"""The willow avenue entrance. Metres. Local origin is the centreline of the threshold."""
from math import ceil
from scene import *
from architecture import between,slab,leaf
import graphics as g
from math import pi,sqrt,sin,cos,atan2
from random import Random
from PIL import Image,ImageDraw

def accordion(s):
 # The vertical supports travel at successively higher speeds. A pair of crossed
 # rails in each bay pivots about its centre. The guide wheels run over the seam.
 origin=-4.40;length=5.95;intervals=16;step=length/intervals
 s.box((-1.312,-.01,.003),(6.31,.041,.006),'steel',bevel=.002)
 for x in [-4.28+i*.41 for i in range(15)]:
  s.rod((x,0,.001),(x,0,.010),.009,'galv',n=8,detail=1)
 with s.actor('concertina','foldgate',(origin,0,0),span=length,value=.772,steps=intervals,minimum=.353,label='伸缩校门',duration=3.15,role='gate'):
  for j in range(intervals+1):
   x=j*step
   for sg in (-1,1):
    s.rod((x,sg*.124,.107),(x,sg*.124,1.362),.019,'railSatin',n=12)
    s.rod((x,sg*.124,.128),(x,sg*.124,.183),.026,'darkSteel',n=10)
    s.ball((x,sg*.124,1.38),.028,'alum',n=12)
    for z in (.23,.444,1.078,1.234):
     s.rod((x,.121*sg,z),(x,.168*sg,z),.017,'steel',n=7,detail=1)
    s.rod((x,sg*.136,.064),(x,sg*.176,.064),.061,'rubber',n=16)
    s.rod((x,sg*.175,.064),(x,sg*.182,.064),.024,'alum',n=12)
   s.rod((x,-.123,1.362),(x,.123,1.362),.019,'railSatin')
   s.box((x,0,.139),(.071,.32,.068),'alum',bevel=.007)
   if j+2<=intervals:
    for side in (-1,1):
     for dz in (-1,1):
      y=side*(.159+dz*.013)
      a=(x,y,.758-.487*dz);b=(x+step*2,y,.758+.487*dz)
      s.box(times(plus(a,b),.5),(.041,.023,norm(minus(b,a))+.031),'railSatin',rot=(0,atan2(step*2,dz*.974),0),bevel=.004)
     s.rod((x+step,side*.17,.758),(x+step,side*.193,.758),.018,'darkSteel',n=8,detail=1)
  with s.group((length,0,0)):
   s.box((0,0,.739),(.379,.405,1.302),'gateChrome',bevel=.034)
   for side in (-1,1):
    s.box((0,side*.211,.949),(.343,.023,.595),'coal',bevel=.008)
    s.box((0,side*.222,.741),(.357,.011,.052),'lead')
    s.box((0,side*.219,.554),(.358,.009,.078),'maroon')
    for i in range(28):
     u=TAU*i/28
     s.ball((.129*cos(u),side*.232,1.072+.129*sin(u)),.009,'redLed',n=7,detail=1)
    s.torus((0,side*.227,1.072),.135,.0065,'coral',rot=(pi/2,0,0),n=34,m=5)
    for i in range(6):
     s.box((0,side*.211,.21+.052*i),(.353,.012,.038),'gateChrome',bevel=.007)
     for j in range(-3,4):s.ball((j*.046,side*.216,.21+.052*i),(.009,.004,.009),'railSatin',n=8,detail=1)
    for sign in (-1,1):
     s.rod((.144*sign,.17*side,.078),(.144*sign,.253*side,.078),.073,'rubber',n=16)
   s.rod((0,0,1.384),(0,0,1.451),.067,'charcoal')
   s.rod((0,0,1.45),(0,0,1.54),.054,'redLed',n=14)
   s.rod((0,0,1.539),(0,0,1.61),.048,'railBlue',n=14,r2=.044)
   s.ball((0,0,1.606),(.044,.044,.018),'railBlue',n=12)
   s.box((0,0,.123),(.438,.531,.071),'darkSteel',bevel=.011)
  s.collider(((length+.231)/2,0,.74),(length+.231,.356,1.48),surface='gate')
def banner(s):
 # A slight dip between fastenings and a scalloped edge.
 mat=g.label(s,'semester','新的学期、新的目标、新的发展',fg='#fff6ed',bg='#c31c2b',w=2048,h=256,size=121,style='bold',twoside=True)
 vv=[];uv=[];ff=[]
 for j in range(9):
  for i in range(65):
   u=i/64;v=j/8
   a=u*2*pi
   vv.append((-2.079+4.171*u,1.47+.049*sin(a*2+.6*v)+.017*sin(a*6.4+v),2.069+.469*v-.052*sin(pi*u)+.012*sin(3*a+v)))
   uv.append((u,v))
   if j and i:
    n=j*65+i;ff.append((n-66,n-65,n,n-1))
 s.mesh(vv,ff,mat,uv,smooth=True)
 for z in (2.07,2.54):
  s.rod((-4.39,.14,z+.19),(-2.079,1.47,z),.0046,'rope')
  s.rod((2.04,1.47,z),(2.14,.19,z+.04),.0046,'rope')
  for x in (-2.051,2.04):s.torus((x,1.424,z+(.032 if z<2.3 else -.026)),.011,.0032,'alum',rot=(pi/2,0,0),n=10,m=5,detail=1)
def bars(s,a,b,z,h,brushed='steel',gap=.139):
 delta=minus(b,a);l=norm(delta);n=ceil(l/gap)
 for t in [z+.048,z+h]:
  s.rod((a[0],a[1],t),(b[0],b[1],t),.022,brushed,n=9)
 for i in range(n+1):
  x,y,_=plus(a,times(delta,i/n))
  s.rod((x,y,z+.015),(x,y,z+h),.011 if i not in (0,n) else .019,brushed,n=7)
def plaque(s):
 s.box((2.071,.00,1.366),(.604,.53,2.732),'blackStone',bevel=.014,hit='stone')
 s.box((2.071,0,2.739),(.611,.542,.029),'signGray',bevel=.008)
 s.box((2.071,-.282,1.347),(.346,.032,2.135),'railSatin',bevel=.007)
 s.box((2.071,-.302,1.347),(.315,.012,2.093),'paper',bevel=.003)
 mat=g.label(s,'identity','河南科技大学附属小学',fg='#121620',bg='#f3f2f3',w=340,h=2124,size=191,style='brush',vert=True)
 s.panel((2.071,-.309,1.345),.313,2.09,mat)
 for sign in (-1,1):
  x=2.071+sign*.087
  s.rod((x,-.295,2.392),(2.071,-.289,2.458),.006,'lead',n=6)
  for z in (.318,2.379):
   s.rod((x,-.299,z),(x,-.311,z),.008,'steel',n=7)
 bars(s,(2.377,-.11,0),(3.76,-.11,0),.095,1.63,'alum',.129)
 bars(s,(3.764,-.11,0),(3.764,.81,0),.095,1.63,'alum')
 s.collider((3.06,-.12,.83),(1.382,.062,1.72),surface='rail')
 for x in (2.42,3.08,3.736):
  s.rod((x,-.171,.074),(x,-.05,.074),.058,'rubber',n=12)
  s.rod((x,-.11,.082),(x,-.11,.314),.021,'steel')
 s.box((-4.566,0,1.335),(.377,.386,2.67),'guardTile',bevel=.009,hit='stone')
 s.box((-4.566,0,2.688),(.404,.418,.056),'coping',bevel=.008)
def glazing(s,center,width,z0,z1,rz=0,pane='glass',sections=3):
 with s.group((*center,z0),rz):
  h=z1-z0
  s.box((0,0,h*.5),(width,.012,h),pane,hit='glass')
  for z in (.025,.68*h,h-.025):
   s.box((0,-.014,z),(width,.073,.055),'alum',bevel=.004)
  for i in range(sections+1):
   s.box((width*(i/sections-.5),-.017,h/2),(.057,.078,h),'alum',bevel=.003)
  s.box((0,0,-.047),(width+.132,.316,.094),'sill',bevel=.009)
def kettle(s,p):
 with s.group(p):
  s.rod((0,0,.01),(0,0,.227),.092,'steel',r2=.075,n=24)
  s.rod((0,0,.005),(0,0,.029),.094,'charcoal',n=18)
  s.rod((0,0,.22),(0,0,.231),.078,'lead')
  s.ball((0,0,.243),(.034,.032,.026),'rubber')
  s.path([(.052,0,.211),(.114,0,.201),(.145,0,.159),(.116,0,.067),(.078,0,.046)],.014,'charcoal')
  s.rod((-.061,0,.151),(-.132,0,.219),.034,'alum',r2=.024,n=16)
def booth(s):
 # Small reception room suggested by the white-tiled canopy. Interior is interpretive.
 x0,x1,y0,y1=3.89,7.18,.422,4.46;z=.102;h=3.05
 slab(s,x0,x1,y0,y1,z,'floorWhite',True)
 slab(s,x0-.628,x1+.19,-.132,y1+.21,3.245,'tileRoof')
 def bw(a,b,c,d,e,f,mat='guardTile'):
  between(s,a,b,c,d,e,f,mat,hit='stone',bevel=.003)
 bw(x1-.15,x1,y0,y1,z,h)
 bw(x0,x1-.15,y1-.16,y1,z,h)
 for a,b in [(x0,4.301),(6.598,x1-.15)]:bw(a,b,y0,y0+.16,z,h)
 for a,b in [(z,1.027),(2.535,h)]:bw(4.301,6.598,y0,y0+.16,a,b)
 glazing(s,(5.4495,y0+.095),2.297,1.027,2.535)
 for a,b in [(y0+.16,.985),(2.51,2.875),(3.88,y1-.16)]:bw(x0,x0+.16,a,b,z,h)
 for a,b in [(z,1.051),(2.503,h)]:bw(x0,x0+.16,.985,2.51,a,b)
 glazing(s,(x0+.076,1.7475),1.525,1.051,2.503,-pi/2,sections=2)
 bw(x0,x0+.16,2.875,3.88,2.265,h)
 for y in (2.895,3.86):
  s.box((x0+.085,y,1.176),(.211,.043,2.155),'doorRim',hit='door')
 with s.actor('visitorRoom','hinge',(x0+.014,3.819,z+.01),angle=-1.61,label='门房',role='door',open=False):
  leaf(s,.881,2.13,-1,True,'door')
 between(s,3.525,4.05,2.857,3.946,-.01,.059,'stepGray',hit='step')
 for y in (.15,1.81,4.12):
  s.box((3.406,y,1.531),(.202,.197,3.09),'guardTile',hit='stone',bevel=.006)
 for y in (1.40,):
  s.box((3.411,y,4.212),(.182,.162,2.468),'guardTile',bevel=.006)
  s.box((3.999,y,4.212),(.182,.162,2.468),'guardTile',bevel=.006)
  for z0 in (3.92,):
   s.box((3.705,y,z0),(.536,.16,.145),'guardTile')
 for x in (3.41,4.):
  s.box((x,1.40,5.484),(.185,.164,.081),'ivoryTile')
 s.box((3.702,1.40,4.604),(.565,.141,.154),'guardTile')
 for a in [3.271,7.354]:
  s.box((a,2.265,3.357),(.103,4.84,.643),'guardTile')
 s.box((5.31,-.143,3.35),(4.171,.115,.664),'signGray',bevel=.009)
 s.box((5.31,-.143,3.696),(4.21,.145,.034),'coping',bevel=.009)
 s.box((5.31,4.651,3.343),(4.14,.124,.59),'guardTile')
 # Reception furniture, water, incident-free blank visitor register, street-facing planters.
 s.box((5.495,1.082,.838),(2.391,.745,.067),'oak',bevel=.014,hit='wood')
 for u in (4.426,6.57):
  s.box((u,1.082,.448),(.115,.66,.746),'doorWhite',bevel=.009,hit='wood')
 s.box((5.495,.82,.559),(2.113,.043,.496),'maple',bevel=.005)
 kettle(s,(6.354,1.11,.87))
 from waterworks import beaker
 for i in (-1,1):
  beaker(s,'guest_cup'+str(i),(5.963+.088*i,1.17,.921),'maroon' if i==-1 else 'enameledBlue',.48+i*1.36)
 from daily import duty
 duty(s)
 s.box((5.102,1.188,.886),(.305,.215,.031),'maroon',rz=.135,bevel=.006)
 s.box((5.102,1.188,.903),(.294,.208,.009),'paper',rz=.135,bevel=.002)
 for a in range(7):s.box((5.11,1.134+a*.016,.909),(.248,.0015,.001),'lead',rz=.135,detail=1)
 s.rod((5.21,1.11,.914),(5.13,1.215,.914),.005,'railBlue',n=8)
 for x in (5.15,5.85):
  s.box((x,1.947,.524),(.416,.417,.051),'oak',bevel=.022,hit='wood')
  for i in (-1,1):
   for j in (-1,1):
    s.rod((x+.19*i,1.947+.19*j,.102),(x+.174*i,1.947+.174*j,.543 if j==-1 else .978),.017,'steel')
  s.box((x,2.123,.894),(.426,.033,.164),'oak',bevel=.017)
 s.box((6.705,3.028,1.052),(.47,1.708,1.9),'doorRim',hit='wood',bevel=.01)
 for j in range(4):
  y=2.391+j*.423
  s.box((6.466,y,1.052),(.026,.411,1.823),'sash',bevel=.003)
  for u in range(5):
   s.box((6.45,y,1.754+.036*u),(.012,.186,.012),'lead')
  s.box((6.437,y+.158,1.157),(.022,.017,.148),'railSatin',bevel=.003)
  s.box((6.439,y,1.643),(.008,.131,.056),'paper')
 cal=g.label(s,'booth','值 班 室',fg='#1b3d5c',bg='#f3f2ea',w=520,h=177,size=92,style='kai',border=True)
 s.panel((x0-.0065,3.381,2.542),.49,.167,cal,-pi/2)
 s.box((5.461,2.49,3.012),(1.165,.285,.061),'white',bevel=.014)
 with s.actor('lodgeLamp','toggle',(5.461,2.49,2.979),link='lodge',mode='light',label='值班室灯',on=True):
  s.box((0,0,0),(1.088,.25,.038),'bulb',bevel=.012)
 s.light('AREA',(5.46,2.48,2.94),size=1.06,power=13,color=(1,.89,.76))
 s.anchor('reception','门房',(4.48,3.48,1.682),(5.59,1.35,1.17),category='entry',floor=1)
def gate(s):
 with s.section('entrance',namespace=''):
  import retrofit
  plaque(s);accordion(s);booth(s);banner(s);retrofit.gateaccents(s)
  s.anchor('gate','校门',(.11,-7.27,1.59),(0.,15.,1.81),category='entry')
  s.camera('gate',(.075,-7.13,1.589),(.016,20.,1.826),31.5,aspect=1.,sky='overcast',ev=1.72)
  s.camera('return',(.01,-6.83,1.59),(.12,17.,2.15),24,sky='day',ev=1.75)
  s.camera('open',(.0,-7.66,1.565),(.0,18.,3.02),27,sky='overcast',ev=1.3)
  s.camera('name',(1.0,-2.41,1.567),(2.04,.09,1.403),29,aspect=.75,aperture=3.7,sky='day',ev=1.43)
