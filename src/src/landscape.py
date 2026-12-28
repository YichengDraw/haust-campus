"""Willow walk, service court, the long bench, flag plaza and surrounding streets."""
import math
from scene import *
from gate import bars,glazing
from architecture import between,slab,leaf
from botany import build_tree
import graphics as gfx
from math import pi,atan2,hypot,cos,sin,sqrt
from random import Random
import numpy as np

VARIANTS={'willow':(11,135,47),'plane':(12,201,63),'cypress':(13,6),'boxwood':(2,29),
          'rose':(0,3),'peony':(1,2),'mondo':(3,27)}
def plants(s,quality=1):
 lib={};defs={}
 for p in s.plants:
  defs[p['id']]=(p['family'],p['seed'],p['far'])
 for k,(kind,seed,far) in sorted(defs.items()):
  tree=Scene();build_tree(tree,kind,seed,2 if far else quality)
  lib[k]=tree
 return lib
def put(s,rng,kind,x,y,z=0,scale=1,far=False,solid=True,variant=None):
 opts=VARIANTS[kind];idx=rng.randrange(len(opts)) if variant is None else variant%len(opts)
 if far:idx=idx%2
 id=('far_' if far else '')+kind+str(idx)
 if isinstance(scale,Real):
  sx=rng.uniform(.935,1.07)*scale;sy=rng.uniform(.935,1.07)*scale;sz=scale
 else:sx,sy,sz=scale
 s.plant(id,(x,y,z-.015),(sx,sy,sz),rng.uniform(0,TAU),family=kind,seed=opts[idx],far=far)
 if solid and not far:
  r={'willow':.281,'plane':.3,'cypress':.213,'boxwood':.26}.get(kind,0)
  if r>0:
   h=.55 if kind=='boxwood' else (5.28 if kind=='cypress' else 3.67)
   s._hit('c',(x,y,z+h*sz/2),I,(r*(sx+sy)/2,h*sz),'wood')
def foundation(s):
 # Layered surfaces with the court rubber and turf lying just proud of the concrete.
 with s.section('ground',surface='stone'):
  s.box((0,0,-.198),(1450,1450,.30),'dirt')
  s.box((0,0,-.076),(325,354,.114),'street')
  s.box((0,20,-.056),(220,190,.104),'patio')
  # Keep the primary footpath continuous, even as its finish changes.
  s.box((-4.5,33.95,-.04),(87,68,.08),'patio',hit='stone')
  s.box((0,-9.02,-.047),(115,18.04,.094),'street',hit='asphalt')
  s.box((0,-5.3,-.037),(5.4,10.62,.076),'entryRoad')
  between(s,-2.23,2.23,.075,36.91,-.012,.005,'boulevard')
  between(s,-41,37.78,35.02,47.68,-.045,.002,'patio')
  between(s,-12.47,12.47,47.69,54.38,-.009,.003,'patio')
  # Narrow tar joints cast into the entrance walk.
  for j in range(12):
   y=1.475+3.05*j
   s.box((0,y,.0058),(4.44,.009,.0018),'paverJoint')
   for k in (-1,1):
    s.box((2.102*k,y+1.5,.0058),(.007,3.,.002),'paverJoint',detail=1)
  for i in range(15):
   x=-40.5+i*5.42
   s.box((x,41.3,.0028),(.012,12.348,.0019),'tileTrim')
  for i in range(3):
   s.box((-1.51,35.3+4*i,.00285),(78.21,.010,.0019),'tileTrim')
  # A resurfaced patch that feathers irregularly into the aggregate of the street.
  rng=Random(713)
  for sign in (-1,1):
   v=[(sign*2.68,-.034,.0032),(sign*3.78,-.034,.0032),(sign*3.78,-6.0,.0032)]
   for i in range(54):
    y=-5.87+5.809*(i/53)
    x=2.46+.45*sin(y*.9-.183*sign)+.098*sin(4.12*y)+.054*sin(8.4*y)+rng.uniform(-.042,.042)
    v.append((x*sign,y,.0032))
   for i in range(3,len(v)-1):
    a,b=v[i],v[i+1]
    c=(3.78*sign,b[1],b[2]);d=(3.78*sign,a[1],b[2])
    s.mesh((a,d,c,b) if sign>0 else (a,b,c,d),[(0,1,2,3)],'street',uv=[(xx/3.1,yy/3.1) for xx,yy,z in ((a,d,c,b) if sign>0 else (a,b,c,d))])
  # A tree-lined secondary street beyond the low residential blocks.
  for x,span in [(69,24),(-138,16)]:
   s.box((x,10,.001),(span,379,.031),'blacktop')
   for k in (-1,1):
    s.box((x+k*.17,10,.019),(.12,377,.005),'roadMark')
    s.box((x+k*(span/2+1.6),10,.063),(3.20,377,.136),'paver')
    for i in range(-16,19):
     s.box((x+k*span*.25,10+i*10.,.019),(.113,5,.006),'whiteLine')
  s.box((0,-121,-.015),(450,25,.036),'street')
  s.box((0,118,.006),(183,90,.023),'dirt')
  # Nearby courtyard approach is bounded by the façades farther south.
  for x in (-3.09,3.09):
   s.box((x,-11,.034),(.18,10,.074),'stepGray')
  s.collider((0,-16.,1.3),(6.3,.2,2.6),surface='street')
