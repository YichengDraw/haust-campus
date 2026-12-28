"""Seeded ground detail for local rectangles. Geometry is relative to each area z.
The leaf, clover and fine grass layer goes into the web scene. Individual tapered
blades are extra geometry for the close Cycles pass (Scene detail=2).
"""
from math import sin, cos, pi, sqrt
from random import Random

TAU=pi*2
GOLD=pi*(3.-sqrt(5.))

class _Patch:
    def __init__(self):
        self.p=[];self.uv=[];self.f=[]
    def sheet(self,slot,nx,ny,evaluate):
        col,row=slot%4,slot//4
        start=len(self.p)
        for j in range(ny+1):
            t=j/ny
            for i in range(nx+1):
                s=i/nx
                self.p.append(evaluate(2*s-1.,t))
                self.uv.append(((col+s)*.25,(row+t)*.25))
                if i and j:
                    n=start+(j-1)*(nx+1)+i-1
                    self.f.append((n,n+1,n+nx+2,n+nx+1))
    def blades(self,rng,x,y,z,scale,yaw):
        """Swept strips with a raised tip and a short trailing edge."""
        u=rng.uniform
        for i in range(rng.randint(7,11)):
            angle=yaw+i*GOLD+u(-.42,.42)
            ca=cos(angle);sa=sin(angle)
            p=x+u(-.022,.022)*scale; q=y+u(-.022,.022)*scale
            reach=u(.021,.079)*scale
            height=u(.036,.099)*scale
            width=u(.0018,.0039)*scale
            twist=u(-.8,.8)
            color=rng.choice((0,0,1,1,1,2))
            start=len(self.p)
            for j in range(4):
                t=j/3
                run=reach*t**1.84
                altitude=height*(1.44*t-.55*t**3)
                span=width*(1.-.97*t**1.58)
                dx=sin(angle+t*twist)*span;dy=-cos(angle+t*twist)*span
                for k in (-1.,1.):
                    self.p.append((p+ca*run+k*dx,q+sa*run+k*dy,z+altitude-.002))
                    # Fifth row of the flowerbed atlas contains three tonal leaf gradients.
                    self.uv.append(((color+.50+.36*k)/4,(4.07+.86*t)/5))
                if j:
                    a=start+(j-1)*2
                    self.f.append((a,a+1,a+3,a+2))

def _fall(mesh,rng,x,y,z,angle,kind):
    u=rng.uniform
    if kind=='plane':
        l=u(.105,.19);w=l*u(.88,1.1);slot=rng.randrange(4,8)
        lift=u(.004,.016);bend=u(-.14,.14);nx,ny=3,3
    elif kind=='willow':
        l=u(.079,.153);w=l*u(.18,.29);slot=rng.randrange(4)
        lift=u(.002,.008);bend=u(-.08,.08);nx,ny=2,2
    else:
        l=u(.025,.047);w=l*u(.90,1.22);slot=15
        lift=u(.002,.005);bend=u(-.15,.15);nx,ny=2,2
    ca=cos(angle);sa=sin(angle);roll=u(-.84,.84)
    def point(s,t):
        run=(t-.50)*l
        cross=.5*w*s+l*bend*sin(t*pi)
        # Cartilage, cupped edges and a single upturned tip. Lowest point stays on grade.
        h=z+.0014+lift*(.42*s*s*(1.+roll*s)+.72*t**4+.19*(1.-t)**3)
        return (x+ca*run+sa*cross,y+sa*run-ca*cross,h)
    mesh.sheet(slot,nx,ny,point)

def _tuft(mesh,rng,x,y,z,a,size,clover=False):
    u=rng.uniform
    for i in range(3 if clover else 2):
        b=a+i*(GOLD if clover else 1.57)+u(-.33,.33)
        ca=cos(b);sa=sin(b)
        if clover:
            length=u(.06,.108)*size
            width=length*u(.79,1.13)
            elevation=u(.023,.055)*size
            slot=rng.randrange(12,15)
        else:
            length=u(.009,.053)*size
            width=u(.102,.18)*size
            elevation=u(.056,.115)*size
            slot=rng.randrange(8,12)
        def point(s,t):
            run=length*t**1.65
            c=.5*width*s
            h=elevation*(1.65*t-.75*t*t if clover else t)
            return (x+ca*run+sa*c,y+sa*run-ca*c,z+h-.002)
        mesh.sheet(slot,1,2,point)

