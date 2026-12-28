"""Export the interactive mesh groups and check the authored curtain attachments."""
from pathlib import Path
import sys,json,collections
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
from build import assemble
from geometry import phys
from scene import dumpable
from weblib import batches
import numpy as np

scene=assemble()
meta=scene.metadata()
actors=meta['entities']
by_id={r['id']:r for r in actors}
panels={i:r for i,r in enumerate(actors) if r['kind']=='curtain'}
links=collections.Counter(r['link'] for r in panels.values())
assert set(links.values())=={2}
for r in panels.values():
    assert by_id[r['window']]['role']=='window'
    assert by_id[r['window']]['zone'].split('_')[-1]==r['zone'].split('_')[-1]
    assert r['open'] and r['height']>0 and r['span']>r['gathered']
nodes=scene.nodes
scene.nodes=[n for n in nodes if n[3] in panels]
meshes=[]
for b in batches(scene,meta,{}):
    ai=b['actor']
    # Web archive stores 1/8192 m vertex positions and 1/16384 UV units.
    q=np.rint(b['p']*8192).astype('i4')
    uv=np.rint(b['uv']*16384).astype('i4')
    normal=np.rint(b['n']*32767).astype('i2')
    meshes.append(dict(ai=ai,detail=b['detail'],pos=q.ravel(),uv=uv.ravel(),n=normal.ravel(),index=b['f'].ravel()))
assert len(meshes)==2*len(panels)
print(len(links),'pairs',len(panels),'panels',len(meshes),'meshes')
print(next(iter(panels.values())))
Path('curtains.json').write_text(json.dumps(dict(entities=actors,shapes=phys(scene),meshes=meshes),
    ensure_ascii=False,separators=(',',':'),default=dumpable))