def perimeter_segment(s,a,b,screen=False,height=2.25):
 dx=b[0]-a[0];dy=b[1]-a[1];length=hypot(dx,dy);n=max(1,int(round(length/3.75)))
 with s.group((*a,0),atan2(dy,dx)):
  h=height;hbase=h-.462 if screen else h
  s.box((length*.5,0,hbase*.5),(length,.191,hbase),'weather')
  s.box((length*.5,0,.254),(length,.206,.511),'graypaint')
  s.box((length*.5,0,.073),(length,.221,.15),'tileTrim')
  for j in range(n):
   for sign in (-1,1):
    with s.group(((j+.5)*length/n,sign*.106,.473),-pi/2+sign*pi/2):
     s.panel((0,0,.17),length/n-.264,.88,'stains',rot=(0,pi,0),detail=1)
    if hbase>1.35:
     with s.group(((j+.5)*length/n,sign*.097,hbase-.411),pi if sign>0 else 0):
      s.panel((0,0,0),length/n-.264,.821,'stains',detail=1)
  if screen:
   s.box((length*.5,0,h-.427),(length,.235,.083),'stucco')
   s.box((length*.5,0,h-.046),(length,.216,.096),'stucco')
  s.box((length*.5,0,h+.024),(length,.255,.05),'coping',bevel=.008)
  s.collider((length*.5,0,h*.5),(length,.20,h),surface='stone')
  for j in range(n+1):
   x=j*length/n
   s.box((x,0,h*.5),(.255,.258,h),'sunbleach',bevel=.006)
   s.box((x,0,h+.045),(.301,.306,.091),'coping',bevel=.011)
   s.box((x,0,.169),(.278,.275,.338),'graypaint')
   if screen and j<n:
    m=round((length/n-.244)/.335);u=(length/n-.25)/m
    for i in range(m):
     xc=x+.125+(i+.5)*u
     s.box((xc-u*.5,0,h-.24),(.024,.127,.325),'sunbleach')
     for sg in (-1,1):
      for sh in (-1,1):
       s.box((xc+sg*u*.239,0,h-.239+sh*.077),(hypot(u*.494,.16),.125,.028),'sunbleach',rot=(0,sg*sh*.776,0))
def walls(s):
 with s.section('campus_wall',surface='stone'):
  perimeter_segment(s,(-47.18,.19),(-4.60,.19),True,2.01)
  perimeter_segment(s,(7.16,.19),(37.84,.19),False,2.05)
  perimeter_segment(s,(-47.18,39.4),(-47.18,.19),False,2.28)
  perimeter_segment(s,(-47.18,67.3),(-47.18,39.4),False,2.22)
  perimeter_segment(s,(37.84,.19),(37.84,47.76),False,2.115)
  perimeter_segment(s,(-47.18,67.3),(37.86,67.3),False,.718)
  bars(s,(-47.18,67.3,0),(37.86,67.3,0),.74,1.32,'firPaint',.118)
  s.collider((-4.66,67.3,1.388),(85.04,.142,1.354),surface='metal')
  for j in range(24):s.rod((-47.18+85.04*j/23,67.30,.726),(-47.18+85.04*j/23,67.30,2.079),.029,'firPaint',n=8)
  perimeter_segment(s,(37.86,65.87),(37.86,67.3),False)
  # Short lengths of green mesh beyond both goals and at the court ends.
  for x in (-46.74,-4.31):
   y0=10.70;y1=24.64
   for j in range(6):
    y=y0+j*(y1-y0)/5
    s.rod((x,y,.021),(x,y,3.48),.038,'firPaint',hit='rail')
    s.ball((x,y,3.51),.041,'firPaint',n=8)
   for z in (.18,1.78,3.46):
    s.rod((x,y0,z),(x,y1,z),.029,'firPaint',n=7)
   netgrid(s,(x,y0,.225),y1-y0,3.19,pi/2)
   s.collider((x,(y0+y1)/2,1.735),(.06,y1-y0,3.47),surface='net')
