"""Summarise the compact hero set and the source mesh cache without copying heavy data."""
from pathlib import Path
import argparse,json,os
parser=argparse.ArgumentParser()
parser.add_argument('base',type=Path)
parser.add_argument('--source',type=Path,default=Path('../fluid/final'))
a=parser.parse_args();base=a.base
heroes={s['id']:s for s in json.loads((base/'heroes.json').read_text())}
inspected=json.loads((base/'stills/inspected.json').read_text())
assert set(heroes)=={s['shot'] for s in inspected}
timeline=json.loads((base/'timeline.json').read_text())
source=a.source.resolve()
relative=os.path.relpath(source,base.resolve())
meta=dict(format='3840x1920 JPEG 99',fps=24,frame_count=len(timeline),
          duration_s=len(timeline)/24,blender='5.3.1',timeline='timeline.json',
          sequence='frames/w%04d.jpg',unit='m',up='+Z',source=relative,
          cameras='timeline.json',sets={})
for hero in sorted(inspected,key=lambda h:h['shot']):
 frm=heroes[hero['shot']]
 group=frm['folder']
 series=[s for s in timeline if s['folder']==group]
 cache=[base/group/f"{s['frame']:05d}.npz" for s in series]
 src=source/group
 file_by_id={e['frame']:e['positionsFile'] for e in json.loads((src/'frames.json').read_text())}
 raw=[src/file_by_id[s['frame']] for s in series]
 img=base/'frames'/(hero['shot']+'.jpg')
 file=base/'stills'/hero['file']
 detail=dict(frame_range=[s['index'] for s in (series[0],series[-1])],
             solver_range=[s['frame'] for s in (series[0],series[-1])],
             solver_manifest=f'{relative}/{group}/frames.json',meshes=f'{group}/%05d.npz',
             cache_MiB=round(sum(c.stat().st_size for c in cache)/2**20,2),
             f32_MiB=round(sum(c.stat().st_size for c in raw)/2**20,2),
             hero_image=str(img.relative_to(base)),image_bytes=img.stat().st_size,
             hero_scene=str(file.relative_to(base)),scene_bytes=file.stat().st_size,
             hero_mesh=f"{group}/{frm['frame']:05d}.npz",
             inspection=hero)
 print(group,len(cache),detail['hero_image'],detail['hero_scene'],detail['cache_MiB'],'MiB')
 meta['sets'][group]=detail
(base/'catalog.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
