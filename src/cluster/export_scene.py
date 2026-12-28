"""Make a portable 3D package. No references to the rendering host are needed."""
from pathlib import Path,PurePosixPath
import json,zipfile,sys
base=Path('tmp/whole10')
meta=json.loads((base/'scene.json').read_text())
dest=Path(sys.argv[1])
dest.parent.mkdir(exist_ok=True,parents=True)
assets={}
for k,src in meta['assets'].items():
 family,name=k.split('/',1)
 pack={'cc':'cc','in':'interiors','fx':'assets'}[family]+'/'+name
 assert Path(src).is_file() and not pack.startswith('/') and '..' not in PurePosixPath(pack).parts
 assets[pack]=Path(src)
 meta['assets'][k]=pack
for item in Path('cc').glob('*.hdr'):assets[str(item)]=item
assert len(assets)>=327
with zipfile.ZipFile(dest.with_suffix('.partial'),mode='w',compression=zipfile.ZIP_DEFLATED,compresslevel=2,allowZip64=True) as z:
 for name,src in assets.items():z.write(src,name,compress_type=zipfile.ZIP_STORED)
 for name in sorted(base.glob('*.npz')):z.write(name)
 tiles=list(base.glob('*.npz'))
 assert len(tiles)==len(meta['objects'])+sum(len(x) for x in meta['library'].values())
 z.writestr(str(base/'scene.json'),json.dumps(meta,ensure_ascii=False,separators=(',',':')))
 for name in ['cluster/cloth.f32']:z.write(name)
 print(str(dest),len(assets),len(tiles),'total entries',len(z.filelist))
dest.with_suffix('.partial').replace(dest)

