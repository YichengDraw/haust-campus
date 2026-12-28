"""Join the gallery metadata, font subset and poster to a local, offline page."""
from pathlib import Path
import json,base64,sys,shutil,re
from routes import collect
p=Path(__file__).resolve().parent
out=p.parents[1]/'outputs'
preview=not ('--publish' in sys.argv)
to=p/'previewsite' if preview else out
to.mkdir(exist_ok=True)
s=(p/'main.html').read_text()
catalog=(p/'album.json').read_text()
rows=json.loads(catalog)
by={r['no']:r for r in rows}
for k,v in {'FONT':base64.b64encode((p/'title.ttf').read_bytes()).decode(),'OFL':(p/'raw/MaShanZheng.txt').read_text(),'FIRST':'影集/'+by[2]['name'],'ALBUM':catalog,'ROUTE':json.dumps(collect(),ensure_ascii=False,separators=(',',':'))}.items():
 s=s.replace('%%'+k+'%%',v)
assert not re.search(r'%%\w+%%',s)
if preview:
 def copy(a,b):
  if not b.exists() or b.stat().st_mtime!=a.stat().st_mtime or a.stat().st_size!=b.stat().st_size:shutil.copy2(a,b)
 (to/'影集').mkdir(exist_ok=True)
 for item in rows:copy(out/'影集'/item['name'],to/'影集'/item['name'])
 copy(p/'campus-preview.mp4',to/'campus.mp4')
 for src in ['复原依据.html','使用与制作说明.html']:
  if (out/src).exists():copy(out/src,to/src)
(to/'打开校园.html').write_text(s)
print(to,len(rows),len(s))
