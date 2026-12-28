"""Read the common cloth cache and wind modes, keeping the gate stationary."""
from pathlib import Path
import numpy as np
import bpy
from math import sin,cos
from mathutils import Quaternion
from wind_snapshot import FilmDynamics,write,fabric_norms

class Wind:
    def __init__(self,meta,folder,speed):
        self.dyn=FilmDynamics(meta,folder.resolve(),Path.cwd())
        self.speed=speed
    def apply(self,t):
        d=self.dyn
        frame=88.+24.*t*(.57+.37*self.speed)
        i=int(frame)
        c=d.cache[i]*(1.-frame+i)+d.cache[i+1]*(frame-i)
        write(d.flag,c)
        fabric_norms(d.flag,c)
        g=.44+.56*self.speed
        w=t*g
        if len(d.active):
            a=d.vertices.copy()
            u,v=d.uv.T
            f=np.sin(np.pi*u)*g
            a[d.active,1]+=f*(.05*np.sin(5*w-7.6*u-.62*v)+.019*np.sin(9.1*w-21*u+2.36*v))
            a[d.active,2]+=f*(.032*np.cos(4.4*w-9*u+v))*(1.35-.41*v)
            write(d.banner,a)
        for kind,(mesh,p,A,B,C,D,a) in d.wind:
            phase=w*3.146+a*1.7
            h=1.63*w+a
            out=p+g*(A*(.69*sin(h)+.35*sin(1.84*h+.354))+B*sin(phase)+C*cos(phase)+D*cos(w*7.12+a))
            write(mesh,out)
        for ob,q,a,key in d.plants:
            amount=(.0082 if key.startswith('willow') else .0062)*g
            angle=amount*(.65*sin(w*1.653+a)+.39*cos(w*2.61-1.73*a))
            ob.rotation_quaternion=Quaternion((-.24,.971,0),angle)@q