def netgrid(s,p,w,h,rz=0):
 from PIL import Image,ImageDraw
 fn='sign_greenfence'
 if fn not in s.mats:
  im=Image.new('RGBA',(768,768),(35,75,59,0));dr=ImageDraw.Draw(im)
  for i in range(-18,33):
   for sg in (-1,1):dr.line((i*48,0,i*48+sg*768,768),fill=(50,83,70,255),width=2)
  g=gfx.save(s,'greenfence',im,cutout=True,twoside=True)
 with s.group(p,rz):
  s.mesh([(0,0,0),(w,0,0),(w,0,h),(0,0,h)],[(0,1,2,3)],fn,[(0,0),(w/1.39,0),(w/1.39,h/1.39),(0,h/1.39)])
def bench(s,p,angle,style=0):
 with s.group(p,angle):
  length=1.82 if style==0 else 2.168
  for sg in (-1,1):
   x=sg*length*.419
   s.box((x,.016,.036),(.114,.59,.056),'darkSteel',bevel=.012)
   s.box((x,.055,.229),(.071,.298,.361),'lead',bevel=.025)
   s.box((x,-.031,.376),(.076,.591,.047),'darkSteel',bevel=.009)
   s.rod((x,.12,.028),(x,.336,.867),.034,'darkSteel',n=9)
   s.path([(x,-.231,.404),(x,-.22,.582),(x,-.178,.652),(x,.278,.666)],.028,'darkSteel',n=9)
   for yy in (-.206,.219):s.rod((x,yy,.062),(x,yy,.078),.017,'steel',n=6,detail=1)
  for i in range(6):
   s.box((0,-.229+i*.084,.419),(length,.075,.042),'oak' if i!=2 else 'woodEnd',bevel=.007)
  for i in range(4):
   y=.198+i*.024;z=.544+i*.094
   s.box((0,y,z),(length,.043,.082),'oak',rot=(-.245,0,0),bevel=.008)
   for sg in (-1,1):
    x=sg*length*.419
    s.rod((x,y-.026,z),(x,y-.021,z),.008,'alum',n=8,detail=1)
  s.collider((0,.003,.244),(length,.58,.482),surface='wood')
  s.collider((0,.23,.687),(length,.081,.387),rot=(-.245,0,0),surface='wood')
def lamp(s,p,angle,high=True):
 with s.group((*p,.017),angle):
  h=(7.744 if high==2 else 6.24) if high else 3.42
  s.box((0,0,.086),(.39,.39,.172),'masonry',bevel=.018,hit='stone')
  s.rod((0,0,.151),(0,0,.184),.153,'steel',n=10)
  s.rod((0,0,.182),(0,0,h),.079,'sash',hit='rail',r2=.049,n=14)
  for u in (-1,1):
   for v in (-1,1):s.rod((u*.096,v*.096,.17),(u*.096,v*.096,.198),.015,'galv',n=6)
  if high:
   s.box((0,0,h-.01),(.891,.065,.078),'galv')
   for sg in (-1,1):
    with s.group((sg*.239,-.10,h+.181),rot=(.33,0,sg*.14)):
     s.box((0,.029,0),(.435,.118,.324),'sash',bevel=.014)
     s.box((0,-.031,0),(.394,.033,.284),'charcoal',bevel=.008)
     s.box((0,-.05,0),(.333,.012,.198),'milky',bevel=.006)
     for j in range(5):
      s.box((0,.091,-.114+.051*j),(.368,.023,.023),'lead',detail=1)
   s.light('AREA',(0,-.3,h),target=s.wp((0,-8,0)),power=290,size=.86,night=True,color=(.85,.925,1))
  else:
   s.rod((0,0,h-.18),(0,0,h-.14),.15,'lead',n=12)
   s.ball((0,0,h),(.193,.193,.207),'bulbWarm',n=16)
   s.rod((0,0,h+.116),(0,0,h+.252),.224,'darkSteel',r2=.05,n=16)
   s.light('POINT',(0,0,h-.243),power=48,size=.134,night=True,color=(1,.706,.425))
