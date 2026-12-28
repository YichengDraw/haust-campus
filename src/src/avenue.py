"""Details of the willow walk, in metres. South gate is at y=0.
The photograph establishes the low rail and hedging. Spacing and individual
plant locations are visual estimates. There are no branches in the walking lane.
"""
from math import sin, cos, pi
from random import Random
from scene import quat
from botany import Tree, Garden, add, polar, sample

# Root, crown width factors, height factor, azimuth of the lean, stock.
_WILLOWS=(
    (-3.71, 2.59, .88,.97,1.14, -.09,0),
    (-3.62, 7.73, .86,.99,1.04,  .68,1),
    (-3.55,13.96, .83,.90, .88, -.19,2),
    (-3.79,20.64, .88,.92,1.18, -.75,1),
    (-3.72,26.91, .79,.92, .94,  .36,2),
    (-3.58,32.23, .80,.87,1.08,  .96,0),
    ( 4.04, 7.66,1.04,.99,1.06, 3.02,0),
    ( 3.70,12.81, .79,.95,1.21, 3.71,1),
    ( 3.80,17.96, .82,.91, .93, 2.57,2),
    ( 4.08,21.48, .92,.96,1.08, 3.98,1),
    ( 3.55,27.59, .83,.91,1.11, 3.52,2),
    ( 3.94,33.34, .89,.94, .92, 2.74,0),
)

def walk(s,rng,bed,put,pot):
    areas=[]
    s.mats['walk_lawn']=dict(s.mats['garden'],color='#c4f1bf',gain=1.51)
    for x,y,sx,sy,sz,yaw,stock in _WILLOWS:
        put(s,rng,'willow',x,y,.126,(sx,sy,sz),variant=stock)
        s.plants[-1]['q']=quat(yaw)
    for sign in (-1,1):
        a,b=(-4.28,-2.125) if sign<0 else (2.122,6.78)
        for u,v in ((1.76 if sign<0 else 4.92,9.41),(11.82,22.53),(25.108,34.64)):
            bed(s,a,b,u,v,fill='walk_lawn')
            roots=[(x,y) for x,y,*_ in _WILLOWS if a<x<b and u<y<v]
            areas.append(dict(x0=a+.14,x1=b-.14,y0=u+.14,y1=v-.14,z=.124,
                              style='lawn',roots=roots))
            # Local groups of arching blades rooted in the shade of each tree.
            for x,y in roots:
                for j in range(7):
                    t=2.4*j+rng.uniform(-.35,.35)
                    dist=rng.uniform(.405,.768)
                    xx=x+cos(t)*dist;yy=y+sin(t)*dist
                    if not (a+.215<xx<b-.215 and u+.28<yy<v-.28):continue
                    if (x<0 and 3.25<yy<4.67) or (x>0 and yy<5.37):continue
                    put(s,rng,'mondo',xx,yy,.129,rng.uniform(.59,1.24),solid=False)
            if sign>0:
                for j in range(round((v-u)/1.85)):
                    y=u+.85+j*1.82
                    put(s,rng,'boxwood',b-.73+rng.uniform(-.11,.115),y,.126,
                        scale=rng.uniform(.83,1.19),solid=False)
    # Occasional groups leave the long edges and both crossings open.
    for x,y,f,k in ((-2.63,5.62,'boxwood',.79),(-2.59,6.37,'rose',.67),
                    (-2.64,15.47,'rose',.78),(-2.55,28.43,'boxwood',.83),
                    (2.77,12.57,'boxwood',.80),(2.70,20.41,'rose',.76),
                    (2.72,29.86,'boxwood',.76)):
        pot(s,rng,x,y,.124,k,f)
    return areas

