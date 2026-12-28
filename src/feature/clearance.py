"""Read-only Blender background audit. Test physical camera positions, not sight lines.
Usage: blender -b -P clearance.py -- path/to/whole5 path/to/film.json path/to/report.json
"""
import json,sys,math
from pathlib import Path
import numpy as np
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree

scene,film,dest=map(Path,sys.argv[sys.argv.index('--')+1:])
meta=json.loads((scene/'scene.json').read_text())
rows=json.loads(film.read_text())
tracks={}
for row in rows:tracks.setdefault(row['shot'],[]).append(row)
margin=.28
ranges={}
chunks={key:[] for key in tracks}
for key,frames in tracks.items():
    cam=np.array([r['p'] for r in frames])
    ranges[key]=(cam.min(axis=0)-margin,cam.max(axis=0)+margin)

def bounds_overlap(ul,uh,vl,vh):
    return np.all(ul<vh) and np.all(uh>vl)

def pose(p,a):
    q=Quaternion((a['q'][3],*a['q'][:3]))
    shift=np.asarray(a['p'])
    sc=np.asarray(a.get('scale',[1.,1.,1.]))
    if a.get('open'):
        if a['kind']=='hinge':q=q@Quaternion(a.get('axis',(0,0,1)),a['angle'])
        if a['kind']=='slide':shift+=np.array(q.to_matrix())@a['delta']
        if a['kind']=='screenRoll':sc[2]=.025
    if a.get('kind')=='foldgate':
        x=p[:,0];step=a['span']/a['steps']
        x+=np.where(x>a['span']-.232,a['span'],np.clip(np.round(x/step)*step,0,a['span']))*(a.get('value',1)-1)
    return (p*sc)@np.asarray(q.to_matrix()).T+shift

def ingest(p,f,label):
    low,high=p.min(axis=0),p.max(axis=0)
    maybe=[k for k,(a,b) in ranges.items() if bounds_overlap(low,high,a,b)]
    if not maybe:return
    tri=p[f];lo,hi=tri.min(axis=1),tri.max(axis=1)
    for key in maybe:
        a,b=ranges[key]
        mask=((hi>a)&(lo<b)).all(axis=1)
        if not mask.any():continue
        chunks[key].append((label,tri[mask].copy()))
for o in meta['objects']:
    with np.load(scene/o['file']) as raw:
        p=raw['p'];f=raw['f']
    a=None if o['actor']<0 else meta['entities'][o['actor']]
    if a:p=pose(p,a)
    ingest(p,f,a['id'] if a else o['zone'])
for key,defs in meta['library'].items():
    for o in defs:
        with np.load(scene/o['file']) as raw:
            p=raw['p'];f=raw['f']
        size=np.abs(p).max(axis=0)
        for a in meta['plants']:
            if a['id']!=key:continue
            ext=np.abs(np.asarray(Quaternion((a['q'][3],*a['q'][:3])).to_matrix()))@(size*a['scale'])
            if not any(bounds_overlap(a['p']-ext,a['p']+ext,L,H) for L,H in ranges.values()):continue
            ingest(pose(p,a),f,key)
result=[]
for key,frames in tracks.items():
    cam=np.asarray([r['p'] for r in frames]);focus=np.asarray([r['look'] for r in frames])
    v=focus-cam;v/=np.linalg.norm(v,axis=-1,keepdims=True)
    fps=24
    velocity=np.linalg.norm(np.diff(cam,axis=0),axis=1)*fps
    omega=np.degrees(np.arccos((v[:-1]*v[1:]).sum(axis=-1).clip(-1.,1.)))*fps
    summary=dict(shot=key,frames=len(frames),speed=round(float(velocity.max()),3),angular=round(float(omega.max()),3),clearance_at_least=margin)
    if chunks[key]:
        boundaries=np.cumsum([len(f) for label,f in chunks[key]])
        points=np.vstack([f for label,f in chunks[key]]).reshape(-1,3)
        tree=BVHTree.FromPolygons(points.tolist(),np.arange(len(points)).reshape(-1,3).tolist(),all_triangles=True)
        closest=margin
        for row in frames:
            _,_,index,d=tree.find_nearest(row['p'],closest)
            if index is not None and d<closest:
                closest=d
                summary.update(clearance_at_least=round(d,4),nearest=chunks[key][np.searchsorted(boundaries,index,side='right')][0],at=row['frame'])
        del tree
    result.append(summary)
    print('CHECK',key,summary['clearance_at_least'],summary.get('nearest','-'),summary['angular'],flush=True)
dest.write_text(json.dumps(result,indent=2))
