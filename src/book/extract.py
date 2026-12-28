"""Extract only the two synchronized video streams from the delivered single-page viewer."""
import base64,json,sys,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else here.parents[1]/'outputs'
s=(root/'水流慢镜.html').read_text()
data,_=json.JSONDecoder().raw_decode(s.split('const data=',1)[1])
for item,name in zip(data,['art','lab']):
 p=here/'micro'/name
 p.with_suffix('.mp4').write_bytes(base64.b64decode(item['movie'].split(',',1)[1]))
 p.with_suffix('.json').write_text(json.dumps({k:item[k] for k in ('series','flow')},ensure_ascii=False))
 shutil.copyfile(root/'制作工程'/item['file'],p.with_suffix('.csv'))
 print(item['title'],p.with_suffix('.mp4').stat().st_size,'bytes')