def _pickets(s):
    # Low enamel edging. The two short lengths meet at a corner post.
    mat=s.mat('edging_enamel','#f6f7ee',.38,.05)
    with s.group((2.37,5.153,.123)):
        for count,angle in ((11,0.),(5,.5*pi)):
            with s.group((0,0,0),angle):
                for h in (.053,.143):
                    s.box((.059*count,.018,h),(.118*count,.012,.024),mat,bevel=.002)
                for j in range(1 if angle else 0,count+1):
                    x=j*.118;big=j%5==0 or j==count
                    w=.052 if big else .04
                    h=.223 if big else .188+.006*cos(j*.8)
                    s.box((x,0,h*.5),(w,.028,h),mat,bevel=.003)
                    s.rod((x,0,h-.003),(x,0,h+.036),w*.58,mat,n=5,r2=.004)
                    if big:
                        s.box((x,0,h-.006),(w+.014,.043,.013),mat,bevel=.002)
                        for z in (.053,.143):
                            s.rod((x,-.014,z),(x,-.016,z),.0038,'galv',n=7,detail=1)

def _hedges(s):
    # Two cut profiles, each with its own colour variation and leaders.
    for i,(x,y,w,l,h) in enumerate((
        (2.92,6.27,.93,1.21,1.01),(2.91,8.26,.91,1.28,.93),
        (2.90,15.51,1.02,1.39,.94),(2.86,18.47,.93,1.02,.86),
        (2.94,26.13,.91,1.24,1.),(2.87,32.65,1.04,1.32,.88),
        (-2.86,8.63,.97,.86,.88),(-2.83,12.71,.95,1.06,.82),
        (-2.94,20.06,.96,1.13,.86),(-2.82,32.68,.86,1.07,.89))):
        stock=i%2
        s.plant('hedge'+str(stock),(x,y,.121),(w,l,h),pi*(i//2%2)+.03*sin(i),
                family='hedge',seed=stock,far=False)
        s.collider((x,y,.123+.224*h),(.56*w,.59*l,.448*h),surface='wood')

def _overhang(s):
    # Low lateral bough of the London plane west of the threshold. Split
    # branchlets descend over the raised bed and frame the pale stone statue.
    anchor=next(p['p'] for p in s.plants if p['family']=='plane' and
                abs(p['p'][0]+7.74)<.1 and abs(p['p'][1]+.89)<.1)
    tree=Tree('plane','gate-bough',0)
    a=(anchor[0]-.11,anchor[1],2.37)
    limb=[a,(-7.16,-.74,2.86),(-6.3,-.46,3.62),(-5.61,-.21,3.99),
          (-4.92,.47,4.04),(-4.31,.91,3.84),(-3.88,1.47,3.65),
          (-3.65,1.81,3.19),(-3.52,2.00,2.92)]
    tree.pipe(limb,[.134,.13,.111,.089,.074,.059,.044,.032,.017],10,.062)
    u=tree.u
    for i,(t,tip) in enumerate((
        (.24,(-3.78,-.45,5.47)),(.37,(-2.92,.72,5.86)),
        (.51,(-3.71,1.02,4.72)),(.59,(-4.39,1.48,3.11)),
        (.69,(-3.24,1.76,3.52)),(.80,(-3.12,2.38,2.76)),
        (.89,(-3.76,2.38,2.58)),(.97,(-2.93,2.16,2.47)),
        (.41,(-3.67,.98,4.15)),(.57,(-3.09,1.46,3.78)),
        (.65,(-3.86,1.62,3.44)),(.83,(-3.42,2.19,2.94)))):
        start=sample(limb,t)
        twig=tree.limb(start,tip,max(.014,.051-.005*i),.006,(.06,-.09,.135),.094,1)
        for j in range(8):
            p=sample(twig,.29+j*.10)
            angle=i*.43+2.4*j
            q=add(p,polar(angle,u(.237,.53),u(-.184,.234)))
            if 5<=i<=7:q=(min(-2.885,q[0]),q[1],q[2])
            spur=tree.limb(p,q,.009,.002,polar(angle,.052,.071),.028,2)
            for k in range(10):
                b=angle+k*2.4
                root=sample(spur,u(.32,.97))
                end=add(root,polar(b,u(.163,.373),u(-.26,.22)))
                tree.spray(root,end,u(.28,.41),u(-pi,pi),k,.045,.55,.075,2)
    tree.wood.submit(s,s.mat('avenue_wood','#a6a39d',.85,tex='assets/flora/plane_bark.jpg'))
    tree.sprays.submit(s,s.mat('avenue_leaf','#9aa9a7',.82,tex='assets/flora/plane.png',
                              twoside=True,leaf=True,translucent=.21,cutoff=.31))

def _arch(s):
    # One extended leader on the near willow, above the sign. It forks into
    # small pendent shoots on the outer edge of the otherwise upright crown.
    tree=Tree('willow','gate-willow',0)
    u=tree.u
    arm=[(3.83,6.04,2.22),(3.59,5.54,2.86),(3.37,5.17,3.57),
         (3.19,4.92,4.03),(3.08,4.61,4.82),(2.73,4.39,5.62),
         (2.67,4.02,6.11),(2.10,3.57,7.04),(1.81,3.14,7.87)]
    tree.pipe(arm,[.138,.127,.113,.095,.087,.072,.065,.043,.024],10,.077)
    for j in range(9):
        a=sample(arm,.43+.069*j)
        ang=-1.21+.86*sin(2.32*j)
        tip=add(a,polar(ang,u(.52,1.07),u(.87,1.42)))
        shoot=tree.limb(a,tip,.026,.005,polar(ang-.9,.14,.03),.07,1)
        for i in range(9):
            origin=p=sample(shoot,u(.33,1.))
            b=ang+i*2.399
            phase=u(0,6.28); reach=u(.121,.385)
            h=u(1.12,2.86)
            for k in range(4):
                t=(k+1)*.25
                drift=reach*(1.-(1.-t)**6)+.058*sin(t*6.3+phase)
                q=add(origin,polar(b,drift,-t*h))
                tree.spray(p,q,u(.17,.33)*(1.-.23*t),b+1.71*k,i+k,.026,.55,.093,2)
                p=q
    tree.wood.submit(s,s.mat('arch_wood','#998f83',.89,tex='assets/flora/willow_bark.jpg'))
    tree.sprays.submit(s,s.mat('arch_leaf','#bbd9ce',.80,tex='assets/flora/willow.png',
                              twoside=True,leaf=True,translucent=.34,cutoff=.30))

def _groundcover(s):
    # Short broad-leaved ground cover in clusters, leaving plenty of turf
    # between the shaded perennial plants and the limestone edging.
    rng=Random('dappled-shade');u=rng.uniform
    green=Garden('boxwood',29,0)
    for sign in (-1,1):
        for y in (5.61,6.83,7.35,8.42,12.23,13.02,14.31,16.22,17.33,18.51,21.37,
                  26.24,28.43,28.97,31.33,33.65):
            cx=sign*u(2.41,2.58);cy=y+u(-.16,.16)
            vigor=u(.68,1.21)
            for k in range(rng.randrange(3,8)):
                x=sign*max(2.355,abs(cx)+u(-.08,.084))
                p=(x,cy+u(-.276,.276),.122)
                for j in range(8):
                    a=j*2.4+k+.21*u(-1,1)
                    l=u(.076,.142)*vigor
                    tip=add(p,polar(a,l,u(.028,.105)*vigor))
                    green.spray(p,tip,l*1.11,pi+u(-.8,.8),rng.randrange(8),
                                .014,.5,.043,2)
    green.sprays.submit(s,s.mat('ground_sprays','#f4ffe6',.73,tex='assets/flora/garden.png',
                                  gain=1.57,twoside=True,leaf=True,translucent=.34,cutoff=.30))

def enhance(s):
    with s.section('green',namespace=''):
        _pickets(s)
        _hedges(s)
        _overhang(s)
        _arch(s)
        _groundcover(s)
