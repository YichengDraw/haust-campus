"""Open each packed hero in a fresh data context, without rendering."""
import json,sys
from pathlib import Path
import bpy
summary=[]
photo_file=Path(__file__).with_name("photos.json")
albums={Path(t["album"]).stem:t["shot"] for t in json.loads(photo_file.read_text())} if photo_file.is_file() else {}
for arg in sys.argv[sys.argv.index('--')+1:]:
 path=Path(arg).resolve()
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
 sc=bpy.context.scene
 water=bpy.data.objects['流动的水']
 images=[i for i in bpy.data.images if i.source=='FILE' and i.filepath and i.users]
 missing=[i.name for i in images if not i.packed_file]
 assert not missing,missing
 assert sc.camera and sc.camera.data.dof.use_dof
 assert (sc.render.resolution_x,sc.render.resolution_y)==(3840,1920)
 assert sc.frame_current==1 and len(water.data.vertices)>0
 assert len(water.data.shape_keys.key_blocks)==3
 assert sc['solver_frame']==water['solver_frame']
 assert sc['film_frame'] in path.stem or albums.get(path.stem)==sc['film_frame']
 item=dict(file=path.name,shot=sc['film_frame'],frame=sc['solver_frame'],
           packed=len(images),vertices=len(water.data.vertices),faces=len(water.data.polygons),
           particles=water['particle_count'],camera=sc.camera.name,shutter=sc.render.motion_blur_shutter,
           focus=sc.camera.data.dof.focus_distance,samples=sc.cycles.samples)
 print('BLEND OK',item,flush=True)
 summary.append(item)
path.with_name('inspected.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
