"""Staff meeting room from the HAUST visit photos and the related staff furnishings."""
from math import pi,sin,cos
from random import Random
from .common import (box,rod,ball,tube,m,tex,profile,frames,bent_slab,stack,print_up,potted,arc,panel,seed)

def file_cabinet(s,p,rz=0,*,width=.88,tag='archive',openable=False,choice=0):
    rng=Random(str(choice)+tag)
    w=width; h=1.84; d=.4
    with s.group(p,rz=rz):
        # Bent, powder-coated metal carcass. Doors and glass are separate leaves.
        box(s,(0,.188,h/2),(w-.015,.023,h-.022),'cream',.004)
        for a in (-1,1):
            box(s,(a*(w*.5-.009),0,h/2),(.018,d,h),'cream',.0028)
        for z in (.039,.597,.777,1.27,1.814):
            thick=.064 if z<.05 else .024
            box(s,(0,0,z),(w-.028,d-.014,thick),'cream',.003)
        box(s,(0,.014,.323),(w-.039,.33,.522),'greycream',.005)
        s.collider((0,.02,h*.5),(w,d-.05,h))
        for a in (-1,1):
            cx=a*w*.236
            box(s,(cx,-.198,.336),(w*.468,.024,.508),'enamel',.004)
            box(s,(cx,-.198,.686),(w*.468,.024,.136),'enamel',.004)
            handle(s,cx,-.212,.68,.117)
            handle(s,.046*a,-.211,.427,.136,vertical=True)
            for z in (.708,.509):
                rod(s,(cx,-.208,z),(cx,-.218,z),.010,'iron',detail=1,n=10)
        for k,z in enumerate((.79,1.283)):
            for side in (-1,1):
                x=side*w*.235
                if (k+choice+(side==1))%3==0:
                    for col in range(2):
                        stack(s,(x+.003,rng.uniform(-.024,.004),z+col*.071),w=w*.33,d=.258,height=.071,tags=('navy','ivory','blush' if col else 'green','notebook'),rz=rng.uniform(-.068,.068))
                else:
                    left=x-.165
                    for j in range(rng.randint(3,5)):
                        bw=rng.uniform(.037,.071);height=rng.uniform(.293,.347)
                        mt=rng.choice(['binder','ink','lightblue','navy','ivory','cool','cream','turquoise'])
                        if left+bw>x+.151:break
                        xx=left+bw*.5; yy=rng.uniform(-.03,.038)
                        box(s,(xx,yy,z+height*.5),(bw,.246,height),mt,.003)
                        box(s,(xx,yy-.124,z+.21),(bw*.64,.002,.117),'page',.0005,detail=1)
                        rod(s,(xx,yy-.125,z+.066),(xx,yy-.13,z+.066),.011,'silver',n=8,detail=1)
                        rod(s,(xx,yy-.13,z+.066),(xx,yy-.131,z+.066),.008,'knob',n=8,detail=1)
                        for ii in range(3):box(s,(xx,yy-.1253,z+.228-ii*.012),(bw*.475,.001,.002),'ink',0,detail=2)
                        left+=bw+.003
                    if left<x+.124:
                        box(s,(left+.036,.004,z+.16),(.03,.247,.317),'notebook',.002,rot=(0,.125,0),detail=1)
        for sign in (-1,1):
            leaf=w*.472
            pivot=(sign*(w/2-.021),-.201,.795)
            scope=s.actor(tag+('_left' if sign<0 else '_right'),'hinge',pivot,angle=sign*1.83,label='档案柜 · 玻璃门') if openable else s.group(pivot)
            with scope:
                mid=-sign*leaf/2
                for x in (-sign*.029,-sign*(leaf-.032)):
                    box(s,(x,0,.502),(.06,.023,1.0),'enamel',.002)
                for z in (.039,.96):
                    box(s,(mid,0,z),(leaf-.118,.023,.076),'enamel',.002)
                box(s,(mid,.003,.5),(leaf-.114,.004,.852),'powderglass',.001)
                handle(s,-sign*(leaf-.035),-.016,.477,.121,vertical=True)
                if sign>0:
                    xx=-leaf+.034
                    rod(s,(xx,-.019,.611),(xx,-.027,.611),.011,'iron',n=12)
                    s.torus((xx,-.035,.591),.015,.0018,m('bracket'),rot=(pi/2,0,0),n=14,m=5,detail=1)
                    box(s,(xx-.005,-.036,.566),(.008,.003,.045),'iron',.001,rot=(0,.33,0),detail=1)
                if openable:s.collider((mid,0,.497),(leaf,.024,.994))
        box(s,(0,-.2025,1.817),(.099,.004,.028),'iron',.0015,detail=1)
        for i in range(3):
            box(s,((i-1)*.022,-.205,1.817),(.012,.001,.012),'porcelain',0,detail=1)

