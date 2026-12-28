"""Meal distribution and dining, inferred from the school visit of September 2020.

A paired classroom bay with an open service line, two-sided dining tables and
a separate trolley/storage end. Furnishings and meal contents are illustrative.
"""
from math import pi, cos, sin
from random import Random
from .common import bent_slab, m, profile
from .staff import cup, handle


def _dm(name):
    return 'in_arts_dining_'+name


def _palette(s):
    for name,color,rough,metal in [
            ('inox','#bdbebc',.27,.77),('matte','#929795',.39,.68),
            ('surface','#e3e6db',.31,.15),('blue','#447da3',.37,.05),
            ('mint','#609f98',.34,.03),('sage','#97b888',.42,.03),
            ('storage','#356983',.41,.02),('seal','#235365',.43,.04),
            ('orange','#cd7038',.44,.015),('pumpkin','#e79548',.37,.02),
            ('wheat','#edd3a6',.44,.02),('rice','#f8ede0',.73,0),
            ('green','#80a747',.58,0),('leaf','#48833a',.54,0),
            ('tomato','#be482d',.45,0),('egg','#edc259',.66,0),
            ('stew','#b4723e',.42,0),('broth','#c5a04b',.19,.05),
            ('soup','#f2d38a',.26,.04),('rubber','#283637',.49,.15),
            ('olive','#84983f',.56,.01),('coral','#d76138',.36,0),('ivory','#e1d6bf',.73,0),
            ('milk','#e3f0eb',.42,.05),('tray','#d8e3d9',.38,.04)]:
        s.mat(_dm(name),color,rough=rough,metal=metal)


def _sign(s,name,p,width,rz=0):
    height=width*(208/2160 if name=='courtesy' else 208/750)
    mat=s.mat(_dm(name),'#ffffff',tex='textures/arts/'+name+'.jpg',rough=.5)
    with s.group(p,rz=rz):
        s.box((0,0,0),(width+.02,.026,height+.02),'alum',bevel=.004)
        s.panel((0,-.014,0),width,height,mat)


    s.mat(_dm('paper'),'#fbfbf6',rough=.85,twoside=True)


def _round(w,d,r,n=4):
    """CCW profile of a deep-drawn rounded rectangular pan."""
    loop=[]
    for k,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(n+1):
            a=pi/2*(k+j/n)
            loop.append((x*(w/2-r)+r*cos(a),y*(d/2-r)+r*sin(a)))
    return loop


def _dish(s,w,d,h,mat,thin=.005,detail=0):
    r=min(w,d)*.102
    # Bottom, side draft, rolled lip and the reverse contour of the inside.
    layers=[]
    for a,z in ((.012,0),(.007,.117*h),(.002,h-thin),(0,h-.002),(.001,h),
                (thin,h),(.003+thin,h-.005),(.005+thin,.28*h),(.01+thin,.18*h)):
        layers.append((z,_round(w-2*a,d-2*a,max(.003,r-a*.52))))
    bent_slab(s,layers,mat,detail=detail,smooth=True)


def _rice(s,p,w,d,qty,seed):
    rng=Random(seed)
    x,y,z=p
    s.ball(p,(w*.49,d*.49,.021),_dm('rice'),n=14)
    for i in range(qty):
        a=2*pi*rng.random()
        t=rng.random()**.52
        s.ball((x+w*.44*t*cos(a),y+d*.44*t*sin(a),z+.02*(1-t*t)**.5),
               (.005,.0024,.0025),_dm('wheat' if i%9==0 else 'rice'),
               n=6,rot=(0,t*.3,a),detail=2)


def _vegetables(s,p,w,d,kind,qty=16,seed=0):
    rng=Random(seed)
    palette=(('green','leaf','green','pumpkin'),('tomato','egg','egg','tomato'),
             ('stew','tomato','wheat','green'))[kind]
    x,y,z=p
    s.ball(p,(w*.48,d*.48,.013),_dm(palette[1]),n=12)
    for i in range(qty):
        a=2*pi*rng.random()
        t=rng.random()**.61
        where=(x+w*.4*t*cos(a),y+d*.38*t*sin(a),z+.013*(1-t*t)**.5)
        scale=rng.uniform(.007,.013)*(1.48 if w>.15 else 1)
        col=_dm(rng.choice(palette))
        if i%4==1:
            s.box(where,(scale*1.6,scale*1.28,scale*1.22),col,
                  rot=(.27,.06,a),bevel=.003,detail=1)
        else:
            s.ball(where,(scale,scale*.75,scale*.68),col,rot=(0,.33,a),
                   n=8,detail=1)


