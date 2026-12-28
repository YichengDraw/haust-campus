"""Residential context for the Xiyuan primary school.

All measurements are in metres. Each block faces local -Y. Gate centre is (0,0).
Photographic evidence and distinctions between reconstruction and estimates are
documented in work/exterior/index.md and neighborhood.md. All materials are
original, authored offline in work/exterior/{home,distant}_textures.py and
work/tests/homes2.py --assets. Work photos 0/1/4 constrain the west gable
and north-facing apartments; the remote skyline and roof fittings are inferred.
"""
from __future__ import annotations

from collections import defaultdict
from math import cos, sin, pi, hypot, atan2, sqrt
from random import Random

STOREY = 2.92
PLINTH = .31
WALL_U = 6.24
WALL_V = 4.16
NAMES = ('home_clay','home_ivory','home_cement','home_rosetile','home_steel')
CLAY, CREAM, CEMENT, ROSE, STEEL = NAMES
TRIM, SASH, GREEN, SHADE, PIPE, BLACK = ('home_'+x for x in ('trim','sash','green','shade','pipe','black'))
WIN, GRILLE, TIRE, FAN = ('home_'+x for x in ('window','grille','tire','fan'))
SLATE, GRAY, LOW = 'home_slate','home_gray','home_low'
FRAME = (SASH, SASH, TRIM, STEEL, GRAY, SLATE)
SHIRT = ('home_shirt_blue','home_shirt_red','home_shirt_linen','home_shirt_green','home_shirt_denim')
PAINT = ('home_car_pearl','home_car_iron','home_car_blue','home_car_claret','home_car_black')
# (center, facade length, depth, stories, heading, number of bays)
# Local -Y faces north when heading is pi. In the east row it faces west.
NEAR = (
    ((-67.,22.),38.,12.,5,pi,12),
    ((-30.,-11.5),54.,11.,5,pi,17),
    ((29.,-11.5),52.,11.,5,pi,17),
    ((48.5,34.5),67.,11.,5,-pi/2,21),
    ((-67.,49.5),38.,11.,5,pi,12),
)
# The two end walls lining the gate alley, and the gables near the school.
ENDS = ((-1,),(-1,),(1,),(-1,1),(-1,))

def _materials(s):
    def surface(name,color,rough=.64,metal=0,texture=None,normal=False,scale=1,**kw):
        s.mat(name,color,rough,metal,
              tex='homes/'+texture+'.jpg' if texture else None,
              normal='homes/'+texture+'_n.jpg' if normal else None,
              scale=scale,**kw)
    surface(CLAY,'#fff5ef',.89,0,'clay',True,(WALL_U,WALL_V),world=True,gain=1.16)
    surface(CREAM,'#ffffff',.87,0,'ivory',True,(WALL_U,WALL_V),world=True)
    surface(CEMENT,'#ffffff',.85,0,'cement',False,(5.4,3.6),world=True)
    surface(LOW,'#9a938a',.9,0,'cement',False,(4.,3.),world=True)
    surface(ROSE,'#ffcfcb',.51,.04,'rosetile',True,(2.4,2.10),nStrength=1.16,gain=1.46)
    surface('home_felt','#ffffff',.8,0,'felt',True,(10,6),nStrength=.85,world=True)
    surface('home_drip','#fff9f3',.89,0,'drip',gain=1.11)
    surface('home_district','#ffffff',.97,0,'district',False,(112,114),world=True)
    surface('home_screened','#ffffff',.91,0,'screened')
    s.mat('home_crown','#ffffff',.94,0,tex='homes/district_trees.png',twoside=True,cutoff=.42)
    surface(STEEL,'#f7fafc',.54,.34,'steel',False,(1.55,1.55),world=True)
    surface(TRIM,'#f8faff',.72,0,'cement',False,(5.4,3.6),world=True,gain=1.18)
    surface(SASH,'#deddd5',.46,.15)
    surface(GREEN,'#435953',.56,.23)
    surface(SHADE,'#393938',.81)
    surface(GRAY,'#868884',.54,.35)
    surface(PIPE,'#d8d5c2',.64,.17)
    surface(SLATE,'#484f53',.64,.17)
    surface(BLACK,'#232527',.74)
    surface(WIN,'#f5fcff',.24,.09,'windows',clearcoat=.29,gain=1.53)
    surface('home_amber','#ffcf94',.29,.04,'windows',clearcoat=.15,gain=2.4,emit=.59)
    surface('home_cobalt','#afd4ff',.18,.22,'windows',clearcoat=.37,gain=1.35)
    surface('home_plaque','#633034',.52,.18)
    surface(FAN,'#f6f5f2',.54,.1,'condenser')
    s.mat(GRILLE,'#f1f1ea',.58,.27,tex='homes/guard.png',twoside=True,cutoff=.39)
    surface(TIRE,'#ffffff',.48,.1,'wheel')
    for family in ('brick','ash','cream','tower','porch','office'):
        tint={'cream':'#e6dbc2','ash':'#c0c6ce','tower':'#dbd4c2','porch':'#c6b8ae'}
        surface('home_'+family,tint.get(family,'#ffffff'),.72,0,'facade_'+family)
    for name,c in zip(SHIRT,('#7e99b6','#aa575d','#d9d2c3','#738e78','#364b6a')):
        surface(name,c,.91,twoside=True)
    for name,c in zip(PAINT,('#cdcfc9','#757a7d','#40576c','#7b3230','#2d3138')):
        surface(name,c,.32,.21,clearcoat=.48)
    for name,c,r,m in (
        ('windshield','#263540',.16,.23),('aluminum','#b2b4b3',.29,.76),
        ('stop','#9f1918',.29,.15),('lamp','#d8dcde',.25,.37),
        ('plate','#205478',.42,.31),('tank','#5b7587',.38,.37),
        ('gold','#b28443',.53,.31),('rubber','#191b1d',.88,.0),
        ('rust','#794b3e',.81,.2),('terracotta','#a86543',.9,.0),
        ('leaf','#466336',.84,.0),('leaf2','#637a46',.77,.0),
        ('board','#557778',.64,.19),('light','#e7d8b1',.36,.0),
        ('milk','#d4cbbb',.85,.0),('offwhite','#ada9a4',.8,.0),
    ):
        surface('home_'+name,c,r,m)

class _Patches:
    """Batch separate quads without smoothing across architectural edges."""
    def __init__(self):
        self.data = defaultdict(lambda: ([],[],[]))
    def quad(self,mat,points,uv=None,detail=0):
        v,f,t=self.data[mat,detail]
        i=len(v);f.append((i,i+1,i+2,i+3));v.extend(points)
        if uv is None:
            a,b,_,d=points
            du=sqrt(sum((p-q)**2 for p,q in zip(b,a)))/1.8
            dv=sqrt(sum((p-q)**2 for p,q in zip(d,a)))/1.8
            uv=((0,0),(du,0),(du,dv),(0,dv))
        t.extend(uv)
    def wall(self,mat,x1,x2,z1,z2,y=0,rect=None,detail=0):
        if x2-x1<=1e-5 or z2-z1<=1e-5:return
        if rect is None:
            rect=(x1/WALL_U,z1/WALL_V,x2/WALL_U,z2/WALL_V)
        a,b,c,d=rect
        self.quad(mat,((x1,y,z1),(x2,y,z1),(x2,y,z2),(x1,y,z2)),
                  ((a,b),(c,b),(c,d),(a,d)),detail)
    def recess(self,mat,x1,x2,z1,z2,front,back,detail=0):
        # Inner surfaces between the front rectangle and the recessed opening.
        A=((x1,front,z1),(x2,front,z1),(x2,front,z2),(x1,front,z2))
        B=((x1,back,z1),(x2,back,z1),(x2,back,z2),(x1,back,z2))
        for i in range(4):
            j=(i+1)%4
            self.quad(mat,(A[i],A[j],B[j],B[i]),detail=detail)
    def emit(self,s):
        for (mat,detail),(v,f,t) in self.data.items():
            s.mesh(v,f,mat,t,smooth=True,detail=detail)
        self.data.clear()