def bed(s,a,b,c,d,dim=.156,fill='garden',rim='powder'):
 # Raised lawns and individual tree pits.
 between(s,a+.061,b-.061,c+.061,d-.061,-.004,dim-.032,fill,hit='dirt')
 for lo,hi in [(a,a+.112),(b-.112,b)]:
  between(s,lo,hi,c,d,-.01,dim,rim,hit='stone',bevel=.008)
 for f,q in [(c,c+.112),(d-.112,d)]:
  between(s,a+.11,b-.11,f,q,-.01,dim,rim,hit='stone',bevel=.007)
 for y in np.arange(c+1.13,d-.11,1.12):
  for x in (a+.056,b-.056):s.box((x,y,dim+.0007),(.105,.006,.0014),'tileTrim',detail=1)
def pot(s,rng,x,y,z=0,scale=.6,flower='rose'):
 height=.57*scale; rad=.343*scale
 s.rod((x,y,z+.003),(x,y,z+height),rad*.694,'clayPot',hit='stone',r2=rad,n=18)
 for h in (.12,.741,.853,.966):
  s.torus((x,y,z+height*h),rad*(.697+.302*h),.017*scale,'clayPot',n=21,m=5)
 s.rod((x,y,z+height-.02),(x,y,z+height+.006),rad*.934,'dirt',n=14)
 put(s,rng,flower,x,y,z+height,scale,solid=False)
def flagpole(s,x,y):
 with s.group((x,y,0)):
  for i in range(3):
   w=3.04-i*.54;dep=2.235-i*.48
   s.box((0,0,.071+.136*i),(w,dep,.143),'stepGray',bevel=.013,hit='stone')
   s.box((0,0,.13+.136*i),(w+.015,dep+.015,.026),'creamTile',bevel=.004)
  s.box((0,0,.621),(1.35,.904,.451),'flagStone',hit='stone',bevel=.017)
  s.box((0,0,.872),(1.44,.986,.075),'stone',bevel=.009)
  s.box((0,0,.955),(.553,.544,.115),'ivoryTile',bevel=.018)
  s.rod((0,0,1.015),(0,0,1.154),.174,'steel',r2=.095,n=24)
  s.rod((0,0,1.125),(0,0,10.518),.093,'chrome',hit='rail',r2=.043,n=20)
  s.ball((0,0,10.593),.114,'gold',n=18)
  for i in (-1,1):
   s.rod((i*.089,0,1.455),(i*.07,0,10.482),.0045,'rope',n=6)
  s.box((.092,.0,1.644),(.059,.079,.205),'chrome',bevel=.008)
  with s.actor('flag','flag',(.058,0.,10.371),rz=.26,label='升旗',span=2.18):
   vv=[];uv=[];ff=[];n=48;m=26
   for j in range(m+1):
    t=j/m
    for i in range(n+1):
     u=i/n; amp=.045+.177*u
     y=amp*(.73*sin(u*9+1.24*t)+.23*cos(u*17-1.41*t)+.11*sin(u*38+.41*t))*(min(u*10,1))
     x=2.06*u+.055*t*t*u;z=-t*1.414-.26*u**1.27+.088*sin(9*u+2*t)*u+.023*cos(19*u)*u
     vv.append((x,y,z));uv.append((u,1-t));k=j*(n+1)+i
     if i and j:ff.append((k-n-2,k-1,k,k-n-1))
   s.mesh(vv,ff,gfx.flag(s),uv,smooth=True)