def handle(s,x,y,z,length,vertical=False):
    for k in (-1,1):
        px=x if vertical else x+length*k/2; pz=z+length*k/2 if vertical else z
        rod(s,(px,y,pz),(px,y-.027,pz),.005,'silver',n=8)
    if vertical:rod(s,(x,y-.027,z-length/2),(x,y-.027,z+length/2),.0062,'silver',n=10)
    else:rod(s,(x-length/2,y-.027,z),(x+length/2,y-.027,z),.0062,'silver',n=10)

def bottle(s,p,angle=0,tag='water',dynamic=False):
    scope=s.actor(tag,'prop',(p[0],p[1],p[2]+.099),rz=angle,mass=.516,friction=.46,restitution=.21,label='拿起矿泉水') if dynamic else s.group((p[0],p[1],p[2]+.099),rz=angle)
    with scope:
        if dynamic:
            # Wide base and a separate neck keep a knocked-over bottle from floating.
            s.collider((0,0,-.013),(.057,.057,.172))
            s.collider((0,0,.092),(.03,.03,.038))
        with s.group((0,0,-.099)):
            stations=[(.022,.002),(.028,.001),(.030,.005),(.030,.012),(.029,.016),(.03,.019),(.030,.029),(.028,.033),(.030,.036),(.030,.106)]
            for i in range(5):stations.extend([(.030,.109+i*.008),(.0288,.113+i*.008),(.0302,.115+i*.008)])
            stations+=[(.03,.15),(.0288,.158),(.026,.164),(.015,.178),(.013,.184),(.013,.193)]
            profile(s,(0,0,0),stations,m('clear'),n=18)
            profile(s,(0,0,0),[(.025,.005),(.0284,.01),(.0286,.145),(.027,.157),(.024,.163),(.022,.164)],m('water'),n=16,detail=1)
            profile(s,(0,0,0),[(.0305,.046),(.0305,.094)],tex(s,'water_label',rough=.32),n=26,textured=True,closed=False)
            rod(s,(0,0,.184),(0,0,.188),.016,'clear',n=16)
            rod(s,(0,0,.1885),(0,0,.192),.0145,'cap',n=16)
            profile(s,(0,0,0),[(.0147,.193),(.0147,.205),(.0139,.207)],m('cap'),n=24)
            for j in range(22):
                a=2*pi*j/22
                box(s,(.0147*cos(a),.0147*sin(a),.199),(.00065,.00065,.01),'cap',0,detail=2)

def cup(s,p,tag='cup',active=False):
    scope=s.actor(tag,'prop',(p[0],p[1],p[2]+.044),mass=.032,friction=.52,restitution=.13,label='纸杯',vessel=dict(radius=.034,rFoot=.024,height=.081,base=-.039,rim=.042,thickness=.0016)) if active else s.group((p[0],p[1],p[2]+.044))
    with scope:
        if active:s.collider((0,0,0),(.063,.063,.087))
        profile(s,(0,0,0),[(.024,-.044),(.026,-.044),(.037,.042),(.036,.044),(.035,.042),(.024,-.039)],m('warmwhite'),n=20)
        profile(s,(0,0,0),[(.0268,-.038),(.034,.017)],'#92b962',n=18,closed=False)
        s.torus((0,0,.043),.036,.0016,m('page'),n=20,m=5)
        for i in range(5):
            a=2*pi*i/5
            ball(s,(.031*cos(a),.031*sin(a),-.009),(.0015,.009,.013),'green',n=8,rot=(.45,-.115,a),detail=1)

def chair(s,p,rz=0,seat=.447):
    with s.group(p,rz=rz):
        for sign in (-1,1):
            x=sign*.202
            box(s,(x,.182,.208),(.036,.037,.415),'deepwood',.005,rot=(.05,0,0))
            box(s,(x,-.192,.218),(.035,.039,.436),'deepwood',.004,rot=(-.02,0,0))
            box(s,(x,-.216,.65),(.038,.04,.526),'rededge',.005,rot=(.1,0,0))
            box(s,(x,0,seat-.079),(.029,.382,.064),'wine',.004)
            for v in (-1,1):box(s,(x,.192*v,.011),(.036,.04,.02),'jet',.002,detail=1)
        for sign in (-1,1):
            box(s,(0,.185*sign,seat-.071),(.391,.034,.056),'deepwood',.005)
        box(s,(0,0,seat-.024),(.447,.433,.055),'seat',.021)
        box(s,(0,-.237,.855),(.469,.054,.103),'wine',.017,rot=(.112,0,0))
        box(s,(0,-.221,.726),(.382,.028,.226),'deepwood',.009,rot=(.10,0,0))
        box(s,(0,-.207,.729),(.339,.052,.203),'seat',.025,rot=(.1,0,0))
        s.collider((0,0,seat*.5),(.435,.424,seat))
        s.collider((0,-.22,.682),(.446,.049,.461),rot=(.10,0,0))

