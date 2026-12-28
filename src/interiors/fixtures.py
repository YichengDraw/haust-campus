"""Observable hardware: luminaires, heating sections, switch plates, hand-folded curtains and fans."""
from math import pi,cos,sin
from .common import box,rod,tube,m,profile

def _hangers(s,span,drop,ceiling=0):
    for side in (-1,1):
        x=side*span*.5
        rod(s,(x,0,-ceiling-.018),(x,0,-ceiling),.026,'whitepaint',r2=.041,n=10)
        rod(s,(x,0,-ceiling-.013),(x,0,-drop),.005,'nickel',n=7)
        rod(s,(x,0,-drop),(x,0,-drop+.022),.010,'bracket',n=8,detail=1)
    tube(s,[(span*.5+.013,0,-ceiling-.012),(span*.5+.006,0,-ceiling-.073),
            (span*.5+.006,0,-drop+.044),(span*.5+.032,0,-drop+.003)],
         .0027,'warmwhite',n=5,detail=1)


def _lamp(s,p,turn,drop,ceiling=0):
    # One downward-facing 48 x 12 louvre print per diffuser. Its UVs also
    # drive the emission colour, so the lattice remains visible when lit.
    grid=s.mat('in_r_louvre','#ffffff',tex='textures/rooms/louvre.png',rough=.44,emit=4.22)
    with s.group(p,rz=turn):
        _hangers(s,.892,drop-.013,ceiling)
        box(s,(0,0,-drop),(1.222,.312,.033),'enamel',.006)
        box(s,(0,0,-drop-.016),(1.212,.303,.004),'bracket',.001)
        s.panel((0,0,-drop-.0186),1.196,.296,grid,rot=(pi/2,0,0))
        for side in (-1,1):
            box(s,(0,side*.151,-drop-.012),(1.219,.009,.022),'whitepaint',.001)
            box(s,(side*.604,0,-drop-.011),(.012,.304,.024),'whitepaint',.001,detail=1)
            for x in (-.418,.418):
                box(s,(x,side*.1564,-drop-.004),(.023,.0015,.01),'silver',.0006,detail=1)


def _board_lamp(s,p):
    # Local -Z is pitched towards the teaching wall at +Y.
    with s.group(p):
        _hangers(s,.968,.493)
        for x in (-.484,.484):
            box(s,(x,0,-.493),(.022,.041,.036),'nickel',.003)
            rod(s,(x-.014,0,-.501),(x+.014,0,-.501),.007,'iron',n=8,detail=1)
        with s.group((0,0,-.526),rot=(.56,0,0)):
            box(s,(0,0,0),(1.302,.086,.043),'ivory',.005)
            box(s,(0,.004,-.022),(1.268,.081,.007),'silver',.002)
            box(s,(0,-.047,-.029),(1.288,.019,.066),'enamel',.003,rot=(-.32,0,0))
            for side in (-1,1):
                box(s,(side*.616,.005,-.042),(.033,.038,.047),'warmwhite',.004)
                rod(s,(side*.604,.005,-.046),(side*.585,.005,-.046),.015,'nickel',n=10,detail=1)
            rod(s,(-.591,.005,-.046),(.591,.005,-.046),.013,'tube',n=12)


def _fan(s,p,name):
    # The motor casing and blades rotate below a fixed hanger and wiring.
    x,y,z=p
    with s.group(p):
        box(s,(0,0,-.009),(.164,.112,.018),'greycream',.004)
        for v in (-.063,.063):
            rod(s,(v,0,-.026),(v,0,-.016),.009,'iron',n=6,detail=1)
        rod(s,(0,0,-.082),(0,0,-.017),.029,'cream',r2=.066,n=16)
        rod(s,(0,0,-.066),(0,0,-.047),.054,'bracket',r2=.055,n=16,detail=1)
        rod(s,(0,0,-.323),(0,0,-.075),.012,'ivory')
        tube(s,[(.062,.029,-.018),(.088,.014,-.053),(.065,.003,-.091),
                (.019,0,-.086),(.010,0,-.15)],.003,'knob',n=6,detail=1)
        rod(s,(0,0,-.332),(0,0,-.262),.074,'ivory',r2=.022,n=18)
        rod(s,(0,0,-.345),(0,0,-.324),.077,'cream',n=18)
        rod(s,(0,0,-.355),(0,0,-.339),.035,'iron',n=14)
    with s.actor(name,'fan',(x,y,z-.372),speed=8.7,label='吊扇',on=False):
        profile(s,(0,0,0),[(.036,-.080),(.074,-.073),(.098,-.060),(.112,-.042),
                (.114,-.01),(.109,.008),(.091,.019),(.061,.026)],m('enamel'),n=24)
        for depth,r in ((-.024,.114),(-.055,.102),(-.076,.062)):
            s.torus((0,0,depth),r,.003,m('silver'),n=24,m=5,detail=1)
        rod(s,(0,0,-.084),(0,0,-.079),.038,'iron',n=16)
        rod(s,(0,0,-.087),(0,0,-.083),.032,'silver',n=16,detail=1)
        for j in range(3):
            with s.group((0,0,-.021),rz=2*pi*j/3+.14):
                box(s,(.132,0,0),(.101,.054,.014),'cream',.004)
                # A pitched, pressed-steel blade with rounded outer corners.
                outline=[(.133,-.022),(.184,-.047),(.247,-.055),(.610,-.065),
                         (.648,-.060),(.657,-.050),(.657,.047),(.65,.056),
                         (.632,.059),(.25,.057),(.181,.046),(.133,.026)]
                vv=[];ff=[];N=len(outline)
                for dz in (-.002,.002):
                    for xx,yy in outline:vv.append((xx,yy,dz+yy*(.24-.18*xx)-.013*xx))
                for n in range(N):
                    k=(n+1)%N;ff.append((n,k,k+N,n+N))
                for n in range(1,N-1):
                    ff.extend([(0,n+1,n),(N,N+n,N+n+1)])
                s.mesh(vv,ff,m('whitepaint'))
                for v in (-.016,.016):
                    rod(s,(.159,v,-.011),(.159,v,.008),.005,'nickel',n=8,detail=1)
                box(s,(.239,0,-.005),(.161,.022,.006),'enamel',.002,detail=1)