def statue(s):
 # Pale stone group at the entrance: a larger figure holding a book, a smaller raised hand.
 mat='statue';s.mat(mat,'#fff9ed',.74,tex='cc/white_plaster_02/Diffuse.jpg',scale=1.52,gain=4.62)
 s.box((0,0,.278),(1.25,.894,.34),'flagStone',hit='stone',bevel=.023)
 s.box((0,0,.469),(1.363,.986,.069),'creamTile',bevel=.014)
 s.box((0,0,.52),(1.146,.771,.073),mat,bevel=.014)
 def body(p,rows,n=18):
  x,y,z=p;vs=[];fs=[]
  for j,(rx,ry,dz,ox,oy) in enumerate(rows):
   for k in range(n):
    u=TAU*k/n
    vs.append((x+ox+rx*cos(u),y+oy+ry*sin(u),z+dz))
    if j:
     i=n*(j-1)+k;t=n*(j-1)+(k+1)%n
     fs.append([i,t,t+n,i+n])
  fs+=[list(reversed(range(n))),list(range(len(vs)-n,len(vs)))]
  s.mesh(vs,fs,mat,smooth=True)
 for person in range(2):
  f=1 if person==0 else .683
  with s.group((-.235 if not person else .212,.036 if not person else -.105,.548),-.12 if not person else -.419):
   for side in (-1,1):
    p=(side*.095*f,.01*side*f,.05*f)
    s.ball(p,(.059*f,.135*f,.059*f),mat)
    s.rod((p[0],.056*f*side,.049*f),(side*.098*f,-.008*f,.498*f),.056*f,mat,r2=.075*f,n=15)
    s.rod((side*.098*f,-.008*f,.42*f),(side*.079*f,.012,.886*f),.076*f,mat,r2=.107*f,n=15)
   sections=[(.249,.189,.567,0,.039),(.253,.175,.649,.018,.039),(.192,.147,.884,0,0),(.163,.128,1.06,0,0),(.193,.151,1.20,.01,-.013),(.218,.139,1.33,.01,.00),(.109,.105,1.397,0,0)]
   if person:sections=sections[2:]
   body(O,[tuple(c*f for c in row) for row in sections])
   s.rod((0,0,1.31*f),(.009,-.03,1.49*f),.074*f,mat,n=12)
   s.ball((.013,-.023,1.555*f),(.114*f,.123*f,.158*f),mat,n=18)
   s.ball((.009,.022,1.621*f),(.124*f,.134*f,.119*f),mat,n=16)
   s.ball((.025,-.139*f,1.55*f),(.023*f,.032*f,.026*f),mat,n=9)
   for side in (-1,1):
    a=(side*.168*f,.001,1.309*f)
    b=(side*.27*f,-.046,1.075*f)
    e=(side*.14*f,-.238,1.18*f)
    if side<0 and not person:b=(-.29,.047,1.544);e=(-.325,-.018,1.793)
    if side<0 and person:b=(-.32*f,-.123,1.085*f);e=(-.283*f,-.147,1.337*f)
    s.ball(a,.083*f,mat,n=12);s.rod(a,b,.085*f,mat,r2=.058*f,n=12)
    s.ball(b,.059*f,mat,n=12);s.rod(b,e,.058*f,mat,r2=.042*f,n=12)
    s.ball(e,(.058*f,.052*f,.078*f),mat,n=12)
   s.box((.063*f,-.191,1.207*f),(.253*f,.045*f,.205*f),mat,rot=(-.19,0,.18),bevel=.014)
 s.collider((0,0,1.292),(.907,.53,1.47),surface='stone')
