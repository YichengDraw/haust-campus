"""Bunk frames, individual bedding and room accessories as seen in the public campus visit."""
from math import pi,sin,cos,exp,sqrt
from random import Random
from .common import box,rod,ball,tube,arc,profile,m,frames,seed,tex,stack
from .teaching import board, school_clock
from .staff import file_cabinet

def printed(s,key):
    return s.mat('in_r_fabric_'+key,'#f8f5ef',rough=.87,tex='textures/rooms/'+key+'.jpg',normal='textures/rooms/cotton_n.jpg',nStrength=.38,twoside=True)

def padding(s,p,w,l,h,mat,seed0,*,tilt=0,style=0,detail=0,top_tier=True,edging=None):
    """A closed, softly gathered double surface with gusset and hem.
    Style 0 is a mattress cover, 1 a plump pillow and 2 a folded quilt.
    """
    rng=Random(491+seed0)
    nx,ny=((13,21) if style==0 else (19,11) if style==1 else (21,15))
    if not top_tier:nx=max(7,nx//2+1);ny=max(5,ny//2+1)
    n=nx+1
    verts=[];faces=[];uv=[];N=(nx+1)*(ny+1)
    wrinkle=rng.uniform(0,2*pi)
    sx=rng.uniform(-.125,.125)
    tuck=rng.uniform(.5,2.8)
    for side in (1,-1):
        for j in range(ny+1):
            v=j/ny; b=2*v-1
            for i in range(nx+1):
                u=i/nx;a=2*u-1
                core=(max(0.,1-abs(b)**3.4)*max(0.,1-abs(a)**3.4))**.63
                if style==1:
                    tx=.5*w*a*(.96+.057*b*b)
                    ty=.5*l*b*(.95+.08*a*a)
                    zl=h*(.43+.5*side*(.16+.84*core))
                    wrinkle_z=(.0021*cos(31*b+9*a+wrinkle)+.0028*sin(30*a-3*b))*(1-core)
                    depression=exp(-((a-sx)*2.15)**2-((b-.17)*1.51)**2)
                    zl-=.18*h*depression*(side>0)
                elif style==2:
                    tx=.5*w*a*(1-.046*abs(b)**8)+.009*sin(3*b+wrinkle)+.004*cos(17*b+a*4)
                    ty=.5*l*b*(1-.041*abs(a)**6)+.012*cos(4*a+wrinkle)+.002*sin(21*a)
                    zl=h*(.5+side*(.28+.23*core))
                    wrinkle_z=.006*sin(10*a+b*3+wrinkle)+.003*cos(16*a-5*b+wrinkle)+.005*sin(9*b+4*a)+.0018*cos(33*a+6*b)
                    zl+=.15*h*exp(-((b-.71)*5.1)**2)
                else:
                    tx=.5*w*a*(1-.025*abs(b)**15)+.0016*cos(16*b+2*a)
                    ty=.5*l*b*(1-.015*abs(a)**8)
                    zl=h*(.44+side*(.225+.264*core))
                    wrinkle_z=.0027*sin(6*b+11*a+wrinkle)+.0017*cos(31*b-4*a)+.0019*sin(15*b+5*a)
                if side<0:zl=max(.0001,zl+wrinkle_z*.18)
                else:zl+=wrinkle_z
                verts.append((tx,ty,zl));uv.append((u,v))
                if i and j:
                    ix=len(verts)-1
                    f=(ix-n-1,ix-n,ix,ix-1)
                    faces.append(f if side>0 else f[::-1])
    contour=[*range(n),*[j*n+nx for j in range(1,ny+1)],*[ny*n+i for i in range(nx-1,-1,-1)],*[j*n for j in range(ny-1,0,-1)]]
    for k,ix in enumerate(contour):
        nxt=contour[(k+1)%len(contour)];faces.append((ix,ix+N,nxt+N,nxt))
    with s.group(p,rz=tilt):
        s.mesh(verts,faces,mat,uv,smooth=True,detail=detail)
        if top_tier and style:
            pts=[(verts[ix][0],verts[ix][1],verts[ix][2]-.006 if style==2 else verts[ix][2]) for ix in contour]
            s.path(pts,.0026,edging or m('whitecloth'),closed=True,n=5,detail=1)
            if style==2:
                # A second, rolled-under layer shows the fold instead of a single block.
                a=[]
                for ix in contour:
                    x,y,z=verts[ix]
                    a.append((x*.996,y*.996,.48*z+.009))
                s.path(a,.003,edging or m('whitecloth'),closed=True,n=5,detail=1)
                a=[(x,y+(-.003 if y<0 else .003),.023+.004*sin(x*25+wrinkle)) for x,y,z in (verts[ix] for ix in range(nx+1))]
                s.path(a,.007,mat,n=8,detail=1)
            elif style==1:
                box(s,(w*.495,.024,h*.38),(.025,.038,.001),'page',.0003,detail=1)

def _bunk(s,p,idno,colour,pattern,flip,active=False,angle=0):
    width=.768;length=1.697
    x=width/2;y=length/2
    rng=Random('bedding'+str(idno))
    top=1.087;low=.241;crest=1.383
    with s.group(p,rz=angle,name='child_cot_'+str(idno)):
        for a in (-1,1):
            for b in (-1,1):
                X=x*a;Y=y*b
                s.rod((X,Y,.008),(X,Y,crest),.0175,colour,n=14)
                rod(s,(X,Y,.001),(X,Y,.037),.019,'knob',n=10)
                rod(s,(X,Y,crest-.001),(X,Y,crest+.006),.0177,'knob',n=12)
                for z in (low-.027,top-.025,crest-.057):
                    rod(s,(X+.015*a,Y,z),(X+.021*a,Y,z),.006,'iron',n=8,detail=1)
        for side in (-1,1):
            Y=side*y
            for z in (crest-.041,top+.024,low+.215):
                s.rod((-x,Y,z),(x,Y,z),.0096,colour,n=10)
            for a in (-1,1):
                xc=a*.168;r=.108;z0=top+.031;z1=top+.116
                pts=[(xc-r,Y,z0)]+[(xc-r*cos(i*pi/13),Y,z1+r*sin(i*pi/13)) for i in range(14)]+[(xc+r,Y,z0)]
                s.path(pts,.0081,colour,n=8)
            # Twin top rails with a small gap at one end for the ladder.
            X=side*x
            span=y-.45 if side==flip else y-.018
            for zz in (top+.137,top+.241):
                s.rod((X,-span,zz),(X,y,zz),.0086,colour,n=10)
            for v in [-span,.167]:
                s.rod((X,v,top-.014),(X,v,top+.241),.009,colour,n=10)
        # Short rung frame, attached to the aisle side.
        for j in range(4):
            z=.369+j*.178
            s.rod((flip*x,-y,z),(flip*x,-y+.449,z),.012,colour,n=9)
            box(s,(flip*x,-y+.224,z+.005),(.027,.238,.014),'greycream',.003,detail=1)
        s.rod((flip*x,-y+.45,low),(flip*x,-y+.45,top+.154),.012,colour,n=10)
        for k,z in enumerate((low,top)):
            for a in (-1,1):
                s.box((a*(x-.009),0,z-.022),(.033,length,.044),colour,bevel=.004)
                s.box((0,a*y,z-.022),(width,.03,.044),colour,bevel=.004)
            for j in range(5):
                s.box((0,(j-2)*.293,z-.024),(width-.035,.047,.027),colour,bevel=.0015,detail=1)
            box(s,(0,0,z-.011),(width-.053,length-.027,.021),'fawn',.004)
            pat=pattern if k else (pattern+3)%8
            cap=printed(s,'quilt'+str(pat));pill=printed(s,'pillow'+str((pat+1)%4))
            padding(s,(0,0,z),width-.039,length-.021,.057,cap,idno*12+2*k,style=0,top_tier=bool(k))
            z0=z+.051
            py=.584+rng.uniform(-.034,.021)
            px=rng.uniform(-.049,.061)
            if active and k:
                with s.actor('cot_pillow','prop',(px,py,z0+.065),rz=.06,mass=.35,friction=.86,restitution=.088,label='拿起枕头'):
                    padding(s,(0,0,-.057),.449,.278,.128,pill,idno+2,style=1)
                    s.collider((0,0,0),(.463,.286,.106))
            else:
                padding(s,(px,py,z0),.433,.271,.123,pill,idno*3+k,tilt=rng.uniform(-.128,.131),style=1,top_tier=bool(k))
            matq=printed(s,'quilt'+str((pat+4)%8))
            if ((idno+k)%4 in (0,3)) or active:
                # Rumpled half-open quilt on the foreground cots.
                padding(s,(0,-.187,z0-.006),.678,1.179,.078,matq,idno*32+k,tilt=.009,style=2,top_tier=bool(k))
                padding(s,(.004,.226,z0+.047),.683,.368,.077,matq,idno*25+4*k,tilt=.012,style=2,top_tier=bool(k))
            else:
                qx=rng.uniform(-.041,.041);qy=.214 if idno%3 else -.459
                padding(s,(qx,qy,z0),.594,.462,.141,matq,idno+612*k,tilt=.046*flip,style=2,top_tier=bool(k))
                if k:
                    padding(s,(qx+.003,qy+.007,z0+.126),.568,.414,.069,matq,idno+129,tilt=.048*flip,style=2)
        # Two horizontal support volumes and side rails allow objects on both bunks.
        for z in (low,top):s.collider((0,0,z+.004),(width,length,.096))
        for a in (-1,1):
            s.collider((a*x,0,.709),(.034,length,1.28))
            s.collider((0,a*y,.771),(width,.025,1.196))
        if not active:s.collider((0,.586,top+.096),(.428,.261,.109))

def nap(s,room):
    w,d,h=room['w'],room['d'],room['h']
    colours=[s.mat('in_r_cot_rose','#d75173',rough=.41,metal=.12),
             s.mat('in_r_cot_teal','#178ec4',rough=.34,metal=.15)]
    board(s,(w*.484,d-.005,1.601),4.26,1.241,lesson=0,active=False)
    frames(s,(w*.484,d-.026,2.502),4.32,.346,'slogan2',side=.017)
    school_clock(s,(w*.806,d-.01,2.383))
    xs=(.91,.307*w,.575*w,w-1.766)
    ys=(1.34,d*.499,d-1.273)
    themes=(4,2,6,3,5,7,0,1,6,4,3,6)
    for row,y in enumerate(ys):
        for col,x in enumerate(xs):
            num=row*4+col
            c=col%2 if row<2 else int(col<2)
            _bunk(s,(x+.006*sin(num*3.21),y+.042*cos(num*2.388),0),num,colours[c],themes[num],1 if col%2==0 else -1,active=(row==1 and col==3),angle=.008*sin(num+1))
    file_cabinet(s,(w-.72,.231,0),pi,width=.877,tag='restcase',openable=True,choice=2)
    frames(s,(w*.49,.024,1.825),.592,.83,'paper0',rz=pi)
    frames(s,(w*.49+.822,.024,1.825),.592,.83,'paper1',rz=pi)