def _servings(s,kind):
    """Pile individual grains and cut vegetables over a gently uneven bed.

    Batch all pieces by colour. The close-up rice grains are offline only.
    """
    rng=Random(427+kind)
    mat=('rice','leaf','egg')[kind]
    s.box((0,0,.044),(.399,.515,.046),_dm(mat),bevel=.019)
    def height(x,y):
        return (.068+.004*sin(39*x+8*y)+.004*cos(42*y-7*x)+.001*sin(67*x-64*y)
                -.004*((x/.2)**6+(y/.255)**6))
    verts=[];faces=[]
    for j in range(35):
        y=(j/34-.5)*.508
        for i in range(27):
            x=(i/26-.5)*.396
            verts.append((x,y,height(x,y)+rng.uniform(-.002,.002)))
            if j and i:
                k=j*27+i
                faces.append((k-28,k-27,k,k-1))
    s.mesh(verts,faces,_dm(mat),smooth=True)
    groups={}
    def piece(x,y,z,rx,ry,rz,col,ang,n=6,grain=False):
        v,f=groups.setdefault(col,([],[]))
        a,b=cos(ang),sin(ang)
        start=len(v)
        v.append((x-rx*a,y-rx*b,z-.001))
        for j in range(n):
            u=2*pi*j/n
            e=ry*cos(u)*rng.uniform(.78,1.17)
            h=rz*sin(u)*rng.uniform(.73,1.31)
            w=0 if grain else rng.uniform(-.33,.33)*rx
            v.append((x-e*b+w*a,y+e*a+w*b,z+h))
            ia=start+j+1;ib=start+(j+1)%n+1
            f.append((start,ib,ia))
            f.append((start+n+1,ia,ib))
        v.append((x+rx*a,y+rx*b,z+.001))
    if kind==0:
        for _ in range(3050):
            x=rng.uniform(-.192,.192);y=rng.uniform(-.252,.252)
            piece(x,y,height(x,y)+rng.uniform(.0002,.0028),.0046,.00159,.00197,
                  rng.choice(('rice','milk','rice','ivory')),rng.random()*pi,5,True)
    else:
        for i in range(230):
            x,y=rng.uniform(-.182,.182),rng.uniform(-.24,.24)
            z=height(x,y)+rng.uniform(.003,.012)
            a=rng.random()*pi
            if kind==1:
                if i%6==0:
                    piece(x,y,z+.01,.019,.009,.006,'pumpkin',a)
                else:
                    piece(x,y,z,.034,.016,.011,rng.choice(('green','leaf','olive')),a)
                    for _ in range(5):
                        dx,dy=rng.uniform(-.009,.009),rng.uniform(-.008,.008)
                        piece(x+dx,y+dy,z+.008,.011,.008,.009,rng.choice(('green','leaf')),a)
            else:
                tomato=rng.random()<.39
                base='tomato' if tomato else 'egg'
                piece(x,y,z,.031,.019,.014,base,a,8)
                for _ in range(3):
                    dx,dy=rng.uniform(-.011,.011),rng.uniform(-.008,.008)
                    col=rng.choice(('coral','tomato')) if tomato else rng.choice(('egg','soup','wheat'))
                    piece(x+dx,y+dy,z+.006,.014,.009,.008,col,a)
        for _ in range(43):
            x,y=rng.uniform(-.176,.176),rng.uniform(-.232,.232)
            piece(x,y,height(x,y)+.025,.01,.0038,.0025,'olive',rng.random()*pi)
    for key,(v,f) in groups.items():
        s.mesh(v,f,_dm(key),smooth=True,detail=2 if kind==0 else 1)