def _radiator(s,win):
    y,wide,sill,rise=win
    if sill<.6:return
    h=min(.673,sill-.181);w=min(1.26,wide-.165)
    if w<.42:return
    with s.group((.084,y,.109)):
        count=max(6,round(w/.076))
        u=w/count
        paint=s.mat('in_r_heater','#e6e3db',rough=.48,metal=.09)
        # Short shoulders, pinched necks and rounded ends leave the wall
        # visible between cast iron sections. All sections share one mesh.
        verts=[];faces=[]
        levels=[(0,.035,.268),(.009,.048,.391),(.031,.053,.423),
                (.065,.053,.421),(.089,.043,.288),(.122,.042,.316),(.136,.043,.35)]
        levels+=[(h-z,a,b) for z,a,b in reversed(levels)]
        ring=[(1,.52),(.79,1),(-.76,1),(-1,.54),(-1,-.54),(-.76,-1),(.79,-1),(1,-.52)]
        n=len(ring)
        for i in range(count):
            v=-w/2+u*(i+.5)
            start=len(verts)
            for j,(z,a,b) in enumerate(levels):
                base=len(verts)
                for k,(x,t) in enumerate(ring):
                    verts.append((x*a,v+t*b*u,z))
                    if j:
                        lo=base+k;hi=base+(k+1)%n
                        faces.append((lo-n,hi-n,hi,lo))
            faces.extend([tuple(range(start+n-1,start-1,-1)),tuple(range(base,base+n))])
        s.mesh(verts,faces,paint,smooth=True)
        for side in (-1,1):
            z=.049 if side<0 else h-.049
            rod(s,(0,-w*.5-.037,z),(0,w*.5+.037,z),.023,'greycream',n=10)
            yy=side*(w*.5+.035)
            rod(s,(0,yy-.023,z),(0,yy+.023,z),.031,'cream',n=6)
            rod(s,(0,yy,z),(-.084,yy,z),.015,'warmwhite',n=10)
            rod(s,(-.079,yy,z),(-.057,yy,z),.023,'nickel',n=8,detail=1)
            if side>0:
                rod(s,(0,yy,z),(.002,yy,z+.056),.008,'silver',n=8)
                rod(s,(.002,yy,z+.052),(.002,yy,z+.071),.019,'bracket',r2=.017,n=8)
                rod(s,(.002,yy,z+.069),(.002,yy,z+.074),.009,'nickel',n=6,detail=1)
            for z0 in (.124,h-.124):
                box(s,(-.059,side*w*.34,z0),(.054,.031,.023),'bracket',.001,detail=1)
        s.collider((0,0,h*.5),(.111,w+.063,h))


def _drape(s,win,tint,tag):
    y,w,sill,height=win
    top=sill+height+.052;bottom=max(.22,sill-.072)
    rod(s,(.077,y-w/2-.088,top+.037),(.077,y+w/2+.088,top+.037),.012,'iron',n=10)
    # Keep the rail in the wall mesh. Each hanging half has a local frame
    # with +X towards the interior and starts in its original gathered pose.
    link=f'{s.namespace}/curtain_{tag}'
    inner=tag.startswith('inner')
    window=f'{s.namespace}/{"in" if inner else "out"}_win{tag[5:]}'
    nv=10;nu=44
    for sign in (-1,1):
        x=.107;start=y+sign*(w/2+.045)
        stop=min(.348,w*.169)
        with s.actor('curtain_'+tag+('_a' if sign<0 else '_b'),'curtain',(x,start,top),
                     side=-sign,span=w/2+.05,gathered=stop,height=top-bottom,nu=nu,nv=nv,
                     link=link,window=window,inner=inner,open=True,duration=1.24,label='窗帘'):
            for k in range(7):
                v=-sign*(k+.45)*stop/7
                s.torus((-.03,v,.028),.021,.0038,m('bracket'),rot=(pi/2,0,0),n=10,m=4,detail=1)
            verts=[];uv=[];faces=[]
            for j in range(nv+1):
                v=j/nv
                for i in range(nu+1):
                    u=i/nu
                    theta=2*pi*5.5*u+.276*sin(3*v+4*u)
                    depth=.038*cos(theta)+.013*sin(theta*2)+.004*sin(2*v+12*u)
                    zz=-(top-bottom)*v+(.015*sin(6*u)+.012*cos(27*u))*v**2
                    yy=-sign*((stop+.025*v)*u+.009*sin(2.13*u+8*v)*v)
                    verts.append((depth,yy,zz));uv.append((1.4*u,1-5*v))
                    if j and i:
                        n=j*(nu+1)+i;f=(n-nu-2,n-nu-1,n,n-1);faces.append(f if sign>0 else f[::-1])
            s.mesh(verts,faces,tint,uv,smooth=True)
            tube(s,verts[-nu-1:],.0022,'ink',n=4,detail=1)
            tube(s,verts[nu::nu+1],.0024,'knob',n=4,detail=1)