def shed(s):
 # Small light-blue equipment shed suggested by the white-and-blue structure in the PE photograph.
 with s.group((-43.64,39.42,0),-pi/2):
  slab(s,-2.58,2.58,-1.445,1.505,.095,'concreteClass',True)
  for i in (-1,1):
   s.box((2.545*i,.0,1.335),(.105,2.93,2.5),'sash',hit='stone')
   for j in range(13):
    y=-1.39+.229*j
    s.box((2.608*i,y,1.345),(.026,.038,2.40),'pvc',detail=1)
   s.box((1.632*i,-1.417,1.338),(1.86,.089,2.5),'shirt',hit='stone')
   for r in (-1,1):
    s.box((2.548*i,1.42*r,1.324),(.123,.122,2.554),'enameledBlue',bevel=.005)
   s.box((.696*i,-1.428,1.19),(.082,.112,2.21),'railBlue')
  s.box((0,1.435,1.342),(5.068,.09,2.5),'doorWhite',hit='stone')
  s.box((0,-1.411,2.406),(1.41,.089,.352),'pvc')
  s.box((0,0,2.659),(5.4,3.183,.116),'steel',rot=(.062,0,0),hit='stone')
  for j in range(35):s.box((-2.642+.155*j,0,2.733),(.037,3.17,.04),'enameledBlue',rot=(.062,0,0))
  for r in (-1,1):
   s.box((0,r*1.572,2.67+r*.096),(5.39,.101,.163),'enameledBlue')
   s.box((r*2.678,0,2.679),(.104,3.15,.155),'enameledBlue',rot=(.062,0,0))
   with s.actor('store_door'+str(r),'hinge',(r*.65,-1.478,.112),angle=r*1.82,label='器材室门',role='door',open=(r==-1)):
    s.box((-r*.32,0,1.03),(.64,.044,2.06),'enameledBlue',bevel=.008,hit='door')
    for i in range(5):s.box((-r*(.072+i*.121),-.031,1.03),(.037,.029,1.94),'railBlue',bevel=.004)
    s.box((-r*.552,-.054,1.101),(.036,.065,.166),'chrome',bevel=.009)
  tag=gfx.label(s,'equipment','体育器材室',w=488,h=154,fg='#135c90',bg='#f3f6ef',size=77,style='kai',border=True)
  s.panel((0,-1.474,2.399),.724,.228,tag)
  s.light('AREA',(0,0,2.47),size=.72,power=12)
  s.box((0,0,2.521),(.87,.245,.057),'bulb')
  # Multi-shelf steel rack of cones, coiled skipping ropes, a ball rack and mat stacks.
  for x in [-2.36,-.756,.812,2.338]:
   for y in (.756,1.324):
    s.box((x,y,1.114),(.045,.045,2.037),'steel',bevel=.004)
  for j in range(4):
   s.box((0,1.04,.232+.579*j),(4.776,.624,.048),'galv',hit='metal',bevel=.005)
  s.collider((0,1.045,1.034),(4.85,.55,1.91),surface='metal')
  colors=['coral','skyBlue','firPaint','gold','maroon']
  for j in range(7):
   for k in range(3):
    x=-2.11+j*.395;z=.256+.579*k
    s.box((x,1.021,z+.01),(.295,.295,.02),colors[(j+k)%5],bevel=.009)
    s.rod((x,1.021,z+.016),(x,1.021,z+.365+k*.037),.127,colors[(j+k)%5],r2=.029,n=16)
    s.rod((x,1.021,z+.156),(x,1.021,z+.183),.099+k*.006,'white',r2=.082+k*.008,n=16)
  for j in range(6):
   s.box((-1.685,-.619,.19+j*.184),(1.201,1.012,.178),'firPaint' if j%2 else 'railBlue',bevel=.05,hit='plastic')
   s.box((-1.072,-.619,.19+j*.184),(.018,.186,.029),'rubber')
  for j in range(4):
   for k in range(3):
    x=.97+j*.338;z=.383+.579*k
    s.torus((x,1.05,z),.115,.034,colors[(j+k)%5],rot=(pi/2,0,0),n=18,m=6)
  for j in range(5):
   z=.326+j*.224
   for y in [-.981,-.338]:s.rod((.971,y,z),(2.35,y,z),.014,'steel')
   for x in [1.023,2.299]:s.rod((x,-1.,z),(x,-.324,z),.013,'steel')
   for a in range(5):
    for b in range(2):
     s.ball((1.145+a*.24,-.873+b*.29,z-.104),.111,'woodEnd' if b else 'terracottaRubber',n=12)
  for x in [1.013,2.31]:
   for y in (-.98,-.335):s.rod((x,y,.095),(x,y,1.30),.018,'steel')
  s.collider((1.688,-.665,.71),(1.44,.75,1.23),surface='metal')
  s.anchor('store','器材室',(-.02,-.618,1.675),(-.518,.72,1.157),category='sports',floor=1)
