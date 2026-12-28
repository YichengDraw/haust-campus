"""Procedural trees for the Xiyuan courtyard. Metres, Z up, origin at grade.

build_tree(scene, 'willow'|'plane'|'cypress', seed, level)
Level 0 = interactive, 1 = close-up, 2 = distant.
All LODs use the same branching graph, with independent tessellation/detail RNG.
Atlas generation is in assets/flora/make_maps.py. No dependencies beyond scene.py.
"""
from math import cos, sin, sqrt, pi, atan2, exp
from random import Random

TAU = 2*pi
GOLD = pi*(3-sqrt(5))
Z = (0.,0.,1.)
X = (1.,0.,0.)

def add(a,b):return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def mul(a,k):return (a[0]*k,a[1]*k,a[2]*k)
def offset(p,v,t):return (p[0]+v[0]*t,p[1]+v[1]*t,p[2]+v[2]*t)
def mix(a,b,t):return offset(a,sub(b,a),t)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def length(a):return sqrt(dot(a,a))
def axis(a):return mul(a,1/max(1.e-9,length(a)))
def polar(a,r=1,z=0):return (r*cos(a),r*sin(a),z)
def radial(a):return sqrt(a[0]*a[0]+a[1]*a[1])
def tangent(v):
    return axis(cross(Z if abs(v[2])<.91 else X,v))

def sample(path,t):
    x=max(0,min(1,t))*(len(path)-1)
    i=min(int(x),len(path)-2)
    return mix(path[i],path[i+1],x-i)

class Batch:
    def __init__(self):
        self.verts=[]; self.uv=[]; self.faces=[]
    def push(self,p,s=0.,t=0.):
        self.verts.append(p);self.uv.append((s,t))
    def submit(self,s,mat):
        if self.faces:s.mesh(self.verts,self.faces,mat,uv=self.uv,smooth=True)

