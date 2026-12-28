"""Summarise committed images, grouped by shot and contiguous frame interval."""
from pathlib import Path
import json,datetime,itertools
tz=datetime.timezone(datetime.timedelta(hours=8))
print(datetime.datetime.now(tz).strftime('%H:%M %Z'))
for base in map(Path,('production','edition2')):
 plan=json.loads((base/'timeline.json').read_text())
 done={p.stem for p in (base/'frames').glob('w????.jpg')}
 print(base,len(done),'/',len(plan))
 for name,group in itertools.groupby(plan,key=lambda f:f['folder']):
  ix=[f['index'] for f in group if f['id'] in done]
  spans=[]
  for _,seg in itertools.groupby(enumerate(ix),key=lambda p:p[1]-p[0]):
   r=[v for _,v in seg];spans.append(f'{r[0]:04d}–{r[-1]:04d} ({len(r)}f {len(r)/24:.3f}s)' if len(r)>1 else f'{r[0]:04d}')
  print(name,', '.join(spans) or '—')
