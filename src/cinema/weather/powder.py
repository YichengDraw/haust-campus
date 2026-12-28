"""Rounded snow shoulders on the leeward sides of the beds and on benches."""
import bpy
import numpy as np

def deposit(sc):
    points=[]
    quads=[]
    start=0
    rng=np.random.default_rng(1316)
    def surface(x,y,z):
        nonlocal start
        m,n=x.shape
        grid=np.arange(m*n,dtype='i4').reshape(m,n)+start
        points.append(np.stack([x,y,z],axis=-1).reshape(-1,3))
        quads.append(np.stack([grid[:-1,:-1],grid[:-1,1:],grid[1:,1:],grid[1:,:-1]],axis=-1).reshape(-1,4))
        start+=x.size
    def detail(x,y):
        return (.0023*np.sin(21*x+8*y)+.0020*np.cos(27*y-18*x)+.0017*np.cos(35*x+40*y)+.0011*np.sin(64*y-98*x))
    def bed(x0,x1,y0,y1,z):
        # Smooth snow lying across the mulch. Its thin outer lip folds inward.
        y,x=np.mgrid[y0:y1:complex(0,int(19*(y1-y0))),x0:x1:complex(0,int(21*(x1-x0)))]
        d=np.minimum(np.minimum(x-x0,x1-x),np.minimum(y-y0,y1-y))
        h=(.032+.009*np.sin(4.5*x+3.4*y)+.009*np.cos(6*x-2.32*y)+detail(x,y))
        h=np.minimum(h,(d-.011)*1.26)
        surface(x,y,z+h)
    def windrow(x0,y0,y1,sign):
        y,u=np.mgrid[y0-.14:y1+.15:complex(0,round(34*(y1-y0))),0:1:27j]
        u=u if sign>0 else 1.-u
        phase=rng.uniform(0.,6.28)
        width=.17+.032*np.sin(y*2.35+phase)+.042*np.cos(5.78*y)+.075*np.exp(-((y-y0-.07)/.38)**2)
        x=x0+sign*(width*u-.009)
        h=.051+.008*np.sin(y*5.3)+.015*np.cos(3.8*y+phase)+.016*np.cos(1.6*y)+detail(x,y)
        e=np.clip(np.minimum(y-y0+.14,y1+.15-y)*5.,0.,1.)
        z=-.003+(h*(1.-u**1.23)+.006)*e
        surface(x,y,z)
    for sign in (-1,1):
        a,b=(-4.28,-2.125) if sign<0 else (2.122,6.78)
        for u,v in ((1.76 if sign<0 else 4.92,9.41),(11.82,22.53),(25.108,34.64)):
            bed(a,b,u,v,.156)
            windrow(a if sign>0 else b,u,v,-sign)
    for x in [11.7,16.28,21.72,27.54,32.008,35.406]:
        bed(x-.87,x+.87,36.43,38.44,.196)
    for x in [-7.64,2.68]:bed(x,x+4.96,48.45,50.043,.24)
    for x,y in ((-10.23,44.5),(10.17,44.94)):bed(x-.925,x+.925,y-.847,y+.847,.184)
    for mid in [14.1,24.68,29.75]:
        y,x=np.mgrid[37.461:37.941:23j,mid-.907:mid+.907:68j]
        d=np.minimum(np.minimum(x-mid+.907,mid+.907-x),np.minimum(y-37.461,37.941-y))
        h=np.minimum(.033+.007*np.cos(7.2*x-3.1*y)+detail(x,y),.61*d)
        surface(x,y,.460+h)
    # Additional low irregular drifts beneath trunks and the foot of steps.
    for x0,y0,sx,sy,z in [(21.72,37.38,.67,.61,.204),(27.54,37.38,.71,.56,.202),
                          (-.17,45.014,1.72,.182,.001),(.18,46.981,1.59,.28,.001),
                          (-3.09,8.82,.47,.52,.171),(3.35,14.12,.51,.44,.166)]:
        y,x=np.mgrid[-1.:1.:37j,-1.:1.:67j]
        r2=(x+.051*np.sin(y*7.))**2+y**2
        x=x*sx+x0
        y=y*sy+y0
        surface(x,y,z-.02+.079*np.exp(-1.95*r2)+detail(x,y))
    mesh=bpy.data.meshes.new('花坛与长凳积雪')
    verts=np.concatenate(points).astype('f4')
    faces=np.concatenate(quads).astype('i4')
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set('co',verts.ravel())
    mesh.loops.add(faces.size)
    mesh.polygons.add(len(faces))
    mesh.loops.foreach_set('vertex_index',faces.ravel())
    mesh.polygons.foreach_set('loop_start',np.arange(0,faces.size,4,dtype='i4'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    mesh.update()
    mat=bpy.data.materials.new('薄雪 · 冷光')
    mat.use_nodes=True
    node=mat.node_tree
    bs=next(k for k in node.nodes if k.type=='BSDF_PRINCIPLED')
    bs.inputs['Roughness'].default_value=.85
    bs.inputs['Base Color'].default_value=(.749,.809,.887,1.)
    noise=node.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=108.
    noise.inputs['Detail'].default_value=3.
    geo=node.nodes.new('ShaderNodeNewGeometry')
    node.links.new(geo.outputs['Position'],noise.inputs[0])
    bump=node.nodes.new('ShaderNodeBump')
    node.links.new(noise.outputs[0],bump.inputs['Height'])
    bump.inputs['Distance'].default_value=.0019
    bump.inputs['Strength'].default_value=.28
    node.links.new(bump.outputs[0],bs.inputs['Normal'])
    mesh.materials.append(mat)
    obj=bpy.data.objects.new('花坛与长凳积雪',mesh)
    sc.collection.objects.link(obj)