def _spoon_shell(s,length,width,depth):
    v=[];f=[]
    n=22
    for t,z in ((.03,-depth),(.39,-.884*depth),(.73,-.54*depth),(.97,.09*depth),
                (1,.25*depth),(.962,.32*depth),(.701,-.355*depth),
                (.34,-.764*depth),(.02,-.843*depth)):
        k=len(v)
        for i in range(n):
            a=i*2*pi/n
            v.append((width*t*cos(a)*(1+.133*sin(a)),length*t*sin(a),z))
            if k:
                j=(i+1)%n
                f.append((k+i-n,k+j-n,k+j,k+i))
    s.mesh(v,f,_dm('inox'),smooth=True)


def _tissue(s):
    v=[];f=[]
    for j in range(6):
        for i in range(23):
            u=i/22; t=j/5
            x=.03+(u-.5)*(.093+.031*t)
            y=.086+.0048*sin(5*pi*u)+t*(.013*cos(2*pi*u)+.007*sin(14*pi*u))
            z=.774+(.043+.028*sin(pi*u)+.005*cos(4*pi*u))*t
            v.append((x,y,z))
            if j and i:
                k=j*23+i
                f.append((k-24,k-23,k,k-1))
    s.mesh(v,f,_dm('paper'),smooth=True)


def _lunch(s,p,idx,open_lid=False,interactive=False,rz=0):
    with s.group(p,rz=rz):
        col=_dm(('orange','mint','blue','sage')[idx%4])
        _dish(s,.263,.198,.052,col,thin=.0055)
        for sign in (-1,1):
            s.box((sign*.129,0,.051),(.007,.18,.012),_dm('surface'),bevel=.003)
            s.box((0,sign*.096,.051),(.248,.007,.012),_dm('surface'),bevel=.003)
        s.collider((0,0,.025),(.26,.19,.05))
        if open_lid or interactive:
            for j,(x,y,w,d) in enumerate(((-.062,0,.113,.173),(.056,-.044,.115,.081),
                                         (.056,.044,.115,.081))):
                with s.group((x,y,.018)):
                    _dish(s,w,d,.033,_dm('inox'),thin=.003)
                    if not j:
                        _rice(s,(0,0,.009),w-.018,d-.017,39,idx)
                    else:
                        _vegetables(s,(0,0,.009),w-.015,d-.014,(idx+j)%3,12,idx+3*j)
        for side in (-1,1):
            s.rod((side*.101,.096,.056),(side*.067,.096,.056),.007,col,n=8)
        pivot=(0,.099,.056)
        mount=(s.actor('arts_lunch','hinge',pivot,axis=[1,0,0],angle=-1.83,
                       label='打开餐盒') if interactive else
               s.group(pivot,rot=(-1.94 if open_lid else 0,0,0)))
        with mount:
            s.box((0,-.099,.011),(.269,.203,.022),col,bevel=.01,hit=interactive)
            s.box((0,-.099,.022),(.241,.176,.009),col,bevel=.004)
            s.box((0,-.099,-.003),(.234,.163,.006),_dm('tray'),bevel=.003)
            s.box((0,-.199,-.003),(.069,.014,.036),col,bevel=.005)
            for sign in (-1,1):
                s.box((sign*.114,-.099,-.008),(.006,.156,.006),_dm('surface'),bevel=.002)


def _spoon(s,p,active=False,rz=0):
    mount=(s.actor('arts_spoon','prop',p,rz=rz,label='汤匙',mass=.046,
                   friction=.52,restitution=.12) if active else s.group(p,rz=rz))
    with mount:
        with s.group((0,.048,.001)):
            _spoon_shell(s,.031,.019,.008)
        s.box((0,-.039,.0005),(.013,.124,.0045),_dm('inox'),bevel=.002,
              rot=(.083,0,0))
        s.ball((0,-.098,-.004),(.009,.013,.002),_dm('inox'),n=8)
        if active:
            s.collider((0,-.015,-.001),(.027,.182,.014))


