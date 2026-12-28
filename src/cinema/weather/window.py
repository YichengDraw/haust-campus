"""Water on room 213's lower panes. Model each bead as a small refracting cap."""
import numpy as np
import bpy

class Beads:
    def __init__(self,scene):
        rng=np.random.default_rng(281)
        n=4300
        self.x=rng.uniform(25.554,27.036,n)
        self.z=rng.uniform(4.859,5.679,n)
        radius=rng.lognormal(np.log(.00092),.59,n).clip(.00027,.0034)
        self.phase=rng.uniform(0.,10.,n)
        self.speed=(radius>.0022)*rng.uniform(.018,.16,n)*(rng.random(n)>.84)
        self.moving=np.where(self.speed>0.)[0]
        skew=rng.uniform(-.25,.25,n)
        stretch=1.+np.clip(radius*150.,.0,.52)+(self.speed>0)*.8
        angle=np.arange(10)*np.pi*.2
        x,z=np.cos(angle),np.sin(angle)
        local=[(0.,0.,0.)]
        faces=[]
        ring=[(.99,0.),(.925,.316),(.709,.523),(.379,.646)]
        for i,(r,thickness) in enumerate(ring):
            for j in range(10):
                local.append((x[j]*r,-thickness,z[j]*r))
                p,q=i*10+1+j,i*10+1+(j+1)%10
                if not i:faces.append((0,q,p))
                else:faces.extend([(p-10,q-10,q),(p-10,q,p)])
        local.append((0.,-.688,0.))
        for j in range(10):faces.append((31+j,31+(j+1)%10,41))
        # Normals on the flat side point towards the inside of the building.
        self.verts=xyz=radius[:,None,None]*np.array(local)[None,:,:]
        xyz[:,:,0]+=self.x[:,None]+xyz[:,:,2]*skew[:,None]
        xyz[:,:,1]+=47.69635
        xyz[:,:,2]=xyz[:,:,2]*stretch[:,None]+self.z[:,None]
        self.initial=xyz[self.moving].copy()
        faces=np.array(faces,dtype=np.int32)[None,:,:]+len(local)*np.arange(n,dtype=np.int32)[:,None,None]
        mat=bpy.data.materials.new('窗外 · 挂水')
        mat.use_nodes=True
        t=mat.node_tree
        t.nodes.clear()
        glass=t.nodes.new('ShaderNodeBsdfGlass')
        glass.inputs['IOR'].default_value=1.333
        glass.inputs['Roughness'].default_value=.033
        t.links.new(glass.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
        mesh=self.mesh=bpy.data.meshes.new('音乐室窗外的雨滴')
        mesh.vertices.add(xyz.size//3)
        mesh.vertices.foreach_set('co',xyz.ravel().astype('f4'))
        mesh.loops.add(faces.size)
        mesh.polygons.add(faces.size//3)
        mesh.loops.foreach_set('vertex_index',faces.ravel())
        mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype=np.int32))
        mesh.polygons.foreach_set('use_smooth',np.ones(faces.size//3,dtype=bool))
        mesh.update()
        mesh.materials.append(mat)
        obj=self.obj=bpy.data.objects.new('音乐室玻璃水珠',mesh)
        scene.collection.objects.link(obj)
        obj.visible_shadow=False
    def advance(self,t):
        ids=self.moving
        phase=self.phase[ids]
        drop=self.speed[ids]*(t+.17*np.sin(t*4.8+phase))
        self.verts[ids,:,2]=self.initial[:,:,2]+((self.z[ids]-4.86-drop)%.816+4.86-self.z[ids])[:,None]
        self.verts[ids,:,0]=self.initial[:,:,0]+.0017*np.sin(76*drop+phase)[:,None]
        self.mesh.vertices.foreach_set('co',self.verts.ravel().astype('f4'))
        self.mesh.update()