def scatter(s,areas):
    """Fill lawn/path rectangles in caller's active section and coordinate frame.
    Each dictionary has x0,x1,y0,y1,z,style, optionally seed and density.
    Returns triangle counts so the caller can check its combined area budget.
    """
    shared=_Patch();extra=_Patch()
    for ar in areas:
        style=ar['style']
        if style not in ('lawn','path'):raise ValueError('unknown scatter style '+str(style))
        x0,x1=sorted((ar['x0'],ar['x1']));y0,y1=sorted((ar['y0'],ar['y1']))
        z=ar['z']
        w=x1-x0;h=y1-y0
        if min(w,h)<.052:continue
        area=w*h*ar.get('density',1.)
        seed=ar.get('seed',f'{style} {x0:.3f} {x1:.3f} {y0:.3f} {y1:.3f}')
        rng=Random(str(seed));fine=Random('grass '+str(seed))
        u=rng.uniform
        def count(rate):return int(area*rate+rng.random())
        def centre(edge=False,margin=.068):
            mx=min(w*.35,margin);my=min(h*.35,margin)
            x=u(x0+mx,x1-mx);y=u(y0+my,y1-my)
            if edge:
                if rng.random()<h/(w+h):
                    off=mx+min(.28,(w-2*mx)*.44)*rng.random()**2
                    x=x0+off if rng.random()<.5 else x1-off
                else:
                    off=my+min(.28,(h-2*my)*.44)*rng.random()**2
                    y=y0+off if rng.random()<.5 else y1-off
            return x,y
        # Leaf groups collect at edges, with occasional individual leaves farther out.
        lawn=style=='lawn';wind=u(0,TAU)
        for i in range(count(.382 if lawn else .195)):
            x,y=centre(rng.random()<(.30 if lawn else .69),.091)
            angle=wind+u(-1.52,1.52)
            for j in range(rng.choice((1,1,1,1,2,3))):
                px=x+j*u(-.112,.112);py=y+j*u(-.13,.13)
                if not (x0<px<x1 and y0<py<y1):continue
                kind='plane' if rng.random()<.28 else 'willow'
                _fall(shared,rng,px,py,z,angle+u(-.75,.75),kind)
        for i in range(count(.019 if lawn else .013)):
            x,y=centre(True)
            for j in range(rng.randint(3,6)):
                px=x+rng.gauss(0,.075);py=y+rng.gauss(0,.068)
                if x0<px<x1 and y0<py<y1:
                    _fall(shared,rng,px,py,z,u(0,TAU),'petal')
        if not lawn:continue
        # Loose, irregular patches rather than a uniform carpet.
        for i in range(count(1.60)):
            x,y=centre(rng.random()<.21)
            scale=u(.64,1.36)
            n=rng.choice((1,2,2,3,4,5,6))
            for j in range(n):
                px=x+(rng.gauss(0,.129) if j else 0)
                py=y+(rng.gauss(0,.118) if j else 0)
                if not (x0<px<x1 and y0<py<y1):continue
                a=u(0,TAU);sz=scale*u(.81,1.28)
                _tuft(shared,rng,px,py,z,a,sz)
                extra.blades(fine,px,py,z,sz,a)
        for i in range(count(.37)):
            x,y=centre()
            for j in range(rng.randint(1,3)):
                px=x+u(-.058,.058);py=y+u(-.058,.058)
                if x0<px<x1 and y0<py<y1:
                    _tuft(shared,rng,px,py,z,u(0,TAU),u(.8,1.24),True)
        # Fan out from the root buttresses. Well-watered patches and openings
        # between them are more apparent than the individual blade placements.
        for x,y in ar.get('roots',()):
            heading=u(-pi,pi)
            for j in range(11):
                a=heading+j*GOLD+u(-.38,.38)
                radius=u(.34,1.16)
                cx=x+cos(a)*radius;cy=y+sin(a)*radius
                clover=j%3==0
                vigor=u(.95,1.63)
                for k in range(rng.randint(4,9)):
                    px=cx+rng.gauss(0,.126);py=cy+rng.gauss(0,.109)
                    if not (x0+.031<px<x1-.031 and y0+.031<py<y1-.031):continue
                    scale=vigor*u(.58,1.15)
                    _tuft(shared,rng,px,py,z,a+k*GOLD,scale,clover)
                    if not clover and k%2==0:extra.blades(fine,px,py,z,scale,a)
                if j%2 and x0<cx<x1 and y0<cy<y1:
                    _fall(shared,rng,cx,cy,z,a,'willow')
    for batch,mat,file,detail in [(shared,'flora_litter','litter.png',0),(extra,'flora_blades','garden.png',2)]:
        if not batch.f:continue
        name=s.mat(mat,'#ffffff',.84,tex='assets/flora/'+file,leaf=True,twoside=True,cutoff=.30,translucent=.14)
        s.mesh(batch.p,batch.f,name,uv=batch.uv,smooth=True,detail=detail)
    return {'shared':len(shared.f)*2,'offline_extra':len(extra.f)*2}
