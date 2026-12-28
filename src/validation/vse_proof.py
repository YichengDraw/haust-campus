import bpy
from pathlib import Path
s=bpy.data.scenes['02　影片剪辑']
bpy.context.window.scene=s
s.render.engine='CYCLES';s.cycles.samples=2
s.render.image_settings.file_format='PNG'
s.render.resolution_percentage=25
p=Path('render/vse').resolve();p.mkdir(exist_ok=True,parents=True)
for t in (128,667,1970,2848,3117,3701):
 s.frame_set(t)
 s.render.filepath=str(p/f'{t}.png')
 bpy.ops.render.render(write_still=True,scene=s.name)
 print(t,'ok')
