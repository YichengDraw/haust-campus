"""Shared centimetre-scale joinery, turned surfaces and the school material palette."""
from math import pi, sin, cos, sqrt
from random import Random
from pathlib import Path

texroot = Path(__file__).resolve().parent / 'textures' / 'rooms'

def seed(room, namespace=''):
    return Random(str(room['id'])+'::'+namespace)

def tex(s, name, *, rough=.64, col='#ffffff', emit=0, scale=1, **kw):
    f = texroot/(name+'.jpg')
    if not f.is_file(): raise FileNotFoundError(f)
    return s.mat('in_r_t_'+name, col, rough=rough, tex='textures/rooms/'+f.name, scale=scale, emit=emit, **kw)

def palette(s):
    for key,color,rough,metal in [
        ('enamel','#e6e3d5',.43,.14), ('ivory','#e7e3d5',.36,.05), ('warmwhite','#fcf7ec',.51,.02),
        ('silver','#c9cbca',.29,.73), ('nickel','#a0a5a5',.34,.61), ('iron','#555a5a',.38,.34),
        ('porcelain','#efede3',.22,.03), ('cream','#d0ccbb',.34,.31), ('greycream','#b7b5a8',.45,.29),
        ('bracket','#737775',.37,.71), ('knob','#282b2a',.42,.08), ('jet','#242724',.55,.02),
        ('chalk','#faf5e8',.93,.0), ('peach','#f2b094',.68,.0), ('dust','#b1b4a5',.84,.0),
        ('fawn','#c69468',.43,.0), ('deepwood','#623129',.30,.01), ('rededge','#5c2e27',.24,.0),
        ('wine','#7d3830',.28,.03), ('ink','#263552',.48,.0), ('notebook','#718d9d',.62,.0),
        ('turquoise','#2f8179',.48,.0), ('blush','#c75f70',.42,.0), ('lemon','#e7b354',.53,.0),
        ('cap','#ce2931',.31,.03), ('gilt','#ccab6a',.34,.47), ('brown','#7b4931',.47,.0),
        ('bookpaper','#e9e4d6',.73,0), ('page','#fcfaf4',.73,0), ('navy','#304e6b',.51,0),
        ('binder','#4581b5',.44,0), ('smoke','#7a7e7b',.41,0), ('cool','#667797',.43,0),
        ('ochre','#b88649',.5,0), ('green','#426657',.50,0), ('whitepaint','#f3f2e9',.39,.11),
        ('seal','#b83734',.52,0), ('buttons','#d6d4c7',.33,.04), ('bamboo','#bd8353',.56,0),
        ('seat','#592e26',.35,0), ('lightblue','#79a0b1',.36,0), ('leaf','#4d7842',.48,0),
        ('leaf2','#829651',.53,0), ('leaf3','#385c35',.49,0), ('stem','#587741',.57,0),
        ('pot','#9a583d',.74,0), ('soil','#483327',1,0), ('petal','#e7aba4',.73,0),
        ('blackboard','#23524c',.68,0),('pin','#96574c',.39,.06), ('whitecloth','#eee6d5',.95,0)
    ]: s.mat('in_r_'+key,color,rough=rough,metal=metal)
    s.mat('in_r_powderglass','#b9cfc9',rough=.15,alpha=.18,glass=True,transmission=.9)
    s.mat('in_r_clear','#d9edf4',rough=.11,alpha=.22,glass=True,transmission=.96)
    s.mat('in_r_water','#bad6df',rough=.09,alpha=.22,glass=True,transmission=.92,ior=1.333)
    s.mat('in_r_tube','#fff7e8',rough=.29,emit=4.8)
    s.mat('in_r_led','#9ef8a0',rough=.31,emit=1.2)
    s.mat('in_r_black','#10191c',rough=.27,clearcoat=.22)

def m(name):
    return 'in_r_'+name

def box(s, p, size, mat, bevel=.001, **kw):
    s.box(p,size,m(mat),bevel=bevel,**kw)

def rod(s, a, b, r, mat, n=12, **kw):
    s.rod(a,b,r,m(mat),n=n,**kw)

def ball(s, p, r, mat, **kw):
    s.ball(p,r,m(mat),**kw)

def tube(s, points, r, mat, **kw):
    s.path(points,r,m(mat),**kw)

def panel(s, p, w, h, name, rz=0, *, rough=.65, col='#ffffff', emit=0, detail=0, rot=None):
    s.panel(p,w,h,tex(s,name,rough=rough,col=col,emit=emit),rz=rz,rot=rot,detail=detail)

def print_up(s,p,w,h,name,rz=0,*,detail=0,rough=.65):
    panel(s,p,w,h,name,rot=(-pi/2,0,rz),detail=detail,rough=rough)

def profile(s, p, rings, mat, n=24, closed=True, detail=0, smooth=True, *, textured=False, start=-pi*1.5, extent=2*pi):
    """Turn a list of radius,z stations into a solid or a sheet; outer contour from bottom to top."""
    x,y,z=p
    verts=[]; faces=[]; uv=[]
    rows=len(rings); twopi=abs(extent-2*pi)<.00001
    stride=(n+1 if textured or not twopi else n)
    for j,(r,dz) in enumerate(rings):
        for i in range(stride):
            a=start+i*extent/n
            verts.append((x+r*cos(a),y+r*sin(a),z+dz))
            if textured:uv.append((i/n,j/(rows-1)))
    for j in range(rows-1):
        for i in range(n):
            a=j*stride+i; b=j*stride+(i+1)%stride
            faces.append([a,b,b+stride,a+stride])
    if closed and twopi:
        for row,rev in ((0,True),(rows-1,False)):
            off=row*stride
            c=len(verts); verts.append((x,y,z+rings[row][1]))
            if textured: uv.append((.5,float(row>0)))
            for i in range(n):
                face=[c,off+i,off+(i+1)%stride]
                faces.append(face[::-1] if rev else face)
    s.mesh(verts,faces,mat,uv=(uv or None),smooth=smooth,detail=detail)

