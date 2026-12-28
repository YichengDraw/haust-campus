"""Run the campus Cycles pipeline with spherical cameras, without editing its sources.

Called by tools/blender -b -P panorama/tour/pano_driver.py -- SCENE --camera-json ...
Relative paths (including cc/) must be resolved against the root of the original project.
"""
import os
from pathlib import Path
src = Path(os.environ.get('FX_CYCLES', 'src/render.py')).resolve()
code = src.read_text()
def patch(anchor, replacement):
    global code
    if code.count(anchor) != 1:
        raise SystemExit(f'Confirm current render.py integration at {anchor!r}')
    code=code.replace(anchor,replacement)
patch("infos=meta['cameras'][:]", "infos=[]")
patch(" sc.camera=o\ndef image_settings", """ if info.get('pano'):
  c.type='PANO'
  c.panorama_type='EQUIRECTANGULAR'
  px=info.get('pixels',A.width)
  margin=int(os.environ.get('PANO_MARGIN','96'))
  c.longitude_min=-math.pi*(1+2*margin/px)
  c.longitude_max=math.pi*(1+2*margin/px)
  c.latitude_min=-math.pi/2
  c.latitude_max=math.pi/2
  c.dof.use_dof=False
 sc.camera=o
def image_settings""")
patch(" sc.render.resolution_x=A.width\n sc.render.resolution_y=A.height or round(A.width/info.get('aspect',16/9)/2)*2", """ w=info.get('pixels',A.width)
 sc.render.resolution_x=w+2*int(os.environ.get('PANO_MARGIN','96')) if info.get('pano') else w
 sc.render.resolution_y=A.height or round(w/info.get('aspect',16/9)/2)*2
 sc.cycles.samples=info.get('samples',A.samples)
 sc.cycles.adaptive_threshold=info.get('threshold',.012 if sc.cycles.samples>=96 else (.020 if sc.cycles.samples>=48 else .047))
 if sc.cycles.samples>=48:
  sc.cycles.diffuse_bounces=5
  sc.cycles.max_bounces=9
 if info.get('pano') and w>=4800:
  sc.cycles.filter_width=1.20
 print('BEGIN',info['id'],w,sc.cycles.samples,'EV',round(sc.view_settings.exposure,2),flush=True)""")
exec(compile(code,str(src),'exec'),{'__file__':str(src),'__name__':'__main__'})