class Tree:
    def __init__(self,kind,seed,level):
        self.kind=kind;self.level=level;self.seed=seed
        key=f'{kind}:{seed}'
        self.rng=Random(key)
        self.u=self.rng.uniform
        self.fx=Random('detail:'+key).uniform
        self.bot=Random('species:'+key).uniform
        self.grain=Random('bark:'+key).uniform
        self.wood=Batch()
        self.sprays=Batch()
        self.knots=Batch()
        self.leaves=[Batch(),Batch(),Batch()]
        self.angle=self.u(0,TAU)
        self.phase=self.u(0,TAU)
        self.lean=self.u(.07,.19)
        self.envelope_r=self.envelope_h=0.
        self.cols=3 if kind=='willow' else 2
        self.rows=2

    def crown(self,p,rise,reach):
        self.envelope_h=max(self.envelope_h,p[2]+rise)
        self.envelope_r=max(self.envelope_r,radial(p)+reach)

    def emit(self,s):
        k=self.kind
        # The envelope is measured on the shared terminal shoots, so remeshing
        # never changes the primary forks, even where a far LOD omits twigs.
        radius,height={'willow':(3.7,11.),'plane':(5.,14.),'cypress':(.95,6.8)}[k]
        xy=radius/self.envelope_r
        z=height/self.envelope_h
        lean={11:.86,135:.59,47:.37}.get(self.seed,.30) if k=='willow' else 0.
        for batch in (self.wood,self.sprays,self.knots,*self.leaves):
            # Wind-form the lower bole, keeping the high crown almost level.
            batch.verts=[(a*xy+lean*(1.-exp(-.094*max(0,c)**2)),b*xy,c*z)
                         for a,b,c in batch.verts]
        base='assets/flora/'
        tex='plane' if k=='plane' else 'willow'
        mat=s.mat(k+'_bark','#ffffff' if k!='cypress' else '#e0cdc5',.87,
                  tex=base+tex+'_bark.jpg',normal=base+tex+'_n.jpg')
        self.wood.submit(s,mat)
        if self.knots.faces:
            color='#917556' if k=='plane' else '#765739'
            self.knots.submit(s,s.mat(k+'_knots',color,.92))
        color={'willow':'#ddf4ff','plane':'#e9f9fe','cypress':'#f7f7f3'}[k]
        mat=s.mat(k+'_spray',color,.79,tex=base+k+'.png',twoside=True,leaf=True,cutoff=.30,
                  translucent=.4 if k=='willow' else .28,gain=1.18 if k=='willow' else 1.03)
        self.sprays.submit(s,mat)
        shades={'willow':('#4b7735','#638942','#7da14a'),
                'plane':('#507332','#678735','#7b9641'),
                'cypress':('#31492e','#3e6334','#506e3e')}[k]
        for i,b in enumerate(self.leaves):
            if b.faces:b.submit(s,s.mat(k+'_blade'+str(i),shades[i],.71,leaf=True,twoside=True))

    def pipe(self,path,radii,sides,rough=.04,cap=False,fixed_axis=None):
        """Rotation-minimising cross sections keep longitudinal bark grain aligned."""
        if not sides:return
        m=self.wood
        per=TAU*radii[0]
        scale=.98 if self.kind=='plane' else .63
        phase=self.grain(0,TAU)
        u0=self.grain(0,1);v=self.grain(0,1)
        base=len(m.verts); w=sides+1
        for i,(p,r) in enumerate(zip(path,radii)):
            direction=fixed_axis or axis(sub(path[min(len(path)-1,i+1)],path[max(0,i-1)]))
            if i==0:
                ex=tangent(direction)
            else:
                v+=length(sub(p,path[i-1]))/(1.5*scale)
                ex=axis(offset(ex,direction,-dot(ex,direction)))
            ey=cross(direction,ex)
            for j in range(w):
                t=TAU*j/sides
                mult=1+rough*(.75*cos(3*t+phase)+.40*sin(5*t+phase+v*.67)+.38*cos(8*t+v*.38))
                pos=offset(offset(p,ex,r*mult*cos(t)),ey,r*mult*sin(t))
                m.push(pos,u0+j/sides*per/scale,v)
                if i and j:
                    k=base+(i-1)*w+j-1
                    m.faces.append((k,k+1,k+1+w,k+w))
        if cap:
            end=len(m.verts)-w
            for j in range(1,sides-1):m.faces.append((end,end+j,end+j+1))

    def limb(self,a,b,r0,r1,bow,wiggle,order):
        """A shared centreline sampled at identical fork points for each resolution."""
        phase=self.u(0,TAU); tilt=self.u(0,TAU)
        n=(16,12,8,6)[order]
        path=[]; radii=[]
        for i in range(n+1):
            t=i/n; arch=4*t*(1-t)
            p=offset(mix(a,b,t),bow,arch)
            f=wiggle*arch
            p=add(p,polar(tilt,sin(8*t+phase)*f,sin(6*t+phase)*f*.43))
            p=add(p,polar(tilt+1.57,sin(13*t+phase)*f*.58))
            path.append(p)
            radii.append((r1+(r0-r1)*(1-t)**.88)*(1+.11*exp(-21*t)+.034*sin(18*t+phase)))
        stride=((2,2,2,3),(1,1,1,1),(4,6,8,6))[self.level][order]
        sides=((8,5,3,0),(15,9,6,4),(4,3,0,0))[self.level][order]
        if sides:self.pipe(path[::stride],radii[::stride],sides,.046 if order<2 else .022,cap=order==0)
        elif (self.level==2 and order==2) or (self.level==0 and order==3):
            d=tangent(axis(sub(b,a)))
            n=len(self.wood.verts)
            self.wood.push(offset(a,d,r0*1.35),.03,0)
            self.wood.push(offset(a,d,-r0*1.35),0,0)
            self.wood.push(b,.015,length(sub(b,a)))
            self.wood.faces.append((n,n+1,n+2))
        return path

    def trunk(self,height,r,spread):
        """Flushed buttress roots and a subtly leaning fluted bole."""
        steps=[-.08,0,.115,.24,.43,.72,1.,1.35,1.68]
        zlist=[h for h in steps if h<height*.64]
        zlist.extend(height*(.64+.36*i/9) for i in range(10))
        zn=self.u(.0,.28); dr=self.u(-.5,.5)
        path=[];radii=[]
        for z in zlist:
            t=max(0,z/height)
            p=add(polar(self.angle,t*spread,z),polar(self.phase,sin(5.1*t)*spread*.48))
            p=add(p,polar(self.angle+1.3,.025*sin(t*15)*t))
            path.append(p)
            flare=.58*exp(-max(0,z)*5)+.115*exp(-max(0,z)*1.6)
            rr=1-.27*t+.038*sin(7*t+zn)+.029*sin(15*t+dr)+flare
            if self.kind=='cypress':rr-=.64*t
            else:rr*=1.-.50*max(0.,(t-.85)/.15)**1.4
            radii.append(r*rr)
        stride=(1,1,3)[self.level]
        indices=sorted(set(range(0,len(path),stride))|{len(path)-1})
        self.pipe([path[i] for i in indices],[radii[i] for i in indices],
                  (12,30,6)[self.level],.093,cap=True)
        for i in range(7):
            a=i*GOLD+self.angle+self.u(-.21,.21); size=r*self.u(2.0,3.75);j=self.u(-.21,.21)
            ps=[polar(a,.45*r,1.54*r),polar(a,.80*r,.86*r),
                polar(a+j,1.30*r,.28*r),polar(a+j,.81*size,.01*r),polar(a+2*j,size,-.065)]
            self.pipe(ps,[r*h for h in (.33,.42,.33,.16,.025)],(5,9,0)[self.level],.08)
        return path

    def spray(self,root,tip,width,roll,slot,bend=0.,twist=.15,fold=.09,steps=None):
        """Bent, lightly cupped two-sided shoots, with the atlas base on the branch."""
        v=sub(tip,root);h=length(v)
        if h<.005:return
        d=mul(v,1/h)
        u=tangent(d);w=cross(d,u)
        m=self.sprays;base=len(m.verts)
        cols=self.cols; col=slot%cols; row=(slot//cols)%self.rows
        ni=2 if self.level==1 else 1
        nj=steps if steps is not None else (1,2,1)[self.level]
        for j in range(nj+1):
            t=j/nj
            a=roll+twist*(t-.5)
            side=add(mul(u,cos(a)),mul(w,sin(a)))
            normal=cross(side,d)
            p=offset(mix(root,tip,t),normal,bend*4*t*(1-t))
            for i in range(ni+1):
                s=i/ni
                x=offset(p,side,(s-.5)*width)
                if i==1 and ni==2:x=offset(x,normal,fold*width*min(1.,3*t))
                m.push(x,(col+s)/cols,(row+t)/self.rows)
                if j and i:
                    k=base+(j-1)*(ni+1)+i-1
                    m.faces.append((k,k+1,k+ni+2,k+ni+1))

    def blade(self,p,a,l,width,slope,shade):
        """A fine pointed, curved 3D blade along the gravity vector of a willow twig."""
        d=axis(polar(a,1,slope)); side=polar(a+1.57)
        mid=offset(offset(p,d,l*.44),Z,.008)
        end=offset(offset(p,d,l),Z,-l*.17)
        m=self.leaves[shade]
        j=len(m.verts)
        for k in (p,offset(mid,side,-width),offset(mid,Z,.003),offset(mid,side,width),end):m.push(k)
        m.faces.extend(((j,j+1,j+2),(j,j+2,j+3),(j+1,j+4,j+2),(j+2,j+4,j+3)))

    def pruning_scar(self,p,angle,r,rad,tilt):
        # A shallow unoccluded scar surrounded by rolled bark, off the trunk axis.
        if self.level==2:return
        out=axis(polar(angle,1,tilt))
        ex=tangent(out); ey=cross(out,ex)
        ring=[offset(p,out,r+rad*k) for k in (-.82,-.14,.19,.35,.34,.24)]
        rr=[rad*k for k in (1.38,1.24,1.11,.87,.71,.62)]
        count=(7,13,0)[self.level]
        self.pipe(ring,rr,count,.065,fixed_axis=out)
        b=self.knots;n=len(b.verts)
        b.push(offset(ring[-1],out,-.05*rad))
        for i in range(count):
            a=i*TAU/count
            b.push(offset(offset(ring[-1],ex,.65*rad*cos(a)),ey,.65*rad*sin(a)))
            b.faces.append((n,n+i+1,n+(i+1)%count+1))

    def fork(self,shoots,h,r,kind):
        """Asymmetric open vase for willow and taller spreading scaffold for plane."""
        is_w=kind=='willow'
        trunk=self.trunk(h,r,self.lean*1.78)
        u=self.u
        for t in (.48,.75):
            self.pruning_scar(sample(trunk,t),self.bot(0,TAU),r*.94,self.bot(.036,.062),self.bot(.18,.47))
        scaffold=[]
        for i in range(shoots):
            a=self.angle+GOLD*i+u(-.20,.20)
            p=sample(trunk,.56+.44*i/(shoots-1))
            inner=i>=shoots-2
            child=i in (3,4)
            if child:
                # Third and fourth-order azimuths lie beside the first two arms.
                # Continue from the side of each arm instead of one radial fork.
                p=sample(scaffold[i-3],self.bot(.23,.4))
            elif i==2:
                p=sample(trunk,.80)
            spread=(u(.60,.94) if inner else u(1.44,2.04))*(1 if is_w else 1.53)
            top=(u(7.8,8.85) if inner else u(5.75,7.28))*(1 if is_w else 1.22)
            q=polar(a,spread,top)
            arch=polar(a+u(-1.45,1.45),u(.19,.53),u(-.30,.23))
            thick=r*u(.35,.51)*(.78 if child else 1.12)
            leader=self.limb(p,q,thick,.032 if is_w else .044,arch,.175 if is_w else .248,0)
            scaffold.append(leader)
            if not is_w and i in (1,2,5):
                self.pruning_scar(sample(leader,.275),a+.53,.82*thick,.041,.44)
            for j in range(5):
                f=.32+.166*j+u(-.036,.018)
                p=sample(leader,f); b=a+(-1)**j*u(.21,.89)*(1.42-.16*j)
                if i==shoots-1:b=self.phase+TAU*j/5+u(-.1,.1)
                if is_w:
                    z=(u(8.72,10.06)+.12*j if inner else p[2]+u(1.32,2.23))
                    z=min(10.13,max(5.12,z))
                    if not inner:z+=.37*max(0.,1-j/3)
                    radius=(u(.58,1.97) if inner else u(2.08,3.0))*(1.-.065*max(0,z-8.3))
                else:
                    z=min(12.85,(u(10.37,12.73)+.12*j if inner else p[2]+u(1.78,3.29)))
                    radius=(u(1.05,2.61) if inner else u(2.96,4.17))
                radius*=1.+.073*cos(3*b+self.phase)
                q=polar(b,radius,z)
                arch=polar(b+1.57,u(-.31,.31),u(.09,.43) if is_w else u(-.24,.32))
                branch=self.limb(p,q,u(.033,.061),.010,arch,.085 if is_w else .137,1)
                yield i,j,branch,b

    def willow(self):
        u=self.u
        for i,j,path,a in self.fork(7,2.78,.263,'willow'):
            for k in range(5):
                start=sample(path,.43+.142*k)
                b=a+u(.53,1.72)*(-1)**(k+j)+.19*sin(i)
                L=u(.45,.91)
                spread=polar(b,L,u(.16,.74))
                end=add(start,spread)
                if radial(end)>3.47:end=add(polar(atan2(end[1],end[0]),3.47),mul(Z,end[2]))
                tw=self.limb(start,end,u(.011,.020),.004,polar(b+1.57,u(-.12,.12),u(.18,.36)),.05,2)
                # Each crown shoulder carries a tuft of young upward shoots.
                self.crown(end,.40,.43)
                n=(3,6,(1 if k%2 else 0))[self.level]
                for z in range(n):
                    root=sample(tw,self.fx(.44,1.))
                    ang=b+GOLD*z+self.fx(-.4,.4)
                    top=add(root,polar(ang,self.fx(.20,.45),self.fx(.12,.50)))
                    self.spray(root,top,self.fx(.22,.34),self.fx(-2,2),int(self.fx(0,6)),.06,.75)
                group=u(2.10,4.26)
                if radial(end)<1.70:group*=.73
                for c in range(4):
                    root=sample(tw,(.35,.59,.83,1.)[c])
                    ang=b+u(-1.44,1.44)
                    span=u(.15,.45)
                    longest=max(1.44,root[2]-u(1.19,2.91))
                    drop=min(longest,group*u(.62,1.31))
                    phase=u(0,TAU);roll=u(0,TAU);slot=int(u(0,6))
                    sway=u(-.19,.17);drift=u(-.142,.142)
                    thinning=self.bot(.68,1.11); loose=self.bot(.58,1.48)
                    if self.level==2 and c not in (1,3):continue
                    if self.level!=2 and (c*2+k+i*3+j*5)%5<2:continue
                    def at(t):
                        pos=add(root,polar(ang,span*(1-exp(-7*t))+drift*t,-drop*(1.07*t-.07*t*t)))
                        pos=add(pos,polar(ang+1.57,sway*t+.047*loose*(sin(7*t+phase)-sin(phase))))
                        return offset(pos,X, .10*t+.056*loose*sin(8*t)*t)
                    seg=max(2,round(drop/.82)) if self.level!=2 else (1 if c==3 else 2)
                    pts=[at(x/seg) for x in range(seg+1)]
                    if self.level==1:
                        self.pipe(pts,[.0052-.0038*x/seg for x in range(seg+1)],3,0.)
                    for x in range(seg):
                        t=x/seg
                        p=pts[x];q=pts[x+1]
                        end_factor=1.-.31*t
                        w=(.324,.256,.69)[self.level]*end_factor*(.22+.78*thinning)
                        angle=roll+x*1.63
                        self.spray(p,q,w,angle,slot+x,.037*sin(phase+2*x),.50,.045)
                        if self.level==0 and (c+x+k)%4==1:
                            self.spray(p,q,w*.92,angle+1.59,slot+x+1)
                        if self.level==1:
                            if (x+c+2*k)%4==1:
                                self.spray(p,q,w*.78,angle+1.58,slot+x+3,-.033,.58,.053)
                            # Off-centre filaments split from the main pendulous whip.
                            for y in range(1+int(thinning>.9 and t<.55)):
                                start=mix(p,q,self.fx(.04,.33)+.46*y)
                                tip=add(start,polar(angle+y*3.1,self.fx(.07,.19),-self.fx(.21,.52)))
                                self.spray(start,tip,self.fx(.137,.237),angle+y*1.3,slot+y,.026,.47,.07,1)
                            for y in range(6):
                                r=mix(p,q,(y+self.fx(.03,.96))/6)
                                self.blade(r,angle+y*GOLD,self.fx(.08,.168),self.fx(.005,.010),-self.fx(.40,1.93),int(self.fx(0,3)))

    def plane(self):
        u=self.u
        for i,j,path,a in self.fork(7,3.97,.232,'plane'):
            for k in range(5):
                start=sample(path,.30+.17*k)
                b=a+(-1)**(j+k)*u(.14,1.56)
                end=add(start,polar(b,u(.50,1.16),u(.32,1.13)))
                tw=self.limb(start,end,u(.017,.031),.0055,polar(b+1.57,u(-.12,.12),u(-.12,.19)),.085,2)
                for c in range(5):
                    ang=b+(-1)**c*u(.38,1.94)
                    root=sample(tw,.23+.185*c)
                    radius=u(.28,.67)
                    if radial(root)>4.17:radius*=.60
                    tip=add(root,polar(ang,radius,u(-.18,.54)))
                    roll=u(-pi,pi);slot=int(u(0,4));siz=u(.71,1.12)
                    self.crown(tip,.69*siz,.74*siz)
                    bud=self.limb(root,tip,.007,.0023,polar(ang+1.57,.04,.06),.027,3)
                    if self.level==2:
                        if c in (2,4):
                            top=add(root,polar(ang,radius*1.65,.68))
                            self.spray(root,top,1.83,roll,slot)
                            self.spray(root,add(top,polar(ang+1.1,.44,-.49)),1.7,roll+1.47,slot+2)
                        continue
                    for n in range(5):
                        v=n*GOLD+roll
                        p=sample(bud,.37+.157*n)
                        delta=.14+.18*n+.15*cos(ang+n)
                        size=siz*(.78 if self.level==0 else .685)
                        q=add(p,polar(v,size*(1.04-.38*delta),size*delta))
                        self.spray(p,q,size*1.22,v*.82,slot+n,.073,.55,.11)
                        if self.level==1 and (n+c+k)%3:
                            # Broadleaf shoots fan into different planes, including low hanging tips.
                            q=add(p,polar(v+.62,size*.68,size*self.fx(-.82,.32)))
                            self.spray(p,q,size*.86,v+2.16,slot+n+1,-.052,-.61,-.12)
                    if self.level==1:
                        # Petioles support a few individually folded, palmate leaves.
                        for n in range(4):
                            p=sample(bud,.2+n*.25)
                            a0=roll+n*GOLD
                            leaf_root=add(p,polar(a0,.048,.032))
                            self.pipe([p,leaf_root],[.0016,.0012],3,0)
                            self.plane_leaf(leaf_root,a0,self.fx(.10,.165),self.fx(-.94,.87),int(self.fx(0,3)))

    def plane_leaf(self,p,a,l,slope,shade):
        f=axis(polar(a,1,slope));side=polar(a+pi/2)
        up=cross(f,side)
        m=self.leaves[shade];n=len(m.verts)
        m.push(p)
        # Five lobes with minor serrations. Midrib rises above the edges.
        half=[(-.06,.24),(.10,.69),(.19,.52),(.30,.42),(.51,.62),(.68,.78),
              (.69,.59),(.61,.4),(.62,.27),(.81,.20),(.77,.12)]
        shape=half+[(1.,0.)]+[(x,-y) for x,y in half[::-1]]
        for j,(x,y) in enumerate(shape):
            tip=offset(offset(p,f,l*x),side,l*y)
            m.push(offset(tip,up,l*(.09*sin(x*pi)-.17*abs(y)-.09*x*x)))
            if j:m.faces.append((n,n+j+1,n+j))

    def cypress(self):
        u=self.u
        trunk=self.trunk(6.41,.122,.060)
        def stem(z):
            for p,q in zip(trunk,trunk[1:]):
                if q[2]>=z:return mix(p,q,(z-p[2])/(q[2]-p[2]))
            return trunk[-1]
        def radius(t,a):
            return (.72+.095*sin(a*3+self.angle)+.075*cos(6*a-4*t))*max(.016,(1.-t**1.38))**.84
        # Upright lateral tips emerge at slightly different heights around the crown.
        for j in range(6):
            angle=self.angle+j*GOLD
            top=self.bot(4.2,5.97)
            radius1=radius((top-.92)/5.50,angle)
            out=radius1+self.bot(.094,.165)
            root=stem(top-1.79)
            apex=add(stem(top),polar(angle,out,0.))
            path=self.limb(root,apex,.014,.003,polar(angle,.14,-.05),.031,1)
            for n in range(13):
                start=sample(path,.43+.047*n);radius2=.26*(1-n/14)
                for m in range((2,5,1)[self.level]):
                    a1=n*GOLD+m*2.02
                    tip1=add(start,polar(a1,radius2*.67,.39+.03*cos(n)))
                    self.spray(start,tip1,.115+radius2*1.19,a1*.79,m+n,.018,.23,.11)
        for i in range(74):
            t=(i+u(.04,.94))/74
            a=self.angle+GOLD*i+u(-.22,.22)
            h=.92+5.50*t
            pt=stem(max(.5,h-u(.40,1.01)*(1-.22*t)))
            radius0=radius(t,a)
            end=add(stem(h),polar(a,radius0*u(.76,1.09),u(-.09,.13)))
            path=self.limb(pt,end,.020*(1-.50*t),.0038,polar(a,.094*(1.-t),-.126),.032,1)
            factor=1.-.49*t*t
            for n in range(7):
                g=.38+.1*n
                origin=sample(path,g)
                b=a+(-1)**n*u(.62,1.82)
                L=u(.255,.54)*factor
                top=add(origin,polar(b,u(.07,.23)*factor,L))
                roll=u(0,TAU);slot=int(u(0,4))
                self.crown(top,.33*factor,.195*factor)
                bud=self.limb(origin,top,.006,.0017,polar(a,.022,.012),.022,3)
                if self.level==2:
                    if n in (2,6):
                        self.spray(origin,offset(top,Z,L*.67),L*2.9,roll,slot)
                        self.spray(origin,offset(top,Z,L*.6),L*2.6,roll+1.5,slot+1)
                    continue
                # Clustered, upward directly appressed sprays produce a soft cone with side spires.
                for j in range(8):
                    ang=roll+j*GOLD
                    p=sample(bud,.11+j*.127)
                    lift=.21+.038*j+.031*cos(j+a)
                    l=(.45-.022*j)*factor
                    q=add(p,polar(ang,l*(1.-lift)*.72,lift*factor))
                    self.spray(p,q,l*1.18,ang*.69,slot+j,.024,.41,.075)
                    if self.level==1:
                        for k in range(2):
                            z=add(p,polar(ang+1.38*k+.67,l*self.fx(.19,.56),lift*factor*self.fx(.5,.92)))
                            self.spray(p,z,l*.91,ang+1.48*k,slot+j+k+1,-.03,-.31,.095)
        tip=trunk[-1]
        self.crown(tip,.415,0.)
        for n in range(16):
            p=stem(6.12+.017*n)
            q=add(tip,polar(n*GOLD,.13-.008*n,.16+n*.017))
            self.spray(p,q,.26-.011*n,n, n%4)

class Garden(Tree):
    """A low planting module. Pigments share UV space with cutout compound leaves."""
    def __init__(self,kind,seed,level):
        super().__init__(kind,seed,level)
        self.cols=4;self.rows=5
        self.cultivar=seed%4 if isinstance(seed,int) else self.rng.randrange(4)
        self.petal=Random('petals:'+kind+str(seed)).uniform
        self.pitch=Random('stems:'+kind+str(seed)).uniform

    def emit(self,s):
        if self.wood.faces:
            self.wood.submit(s,s.mat('garden_cane','#585b2d',.82,twoside=True))
        clipped=self.kind=='hedge'
        self.sprays.submit(s,s.mat('clipped_sprays' if clipped else 'garden_sprays',
                                   '#f0fbe9' if clipped else '#ffffff',.69,tex='assets/flora/garden.png',
                                   gain=1.41 if clipped else 1.,
                                   twoside=True,leaf=True,cutoff=.3,translucent=.32 if clipped else .29))

    def grid(self,slot,nx,ny,point):
        m=self.sprays; start=len(m.verts);col=slot%4;row=slot//4
        for iy in range(ny+1):
            v=iy/ny
            for ix in range(nx+1):
                t=ix/nx
                p=point(2*t-1,v)
                m.push(p,(col+.067+.866*t)/4,(row+.064+.872*v)/5)
                if ix and iy:
                    k=start+(iy-1)*(nx+1)+ix-1
                    m.faces.append((k,k+1,k+nx+2,k+nx+1))

    def stalk(self,p,q,bow,r1,r2):
        n=(3,8,1)[self.level]
        points=[offset(mix(p,q,j/n),bow,4*(j/n)*(1-j/n)) for j in range(n+1)]
        self.pipe(points,[r1+(r2-r1)*j/n for j in range(n+1)],(3,6,3)[self.level],.015)
        return points

    def mondo(self):
        # Strap leaves leave the sheath almost vertically, then fold over under their own weight.
        u=self.u
        for i in range((55,108,21)[self.level]):
            a=i*GOLD+self.angle+u(-.25,.25)
            t=u(0,1); drop=t*t
            p=polar(a+t*1.66,u(.003,.046),-.009)
            h=u(.167,.24)*(1-.14*t)
            run=.027+.145*t+u(-.01,.018)
            sway=u(-.042,.042)
            half=u(.0048,.0083)*(1.,.79,1.65)[self.level]
            slot=16+(i%3 if i%5==0 else i%2)
            d=polar(a);side=polar(a+pi*.5)
            def blade(x,v):
                z=h*(v*1.24-.24*v**3)-drop*(h*.84)*v**3
                w=half*(1-.91*v**3)
                q=offset(offset(p,d,run*v**1.65),side,sway*v*v)
                q=offset(q,side,x*w)
                return offset(q,Z,z+abs(x)*w*.44)
            self.grid(slot,2 if self.level==1 else 1,(6,10,4)[self.level],blade)

    def boxwood(self):
        u=self.u
        for i in range(39):
            a=self.angle+i*GOLD+u(-.10,.10)
            t=sqrt((i+.3)/39)
            z=.105+.315*max(.01,1.-t**3)**.43+u(-.027,.023)
            p=polar(a,.048*t,-.018)
            q=polar(a,t*.283,z)
            stem=self.stalk(p,q,polar(a,.031,-.028),.0095,.0028)
            for j in range((8,15,4)[self.level]):
                d=GOLD*j+a
                b=a+1.33*sin(d)
                base=sample(stem,.60+.39*((j*5)%8)/7)
                radius=u(.079,.168)*(.28+.85*t)
                out=add(base,polar(b,radius,u(.136,.226)*(1.-.45*t**3)))
                L=u(.19,.27)
                self.spray(base,out,L,d,j%4+8,.008,.41)
                if self.level!=2:
                    self.spray(base,add(out,polar(b+1.20,.052,.045)),L*.86,d+1.49,(j+1)%4+8,-.008,.38)
                if self.level==1:
                    self.spray(mix(base,out,.41),add(out,polar(b+.12,.042,.069)),L*.79,d+2,(j+2)%4+8,.011,.55)

    def hedge(self):
        """Small topiary with a rounded square profile and retained basal branches."""
        u=self.u
        for i in range(44):
            a=self.angle+i*GOLD+u(-.09,.09)
            ca,sa=cos(a),sin(a)
            radius=.281/(abs(ca)**7+abs(sa)**7)**(1/7)
            t=min(1.,sqrt((i+.33)/24.))
            h=.43+u(-.018,.014) if i<24 else u(.13,.37)
            p=polar(a,.091*t,-.016)
            q=polar(a,radius*t,h)
            stem=self.stalk(p,q,polar(a,.06,-.026),.012,.0021)
            for j in range((10,17,5)[self.level]):
                base=sample(stem,u(.51,1.))
                b=a+u(-1.33,1.33)
                reach=u(.086,.198)
                tip=add(base,polar(b,reach,u(.072,.226)))
                def trim(v):return max(-.327,min(.327,v))+u(-.019,.019)
                tip=(trim(tip[0]),trim(tip[1]),min(.496+u(-.014,.017),tip[2]))
                # Old, tightly interleaved shoots beneath the annual trim.
                self.spray(base,tip,u(.197,.257),j*GOLD+a,8+j%4,.008,.31,.05)
                if self.level!=2:
                    other=add(tip,polar(b+.86,.042,u(-.044,.009)))
                    self.spray(base,other,u(.146,.207),j*GOLD+a+1.45,8+(j+2)%4,.013)

    def flower(self,p,a,r,open_factor):
        """Overlapping whorls with cupped bases, reflexed margins and rolled central petals."""
        peony=self.kind=='peony'
        axis0=axis(polar(a,self.pitch(.35,1.14),1.))
        ex=tangent(axis0);ey=cross(axis0,ex)
        slot=12+self.cultivar
        pet=self.petal
        theta=pet(0,TAU)
        # number, starting radius, terminal radius, tip height, overlap
        if peony:
            rings=((10,.13,1.00,.55,1.56),(9,.12,.88,.78,1.80),(8,.09,.67,.83,1.72),(6,.10,.43,.63,1.68))
        else:
            rings=((7,.19,1.,.57,1.63),(6,.12,.79,.72,1.83),(5,.075,.57,.83,2.03),
                   (4,.053,.38,.90,1.91),(3,.025,.21,.87,1.93))
        if self.level==2:rings=rings[::2]
        for layer,(count,rb,ro,he,span) in enumerate(rings):
            if self.level==2:count=max(3,count//2+1)
            for j in range(count):
                start=theta+TAU*(j+pet(-.06,.06))/count+layer*GOLD
                wave=pet(0,TAU)
                width=span*pi/count
                R=ro*pet(.92,1.08)*(open_factor+.16*(1.-open_factor))
                H=he*pet(.94,1.08)*(1.27-.27*open_factor)
                fold=pet(.14,.24)
                def point(x,v):
                    t=v*(1.-.205*x**4)
                    ripple=sin(11*x+wave+2*t)*(.043 if peony else .026)+.032*cos(5*x+wave)
                    radius=rb+(R-rb)*(.45*t+.55*t*t)+.10*sin(t*pi)
                    radius*=1.+(.043*sin(x*4+wave)+ripple)*t*t
                    phi=start+width*x*(.61+.39*t)+(.22 if peony else .71)*t
                    height=H*t+fold*sin(t*pi)+(.086*x+ripple)*t**2
                    if layer==0:height-=.13*t**5
                    q=offset(offset(p,ex,r*radius*cos(phi)),ey,r*radius*sin(phi))
                    return offset(q,axis0,r*height)
                self.grid(slot,(3,14 if peony else 9,2)[self.level],(3,6,1)[self.level],point)
        if self.level!=2:
            for j in range((6,21,0)[self.level]):
                a0=GOLD*j
                q=add(mul(ex,cos(a0)),mul(ey,sin(a0)))
                mid=offset(p,q,r*pet(.022,.155))
                h=r*pet(.54,.71) if peony else r*pet(.48,.56)
                def stamen(x,v):
                    w=.018+.030*v**7
                    return offset(offset(mid,axis0,h*v),q,r*(x*w+v*.050))
                self.grid(19,1,(1,3,1)[self.level],stamen)
        for i in range(5):
            a0=theta+TAU*i/5
            d=add(mul(ex,cos(a0)),mul(ey,sin(a0)))
            side=cross(axis0,d)
            def sepal(x,v):
                q=offset(offset(p,d,r*(.03+.58*v)),axis0,r*(-.12+.26*v))
                return offset(q,side,r*x*(.024+.16*(1.-v*v)))
            self.grid(16,1,(1,3,1)[self.level],sepal)

    def bush(self):
        u=self.pitch
        peony=self.kind=='peony'
        stems=10 if peony else 11
        for i in range(stems):
            a=self.angle+i*GOLD+u(-.20,.20)
            t=sqrt((i+.43)/stems)
            h=(.634 if peony else .83)-t*t*(.146 if peony else .23)+u(-.04,.05)
            R=t*(.265 if peony else .327)
            p=polar(a,.059*t,-.017)
            top=polar(a,R,h)
            cane=self.stalk(p,top,polar(a+u(-.81,.81),u(.038,.076),-.025),.008,.0026)
            open_factor=1. if i<stems-3 else u(.27,.56)
            size=u(.071,.098) if peony else u(.041,.062)
            self.flower(top,a,size*(.58+.42*open_factor),open_factor)
            for j in range(3):
                b=a+(-1)**j*u(.78,1.75)
                p=sample(cane,.15+j*.20)
                q=add(p,polar(b,u(.085,.157),u(.125,.225)))
                q=(*q[:2],min(h-.09,q[2]))
                side=self.stalk(p,q,polar(b,.019,-.003),.0031,.0013)
                for k in range(5):
                    d=b+k*GOLD
                    base=sample(side,.13+.21*k)
                    L=u(.174,.229) if peony else u(.135,.191)
                    tilt=u(-.31,.89)
                    v=axis(polar(d,1,tilt))
                    tip=offset(base,v,L)
                    roll=pi+u(-1.1,1.1)
                    sel=(4 if peony else 0)+int(u(0,4))
                    if self.level==2 and k in (1,3):continue
                    self.spray(base,tip,L,roll,sel,L*.12,.49,.078)
                    if self.level==1:
                        # Fine side foliage fans in a second, independently inclined plane.
                        a2=d+.87
                        tip2=add(base,polar(a2,L*.69,L*self.fx(-.19,.45)))
                        self.spray(base,tip2,L*.75,roll-.68,sel,L*.074,-.38,.062)
                if not peony and j==2 and i%3==0:
                    self.flower(q,b,size*.56,.31)
            if not peony and self.level==1:
                for k in range(12):
                    d=a+k*GOLD
                    p=sample(cane,.11+.065*k)
                    tip=add(p,polar(d,.011,-.006))
                    self.pipe([p,tip],[.0029,.0002],4,.01)

    def rose(self):self.bush()
    def peony(self):self.bush()


def build_tree(s,kind,seed,level):
    """Populate a fresh Scene. Seed accepts any stable integer/string variant ID."""
    small=kind in ('rose','peony','mondo','boxwood','hedge')
    if level not in (0,1,2) or (not small and kind not in ('willow','plane','cypress')):
        raise ValueError((kind,level))
    tree=(Garden if small else Tree)(kind,seed,level)
    getattr(tree,kind)()
    tree.emit(s)
    return s

