"""Small world-space precipitation trails, integrated over the shutter interval."""
import numpy as np
import bpy

def unit(v):
    return v / np.maximum(1e-7,np.linalg.norm(v,axis=-1,keepdims=True))

class Drift:
    def __init__(self,scene,weather,rate,wind,height,canopy,x0,y0,scale):
        self.snow=weather=='snow'
        self.wind=wind
        self.rate=rate
        self.sc=scene
        self.H,self.C=height,canopy
        self.map=x0,y0,scale
        self.obj=None
        self.ripple=None
        self.wet=False
        mat=self.material=bpy.data.materials.new('雪团' if self.snow else '飞雨')
        mat.use_nodes=True
        mat.cycles.emission_sampling='NONE'
        t=mat.node_tree
        t.nodes.clear()
        def n(label):
            return t.nodes.new('ShaderNode'+label)
        link=t.links.new
        attr=n('Attribute')
        attr.attribute_name='weight'
        sub=n('Math')
        sub.operation='SUBTRACT'
        sub.inputs[0].default_value=1.
        link(attr.outputs['Fac'],sub.inputs[1])
        tr=n('BsdfTransparent')
        link(sub.outputs[0],tr.inputs[0])
        emission=n('Emission')
        emission.inputs[0].default_value=(.74,.84,1.,1.) if self.snow else (.72,.84,1.,1.)
        link(attr.outputs['Fac'],emission.inputs[1])
        add=n('AddShader')
        link(tr.outputs[0],add.inputs[0])
        link(emission.outputs[0],add.inputs[1])
        link(add.outputs[0],n('OutputMaterial').inputs['Surface'])

    def surface(self,xyz):
        x0,y0,scale=self.map
        X=((xyz[:,0]-x0)*scale).astype(int).clip(0,len(self.H)-1)
        Y=((xyz[:,1]-y0)*scale).astype(int).clip(0,len(self.H)-1)
        return self.H[Y,X], self.C[Y,X]

    def advance(self,shot,t,origin):
        rng=np.random.default_rng(13519)
        eye=np.array(shot['p'])
        fwd=unit(np.array(shot['look'])-eye)
        right=unit(np.cross(fwd,(0,0,1)))
        vert=np.cross(right,fwd)
        snow=self.snow
        a,b=np.asarray(self.wind)
        # Fixed paths wrap outside the camera frustum, around a stationary
        # per-shot anchor. At the ground a second cohort creates tiny sprays.
        high=origin[2]>12.
        size=np.array([50.,50.,22.]) if high else np.array([31.,31.,13.])
        count=round((106000 if snow else 167000)*min(1.,(self.rate/13.)**.42 if not snow else 1.))
        xyz=rng.random((count,3))*size
        D=(rng.lognormal(np.log(4.2),.55,count).clip(1.,15.) if snow else
           rng.lognormal(np.log(1.31 if self.rate>10 else .65),.425,count).clip(.36,3.5))
        speed=(.47+.122*D if snow else 9.65-10.3*np.exp(-.6*D))
        turn=rng.random(count)*6.283185
        w=1+rng.normal(0,.105,count)
        vel=np.stack([a*w,b*w,-speed],axis=-1)
        xyz=(xyz+vel*t)%size - .5*size + np.array(origin)
        if snow:
            twist=turn+2.9*t
            xyz[:,0]+=.30*np.sin(twist)
            xyz[:,1]+=.15*np.cos(twist)
            vel[:,0]+=.87*np.cos(twist)
            vel[:,1]-=.435*np.sin(twist)
        elif high:
            xyz[:,2]-=3.
        z,shade=self.surface(xyz)
        visible=(xyz[:,2]>np.maximum(.03,z)) & ((xyz[:,2]>9.)|(rng.random(count)>shade*.89))
        x=xyz[visible]
        v=vel[visible]
        diam=D[visible]*.001
        weight=rng.uniform(.42,1.,count)[visible]
        if hasattr(self,'cups') and self.cups is not None:self.cups.hide_render=bool(eye[2]>=1.55)
        if self.ripple and eye[2]>=.25 and self.wet:
            self.ripple.pixels.foreach_set(np.zeros(len(self.ripple.pixels),dtype='f4'))
            self.ripple.update()
            self.wet=False
        if not snow and not high:
            # Local crowns become separate ballistic drops. Redrawn seeds are
            # fixed, only their flight phase changes between adjacent frames.
            drops=(3150 if eye[2]<.25 else 1180) if self.rate>10 else 129
            rng=np.random.default_rng(72518)
            strike=rng.uniform(-6.,6.,(drops,3))+origin
            z,shade=self.surface(strike)
            z=np.where((z<.03)&(strike[:,1]>1.)&(strike[:,1]<35.)&(strike[:,0]>7.5)&(strike[:,0]<30.),.018,z)
            strike[:,2]=np.maximum(.005,z)
            keep=(z<.1)&(rng.random(drops)>shade*.8)
            strike=strike[keep]
            period=rng.uniform(.318,.514,len(strike))
            times=rng.random(len(strike))*period+t
            phase=times%period
            if eye[2]<.25:
                # Change the next impact point after each previous crown has faded.
                cycle=np.floor(times/period)
                strike[:,0]+=.11*np.sin(26.*cycle+strike[:,1]*46.)
                strike[:,1]+=.13*np.cos(17.*cycle+strike[:,0]*21.)
                if self.ripple:self.waves(strike,phase,period)
            if eye[2]<1.55:
                self.crowns(strike,phase,t)
            strike=np.repeat(strike,8,axis=0)
            life=np.repeat(phase,8)
            u=rng.uniform(0,6.283,len(life))
            h=rng.uniform(.13,.60,len(life))
            spray=np.stack([np.cos(u)*h,np.sin(u)*h,rng.uniform(.22,.87,len(life))],axis=1)
            strike+=spray*life[:,None]
            strike[:,2]-=4.905*life*life
            spray[:,2]-=9.81*life
            m=strike[:,2]>np.repeat(np.maximum(.005,z[keep]),8)+.0003
            x=np.vstack([x,strike[m]])
            v=np.vstack([v,spray[m]])
            diam=np.r_[diam,rng.uniform(.00052,.00192,m.sum())]
            weight=np.r_[weight,rng.uniform(1.,2.,m.sum())]
        rel=x-eye
        depth=rel@fwd
        ht=21./shot['lens']
        dist=np.linalg.norm(rel,axis=-1)
        inside=(depth>.19)&(np.abs(rel@right)<ht*depth+.25)&(np.abs(rel@vert)<ht*depth*.67+.25)
        dist=dist[inside]
        x,v,diam,weight,rel=(k[inside] for k in (x,v,diam,weight,rel))
        # Smooth the subpixel trails, conserve the brightness of narrow streaks.
        minor=diam*.55+(.00048 if not snow else .00064)*dist
        gain=np.clip(diam/(minor*1.42),.07,1.)**.66
        if snow:
            alpha=np.minimum(.98,weight*gain*1.43)
            blur=.5/137.
        else:
            alpha=np.minimum(.78,weight*gain*.38)
            blur=.5/83.
        across=unit(np.cross(rel,v))*minor[:,None]
        along=unit(np.cross(across,rel))*minor[:,None] + blur*v
        # A smooth alpha peak at the centre of each ellipse fades towards
        # the tip. Each particle occupies world space and clips behind solids.
        angles=np.arange(8)*np.pi*.25
        vs=np.zeros((len(x),9,3),dtype=np.float32)
        vs[:,0]=x
        vs[:,1:]=x[:,None,:]+np.cos(angles)[None,:,None]*along[:,None,:]+np.sin(angles)[None,:,None]*across[:,None,:]
        faces=np.array([(0,i+1,(i+1)%8+1) for i in range(8)],dtype=np.int32)[None,:,:]+9*np.arange(len(x),dtype=np.int32)[:,None,None]
        weights=np.zeros((len(x),9),dtype=np.float32)
        weights[:,0]=alpha
        mesh=bpy.data.meshes.new('降水 · 快门轨迹')
        mesh.vertices.add(vs.size//3)
        mesh.vertices.foreach_set('co',vs.ravel())
        mesh.loops.add(faces.size)
        mesh.polygons.add(faces.size//3)
        mesh.loops.foreach_set('vertex_index',faces.ravel())
        mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype=np.int32))
        mesh.update()
        attr=mesh.attributes.new('weight','FLOAT','POINT')
        attr.data.foreach_set('value',weights.ravel())
        mesh.materials.append(self.material)
        if self.obj is None:
            obj=self.obj=bpy.data.objects.new('飘雪' if snow else '斜雨',mesh)
            self.sc.collection.objects.link(obj)
            obj.visible_shadow=obj.visible_diffuse=obj.visible_glossy=False
            obj.visible_volume_scatter=obj.visible_transmission=False
        else:
            old=self.obj.data
            self.obj.data=mesh
            bpy.data.meshes.remove(old)
        print(f'Particles {len(x)} at {t:.3f}s',flush=True)

    def crowns(self,strike,phase,t):
        # A spread of small water cups, scalloped and irregular in height.
        # Age governs the outward motion of the rim and the collapse of the sheet.
        if not hasattr(self,'cups'):
            self.cups=None
            mat=self.water=bpy.data.materials.new('水花 · 薄缘')
            mat.use_nodes=True
            nt=mat.node_tree
            nt.nodes.clear()
            water=nt.nodes.new('ShaderNodeBsdfGlass')
            water.inputs['IOR'].default_value=1.333
            water.inputs['Roughness'].default_value=.043
            film=nt.nodes.new('ShaderNodeMixShader')
            film.inputs[0].default_value=.58
            nt.links.new(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0],film.inputs[1])
            nt.links.new(water.outputs[0],film.inputs[2])
            nt.links.new(film.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
        alive=phase<.075
        strike=strike[alive]
        a=phase[alive,None]/.075
        n=24
        u=np.arange(n,dtype='f4')[None,:]*(np.pi*2/n)
        angle=strike[:,1:2]*12.43
        scale=.56+.246*np.sin(strike[:,0:1]*21.38)
        r=(.001+.025*np.sqrt(a))*scale*(1.+.12*np.sin(u*5.+angle))
        h=scale*(.003+.010*(.55+.45*np.cos(7.*u+angle))**2+.003*np.sin(angle-u*3.))*(4*a*(1-a))
        xyz=np.zeros((len(strike),4,n,3),'f4')
        for j,(k,l) in enumerate(((.48,-.15),(.75,.23),(1.,1.),(1.11,-.07))):
            xyz[:,j,:,0]=r*k*np.cos(u)
            xyz[:,j,:,1]=r*k*np.sin(u)
            xyz[:,j,:,2]=h*l
        xyz+=strike[:,None,None,:]
        base=np.arange(n*4*len(strike),dtype='i4').reshape(-1,4,n)
        nxt=np.roll(base,-1,axis=2)
        f=np.stack([base[:,:-1],base[:,1:],nxt[:,1:],nxt[:,:-1]],axis=-1).reshape(-1,4)
        mesh=bpy.data.meshes.new('水花')
        mesh.vertices.add(xyz.size//3)
        mesh.vertices.foreach_set('co',xyz.ravel())
        mesh.loops.add(f.size)
        mesh.polygons.add(len(f))
        mesh.loops.foreach_set('vertex_index',f.ravel())
        mesh.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype='i4'))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
        mesh.update()
        mesh.materials.append(self.water)
        if self.cups is None:
            obj=self.cups=bpy.data.objects.new('水花 · 冠状薄膜',mesh)
            self.sc.collection.objects.link(obj)
            obj.visible_shadow=obj.visible_diffuse=False
        else:
            old=self.cups.data
            self.cups.data=mesh
            bpy.data.meshes.remove(old)

    def waves(self,xyz,phase,period):
        # World-space raster of the circular capillary fronts. Every impulse
        # draws from the same time, source and speed as the corresponding splash.
        uv=(xyz[:,:2]-(16.,22.))*256.
        ok=(uv.min(axis=1)>-35)&(uv.max(axis=1)<1571.)
        image=np.zeros((1536+160,1536+160),'f4')
        y,x=np.mgrid[-43:44,-43:44].astype('f4')
        for (u,v),t,end in zip(uv[ok],phase[ok],period[ok]):
            a,b=round(u),round(v)
            r=np.hypot(x+a-u,y+b-v)/256.
            front=.013+.309*t
            d=(r-front)
            amp=np.sin(min(1.,t/.055)*np.pi*.5)*(1.-t/end)**1.15
            profile=np.exp(-(d/.026)**2)*np.cos(d*242.)
            image[b+37:b+124,a+37:a+124]+=profile*amp
        data=np.ones((1536,1536,4),'f4')
        data[:,:,:3]=image[80:-80,80:-80,None]
        self.ripple.pixels.foreach_set(data.ravel())
        self.ripple.update()
        self.wet=True