def _glass(b,r,x1,x2,z1,z2,y,side=None):
    j=r.randrange(16)
    u=(j%4)*.25;v=(j//4)*.25
    a,c=(u+.004,u+.246) if r.random()<.5 else (u+.246,u+.004)
    if side is not None:
        a,c=a,a+(c-a)*.4
        b.quad(WIN,side,((a,v+.004),(c,v+.004),(c,v+.246),(a,v+.246)))
    else:
        glazing='home_amber' if j in (2,7) else 'home_cobalt' if j in (3,11,12) else WIN
        b.wall(glazing,x1,x2,z1,z2,y,(a,v+.004,c,v+.246))

def _framed(b,r,x1,x2,z1,z2,y,panes,transom,mat=None):
    mat=mat or r.choice(FRAME)
    b.wall(mat,x1,x2,z1,z2,y)
    _glass(b,r,x1+.046,x2-.046,z1+.049,z2-.05,y-.007)
    for i in range(1,panes):
        x=x1+(x2-x1)*i/panes
        b.wall(mat,x-.023,x+.023,z1+.015,z2-.015,y-.013)
    if transom:
        z=z1+(z2-z1)*transom
        b.wall(mat,x1+.015,x2-.015,z-.024,z+.024,y-.021)
    # Opening a single sash exposes a strip of the dark recess behind it.
    if panes in (2,3,4) and int((x2*11+z1*31)*7)%6==1:
        x=x1+(x2-x1)/panes
        a=x-min(.26,(x-x1)*.39)
        bot=z+.025 if transom and transom<.5 else z1+.057
        top=z-.025 if transom and transom>.5 else z2-.055
        b.wall(BLACK,a,x-.023,bot,top,y-.016)
        b.wall(mat,a-.026,a+.014,bot,top,y-.024)
        b.wall(GRAY,a-.033,a-.013,bot+.19,bot+.31,y-.034,detail=1)

def _res_window(s,b,r,x,w,z,h,mat,guard=False,y=0):
    x1=x-w/2;x2=x+w/2
    depth=r.uniform(.088,.154)
    b.recess(mat,x1,x2,z,z+h,y,y+depth)
    _framed(b,r,x1,x2,z,z+h,y+depth,2 if w<1.8 else 3,r.choice((.71,0,.28,0,.75)))
    s.box((x,y+.005,z-.028),(w+.126,.24,.064),r.choice((CEMENT,TRIM,LOW)))
    if guard:
        # Protective frame with aged welded cage projecting about a foot.
        protrude=r.choice((.21,.28,.31))
        x1-=.048;x2+=.048
        b.wall(GRILLE,x1,x2,z-.066,z+h+.025,y-protrude,(0,0,1,1))
        for xj in (x1,x2):
            b.quad(GRILLE,((xj,y,z-.056),(xj,y-protrude,z-.056),
                           (xj,y-protrude,z+h+.02),(xj,y,z+h+.02)),
                   ((0,0),(.18,0),(.18,1),(0,1)),detail=1)
        for zz in (z-.064,z+h+.027):
            s.box((x,y-protrude*.5,zz),(w+.14,protrude+.04,.036),STEEL,detail=1)
        for xj in (x1,x2):
            s.box((xj,y-protrude,z+h*.5),(.033,.032,h+.12),STEEL,detail=2)
    elif r.random()<.23:
        s.box((x,y-.195,z+h+.075),(w+.29,.431,.042),r.choice(('home_board',STEEL,SLATE)),rot=(.16,0,0),detail=1)
        for dx in (-.41*w,.41*w):
            s.rod((x+dx,y-.33,z+h+.024),(x+dx,y-.02,z+h-.18),.016,STEEL,n=6,detail=2)

def _air(s,b,r,x,z,y=0):
    w=r.uniform(.72,.89);h=w*.64
    mat=r.choice((TRIM,'home_milk',STEEL))
    s.box((x,y-.22,z),(w,.343,h),mat)
    b.wall(FAN,x-w*.487,x+w*.487,z-h*.482,z+h*.482,y-.394,(0,0,1,1))
    for dx in (-.345*w,.345*w):
        a=x+dx;c=z-h/2-.031
        s.box((a,y-.205,c),(.046,.43,.052),STEEL,detail=1)
        s.rod((a,y-.365,c-.023),(a,y-.025,c-.28),.017,'home_rust',n=4,detail=2)
    sign=1 if r.random()<.56 else -1
    x0=x+sign*w*.5
    z1=z+r.uniform(.25,.49)
    s.path([(x0,y-.18,z-.105),(x0+sign*.114,y-.18,z-.14),
            (x0+sign*.188,y-.1,z-.022),(x0+sign*.215,y-.07,z1-.05),
            (x0+sign*.225,y+.015,z1)],.023,PIPE,n=5,detail=1)
    if r.random()<.42:
        s.path([(x0,y-.08,z-.015),(x0+sign*.128,y-.092,z-.08),(x0+sign*.138,y-.069,z-.47),
                (x0+sign*.167,y-.046,z-.91)],.011,SLATE,n=4,detail=2)

def _pipe(s,x,h,y=0):
    # Multiple PVC sections: shoe, sleeve joints and clamps.
    s.rod((x,y-.093,.25),(x,y-.093,h+.15),.0565,PIPE,n=8)
    s.path([(x,y-.093,.25),(x,y-.101,.198),(x,y-.247,.106)],.058,PIPE,n=8,detail=1)
    for k in range(int(h/STOREY)):
        z=k*STOREY+.66
        s.rod((x,y-.093,z),(x,y-.093,z+.104),.069,TRIM,n=8,detail=1)
        s.box((x,y-.07,z+.36),(.123,.163,.034),GRAY,detail=2)

def _cloth(s,r,x,y,z):
    # A suspended, rippled textile mesh. The lower edge hangs below a rigid line.
    kind=r.randrange(3)
    w,h=((.48,.6),(.68,.93),(.4,.75))[kind]
    mat=r.choice(SHIRT)
    v=[];f=[];uv=[];n=10
    ys=r.uniform(-.095,.13)
    phase=r.uniform(0,6.28)
    for j,t in enumerate((0,.1,.26,.42,.76,1)):
        for i in range(n+1):
            u=i/n
            ew=1
            if kind==0:ew=(.6,1.3,1.38,.95,.94,.98)[j]
            q=u*6.283
            xx=x+w*(u-.5)*ew
            yy=y+.025*sin(q*3.6+phase+t*.7)*(.4+t)+ys*t*t
            zz=z-h*t-.027*sin(q*.54)*t
            v.append((xx,yy,zz));uv.append((u,1-t))
            if i and j:
                m=len(v)-1
                f.append((m-n-2,m-1,m,m-n-1))
    s.mesh(v,f,mat,uv,smooth=True,detail=1)
    for dx in (-w*.32,w*.32):
        s.box((x+dx,y,z),(.019,.042,.078),r.choice((SASH,'home_gold')),detail=2)

def _laundry(s,r,x,z,width,y=-1.13):
    w=width*.47
    y2=y-.5
    for dx in (-w,w):s.rod((x+dx,y,z+.02),(x+dx,y2,z),.021,STEEL,n=6,detail=1)
    s.rod((x-w,y2,z),(x+w,y2,z),.014,STEEL,n=6,detail=1)
    for i in (-1,0,1):
        if r.random()<.8:_cloth(s,r,x+i*width*.29,y2,z)

def _planter(s,r,x,y,z):
    s.rod((x,y,z),(x,y,z+.204),.091,'home_terracotta',n=9,r2=.144,detail=1)
    s.rod((x,y,z+.176),(x,y,z+.218),.153,'home_terracotta',n=9,detail=1)
    s.ball((x,y,z+.281),(.185,.17,.121),'home_leaf',n=7,detail=1)
    for i in range(3):
        s.ball((x+r.uniform(-.132,.132),y+r.uniform(-.12,.12),z+r.uniform(.275,.37)),
               (.08,.073,.121),'home_leaf2',n=7,detail=2)

def _balcony(s,b,r,x,w,z,k,mat,depth):
    w-=.13;d=depth;h=STOREY
    deck=r.choice((TRIM,CEMENT,TRIM))
    frame=r.choice((SASH,TRIM,SLATE,'home_board',STEEL))
    enclosed=k==0 or r.random()<.79
    x1=x-w/2;x2=x+w/2
    cap=z+.84
    if k==0:s.collider((x,-d*.5,1.604),(w+.043,d+.073,3.208))
    if not enclosed:
        _framed(b,r,x1+.18,x2-.18,z+.086,z+2.58,-.002,3,.31,GRAY)
    if k==0:
        s.box((x,-d*.5,.14),(w+.042,d+.025,.348),LOW)
        # Mortared plinth and a narrow damp proof course.
        s.box((x,-d*.5,.260),(w+.129,d+.086,.064),SLATE,detail=1)
    s.box((x,-d/2,z+.026),(w+.116,d+.085,.134),deck)
    s.box((x,-d+.022,z+.441),(w,.108,.738),r.choice((mat,CEMENT,TRIM,'home_offwhite')))
    s.box((x,-d+.017,z+.815),(w+.052,.161,.066),deck,detail=1)
    for side in (-1,1):
        a=x+side*(w-.092)/2
        s.box((a,-d*.5,z+.444),(.1,d,.734),deck)
        s.box((a,-d+.012,z+h*.54),(.092,.098,h-.32),frame)
    if enclosed:
        _framed(b,r,x1+.044,x2-.044,cap,z+h-.07,-d,4,.26,frame)
        for j in (-1,1):
            side_x=x+j*(w/2-.022)
            a,c=(-d+.04,-.017) if j>0 else (-.017,-d+.04)
            _glass(b,r,0,0,0,0,0,((side_x,a,cap),(side_x,c,cap),(side_x,c,z+h-.07),(side_x,a,z+h-.07)))
            s.box((side_x,-d*.51,z+h*.61),(.054,.045,h-.71),frame,detail=1)
            s.box((side_x,-d*.5,z+1.37),(.059,d,.049),frame,detail=1)
        if r.random()<.19:
            b.wall(GRILLE,x1,x2,cap,z+h-.052,-d-.093,(0,0,1.6,1),detail=1)
    else:
        for i in range(13):
            a=x1+.07+(w-.14)*i/12
            s.box((a,-d,cap+.14),(.024,.024,.294),GRAY,detail=1)
        s.box((x,-d,cap+.29),(w,.055,.043),STEEL)
        for i in (-1,0,1):
            if r.random()<.72:_planter(s,r,x+i*w*.27,-d+.145,cap)
    if r.random()<.31 and k>0:_laundry(s,r,x,z+2.46,w,-d-.03)
    if r.random()<.32:_air(s,b,r,x+w*.24,z+.42,-d-.06)

def _entry(s,b,x,w,z,number):
    # Inset entrance and iron-framed vestibule; the interior is deliberately opaque.
    x1=x-w/2;x2=x+w/2
    b.recess(CEMENT,x1,x2,z,z+2.56,0,.77)
    b.wall(SHADE,x1,x2,z,z+2.56,.77)
    s.box((x,.735,z+1.145),(1.62,.085,2.288),GREEN)
    for side in (-1,1):
        a=x+.397*side
        b.wall(SHADE,a-.324,a+.324,z+1.01,z+2.11,.685)
        for i in range(-2,3):s.box((a+i*.111,.659,z+1.563),(.018,.018,1.085),GREEN,detail=1)
        s.box((x+side*.089,.644,z+1.086),(.036,.042,.242),STEEL,detail=1)
    s.box((x,.665,z+1.136),(.043,.046,2.26),SLATE)
    s.box((x,-.48,z+2.676),(w+.43,1.17,.144),CEMENT)
    s.box((x,-1.069,z+2.679),(w+.44,.044,.15),TRIM,detail=1)
    s.box((x,-.47,z+2.581),(.4,.149,.056),'home_light',detail=1)
    for k in range(2):
        s.box((x,-.31+k*.171,(k+1)*z/4),(w+.28-.15*k,.96-.274*k,(k+1)*z/2),CEMENT,hit=True)
    # Geometric single-unit marker on the wall, without copying any address.
    s.box((x2+.219,-.024,z+1.809),(.29,.06,.217),'home_board',detail=1)
    for i in range(1+number%3):s.box((x2+.183+i*.044,-.058,z+1.81),(.017,.01,.113),TRIM,detail=2)

def _stair(s,b,r,x,w,z,k,material,finned):
    width=min(1.78,w-.68)
    x1=x-width*.5;x2=x+width*.5
    h=STOREY
    b.wall(material,x-w/2,x1,z,z+h)
    b.wall(material,x2,x+w/2,z,z+h)
    if k==0:
        b.wall(material,x1,x2,z+2.56,z+h)
        _entry(s,b,x,width,z,int(abs(x)))
        return
    b.wall(material,x1,x2,z,z+.11)
    b.wall(material,x1,x2,z+h-.132,z+h)
    b.recess(TRIM,x1,x2,z+.11,z+h-.132,0,1.461)
    b.wall(LOW,x1,x2,z+.11,z+h-.132,1.461)
    b.wall(SHADE,x1+.083,x1+.79,z+.11,z+2.18,1.439)
    if finned:
        for i in range(9):
            xc=x1+.062+i*(width-.124)/8
            s.box((xc,-.015,z+h*.5),(.065,.245,h),TRIM)
        s.box((x,.175,z+.98),(width,.059,.055),SLATE,detail=1)
    else:
        s.box((x,-.043,z+.124),(width+.11,.198,.128),TRIM)
        s.box((x,-.056,z+.979),(width,.065,.05),STEEL)
        s.box((x,-.039,z+.245),(width,.043,.032),GRAY,detail=1)
        for i in range(12):
            s.box((x1+.075+i*(width-.15)/11,-.046,z+.566),(.026,.024,.78),STEEL,detail=1)
        # A half flight visible in the recessed exterior opening.
        for i in range(4):
            s.box((x+.432,.443+.234*i,z+.166+.166*i),(.79,.24,.153),CEMENT,detail=2)
        s.rod((x+.044,.23,z+.99),(x+.044,1.37,z+1.72),.038,PIPE,n=6,detail=2)

def _face(s,r,w,n,cols,idx,end=False):
    b=_Patches()
    pitch=w/cols;start=-w*.5
    eave=PLINTH+n*STOREY
    b.wall(LOW,start,-start,-.24,PLINTH)
    b.wall(CREAM,start,-start,eave,eave+.23)
    if end:
        # Side walls are comparatively quiet: substantial blank areas between two window stacks.
        kinds=['plain','lite','plain','lite','plain'] if cols==5 else ['lite','plain','lite']
    else:
        kinds=['lite']*cols
        units=max(2,round(cols/6))
        for unit in range(units):
            a=round(unit*cols/units)
            c=round((unit+1)*cols/units)
            kinds[a+1]='stair' if unit%2==0 else 'fins'
            kinds[c-2]='bay'
    for j,kind in enumerate(kinds):
        x=start+pitch*(j+.5)
        x1=x-pitch/2;x2=x+pitch/2
        bay_depth=r.uniform(.76,1.09)
        window_w=(1.12 if end else r.choice((1.44,1.54,1.64,1.7)))
        for k in range(n):
            z=PLINTH+STOREY*k
            mat=CREAM if k==n-1 else CLAY
            if kind=='plain':
                b.wall(mat,x1,x2,z,z+STOREY)
            elif kind=='bay':
                b.wall(mat,x1,x2,z,z+STOREY)
                _balcony(s,b,r,x,pitch,z,k,mat,bay_depth)
            elif kind in ('stair','fins'):
                _stair(s,b,r,x,pitch,z,k,mat,kind=='fins')
            else:
                xl=x-window_w/2;xr=x+window_w/2
                sill=z+.875
                hh=1.48 if not end else 1.35
                # Rain starts at the sill, with darker cement at the ends.
                u=.5 if mat==CREAM else 0
                v=((k+idx*2+j*7)%4)*.25
                rect=(u+.003,v+.004,u+.497,v+.246)
                if j%3==0:rect=(u+.497,v+.004,u+.003,v+.246)
                b.wall('home_drip',x1,x2,z,sill,rect=rect)
                b.wall(mat,x1,x2,sill+hh,z+STOREY)
                b.wall(mat,x1,xl,sill,sill+hh)
                b.wall(mat,xr,x2,sill,sill+hh)
                _res_window(s,b,r,x,window_w,sill,hh,mat,guard=(r.random()<(0.6 if k<2 else .265)))
                if k>0 and r.random()<(.57 if not end else .29):
                    _air(s,b,r,x+r.uniform(-.34,.399),z+.432)
                elif k>0 and r.random()<.089:_laundry(s,r,x,z+2.31,window_w+.5,-.14)
        if kind=='bay':
            s.box((x,-bay_depth/2,eave),(pitch+.09,bay_depth+.19,.177),TRIM)
            s.box((x,-bay_depth/2,eave+.1),(pitch+.14,bay_depth+.259,.055),ROSE,rot=(.085,0,0))
        if kind in ('stair','fins') or (kind=='plain' and j==0):
            _pipe(s,x1+.105,eave)
        elif kind=='lite' and not end and j%5==3:
            _pipe(s,x2-.108,eave)
        if kind=='lite' and not end and r.random()<.21:
            s.box((x1+.278,-.114,1.412),(.383,.218,.652),r.choice((STEEL,LOW,SLATE)),detail=1)
            s.box((x1+.282,-.226,1.53),(.22,.018,.131),SHADE,detail=1)
            s.rod((x1+.23,-.054,.035),(x1+.23,-.054,1.13),.029,GRAY,n=6,detail=1)
    # Continuous cornice below the cream storey. It bends around balconies.
    for j,kind in enumerate(kinds):
        if kind in ('bay','stair','fins'):continue
        x=start+pitch*(j+.5)
        s.box((x,-.018,eave-STOREY+.126),(pitch,.089,.312),TRIM)
        s.box((x,-.068,eave-STOREY-.037),(pitch,.041,.049),LOW,detail=1)
    s.box((0,-.019,eave+.134),(w,.094,.148),LOW)
    if not end:
        # Faintly sagging cables, all fixed to the façade, never over the campus.
        for c in range(2):
            zz=3.09+c*.072
            points=[]
            for j in range(cols+1):
                points.append((start+j*pitch,-.123,zz))
                if j<cols:
                    points.append((start+(j+.5)*pitch,-.158,zz-r.uniform(.06,.198)))
            s.path(points,.011+(c*.003),BLACK,n=4,detail=1)
    b.emit(s)

def _solar(s,x,y,z,angle):
    with s.group((x,y,z),angle):
        s.box((0,.329,.052),(1.81,.23,.138),LOW,detail=1)
        s.box((0,-.45,.052),(1.74,.21,.138),LOW,detail=1)
        s.rod((-.91,.34,.956),(.91,.34,.956),.189,'home_aluminum',n=10,detail=1)
        s.rod((-.946,.34,.956),(-.904,.34,.956),.186,'home_tank',n=10,detail=1)
        s.rod((.946,.34,.956),(.904,.34,.956),.186,'home_tank',n=10,detail=1)
        s.path([(.945,.34,.918),(1.031,.34,.91),(1.031,.34,.151),
                (.942,.204,.106),(.83,-.38,.096)],.035,PIPE,n=5,detail=2)
        for side in (-1,1):
            u=side*.75
            s.rod((u,.332,.084),(u,.332,.96),.029,GRAY,n=4,detail=1)
            s.rod((u,-.487,.058),(u,.366,.86),.027,GRAY,n=4,detail=1)
        s.box((0,-.087,.463),(1.4,1.064,.08),'home_tank',rot=(.73,0,0),detail=1)
        for i in range(13):
            u=(i-6)*.10
            s.rod((u,-.49,.143),(u,.27,.86),.036,'home_windshield',n=6,detail=2)

def _roof(s,r,w,d,h,near=True,angle=pi):
    # Satellite imagery shows a broad flat centre and a shallow tiled skirt.
    eave=h+.21
    rise=.941 if near else .718
    z=eave+rise
    s.box((0,0,eave-.026),(w+.39,d+.39,.105),LOW)
    s.box((0,0,eave+.068),(w-.118,d-.118,.11),'home_felt')
    for length,depth,angle in ((w,d,0),(w,d,pi),(d,w,pi/2),(d,w,-pi/2)):
        with s.group((0,0,0),angle):
            a=length/2+.271;b=depth/2+.271;m=1.074
            u0=.27
            # Both long and short roof edges are mitred to meet at the corners.
            v=[(-a,-b,eave),(a,-b,eave),(a-m,-b+m,z),(-a+m,-b+m,z)]
            uv=[(u/2.4+u0,dy/2.10) for u,dy in [(-a,0),(a,0),(a-m,hypot(m,rise)),(-a+m,hypot(m,rise))]]
            s.mesh(v,[(0,1,2,3)],ROSE,uv)
            s.box((0,-b+m,z-rise*.5),(2*(a-m)+.06,.174,rise+.042),LOW)
            s.box((0,-b+m,z+.036),(2*(a-m)+.127,.227,.064),ROSE)
            s.box((0,-b+.022,eave-.022),(2*a,.09,.111),'home_rust')
            if near:
                s.rod((-a,-b,eave+.037),(-a+m,-b+m,z+.039),.078,ROSE,n=7,detail=1)
                s.rod((-a,-b-.034,eave-.008),(a,-b-.034,eave-.008),.039,ROSE,n=7,detail=1)
                # A slight scallop under the eave, only in offline views.
                if length>w*.65:
                    for j in range(round((length+.3)*4.12)):
                        xx=-a+.12+j*.24
                        s.rod((xx,-b,eave+.012),(xx,-b+.112,eave+.012+rise*.112/m),.036,ROSE,n=5,detail=2)
    if not near:return
    # Aged strips of patched waterproofing; only above the roof membrane.
    repairs=Random(1748+int(w)*23)
    for i in range(int(w*.24)):
        x=repairs.uniform(-.42*w,.42*w)
        y=repairs.uniform(-.28*d,.28*d)
        s.box((x,y,eave+.127),(repairs.uniform(.21,1.43),repairs.uniform(.48,1.64),.009),
              repairs.choice(('home_offwhite',LOW,GRAY)),rz=repairs.uniform(-.047,.047),detail=1)
    for i in range(1,int(w/3.2)):
        s.box((-w*.5+i*3.2,0,eave+.124),(.02,d-1.75,.009),LOW,detail=2)
    for j in range(max(1,round(w/17))):
        x=-w/2+(j+.5)*(w/round(w/17))
        by=r.choice((-.9,1.4))
        s.box((x,by,eave+.767),(2.78,2.91,1.55),r.choice((CEMENT,CREAM,CLAY)))
        s.box((x,by,eave+1.604),(3.04,3.137,.149),TRIM)
        s.box((x,by-1.468,eave+.686),(.783,.057,1.269),SLATE,detail=1)
        s.box((x-.33,by-1.51,eave+.686),(.048,.052,.243),STEEL,detail=2)
        # Tank/collector pairs share a feed pipe on the flat roof membrane.
        for sign in (-1,1):
            if repairs.random()<.16:continue
            row=by-.73*sign
            for j in range(repairs.choice((1,1,2,2,3))):
                xx=x+sign*(2.76+j*2.214)
                if abs(xx)>w*.5-2.2:continue
                _solar(s,xx,row,eave+.136,-angle+repairs.uniform(-.11,.14))
            s.path([(x+sign*1.39,by,eave+.468),(x+sign*1.71,by,eave+.173),
                    (x+sign*2.16,row+.39,eave+.173),(x+sign*2.71,row+.39,eave+.173)],
                   .046,'home_offwhite',n=6,detail=1)
        if repairs.random()<.55:
            s.rod((x+.83,by+1.,eave+1.68),(x+.83,by+1.,eave+3.08),.029,STEEL,n=5,detail=1)
            s.rod((x+.3,by+.39,eave+2.97),(x+1.34,by+1.6,eave+2.97),.024,GRAY,n=4,detail=1)
        s.box((x,by,eave+1.69),(2.79,2.91,.04),'home_felt',detail=1)
    for j in range(round(w/3.1)):
        x=r.uniform(-w*.444,w*.444)
        y=r.choice((-1,1))*r.uniform(2.67,d*.5-1.4)
        if r.random()<.57:
            s.box((x,y,eave+.456),(.47,.47,.73),CEMENT)
            s.box((x,y,eave+.842),(.59,.59,.072),LOW)
        else:
            s.rod((x,y,eave+.125),(x,y,eave+1.14),.093,GRAY,n=7,detail=1)
            s.rod((x,y,eave+1.14),(x,y,eave+1.251),.184,STEEL,n=8,r2=.093,detail=1)

def _atlas(b,w,n,family,y=0,offset=0):
    # Full-storey UV boundaries avoid rows of cropped windows.
    bottom=PLINTH;top=bottom+n*STOREY
    if family=='brick':
        count=max(.5,round(w/9)*.5)
        b.wall('home_brick',-w/2,w/2,bottom,top-STOREY,y,(offset,0,offset+count,(n-1)/4))
        b.wall('home_cream',-w/2,w/2,top-STOREY,top,y,(offset,.75,offset+count,1))
    else:
        count=max(.5,round(w/9)*.5)
        b.wall('home_'+family,-w/2,w/2,bottom,top,y,(offset,0,offset+count,n/4))
    b.wall(LOW,-w/2,w/2,-.41,bottom,y)
    b.wall(TRIM,-w/2,w/2,top,top+.323,y)
    
def _gable17(s,w,n):
    # In the west-facing pitch photograph the eastern end is blank red brick.
    # This is the public building marker above the court, not a unit address.
    b=_Patches()
    h=PLINTH+n*STOREY
    left=-w*.5;right=w*.5
    b.wall(LOW,left,right,-.22,PLINTH)
    b.wall(CLAY,left,right,PLINTH,h-STOREY)
    b.wall(CREAM,left,right,h-STOREY,h+.22)
    s.box((0,-.03,h-STOREY+.137),(w,.12,.334),TRIM)
    s.box((0,-.093,h-STOREY-.036),(w,.046,.052),LOW)
    s.box((0,-.028,h+.118),(w,.092,.161),LOW)
    # South corner is a narrow stack of glazed landings. Photographs give
    # the visible face; returns and the rear connection have estimated depth.
    r=Random(1717)
    for i in range(n):
        z=PLINTH+i*STOREY
        x=left+.883
        if i in (1,3):
            s.box((x,-.18,z+1.45),(1.756,.41,2.90),TRIM)
            s.box((x,-.2,z+.1),(1.812,.456,.105),CEMENT)
        else:
            _balcony(s,b,r,x,1.875,z,i,TRIM,.47)
    s.box((left+.886,-.219,h+.05),(1.92,.547,.152),TRIM)
    for p in (2.32,2.57,3.13):
        _pipe(s,p,h)
    for p in (-.93,.24):
        s.rod((left,-.052,3.01+p*.094),(right,-.052,3.01+p*.094),.023,
              BLACK if p>0 else PIPE,n=5)
    # Small shield with inset border and white "17" strokes.
    x=-.72;z=7.64
    for i,c in enumerate(('home_plaque',SASH,'home_plaque')):
        k=1-i*.067
        vertices=[(x+u*k,-.030-.0075*i,z+t*k) for u,t in
                  ((0,-.55),(.328,-.309),(.37,.48),(-.37,.48),(-.328,-.309))]
        s.mesh(vertices,[(0,1,2,3,4)],c)
    for a,c in (((-.245,.083),(-.129,.194)),((-.129,.194),(-.129,-.175)),
                ((-.208,-.175),(-.062,-.175)),((-.049,.171),(.166,.171)),
                ((.166,.171),(.036,-.181)),((-.197,-.273),(.19,-.273))):
        s.rod((x+a[0],-.067,z+a[1]),(x+c[0],-.067,z+c[1]),.021,SASH,n=5)
    for i in (-1,1):
        s.box((x+.234+i*.042,-.056,z+.083),(.018,.02,.173),SASH)
        s.box((x+.234,-.058,z+.083+i*.039),(.152,.019,.018),SASH)
    b.emit(s)

def _near_block(s,r,idx):
    (cx,cy),w,d,n,angle,cols=NEAR[idx]
    h=PLINTH+n*STOREY
    with s.group((cx,cy,0),angle,name='estate_%d'%idx):
        s.collider((0,0,h*.5),(w,d,h))
        with s.group((0,-d/2,0)):
            _face(s,r,w,n,cols,idx)
        with s.group((0,d/2,0),pi):
            b=_Patches()
            _atlas(b,w,n,'brick')
            count=max(.5,round(w/9)*.5)
            bay=w/(count*2)
            for k in range(round(count*2)):
                centre=-w*.5+(k+.5)*bay
                if k%2:
                    for f in range(n):
                        z=PLINTH+f*STOREY
                        s.box((centre,-.12,z+.073),(bay*.19,.32,.181),TRIM)
                        s.box((centre,-.19,z+.81),(bay*.19,.121,.079),GRAY,detail=1)
                elif idx in (0,1,2,4):
                    for f in range(n):
                        mat=CREAM if f==n-1 else CLAY
                        _balcony(s,b,r,centre,bay*.289,PLINTH+f*STOREY,f,mat,.741)
                    s.box((centre,-.376,h),(bay*.291,.87,.185),TRIM)
            b.emit(s)
            for j in range(max(2,int(w/12))):
                x=-w/2+5+j*11.91
                _pipe(s,x,h)
            s.box((0,-.014,h-STOREY),(w,.043,.185),TRIM)
        for side in (-1,1):
            with s.group((side*w/2,0,0),side*pi/2):
                if idx==0 and side==-1:
                    _gable17(s,d,n)
                elif side in ENDS[idx]:
                    _face(s,r,d,n,5,idx,True)
                else:
                    b=_Patches()
                    b.wall(CLAY,-d/2,d/2,-.12,h-STOREY)
                    b.wall(CREAM,-d/2,d/2,h-STOREY,h+.211)
                    b.emit(s)
                    s.box((0,-.024,h-STOREY),(d,.071,.198),TRIM)
                    _pipe(s,d/2-.59,h)
        _roof(s,r,w,d,h,angle=angle)

def _wheel(s,x,y,z,r,side,width=.19,spokes=14,detail=0):
    s.rod((x,y,z),(x,y+width*side,z),r,'home_rubber',n=spokes,detail=detail)
    # UV-mapped disk clipped to the tyre, with a subtle inset at the hub.
    v=[];uv=[]
    for j in range(spokes):
        a=j*2*pi/spokes
        u=cos(a);w=sin(a)
        v.append((x+r*.987*u,y+side*(width+.002),z+r*.987*w));uv.append((.5+u*.497,.5+w*.497))
    f=list(range(spokes))
    if side>0:f.reverse()
    s.mesh(v,[f],TIRE,uv,smooth=True,detail=detail)

def _car(s,r,p,angle,kind=0,near=False):
    # Vary roof curvature, boot length and rear rake between sedan, hatchback, SUV.
    paint=r.choice((PAINT[0],PAINT[0],*PAINT))
    glass='home_windshield'
    back=(-2.267,-1.954,-2.255)[kind]
    rear=(-1.527,-1.867,-1.971)[kind]
    front=(1.295,1.182,1.207)[kind]
    roof=(1.463,1.491,1.63)[kind]
    height=(.87,.909,1.02)[kind]
    axle1=(-1.369,-1.231,-1.354)[kind]
    axle2=(1.381,1.292,1.361)[kind]
    radius=(.306,.301,.335)[kind]
    bw=(.864,.839,.89)[kind]
    k=0 if near else 1
    with s.group(p,angle):
        s.collider(((back+2.211)/2,0,.694),(2.211-back,2*bw,1.107))
        s.collider((-.23,0,(roof+1.015)/2),(2.06,bw*1.58,roof-1.015))
        # A continuous loft with narrowed bumpers and wheel arches cut in silhouette.
        v=[];f=[];uv=[]
        for x in [back,back+.145,axle1-.42,axle1-.342,axle1-.218,axle1,axle1+.218,
                  axle1+.342,axle1+.42,0,axle2-.42,axle2-.342,axle2-.218,axle2,
                  axle2+.218,axle2+.342,axle2+.42,2.119,2.221]:
            dx=min(abs(x-axle1),abs(x-axle2))
            base=.183 if dx>=.378 else radius+sqrt(max(.001,(radius+.057)**2-dx**2))
            z=height
            narrowing=max(0,x-1.84)*.262+max(0,(back+.291)-x)*.34
            wid=bw-narrowing
            if x>1.23:z-=.176*(x-1.23)**1.35
            if x<rear:z-=.15*abs(rear-x)
            a=len(v)
            for y,u in ((-wid+.056,base),(-wid,base+(z-base)*.46),(-wid+.015,z-.075),
                         (-wid+.091,z),(0,z+.018),(wid-.091,z),(wid-.015,z-.075),
                         (wid,base+(z-base)*.46),(wid-.056,base)):
                v.append((x,y,u));uv.append((x,u))
            if a:
                for j in range(8):f.append((a+j-9,a+j,a+j+1,a+j-8))
        s.mesh(v,f,paint,uv,smooth=True)
        for a,flip in ((0,False),(len(v)-9,True)):
            face=list(range(9))
            if flip:face.reverse()
            s.mesh(v[a:a+9],[face],paint)
        s.box(((back+2.09)/2,0,.338),(2.09-back,1.452,.216),'home_rubber')
        b=_Patches()
        a0,a1=rear,front
        b0,b1=rear+(.701,.32,.391)[kind],front-(.91,.89,.869)[kind]
        y0=bw-.079;y1=bw-.222
        lo=height-.032;hi=roof-.054
        # Windshields with painted borders and a shallow crown across the roof.
        for i,(a,x) in enumerate(((a0,b0),(a1,b1))):
            pts=[(a,-y0,lo),(a,y0,lo),(x,y1,hi),(x,-y1,hi)]
            if not i:pts.reverse()
            b.quad(glass,pts)
        v=[];f=[]
        for i,t in enumerate((0.,.16,.48,.87,1.)):
            x=b0+t*(b1-b0)
            for j,a in enumerate((-1.,-.88,0,.88,1.)):
                height_roof=hi+.039*(1-abs(a))+.024*sin(t*pi)
                v.append((x,a*y1,height_roof))
                index=len(v)-1
                if i*j:f.append((index-6,index-1,index,index-5))
        s.mesh(v,f,paint,smooth=True)
        for side in (-1,1):
            # Side glazing and three structural pillars embedded in the same sloped surface.
            tail=[(a0,b0),(a0+.145,b0+.115),(-.255,-.314),(-.155,-.197),(a1-.139,b1-.11),(a1,b1)]
            for i,((x,u),(y,v)) in enumerate(zip(tail,tail[1:])):
                pts=[(x,y0*side,lo),(y,y0*side,lo),(v,y1*side,hi),(u,y1*side,hi)]
                if side>0:pts.reverse()
                b.quad((paint,glass,BLACK,glass,paint)[i],pts)
            s.box(((a0+a1)*.5,side*y0,lo+.008),(a1-a0,.03,.042),SLATE,detail=k)
            # rubber sills, split lines, door pulls and a small painted mirror
            s.box((.005,side*(bw-.025),.213),(axle2-axle1-.8,.063,.083),SLATE,detail=k)
            for x in (-.915,-.012):
                s.box((x,(bw+.014)*side,height-.129),(.148,.029,.031),'home_aluminum',detail=k)
            s.box((-.226,side*bw,(height+.14)/2),(.011,.009,height-.305),SLATE,detail=1)
            s.rod((front-.45,side*(y0-.028),lo+.063),(front-.47,side*(bw+.045),lo+.109),
                  .029,BLACK,n=5,detail=k)
            s.ball((front-.47,side*(bw+.099),lo+.145),(.082,.103,.056),paint,n=7,detail=k)
            for x in (axle1,axle2):
                _wheel(s,x,(bw-.156)*side,radius,radius,side,width=.173,spokes=14 if near else 10)
            s.box((2.213,side*.512,height-.333),(.039,.324,.124),'home_lamp',rot=(0,.07,.112*side),detail=k)
            s.box((back+.014,side*.502,height-.263),(.055,.392,.156),'home_stop',rz=-.092*side,detail=k)
            if near:
                # One-piece acrylic tail lenses, receding onto the shoulders.
                s.box((back+.095,side*(bw-.082),height-.271),(.255,.059,.146),'home_stop',rz=side*.36,detail=1)
                s.box((back-.017,side*.511,height-.274),(.018,.226,.028),'home_lamp',detail=1)
                s.box((back-.023,side*.572,height-.207),(.019,.233,.023),'home_stop',detail=1)
                s.box((back+.001,side*.575,.338),(.053,.173,.035),'home_stop',detail=1)
                s.box((2.227,side*.491,height-.356),(.024,.153,.012),'home_aluminum',detail=1)
                s.box((2.227,side*.591,height-.288),(.036,.187,.016),'home_lamp',detail=1)
                for x0,x1 in ((a0,b0),(a1,b1)):
                    s.rod((x0,y0*side,lo),(x1,y1*side,hi),.031,paint,n=6,detail=1)
                s.rod((b0,y1*side,hi),(b1,y1*side,hi),.028,paint,n=6,detail=1)
                # Soft black arch liner outlines the gap around each tyre.
                for x0 in (axle1,axle2):
                    path=[(x0+(radius+.047)*cos(pi*j/12),(bw-.006)*side,
                           radius+(radius+.047)*sin(pi*j/12)) for j in range(13)]
                    s.path(path,.019,SLATE,n=4,detail=2)
            if kind==2:
                s.rod((b0+.028,.536*side,roof+.014),(b1-.041,.536*side,roof+.014),.027,'home_aluminum',n=6,detail=1)
        s.box((2.226,0,height-.436),(.023,.617,.188),BLACK)
        s.box((back-.008,0,height-.363),(.022,.594,.177),SLATE)
        for x in [2.247,back-.032]:
            s.box((x,0,height-.379),(.027,.431,.129),'home_plate',detail=k)
            if near:
                for side in (-1,1):
                    s.box((x+.016*(1 if x>0 else -1),side*.206,height-.379),(.006,.006,.123),SASH,detail=2)
                for j in (-.05,.05):
                    s.box((x+.016*(1 if x>0 else -1),0,height-.379+j),(.006,.412,.004),SASH,detail=2)
        if near:
            # Enamel spoiler, rear wiper, hatch trim, sill and exhaust. No
            # copied vehicle ID or manufacturer's logo is present.
            s.box((back-.008,0,height-.255),(.047,1.062,.031),'home_aluminum',detail=1)
            s.ball((back-.021,0,height-.154),(.025,.044,.038),'home_aluminum',n=8,detail=1)
            s.box((back+.027,0,.258),(.138,1.376,.094),BLACK,detail=1)
            s.box((back-.016,0,.353),(.084,1.351,.061),paint,detail=1)
            s.rod((back-.033,.486,.221),(back+.254,.486,.221),.053,'home_aluminum',n=9,detail=1)
            s.rod((back-.036,.486,.221),(back-.03,.486,.221),.042,BLACK,n=9,detail=1)
            if kind:
                s.box((b0-.032,0,hi+.028),(.181,2*y1+.016,.06),paint,detail=1)
                s.box((b0-.119,0,hi+.017),(.016,.434,.024),'home_stop',detail=1)
                s.rod((a0-.011,.05,lo+.05),(a0+.032,.331,lo+.15),.017,BLACK,n=6,detail=2)
                s.rod((a0+.033,.117,lo+.151),(a0+.029,.556,lo+.151),.013,BLACK,n=5,detail=2)
        for j in range(3):
            s.box((2.24,0,height-.533+j*.025),(.015,.574,.008),STEEL,detail=2)
        b.emit(s)

def _scooter(s,r,p,angle):
    mat=r.choice((*PAINT,'home_board',GREEN))
    with s.group(p,angle):
        s.collider((0,0,.516),(1.764,.588,1.055))
        with s.section('housing',detail=1):
            for x in (-.542,.568):
                s.rod((x,-.071,.215),(x,.071,.215),.213,'home_rubber',n=14)
                s.rod((x,-.076,.215),(x,.076,.215),.131,GRAY,n=12)
                s.rod((x,-.085,.215),(x,.085,.215),.089,TRIM,n=11)
            s.box((-.054,0,.253),(.926,.365,.091),mat)
            s.box((-.306,0,.433),(.678,.396,.367),mat)
            s.ball((-.316,0,.646),(.417,.213,.093),BLACK,n=10)
            s.box((.325,0,.539),(.183,.409,.622),mat,rot=(0,.164,0))
            for y in (-.094,.094):
                s.rod((.568,y,.217),(.414,y,1.037),.034,GRAY,n=6)
            s.rod((.394,-.31,1.067),(.394,.31,1.067),.027,BLACK,n=6)
            s.ball((.419,0,1.006),(.115,.192,.093),mat,n=9)
            s.ball((.499,0,1.006),(.066,.094,.065),'home_lamp',n=8)
            s.rod((.398,-.225,1.105),(.379,-.274,1.285),.012,GRAY,n=5)
            s.ball((.376,-.286,1.298),(.024,.082,.05),BLACK,n=7)
            s.box((-.646,0,.291),(.204,.129,.092),'home_stop')
            s.rod((-.096,-.083,.246),(-.139,-.205,.013),.013,BLACK,n=5)
            if r.random()<.59:
                s.box((-.702,0,.768),(.359,.404,.34),r.choice((mat,BLACK)))
                s.box((-.705,0,.93),(.365,.414,.034),SLATE)
            if r.random()<.47:
                s.ball((-.25,0,.81),(.152,.135,.126),r.choice(('home_milk',mat)),n=9)

def _parking(s,r):
    # Main entrance walk x=-2.5..2.5 and the central approach are left clear.
    for x,y,a,kind in (
        (-38.,-3.922,.015,0),(-17.73,-3.83,pi-.018,2),
        (21.32,-3.89,-.014,0),(47.65,-3.935,pi+.024,1),
        (-53.15,8.44,.142,1),(-62.48,9.12,-.086,2),
        (-71.2,7.53,pi+.087,0),(-74.89,32.6,.045,0),(-52.54,38.23,-.077,1),
    ):
        _car(s,r,(x,y,.018),a,kind,near=True)
    for a,b in [(-84,-43),(-36,-9),(9,31),(38,55)]:
        for x in range(a,b,3):
            if r.random()<.37:continue
            _car(s,r,(x+r.uniform(-.136,.136),-21.13+r.uniform(-.19,.18),.019),
                 r.choice((-pi/2,pi/2))+r.uniform(-.061,.061),r.randrange(3))
    for x,y,n,a in [(-10.94,-4.89,3,1.22),(10.44,-4.81,4,1.33),(-47.37,-4.63,2,1.18),
                    (-60.11,13.68,4,1.42),(-69.57,30.44,3,-1.55)]:
        for j in range(n):
            _scooter(s,r,(x+j*.78,y+r.uniform(-.12,.12),.012),a+r.uniform(-.121,.108))

# Insets based on the aerial reference. The columns are X, Y, length, depth,
# estimated stories, yaw and wall family. All positions are approximate.
MIDDLE = (
    (-67,61.72,38,9.40,5,pi,'brick'),
    (-108,53.,35,12.,6,pi,'ash'),
    (-99,14.,29,9.,3,-pi/2,'cream'),
    (-93.5,-11.5,66.,11.,5,pi,'brick'),
    (-51.,-36.,86.,13.,5,pi,'brick'),
    (31.,-35.,48.,14.,5,pi,'ash'),
    (-92.,-64.,68.,11.,5,pi,'brick'),
    (-23.,-63.,49.,11.,5,pi,'brick'),
    (31.,-61.,48.,13.,5,pi,'ash'),
    (-92.,-91.,68.,11.,5,pi,'brick'),
    (-23.,-89.,49.,11.,5,pi,'brick'),
    (39.,-92.,29.,13.,6,pi,'ash'),
    (-115.,-37.,18.,12.,4,pi,'cream'),
    (19.,-91.,14.,8.,2,pi,'ash'),
)

def _mid(s,r,record,near=False):
    x,y,w,d,n,angle,fam=record
    h=PLINTH+n*STOREY
    extras=Random(round(17*y-131*x))
    with s.group((x,y,0),angle,name='estate_timerow'):
        if near:s.collider((0,0,h/2),(w,d,h))
        for length,depth,t in ((w,d,0),(w,d,pi),(d,w,pi/2),(d,w,-pi/2)):
            b=_Patches()
            with s.group((depth*.5*sin(t),-depth*.5*cos(t),0),t):
                offset=r.choice((0,.5))
                _atlas(b,length,n,fam,offset=offset)
                if not near and length==d and fam in ('ash','brick','cream'):
                    # Firewalls are relatively blank on the short sides.
                    side=extras.choice((1,-1))
                    u,v=sorted((side*length*.5,side*length*extras.uniform(-.22,-.025)))
                    b.wall(CLAY if fam=='brick' else CEMENT,u,v,PLINTH,h,-.108)
                    s.box(((u+v)/2,-.046,h*.5),(v-u,.107,h),LOW)
                elif not near and length==w and abs(x)+abs(y)<307:
                    count=max(1,round(length/9))
                    pitch=length/count
                    relief=extras.uniform(.29,.78)
                    for col in range(count):
                        xc=-length/2+pitch*(col+.5)
                        if fam=='ash':
                            a=xc-pitch*.25
                            # The atlas already contains recessed glass, so the
                            # added balcony slabs align to its wide window bay.
                            for k in range(1,n):
                                s.box((a,-relief*.46,k*STOREY+.27),(pitch*.362,relief,.165),TRIM)
                            for sign in (-1,1):
                                s.box((a+sign*pitch*.176,-relief*.42,.5*h),(.119,relief,h),CEMENT)
                        if col%2==0:
                            s.box((xc+pitch*.46,-.075,.5*h),(.107,.136,h),PIPE)
                        if col%3==0:
                            s.box((xc,-.17,1.526),(2.04,.389,2.731),LOW)
                            s.box((xc,-.379,1.414),(1.54,.051,2.36),GREEN)
                            s.box((xc,-.51,2.963),(2.31,1.161,.131),TRIM)
                if near and fam=='brick':
                    s.box((0,-.015,h-STOREY+.033),(length,.076,.196),TRIM)
                if near and length==w:
                    count=max(1,round(w/18))
                    for col in range(count):
                        a=-w/2+(col+.25)*w/count
                        s.box((a,-.312,1.52),(2.15,.79,2.92),LOW)
                        s.box((a,-.714,1.43),(1.65,.03,2.36),GREEN)
                        s.box((a,-.63,2.89),(2.6,1.41,.18),TRIM)
                        s.rod((a+1.243,-.096,.21),(a+1.243,-.096,h),.057,PIPE,n=6)
                b.emit(s)
        if fam=='brick':
            _roof(s,r,w,d,h,False)
        else:
            s.box((0,0,h+.256),(w+.29,d+.231,.186),'home_felt')
            s.box((0,0,h+.101),(w+.36,d+.283,.156),CEMENT)
        for i in range(max(1,round(w/20))):
            a=-w/2+(i+.5)*w/max(1,round(w/20))
            s.box((a,0,h+.94),(3.82,3.14,1.452),LOW)
            s.box((a,0,h+1.721),(4.091,3.421,.166),CEMENT)
        if near or abs(x)+abs(y)<305:
            for i in range(round((.26 if near else .144)*w)):
                p=(extras.uniform(-.454*w,.454*w),extras.choice((-1,1))*d*.298,h+.624)
                s.box(p,(.48,.51,1.06),CEMENT,detail=1 if near else 0)

def _tower(s,r,x,y,w,d,n,angle,style,detail=True):
    h=STOREY*n+PLINTH
    wall=('ash','tower','porch','office')[style]
    spine=(LOW,'home_milk','home_offwhite',SLATE)[style]
    cap=TRIM if style%2 else SLATE
    with s.group((x,y,0),angle,name='skyline'):
        for length,depth,t in ((w,d,0),(w,d,pi),(d,w,pi/2),(d,w,-pi/2)):
            b=_Patches()
            with s.group((depth*.5*sin(t),-depth*.5*cos(t),0),t):
                _atlas(b,length,n,wall)
                if detail:
                    count=max(1,round(length/18))
                    for i in range(count):
                        x0=(i+.5)*length/count-length*.5
                        e=length/count
                        if length==w:
                            s.box((x0-e*.112,-.36,h*.504),(e*.104,.83,h*1.015),spine)
                            s.box((x0-e*.112,-.78,h*.97),(e*.109,.084,h*.083),cap)
                            if i%2==0:
                                s.box((x0+e*.403,-.17,h*.52),(.39,.518,h*.972),TRIM)
                        else:
                            s.box((x0-e*.109,-.44,h*.509),(e*.233,1.012,h*1.028),spine)
                    if t==0 and style in (0,1,2):
                        # Small projecting balconies catch real light at the skyline.
                        for i in range(count):
                            e=length/count
                            x0=(i+.5)*e-length*.5
                            xc=x0+e*(.235 if style==2 else -.24)
                            for k in range(2,n-1):
                                s.box((xc,-.447,k*STOREY+.293),(e*.257,1.048,.229),TRIM)
                                s.box((xc,-.937,k*STOREY+.764),(e*.251,.157,.813),spine)
                    for i in (2,n-3):
                        s.box((0,-.092,i*STOREY+.214),(length+.51,.25,.325),cap)
                b.emit(s)
        s.box((0,0,h+.282),(w+.84,d+.766,.759),cap)
        for j in range(max(1,round(w/29))):
            x0=(j+.5)*w/max(1,round(w/29))-w/2
            hh=3.36 if detail else r.uniform(1.75,4.45)
            s.box((x0,d*.15,h+.55+hh*.5),(min(9.75,w*.41),d*.56,hh),spine)
            if detail:
                s.box((x0,d*.15,h+.57+hh),(min(9.75,w*.41)+.604,d*.56+.713,.415),cap)
                if r.random()<.36:
                    s.rod((x0,d*.11,h+hh+.42),(x0,d*.11,h+hh+6.75),.069,GRAY,n=4)
        if detail and style==2:
            # Open rooftop screen at two corners.
            for side in (-1,1):
                a=side*(w*.5-2.604)
                for i in (-1,1):s.box((a+i*2.14,-d*.4,h+1.69),(.393,.513,2.96),spine)
                s.box((a,-d*.4,h+3.09),(4.86,.713,.359),spine)

def _context(s,r):
    # Broad late-20th-century estates near the two main north-south roads.
    for row in (
        (-182.,-14.,46.,12.,6,pi/2,'ash'),(-232.,-10.,52.,13.,6,pi/2,'cream'),
        (-216.,-71.,70.,12.,4,pi,'cream'),(-167.,-72.,26.,16.,4,pi/2,'ash'),
        (-191.,37.,67.,14.,6,pi,'cream'),(-236.,47.,23.,13.,6,pi,'ash'),
        (-120.,101.,38.,15.,5,pi/2,'brick'),(-118.,136.,32.,14.,5,0,'cream'),
        (-163.,167.,54.,11.,6,pi/2,'ash'),(-83.,182.,51.,12.,7,0,'ash'),
        (10.,181.,63.,16.,6,0,'brick'),(123.,167.,68.,12.,7,0,'brick'),
        (108.,107.,36.,12.,6,0,'brick'),(102.,71.,33.,16.,6,0,'cream'),
        (122.,24.,62.,15.,6,0,'ash'),(117.,-5.,57.,16.,6,0,'porch'),
        (107.,-49.,41.,13.,6,0,'brick'),(108.,-82.,41.,11.,6,0,'brick'),
        (117.,-116.,54.,14.,6,0,'brick'),(47.,-145.,51.,12.,5,pi*.5,'cream'),
        (-116.,-151.,63.,14.,5,0,'ash'),(-44.,-157.,53.,14.,5,0,'ash'),
    ):
        _mid(s,r,row)
    # Staggered skyline silhouettes. Local guest towers follow the WNW mass
    # visible on the satellite image. Outer rows are a scene-design estimate.
    for t in (
        (-199,94,54,18,25,0,2),(-263,94,58,18,25,0,2),(-329,94,61,18,24,0,2),
        (-241,176,39,17,17,0,1),(-286,183,37,17,17,0,1),
        (-369,-169,41,21,27,0,2),(-422,-168,45,22,27,0,2),(-403,-220,45,22,27,0,2),
        (-173,-215,51,21,15,0,0),(-112,-225,53,21,15,0,0),
        (169,-118,41,16,17,0,3),(222,-117,42,16,17,0,3),
        (173,-12,37,18,19,0,2),(177,68,43,18,19,0,2),
        (197,172,43,18,23,0,1),(254,170,42,18,23,0,1),
        (79,253,48,16,19,0,3),(23,256,43,16,14,0,2),
        (-84,271,32,18,12,0,0),
        (-13,295,39,13,8,0,1),(-142,252,48,15,10,0,0),
        (-203,228,51,16,15,0,2),
    ):
        _tower(s,r,*t)
    # Sparse, irregular outer clusters, not a uniform curtain of buildings.
    for cx,cy,count,spacing,storeys,angle in (
        (-438,48,3,49,19,pi*.5),(-453,248,4,49,24,0),
        (-249,326,4,52,27,0),(-10,386,3,53,11,0),
        (179,401,4,52,24,0),(385,282,4,44,26,pi*.5),
        (334,48,3,56,16,pi*.5),(396,-128,4,54,22,pi*.5),
        (245,-262,4,46,29,0),(54,-342,4,54,24,0),
        (-208,-365,4,61,17,0),(-338,-329,2,44,28,0),
    ):
        fam=r.choice((0,1,2,2,3))
        if cx==-249:fam=2
        for i in range(count):
            dist=(i-(count-1)*.5)*spacing
            x=cx+dist*cos(angle)+r.uniform(-3,3);y=cy+dist*sin(angle)+r.uniform(-3,3)
            _tower(s,r,x,y,spacing*.758,r.choice((14,16,17)),storeys+r.choice((0,0,1,-2)),
                   angle,fam,False)
    for j in range(72):
        angle=(j+.5)*pi/36
        rad=r.uniform(510,569)
        _tower(s,r,cos(angle)*rad,sin(angle)*rad,r.uniform(31,46),r.uniform(16,26),
               r.randint(6,13),0 if abs(cos(angle))<.61 else pi/2,r.randrange(4),False)

def build_neighborhood(s):
    """Append static context meshes and coarse colliders to an existing Scene."""
    _materials(s)
    with s.section('housing'):
        for idx in range(len(NEAR)):
            _near_block(s,Random(771+idx),idx)
        r=Random(31047)
        for record in MIDDLE:_mid(s,r,record,True)
        _parking(s,Random(89746))
    with s.section('distant'):
        _context(s,Random(46124))
        _outside(s)

def earthwork(x,y):
    """Cleared northern parcel. Height, off-axis track and bare patch guide.
    Shape inferred from the working overhead view, not a survey of the lot."""
    import numpy as np
    mounds=[
        (-65,99,19,12,1.55),(-42,96,11,8,1.99),(-11,88,14,9,1.04),
        (32,86,17,6,1.34),(-17,122,13,11,2.46),(27,121,15,9,2.32),
        (11,114,10,8,1.55),(-54,121,16,11,2.15),(0,133,11,7,1.94),
        (-79,129,8,18,.93)]
    bank=0.
    for u,v,w,d,h in mounds:
        r=((x-u)/w)**2+((y-v)/d)**2
        bank=bank+h*np.maximum(0.,1-r*.47)**2
    track=y-100-.062*x-.98*np.sin(x*.14)
    margin=np.minimum(1,np.maximum(0,np.minimum(131-y,y-78)*.28))
    margin*=np.minimum(1,np.maximum(0,np.minimum(51-x,x+88)*.28))
    small=.165+.075*np.sin(x*.82+y*.47)+.069*np.sin(y*.58-x*.44)
    z=.045+margin*(small+bank)*(.02+.98*np.clip((np.abs(track)+4-x*.15)/7.7,0,1))
    dirt=.47*np.cos(.12*x)-.27*np.sin(.11*x+.14*y)+.61*np.clip((y-128)/20,0,1)
    return z,track,dirt


def _outside(s):
    """Only beyond the school and outside the roads authored by landscape.py."""
    import numpy as np
    r=Random(9081)
    b=_Patches()
    def patch(x1,x2,y1,y2,z):
        pts=((x1,y1,z),(x2,y1,z),(x2,y2,z),(x1,y2,z))
        b.quad('home_district',pts,[(x/112,y/114) for x,y,_ in pts])
    patch(-720,720,201,720,-.012)
    patch(-720,720,-720,-180,-.012)
    patch(-720,-149.5,-180,201,-.008)
    patch(84.21,720,-180,201,-.003)
    patch(-129,57,164,201,-.009)
    patch(-129,57,-180,-134,-.009)
    patch(-129,-91.1,73,164,-.002)
    # Dust-screened ridges and paths visible in the aerial reference.
    nx,ny=64,41
    x,y=np.meshgrid(np.linspace(-90,53,nx+1),np.linspace(72,163,ny+1))
    z=earthwork(x,y)[0]
    v=np.stack((x,y,z),axis=-1)
    uv=np.stack(((x+90)/143,(y-72)/91),axis=-1)
    f=[]
    for i in range(ny):
        for j in range(nx):
            a=i*(nx+1)+j
            f.append((a,a+1,a+nx+2,a+nx+1))
    s.mesh(v,f,'home_screened',uv,smooth=True)
    # Fencing and interrupted perimeter. The access gap faces the approach ruts.
    for xx,yy,length,rot in ((-90.1,117.5,91,pi*.5),(53,85.7,27.4,pi*.5),
                            (53,135.7,54.6,pi*.5),(-18.5,163.,143.,0),(-18.5,71.9,143.,0)):
        with s.group((xx,yy,0),rot):
            s.box((0,0,.122),(length,.32,.309),LOW)
            s.box((0,0,1.086),(length,.141,1.77),'home_board')
            s.box((0,0,2.005),(length,.208,.089),CEMENT)
            count=round(length/3.51)
            for i in range(count+1):
                s.box(((i/count-.5)*length,0,1.04),(.106,.216,1.969),PIPE,detail=1)
    # Short access roads at the edge of the adjacent housing blocks.
    for y,w,x0,x1 in ((170,7,-127,56),(-142,11,-129,43),(153,12,-316,-151),
                      (59,9,-322,-151),(-92,8,-318,-150),(86,11,84.5,292),(-27,10,84.5,297)):
        s.box(((x0+x1)*.5,y,-.023),(x1-x0,w,.08),SLATE)
        for sy in (-1,1):
            s.box(((x0+x1)*.5,y+sy*(w*.5+.64),.059),(x1-x0,1.32,.144),CEMENT)
            s.box(((x0+x1)*.5,y+sy*(w*.5-.386),.026),(x1-x0,.124,.014),TRIM)
    # Two tilted layers on the remote blocks. The crowns spread backwards
    # from the same root, avoiding a horizontal shadow across each tree.
    def canopy(x,y,h):
        w=h*r.uniform(.79,1.18)
        heading=atan2(-y+31,-x)+pi*.5
        for i in range(2):
            theta=heading+(0,1.32)[i]+r.uniform(-.26,.26)
            C,S=cos(theta),sin(theta)
            tile=r.randrange(4);u=(tile%2)*.5;v=(tile//2)*.5
            lean=.113 if i==0 else -.176
            p=[(x+C*a*w*.5-S*t*w*lean,y+S*a*w*.5+C*t*w*lean,h*t)
               for a,t in ((-1,0),(1,0),(1,1),(-1,1))]
            b.quad('home_crown',p,((u+.006,v+.008),(u+.494,v+.008),(u+.494,v+.494),(u+.006,v+.494)))
    for y,x0,x1,density in (
        (164.44,-126,49,2),(188,-122,78,2),(201,-140,111,3),(218,-274,165,3),
        (236,-267,158,1),(157,-307,-151,2),(146,-330,-151,2),
        (282,-121,37,2),(306,-136,118,2),
        (68,-343,-151,3),(48,-316,-163,1),(-83,-290,-150,2),
        (117,89,162,1),(94,90,284,2),(78,123,270,2),(12,86,227,2),
        (-37,91,258,2),(-157,-291,282,2),(-190,-308,276,3)):
        for j in range(int((x1-x0)*density/8.3)):
            x=r.uniform(x0,x1);yy=y+r.uniform(-3.29,3.3)
            if y>=180 and (56<x<82 or -148<x<-129):continue
            canopy(x,yy,r.uniform(7.83,15.44))
    for x,y0,y1 in ((-95,69,163),(-129,76,163),(-154,-170,190),(-171,-151,152),
                    (87,-123,168),(148,-116,140),(274,-107,114),(-277,-136,151)):
        for i in range(round((y1-y0)*.214)):
            y=r.uniform(y0,y1)
            canopy(x+r.uniform(-2.8,2.8),y,r.uniform(6.61,13.04))
    b.emit(s)