def _table(s,x,y,idx,rng):
    # Four linked stools and a wipe-clean maple top.
    with s.group((x,y,0)):
        s.box((0,0,.665),(1.212,.698,.037),'maple',bevel=.014,hit=True)
        s.box((0,0,.642),(1.202,.692,.014),_dm('surface'),bevel=.006)
        s.box((0,0,.586),(.929,.049,.086),m('greycream'),bevel=.004)
        for side in (-1,1):
            xx=.446*side
            s.box((xx,0,.324),(.052,.05,.572),m('silver'),bevel=.004)
            s.box((xx,0,.601),(.05,.602,.064),m('silver'),bevel=.004)
            s.box((xx,0,.046),(.053,1.111,.051),m('silver'),bevel=.005)
            s.collider((xx,0,.325),(.06,.06,.614))
            for sg in (-1,1):
                ux=.312*side
                uy=.495*sg
                s.box((xx,.514*sg,.016),(.065,.083,.032),m('knob'),bevel=.005)
                s.box(((xx+ux)/2,uy,.083),(.181,.048,.049),m('silver'),bevel=.004)
                s.rod((ux,uy,.086),(ux,uy,.339),.022,m('silver'))
                s.box((ux,uy,.335),(.219,.207,.021),m('bracket'),bevel=.006)
                seat=_dm(('mint','blue','mint','sage')[(idx//3)%4])
                s.box((ux,uy,.36),(.328,.294,.045),seat,bevel=.02)
                for zz in (.36,.374):
                    s.box((ux,uy,zz),(.31,.287,.022),seat,bevel=.01,detail=1)
                s.collider((ux,uy,.194),(.308,.284,.382))
        # Occasional places set for serving, remaining seats clear.
        if idx%5 not in (1,4) or idx==1:
            _lunch(s,(-.298,-.183,.686),idx,open_lid=idx in (0,6,10),
                   interactive=idx==1,rz=rng.uniform(-.07,.07))
            _spoon(s,(-.112,-.184,.694),active=idx==1,rz=-.09)
            cup(s,(-.511,-.078,.687))
        if idx%3==2 or idx in (0,3,9):
            _lunch(s,(.318,.178,.686),idx+4,open_lid=idx in (3,8),rz=pi+.073)
            _spoon(s,(.136,.153,.694),rz=pi-.034)
        if idx in (1,3,5,8,13):
            cup(s,(.467,-.174,.688),tag='arts_cup',active=idx==3)
        if idx%4==1:
            s.box((.03,.086,.73),(.173,.114,.088),_dm('sage'),bevel=.013)
            s.box((.03,.086,.774),(.117,.031,.005),_dm('seal'),bevel=.002)
            _tissue(s)


def _worktop(s,x,y,width,depth,height=.84,wheels=False):
    with s.group((x,y,0)):
        s.box((0,0,height-.021),(width,depth,.042),_dm('inox'),bevel=.009,hit=True)
        s.box((0,0,height-.074),(width-.042,depth-.042,.07),_dm('matte'),bevel=.005)
        bottom=.168 if wheels else .134
        s.box((0,0,bottom),(width-.054,depth-.048,.028),_dm('inox'),bevel=.006)
        for side in (-1,1):
            xx=side*(width/2-.058)
            for sign in (-1,1):
                yy=sign*(depth/2-.056)
                z=.088 if wheels else .004
                s.rod((xx,yy,z),(xx,yy,height-.049),.024,_dm('inox'))
                if wheels:
                    s.rod((xx,yy,.043),(xx,yy,.119),.012,'steel')
                    s.rod((xx-.016,yy,.044),(xx+.016,yy,.044),.044,'rubber')
                    s.rod((xx-.018,yy,.044),(xx+.018,yy,.044),.024,'alum',detail=1)
                else:
                    s.rod((xx,yy,.002),(xx,yy,.035),.026,'rubber')
            s.collider((xx,0,.5*height),(.051,depth-.062,height))
        if wheels:
            s.path([(width/2-.058,-depth/2+.056,height-.068),
                    (width/2+.073,-depth/2+.056,height+.101),
                    (width/2+.105,-depth/2+.031,height+.127),
                    (width/2+.105,depth/2-.031,height+.127),
                    (width/2+.073,depth/2-.056,height+.101),
                    (width/2-.058,depth/2-.056,height-.068)],.015,_dm('inox'))


def _barrel(s,x,y,z,opened=False):
    with s.group((x,y,z)):
        profile(s,(0,0,0),[(.164,.002),(.175,.011),(.177,.021),(.176,.042),
                           (.171,.049),(.171,.326),(.18,.329),(.181,.349),
                           (.179,.356),(.164,.356),(.158,.344),(.157,.042)],
                _dm('inox'),n=36)
        s.collider((0,0,.172),(.302,.302,.344))
        for above in (.04,.31):
            s.torus((0,0,above),.171,.0035,_dm('matte'),n=28,m=6)
        s.rod((0,0,.287),(0,0,.289),.156,_dm('broth'),n=32)
        s.rod((0,-.17,.239),(0,-.175,.239),.038,_dm('seal'),n=18)
        s.rod((0,-.175,.239),(0,-.178,.239),.027,_dm('surface'),n=18)
        rng=Random(54)
        for i in range(29):
            r,a=rng.uniform(.017,.143),rng.random()*2*pi
            s.ball((r*cos(a),r*sin(a),.29),(.009,.004,.002),_dm('soup' if i%3 else 'leaf'),
                   n=6,rot=(0,0,a),detail=1)
        for side in (-1,1):
            xx=side*.174
            s.box((xx,0,.262),(.024,.099,.043),_dm('matte'),bevel=.005)
            s.path([(xx,-.041,.263),(side*.213,-.041,.21),(side*.213,.041,.21),
                    (xx,.041,.263)],.007,_dm('inox'))
            s.rod((side*.213,-.037,.211),(side*.213,.037,.211),.011,m('jet'),n=8)
        mount=(s.group((0,.172,.354),rot=(-1.849,0,0)) if opened else
               s.actor('arts_barrel','hinge',(0,.172,.354),axis=[1,0,0],
                       angle=-1.87,label='保温桶盖'))
        with mount:
            profile(s,(0,-.172,0),[(.16,.002),(.18,.003),(.184,.01),(.181,.029),
                                   (.156,.041),(.136,.042),(.128,.037)],
                    _dm('inox'),n=36)
            s.torus((0,-.172,.003),.159,.004,_dm('seal'),n=28,m=6)
            s.path([(-.048,-.172,.034),(-.044,-.172,.076),(-.039,-.172,.08),
                    (.039,-.172,.08),(.044,-.172,.076),(.048,-.172,.034)],
                   .008,_dm('matte'))
            s.rod((-.042,-.172,.08),(.042,-.172,.08),.012,m('knob'))
            if not opened:
                s.collider((0,-.172,.023),(.292,.307,.038))


def _caddy(s,x,y,z):
    with s.group((x,y,z)):
        profile(s,(0,0,0),[(.048,0),(.051,.009),(.053,.14),(.055,.144),
                           (.055,.152),(.05,.152),(.048,.023)],_dm('inox'),n=20)
        rng=Random(871)
        for i in range(17):
            a=2*pi*i/17
            xx=.036*cos(a)
            yy=.036*sin(a)
            s.rod((xx*.65,yy*.65,.033),(xx*1.21,yy*1.21,.258+rng.uniform(-.015,.015)),
                  .0022,'maple',r2=.0037,n=6)
        for j in range(3):
            for i in range(8):
                a=pi*(1+i/7)
                s.rod((.051*cos(a),.051*sin(a),.045+.022*j),
                      (.054*cos(a),.054*sin(a),.045+.022*j),.0042,m('smoke'),n=8,detail=1)


def _bowl_stack(s,p,n=5):
    for i in range(n):
        profile(s,(p[0],p[1],p[2]+i*.021),[(.038,0),(.042,.002),(.046,.009),
                (.063,.024),(.07,.04),(.076,.066),(.073,.069),(.07,.068),
                (.065,.047),(.06,.033),(.042,.016),(.034,.011)],
                _dm('surface'),n=20)


def _cabinet(s,x,d,active=False):
    with s.group((x,d-.32,0)):
        w=1.093
        s.box((0,.245,.964),(w,.047,1.91),_dm('matte'),bevel=.006)
        for side in (-1,1):
            xx=side*(w/2-.016)
            s.box((xx,0,.967),(.031,.506,1.916),_dm('inox'),bevel=.004)
        s.collider((0,.013,.966),(w,.472,1.917))
        for z in (.044,.59,.987,1.379,1.821):
            s.box((0,0,z),(w-.041,.498,.034),_dm('inox'),bevel=.004)
        s.box((0,0,1.884),(w,.515,.111),_dm('matte'),bevel=.006)
        _sign(s,'sterile',(0,-.266,1.883),.272)
        for j in range(2):
            for i in range(5):
                _bowl_stack(s,((i-2)*.19,-.063,1.008+.392*j),n=6+i%3)
        for i in range(2):
            for j in range(7):
                with s.group(((2*i-1)*.229,-.026,.612+.034*j)):
                    _dish(s,.378,.309,.045,_dm('inox'))
        for sign in (-1,1):
            s.box((sign*.262,-.259,.315),(.518,.031,.518),_dm('inox'),bevel=.008)
            handle(s,sign*.064,-.273,.373,.162,vertical=True)
            pivot=(sign*.525,-.262,.597)
            mount=(s.actor('arts_cab_'+str(sign),'hinge',pivot,angle=sign*1.44,
                           label='餐具柜门') if active else s.group(pivot))
            with mount:
                center=-sign*.259
                for z in (.027,1.176):
                    s.box((center,0,z),(.513,.036,.053),_dm('inox'),bevel=.004)
                for sx in (-1,1):
                    s.box((center+.231*sx,0,.603),(.049,.036,1.117),
                          _dm('inox'),bevel=.004)
                s.box((center,.002,.603),(.423,.007,1.103),m('powderglass'),bevel=.003)
                handle(s,-sign*.489,-.019,.552,.245,vertical=True)
                if active:
                    s.collider((center,0,.601),(.511,.036,1.2))


def _carrier(s,x,y):
    _worktop(s,x,y,1.221,.694,.817,wheels=True)
    with s.group((x,y,.817)):
        for i in (-1,1):
            with s.group((i*.286,0,0)):
                s.box((0,0,.147),(.532,.581,.29),_dm('storage'),bevel=.033)
                s.box((0,0,.28),(.544,.602,.041),_dm('seal'),bevel=.01)
                s.box((0,0,.326),(.547,.605,.073),_dm('storage'),bevel=.018)
                s.box((0,0,.365),(.491,.54,.013),_dm('blue'),bevel=.006)
                for sg in (-1,1):
                    s.box((.163*sg,-.303,.275),(.063,.015,.128),_dm('matte'),bevel=.004)
                    s.box((.163*sg,-.314,.256),(.047,.017,.07),_dm('inox'),bevel=.005)
                    s.box((0,.294*sg,.166),(.168,.029,.066),_dm('seal'),bevel=.011)
                for j in range(5):
                    s.box(((j-2)*.084,0,.372),(.032,.502,.017),_dm('storage'),bevel=.006)
                s.collider((0,0,.184),(.534,.591,.368))
    for side in (-1,1):
        with s.group((x+side*.25,y,.185)):
            _dish(s,.442,.515,.196,_dm('tray'))


def _basin(s,x,d):
    y=d-.424
    _worktop(s,x,y,2.47,.691,.833)
    for sign in (-1,1):
        xx=x+sign*.589
        s.box((xx,y,.837),(.966,.498,.014),_dm('rubber'),bevel=.006)
        with s.group((xx,y,.84)):
            _dish(s,.97,.506,.066,_dm('matte'))
            s.rod((0,0,.011),(0,0,.016),.047,_dm('rubber'),n=20)
            s.rod((0,0,.016),(0,0,.018),.04,'chrome',n=18)
            s.rod((0,.289,0),(0,.289,.129),.023,'chrome',n=14)
            arc=[(0,.166+.123*cos(k*pi/14),.234+.123*sin(k*pi/14)) for k in range(15)]
            s.path([(0,.289,.109)]+arc+[(0,.043,.186)],.011,'chrome',n=12)
            s.rod((0,.043,.173),(0,.043,.21),.016,'chrome',n=14)
            s.rod((0,.289,.104),(.079,.29,.141),.01,'chrome')
            s.box((.113,.29,.146),(.088,.023,.014),_dm('blue'),bevel=.004)
    s.box((x,d-.068,.979),(2.47,.04,.277),_dm('inox'),bevel=.007)
    s.box((x,d-.113,1.347),(.184,.167,.246),_dm('milk'),bevel=.024)
    s.box((x,d-.196,1.318),(.107,.018,.08),_dm('blue'),bevel=.007)
    s.rod((x,d-.141,1.2),(x,d-.141,1.233),.016,'chrome')


def _returns(s,w):
    x=w*.362
    _worktop(s,x,.373,2.55,.636,.767)
    _sign(s,'returns',(x,.028,1.674),.989,rz=pi)
    for i in (-1,0,1):
        xx=x+.768*i
        for j in range(3):
            with s.group((xx,.374,.767+.031*j)):
                _dish(s,.676,.506,.141,_dm('tray') if i else _dm('mint'))
    for k in range(2):
        with s.group((x+1.761+k*.553,.364,0),rz=pi):
            key=_dm('storage' if k else 'mint')
            s.box((0,0,.347),(.456,.466,.65),key,bevel=.029)
            s.box((0,0,.048),(.423,.463,.087),_dm('rubber'),bevel=.013)
            s.box((0,0,.654),(.483,.504,.06),key,bevel=.016)
            s.box((0,0,.686),(.416,.43,.009),_dm('rubber'),bevel=.004)
            s.collider((0,0,.341),(.457,.463,.682))
            mount=(s.actor('arts_return','hinge',(0,.248,.704),axis=[1,0,0],
                           angle=-1.573,label='回收桶盖') if k else s.group((0,.248,.704)))
            with mount:
                s.box((0,-.249,.019),(.492,.516,.055),key,bevel=.018,hit=bool(k))
                s.box((0,-.249,.046),(.436,.462,.039),key,bevel=.015)
                handle(s,0,-.508,.024,.164)


def _service(s,w,y):
    x=w*.472
    h=.824
    _worktop(s,x,y,3.36,.79,h)
    s.box((x,y-.37,.423),(3.259,.033,.621),_dm('matte'),bevel=.006)
    _sign(s,'pickup',(x,y-.398,.46),.792)
    # Extractable deep metal trays in the lower shelf.
    for i in range(4):
        with s.group((x+(i-1.5)*.692,y+.038,.151)):
            _dish(s,.601,.515,.215,_dm('tray'))
    for j in range(3):
        with s.group((x-.921+j*.488,y,h)):
            _dish(s,.437,.552,.088,_dm('inox'))
            _servings(s,j)
            with s.group((.082,.151,.105),rz=-.19+.11*j):
                _spoon_shell(s,.065,.044,.023)
                s.rod((0,.048,.002),(0,.254,.123),.008,_dm('inox'))
                s.rod((0,.184,.082),(0,.306,.154),.013,_dm('seal'))
    _barrel(s,x+.579,y,h)
    _barrel(s,x+1.077,y,h,opened=True)
    _caddy(s,x+1.46,y-.127,h)
    _bowl_stack(s,(x+1.467,y+.122,h),6)
    for k in range(9):
        with s.group((x-1.424,y,h+.022*k)):
            _dish(s,.316,.416,.048,_dm('inox'))
    # Clear sneeze guard and rounded support rails.
    for xx in (x-1.205,x+.312):
        s.rod((xx,y-.311,h),(xx,y-.311,h+.569),.014,'chrome')
        s.rod((xx,y-.311,h+.555),(xx,y+.072,h+.555),.011,'chrome')
    guard=s.mat(_dm('guard'),'#eff6fa',rough=.029,glass=True,transmission=.996,
                alpha=.085,haze=.001,ior=1.39,twoside=True)
    s.box((x-.446,y-.31,h+.402),(1.512,.005,.301),guard)
    s.box((x-.446,y-.127,h+.566),(1.519,.392,.005),guard)
    s.rod((x-1.218,y-.311,h+.247),(x+.318,y-.311,h+.247),.008,'chrome')


def dining(s,room):
    _palette(s)
    w,d=room['w'],room['d']
    long=d>12
    rng=Random(92342)
    _returns(s,w)
    row_count=5 if long else 3
    dy=1.75 if long else 1.59
    service_y=min(d-1.116,11.16)
    for j in range(row_count):
        y=2.067+j*dy
        for i in range(3):
            x=1.216+i*(w-3.083)/2
            _table(s,x,y,3*j+i,rng)
    _service(s,w,service_y)
    if long:
        _carrier(s,.936,service_y+.235)
        _carrier(s,1.523,service_y+2.35)
        _carrier(s,w-2.122,service_y+2.35)
        _cabinet(s,1.172,d,active=True)
        _cabinet(s,w-1.779,d)
        _basin(s,w*.464,d)
        _sign(s,'courtesy',(w*.464,d-.032,2.377),4.204)
    else:
        _sign(s,'courtesy',(w*.464,d-.032,2.377),3.762)