def utility(s):
 s.mat('terracottaRubber','#a95627',.74)
 shed(s)
 for j,(x,y) in enumerate([(-41.82,31.1),(-1.21,31.04),(4.12,40.67),(34.25,36.43),(-22.,43.15),(-18.41,-1.46),(12.1,-2.5)]):
  with s.group((x,y,.004)):
   s.rod((0,0,0),(0,0,.009),.354,'darkSteel',n=36)
   s.rod((0,0,.009),(0,0,.014),.319,'lead',n=36)
   for i in range(-4,5):
    d=.063*i;span=math.sqrt(.299**2-d*d)
    s.box((d,0,.014),(.013,2*span,.004),'darkSteel',detail=1)
   s.torus((0,0,.015),.3,.006,'steel',n=28,m=5,detail=1)
 # Walkway drain grilles at low spots along the bed edges.
 for x in (-1.9,1.9):
  for y in (3.5,18.,32.3):
   s.box((x,y,.007),(.286,.548,.006),'lead')
   for j in range(14):s.box((x,y+(j-6.5)*.035,.0105),(.192,.014,.002),'coal',detail=1)
 for x,y in [(6.22,36.9),(-36.9,39.84),(-2.92,5.49)]:
  if x<0 and y<20:continue
  with s.group((x,y,.017)):
   for sign in [-1,1]:
    s.box((.205*sign,0,.397),(.367,.36,.781),'firPaint' if sign==-1 else 'railBlue',bevel=.026)
    s.box((.205*sign,0,.764),(.336,.366,.155),'charcoal',bevel=.012)
    s.box((.205*sign,0,.823),(.385,.387,.087),'steel',bevel=.017)
    icon=gfx.label(s,'trash'+str(sign),'其他垃圾' if sign<0 else '可回收物',w=347,h=133,fg='#f8fff8',bg='#276758' if sign<0 else '#2b6892',size=56)
    s.panel((.205*sign,-.182,.516),.266,.10,icon)
   s.collider((0,0,.425),(.834,.422,.866),surface='metal')
def promenade(s,rng):
 from avenue import walk
 seedareas=walk(s,rng,bed,put,pot)
 # Two larger gaps between planters align with the sports access.
 for side in (-1,1):
  for y in (9.63,22.78,34.58):
   s.box((side*2.49,y,.295),(.143,.162,.548),'stone',bevel=.025,hit='stone')
   s.box((side*2.49,y,.573),(.162,.177,.062),'milky',bevel=.017)
 with s.group((-3.19,3.982,0),-.218):statue(s)
 for x,y in [(-3.09,8.82),(3.35,14.12),(-3.07,25.86),(3.39,31.67)]:lamp(s,(x,y),.0,False)
 for p,angle in [((-46.57,20.69),pi/2),((-4.721,14.51),-pi/2),((-4.761,31.36),-pi/2)]:lamp(s,p,angle,2)
 for p,angle in [((-45.92,35.29),pi*.82),((-6.16,35.52),-.43),((-4.93,.537),-pi*.97),((8.04,1.35),-pi*.70),((35.72,33.94),-.94),((-41.43,.625),2.934)]:lamp(s,p,angle)
 for i in range(4):
  x=-39.02+i*9.12
  # Seating recesses along the wall next to the touchline.
  bench(s,(x,.602,.0),pi,1)
 for j in range(3):
  bench(s,(36.995,7.02+10.63*j,.0),-pi/2)
 for x in (-35.74,-31.84,-26.15,-19.56,-15.68,-9.93,-7.52):
  put(s,rng,'cypress',x,.517,.014,scale=rng.uniform(.92,1.16))
 for y in [4.2,9.3,19.12,24.,31.8,35.44]:
  put(s,rng,'plane',37.188,y,0,scale=rng.uniform(.78,1.04))
 for x in (11.7,16.28,21.72,27.54,32.008,35.406):
  z=.0
  bed(s,x-.87,x+.87,36.43,38.44,.196,'dirt','stepGray')
  put(s,rng,'plane',x,37.38,.16,scale=rng.uniform(.92,1.19))
 for x in (14.1,24.68,29.75):
  bench(s,(x,37.68,.02),pi)
 # Side path pockets of soil and paired conifers in front of the west wing.
 for x in [-36.2,-31.,-22.85,-18.6]:
  bed(s,x-.692,x+.692,44.314,45.851,.177,'dirt','creamTile')
  put(s,rng,'cypress',x,45.024,.125,scale=rng.uniform(1.02,1.29))
 for x in [-34.78,-27.3,-20.5,17.8,23.66,33.04]:
  bench(s,(x,46.76,.002),0)
 # Keep both sides of the raised gallery clear for the walk along the murals.
 for x,y in ((-10.23,44.50),(10.17,44.94)):
  bed(s,x-.925,x+.925,y-.847,y+.847,.184,'garden','creamTile')
  put(s,rng,'plane',x,y,.146,scale=.712)
  for j in range(9):
   q=TAU*j/9
   put(s,rng,'mondo',x+.645*cos(q),y+.612*sin(q),.159,rng.uniform(.74,1.11),solid=False)
  seedareas.append(dict(x0=x-.80,x1=x+.80,y0=y-.72,y1=y+.72,z=.152,style='lawn',roots=[(x,y)]))
 for sg in (-1,1):
  a,b=sorted([sg*2.68,sg*7.64])
  bed(s,a,b,48.45,50.043,.24,'dirt','creamTile')
  for i in range(6):
   put(s,rng,'peony' if i%3==1 else 'rose',a+.471+.791*i,49.194,.208,rng.uniform(.75,1.04),variant=(i+int(sg>0)),solid=False)
  for i in range(12):
   put(s,rng,'mondo',a+.296+i*.398,48.77,.219,rng.uniform(.69,.93),solid=False)
  if sg>0:pot(s,rng,sg*11.656,52.85,.007,.89,'boxwood')
 for y in (8.23,15.02,24.87,29.72,36.24,45.53,53.75,62.54):
  put(s,rng,'plane',-46.824,y,0,rng.uniform(.592,.746) if y<39 else rng.uniform(.77,1.01))
 for y in (5.9,32.65,39.065,47.96):
  put(s,rng,'cypress',-46.526,y,0,rng.uniform(.89,1.1))
 for j,x in enumerate([-34.3,-26.2,-17.15,-10.34,-4.08,3.5,9.61,18.7,26.81,34.28]):
  put(s,rng,'plane',x,72.1+rng.uniform(-.71,1.4),0.,rng.uniform(.75,1.09),solid=False)
 for x in [-46.22,-7.74,10.82,15.34,29.03,39.6,58.65]:
  put(s,rng,'plane',x,-.89,0,rng.uniform(.85,1.11),solid=True)
 flagpole(s,-.17,46.146)
 seedareas+=[dict(x0=-2.02,x1=2.02,y0=.38,y1=34.98,z=.006,style='path'),
             dict(x0=9.4,x1=34.43,y0=38.75,y1=43.12,z=.004,style='path')]
 try:from scatter import scatter
 except ImportError:scatter=None
 for i,(x0,x1,y0,y1,z,density) in enumerate([
       (-4.02,-2.05,-.83,-.201,.0044,2.15),(-2.06,2.18,-2.66,-.261,.0024,.53),
       (1.97,3.99,-.853,-.156,.0041,3.37),(-35.7,-20.,42.79,46.62,.0024,.92),
       (14.05,35.23,43.52,46.49,.0027,1.),(-11.91,11.85,50.37,54.16,.0036,.61)]):
  seedareas.append(dict(x0=x0,x1=x1,y0=y0,y1=y1,z=z,style='path',density=density,seed=380214+i))
 if scatter:scatter(s,seedareas)
