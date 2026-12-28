"""Kinematic pouring motion. Prescribed handle path, resolved fluid motion."""
import numpy as np
from math import sin,cos,pi
def phase(x):
 x=min(max(0.,x),1.)
 return x**3*(10+x*(-15+6*x))
def plan(t):
 a=phase(t/.94)
 b=phase((t-.25)/.84)
 tilt=phase((t-.76)/2.28)
 hold=phase((t-3.30)/1.50)
 return -.122*b,-.019*b,.056*a+.011*tilt,1.983*(tilt-hold)
def path(t,initial,cup):
 x,y,z,ang=plan(t)
 p=initial+np.array([x,y,z])
 axis=np.array([-sin(ang),0,cos(ang)])
 return p,p+cup['base']*axis,axis,ang
def pose(t,initial,cup,rot,org,item):
 p,base,axis,theta=path(t,initial,cup)
 a=path(t-.0001,initial,cup)
 b=path(t+.0001,initial,cup)
 du=(b[1]-a[1])*5000
 omega=(0,-(b[3]-a[3])*5000,0)
 qx,qy,qz,qw=item['q'];s=sin(theta/2);c=cos(theta/2)
 # local -Y is +Y in the common world
 q=[c*qx+s*qz,c*qy+s*qw,c*qz-s*qx,c*qw-s*qy]
 v={'id':item['id'],'p':(org+rot@p).tolist(),'q':q}
 return (*base,*axis,cup['radius'],cup.get('rFoot',cup['radius']),cup['height'],*du,*omega),v