def desk_top(s,w,l,h):
    # Broad central section and gently bowed ends seen in the room photo.
    def border(inset):
        a=w*.5-inset; b=l*.5-inset; end=.139
        pts=[]
        for side in (-1,1):
            for i in range(25):
                q=-1+i/12
                pts.append((-q*side*a,side*(b-end*q*q)))
        return pts
    bent_slab(s,[(h-.062,border(.009)),(h-.055,border(0)),(h-.007,border(0)),(h-.001,border(.006)),(h,border(.012))],tex(s,'red_veneer',rough=.239,clearcoat=.26,col='#cbbed2'),uv_area=(-w*.5,-l*.5,w,l))
    s.collider((0,0,h-.03),(w,l-.21,.06))
    for side in (-1,1):
        s.collider((0,side*(l/2-.064),h-.03),(w*.61,.122,.06))
        box(s,(0,side*l*.32,(h-.065)/2),(w*.67,.081,h-.065),'deepwood',.011,hit=True)
        box(s,(0,side*l*.32,.032),(w*.72,.124,.06),'rededge',.009)
        box(s,(side*(w*.5-.062),0,h-.105),(.043,l-.27,.095),'rededge',.004)
    box(s,(0,0,h-.29),(.047,.63*l,.368),'wine',.005,hit=True)
    box(s,(w*.426,-l/2+.096,h-.034),(.119,.002,.026),'cap',.0008,rz=.286,detail=1)
    box(s,(w*.426,-l/2+.094,h-.037),(.099,.002,.015),'page',.0006,rz=.286,detail=1)

def rack(s,p):
    emerald=s.mat('in_r_basin_green','#78a919',rough=.33)
    blue=s.mat('in_r_basin_blue','#164b7a',rough=.88)
    with s.group(p):
        for a in (-1,1):
            x=.179*a
            rod(s,(x,0,.014),(x,0,1.341),.010,'wine')
            rod(s,(x,-.154,.021),(x,.148,.021),.013,'wine')
            rod(s,(x,.003,.28),(x,-.145,.47),.006,'wine')
            rod(s,(x,-.132,.47),(x,.153,.47),.009,'wine')
        rod(s,(-.23,0,1.325),(.23,0,1.325),.008,'wine')
        rod(s,(-.222,-.064,.976),(.222,-.064,.976),.007,'silver')
        box(s,(0,.01,.456),(.407,.322,.018),'wine',.005)
        for k in range(2):
            profile(s,(0,-.009,.47+k*.04),[(.12,0),(.171,.101),(.178,.105),(.178,.113),(.165,.114),(.157,.103),(.117,.011)],emerald,n=24)
        arcpts=[(.13*cos(i*pi/20),0,1.207+.166*sin(i*pi/20)) for i in range(21)]
        tube(s,[(.13,0,1.06)]+arcpts+[(-.13,0,1.06)],.014,'rededge')
        ball(s,(0,0,1.226),(.105,.015,.119),'silver',n=18)
        box(s,(0,-.027,1.105),(.25,.105,.028),'wine',.005)
        verts=[];uv=[];faces=[]
        for j in range(7):
            for i in range(24):
                u=i/23;v=j/6
                verts.append((.302*(u-.5),-.075-.008*sin(u*29+v),.963-.31*v+.008*sin(u*16)*v))
                uv.append((u,1-v))
                if j and i:
                    n=j*24+i;faces.append((n-25,n-1,n,n-24))
        s.mesh(verts,faces,blue,uv,smooth=True)
        for i in range(6):box(s,((i-2.5)*.047,-.085,.806),(.002,.001,.297),'ink',.0002,detail=1)
        for z in (.69,.743,.795,.844,.89,.941):box(s,(0,-.085,z),(.29,.001,.003),'ink',.0002,detail=1)
        s.collider((0,0,.6),(.399,.283,1.2))