def context(s,rng):
 with s.section('green_outer'):
  for x,y0,y1,spacing in ((41.,-83,94,6.9),(58.,-94,161,8.12),(82.,-90,167,9.72),(-122.,-96,130,9.5),(-146.,-114,183,9.),(-90.,5,71,7.3)):
   for y in np.arange(y0,y1,spacing):
    if rng.random()<.077:continue
    put(s,rng,'plane',x+(3.78 if x==41 and 42<y<73 else 0)+rng.uniform(-1.18,1.18),float(y+rng.uniform(-1.48,1.37)),0,rng.uniform(.74,1.18),far=True,solid=False)
  for y in [-126.,-108.,-82.,-61.,-39.3,-22.7,78.4,160.]:
   for x in np.arange(-127,53,8.98):
    if rng.random()<.17:continue
    put(s,rng,'plane',float(x+rng.uniform(-1,1)),y+rng.uniform(-1.46,1.45),0,rng.uniform(.63,1.31),far=True,solid=False)
  for y in (11.89,31.57,56.88):
   for i in range(7):put(s,rng,'plane',-47-6*i,y+.44,0,rng.uniform(.81,1.22),far=True,solid=False)
  # Margins of the neighbouring cleared block, soft uneven lines of roadside trees.
  for i in range(77):
   x=rng.uniform(-91.,50.);y=rng.choice([rng.uniform(71.8,77.3),rng.uniform(131.,158.)])
   put(s,rng,'cypress' if i%3==0 else 'plane',x,y,.04,rng.uniform(.44,.997),far=True,solid=False)
def yard(s):
 foundation(s);walls(s)
 with s.section('green',namespace=''):
  r=Random(481421)
  promenade(s,r);context(s,r)
 with s.section('yard_props',namespace=''):utility(s)

 try:from avenue import enhance
 except ImportError:enhance=None
 if enhance:enhance(s)