def light_switch(s,room,link):
    w,d=room['w'],room['d'];doors=room.get('doors',[])
    if not doors:return
    y0,dw=doors[-1]
    y=y0-dw*.5-.144 if y0>d*.5 else y0+dw*.5+.144
    # Choose masonry clear of the corridor windows.
    def clear(a):
        return .06<a<d-.06 and all(abs(c-a)>b*.5+.066 for c,b,*rest in (room.get('right_windows',[])+doors))
    if not clear(y):
        y=next((a for delta in (.155,.28,.43,.62) for a in (y0+dw*.5+delta,y0-dw*.5-delta) if clear(a)),None)
    if y is None:return
    with s.actor('room_switch','toggle',(w-.012,y,1.367),mode='light',link=link,on=True,label='教室照明'):
        box(s,(0,0,0),(.021,.089,.089),'ivory',.005)
        box(s,(-.012,0,0),(.006,.072,.073),'greycream',.002)
        for v in (-.0175,.0175):
            box(s,(-.016,v,0),(.011,.033,.065),'whitepaint',.0025,rot=(0,-.059,0))
        box(s,(-.023,.016,.02),(.002,.014,.0023),'led',0)

def fixtures(s,room):
    k,w,d,h=room['kind'],room['w'],room['d'],room['h']
    short=d<5; double=d>12
    rows=([.085,.25,.415,.585,.75,.915] if double else [.17,.50,.83])
    link=room['id']+'_light'
    if short:
        points=[(fx*w,d*.5,.186,0) for fx in (.18,.50,.82)]
    elif k in ('class','music','art'):
        points=[(fx*w,fy*d,.535,0 if fx==.5 else pi/2)
                for fx in (.196,.50,.804) for fy in rows]
    else:
        points=[(fx*w,fy*d,.402,pi/2) for fx in (.255,.745) for fy in rows]
    beams=[d*f for f in (.25,.5,.75)] if double else ([] if short else [d*.5])
    with s.actor('lighting','toggle',(0,0,0),mode='light',link=link,on=True,label='照明'):
        for x,y,drop,turn in points:
            # Crosswise lamps beneath a structural beam anchor to its underside.
            under=turn==0 and any(abs(y-beam)<.117 for beam in beams)
            _lamp(s,(x,y,h),turn,drop,.214 if under else 0)
        if k=='class':
            for side in (-1,1):
                _board_lamp(s,(w*.5+side*1.355,d-.51,h))
    # Preserve source power and room-space orientation for Cycles.
    for i,(x,y,drop,turn) in enumerate(points):
        with s.group((x,y,h-drop-.045),rz=turn):
            s.light('AREA',(0,0,0),power=9.0,size=1.16,shape='RECTANGLE',size_y=.267,
                    color=(.955,.984,1.0),name=room['id']+' · 吊灯 '+str(i+1),link=link)
    light_switch(s,room,link)
    if k in ('class','music','art','dining'):
        for i,t in enumerate([.165,.335,.665,.835] if double else [.33,.67]):
            _fan(s,(w*.5,d*t,h),'ceiling_fan_'+str(i))
    # Printed fabric is two-sided and slightly different on each room's palette.
    curtain=k in ('music','nap','media','office','reading','infirmary','meeting')
    dark=k in ('music','nap','media')
    if curtain:
        shade='dark' if dark else 'warm'
        col='#273540' if dark else '#998578'
        tint=s.mat('in_r_cloth_'+shade,col,rough=.91,tex='textures/rooms/linen.jpg',twoside=True)
    for i,win in enumerate(room.get('windows',[])):
        if k not in ('music','wc'):_radiator(s,win)
        if curtain:_drape(s,win,tint,'outer'+str(i))
    if k in ('music','nap','media'):
        with s.group((w,d,0),rz=pi):
            for i,win in enumerate(room.get('right_windows',[])):
                y,l,z,r=win;_drape(s,(d-y,l,z,r),tint,'inner'+str(i))