def paper(s,p,face=0,rz=0,thick=.006):
    with s.group(p,rz=rz):
        box(s,(0,0,thick*.5),(.21,.297,thick),'page',.0008)
        print_up(s,(0,0,thick+.0004),.209,.296,'paper'+str(face))
        for j in range(1,4):
            box(s,(0,-.14865,j*thick/4),(.208,.0003,.00022),'dust',0,detail=1)

def meeting(s,room):
    w,d,h=room['w'],room['d'],room['h']
    cx=w*.48; cy=d*.48
    edge=min(1.32,max(.91,w-2.33))
    length=min(3.76,d-2.51)
    if length<1.53:length=max(1.22,d*.53)
    top=.77; hw=edge/2; hl=length/2
    with s.group((cx,cy,0)):
        desk_top(s,edge,length,top)
        count=max(2,min(4,int(length/.79)))
        for side in (-1,1):
            for i in range(count):
                fy=(i-(count-1)/2)*min(.867,(length-.41)/count)
                chair(s,(side*(hw+.205+(i%2)*.071),fy,0),rz=(pi/2*side)+(-.042,.039,-.054,.025)[i])
        chair(s,(0,hl+.253,0),rz=pi+.022)
        # Bottles, cups, printed agenda and slim notebook match the view from the near end.
        for i,(x,y,a) in enumerate([(-.49,-.37,-.65),(.045,-.58,.87),(.68,-.75,-.1),(-.61,.06,1.2),(.53,.65,.38),(-.56,.71,.11),(-.04,.85,-.34)]):
            bottle(s,(x*hw,y*hl,top+.0015),angle=a,tag='water_'+str(i),dynamic=i in [0,1,2,3])
        cup(s,(-.494*hw,-.49*hl,top+.0005),'cup_A',active=True)
        cup(s,(-.736*hw,.166*hl,top+.0005))
        paper(s,(.28*hw,.08*hl,top+.0001),0,rz=-pi*.496,thick=.019)
        paper(s,(.277*hw,.10*hl,top+.0192),2,rz=-pi*.52,thick=.002)
        paper(s,(-.68*hw,-.194*hl,top+.0003),1,rz=pi*.477,thick=.009)
        paper(s,(.765*hw,-.363*hl,top+.0001),1,rz=-pi*.531,thick=.002)
        rod(s,(-.71*hw,-.19*hl,top+.014),(-.68*hw+.132,-.19*hl,top+.014),.005,'ink')
        rod(s,(-.71*hw,-.19*hl,top+.014),(-.71*hw-.008,-.19*hl,top+.014),.004,'silver',r2=.0008)
        with s.actor('recorder','prop',(-.72*hw,-.78*hl,top+.006),rz=.223,mass=.18,restitution=.12,friction=.55,label='拿起手机'):
            box(s,(0,0,0),(.077,.152,.009),'iron',.004,hit=True)
            box(s,(0,0,.0048),(.075,.149,.002),'black',.0008)
            box(s,(0,.068,.006),(.019,.003,.0005),'knob',.0002)
    # For wide rooms the door may be in the corridor wall instead of the end wall.
    end=room.get('doors_end',[])
    right=(end[0][0]-end[0][1]/2 if end else w-.1)
    cw=min(.90,(right-.80)/2)
    cw=max(.62,cw)
    offset=max(.08,min(.43,right-2*cw-.63))
    for i in range(2):
        file_cabinet(s,(offset+cw*(i+.5),d-.24,0),width=cw,tag='mcase'+str(i),openable=(i==0),choice=i+1)
    if offset+2*cw+.41<right:rack(s,(offset+2*cw+.268,d-.247,0))
    # A shallow frame above the cabinets and a red plaque on the right interior wall.
    frames(s,(offset+.96*cw,d-.018,2.33),.473,.334,'paper1',side=.015)
    y= d*.704
    if not any(abs(y-v)<.75+ww/2 for v,ww,*_ in room.get('doors',[])+room.get('right_windows',[])):
        frames(s,(w-.014,y,1.75),1.24,.963,'meeting_plaque',mat='cap',lip='',rz=-pi/2)
    for idx,(px,dw) in enumerate(end):
        box(s,(px,d-.045,2.108),(dw+.018,.034,.04),'brown',.003)
        for a in (-1,1):
            sw=dw*.459
            with s.actor('shade'+str(idx)+str(a),'slide',(px+a*.242*dw,d-.055,2.07),delta=(a*sw*.81,0,0),label='拉动竹帘'):
                panel(s,(0,0,-.96),sw,1.92,'slats',rough=.61)
                box(s,(0,.004,-1.915),(sw,.006,.012),'brown',.001)
                for k in (-.33,.33):box(s,(k*sw,-.001,-.958),(.008,.002,1.91),'seal',0,detail=1)