def bent_slab(s, layers, mat, uv_area=None, detail=0, smooth=False):
    """Closed, bevelled sheet with counterclockwise footprint and variable profile."""
    verts=[]; faces=[]; uv=[]; n=len(layers[0][1])
    for z,pts in layers:
        for x,y in pts:
            verts.append((x,y,z))
            if uv_area: uv.append(((x-uv_area[0])/uv_area[2],(y-uv_area[1])/uv_area[3]))
    for level in range(len(layers)-1):
        for i in range(n):
            a=level*n+i;b=level*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    for level,rev in [(0,True),(len(layers)-1,False)]:
        z,pts=layers[level]; offset=level*n
        c=len(verts); cx=sum(p[0] for p in pts)/n; cy=sum(p[1] for p in pts)/n; verts.append((cx,cy,z))
        if uv_area: uv.append(((cx-uv_area[0])/uv_area[2],(cy-uv_area[1])/uv_area[3]))
        for i in range(n):
            face=(c,offset+i,offset+(i+1)%n);faces.append(face[::-1] if rev else face)
    s.mesh(verts,faces,mat,uv=(uv or None),smooth=smooth,detail=detail)

def arc(a,b,c,steps=5):
    return [tuple((1-t)**2*a[i]+2*t*(1-t)*b[i]+t*t*c[i] for i in range(3)) for t in [j/steps for j in range(steps+1)]]

def frames(s,p,w,h,tag, *, depth=.022, side=.014, mat='silver',lip='warmwhite',rz=0,detail=0):
    with s.group(p,rz=rz):
        box(s,(0,0,0),(w,depth,h),mat,min(depth*.18,.005),detail=detail)
        if lip:
            box(s,(0,-depth*.5-.001,0),(w-2*side,.003,h-2*side),lip,.001,detail=detail)
        if tag:
            extra=side*1.47 if lip else side
            panel(s,(0,-depth*.5-.0032,0),w-2*extra,h-2*extra,tag,rough=.4,detail=detail)

def potted(s,p,scale=.85,shape=0):
    """A peace lily grown from curved longitudinal leaves with a raised central rib."""
    rng=Random(str(shape)+'_plant')
    t=scale
    with s.group(p):
        profile(s,(0,0,0),[(r*t,z*t) for r,z in [(.068,.002),(.086,.008),(.106,.142),(.119,.15),(.119,.18),(.115,.184),(.102,.184),(.102,.161)]],m('pot' if shape%3==0 else 'porcelain'),n=24,closed=False)
        rod(s,(0,0,.15*t),(0,0,.166*t),.099*t,'soil',n=18)
        for k in range(13):
            angle=2*pi*k/13+rng.uniform(-.14,.14)
            stretch=rng.uniform(.12,.27)*t
            rise=rng.uniform(.2,.48)*t
            spread=rng.uniform(.022,.052)*t
            dx,dy=cos(angle),sin(angle)
            small=.019*t; verts=[]; faces=[]; pts=[]
            for j in range(7):
                a=j/6; bulge=sin(pi*a)
                dist=small+stretch*a**1.13
                h=.17*t+rise*(.67*a+.53*bulge)
                w=max(.0005,spread*(max(0,bulge))**.8)
                pts.append((dx*dist,dy*dist,h+.18*w))
                for offset in (-1,0,1):verts.append((dx*dist-dy*w*offset,dy*dist+dx*w*offset,h+(1-abs(offset))*.18*w))
                if j:
                    for col in (0,1):
                        v=3*(j-1)+col;faces.append((v,v+3,v+4,v+1))
            s.mesh(verts,faces,m(rng.choice(['leaf','leaf2','leaf3'])),smooth=True)
            tube(s,pts,.00075*t,'stem',n=4,detail=1)
        if shape%2:
            for a in [0,.77,3.86]:
                top=(.09*t*cos(a),.09*t*sin(a),rng.uniform(.47,.65)*t)
                rod(s,(.016*t*cos(a),.016*t*sin(a),.163*t),top,.002*t,'stem',n=6)
                ball(s,top,(.011*t,.022*t,.051*t),'page',rot=(0,.32,a),n=10)
                ball(s,(top[0]+.01*t*cos(a),top[1]+.01*t*sin(a),top[2]+.016*t),(.006*t,.006*t,.026*t),'lemon',rot=(0,.28,a),n=8)

def stack(s,p,w=.205,d=.275,height=.045,*,tags=('ink','bookpaper','green'),rz=0,face=None):
    with s.group(p,rz=rz):
        count=len(tags);dz=height/count
        for i,tag in enumerate(tags):
            ang=(i%3-1)*.051
            with s.group((.004*(i%2),.003*(i%2),dz*i),rz=ang):
                box(s,(0,0,dz*.5),(w,d,dz*.98),tag,.0015)
                box(s,(.0016,0,dz*.5),(w-.002,d-.002,dz*.81),'bookpaper',.0009,detail=1)
                if i==count-1 and face:print_up(s,(0,0,dz+.0002),w-.004,d-.004,face)

def angle_name(room):
    """Stable low cardinality choice for multiple teaching themes."""
    return seed(room,'theme').randrange(4)
