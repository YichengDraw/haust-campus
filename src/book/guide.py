from pathlib import Path
import json,sys,base64,re,shutil,os
p=Path(__file__).resolve().parent
o=p.parents[1]/'outputs'
c=p/'compare'
g=json.loads((c/'index.json').read_text())
def uri(f):return 'data:image/jpeg;base64,'+base64.b64encode(f.read_bytes()).decode()
for r in g:
 for s in r['shots']:s['image']=uri(c/s['file'])
source=p.parent/'kit/final/frames.json'
if '--publish' in sys.argv:assert source.is_file()
if source.exists():
 stats=json.loads(source.read_text())['counts']
 native,sample,inter=[stats.get(k,0) for k in ('native4k','render2k','rife')]
 assert native+sample+inter==4092
 info=f'{native} 帧以 3840 × 1920 逐帧渲染，{sample} 帧以 2048 × 1024 逐帧渲染后放大。'
 if inter:
  info+=f'另有 {inter} 帧由 RIFE 在同一镜头内补间，细小纹理在运动时可能出现局部软边。'
 print('source',native,sample,inter)
else:
 info='包含两种源画幅，分别为 3840 × 1920 与 2048 × 1024。'
def shot(no):return uri(next((p/'small').glob(f'{no:02d}-*.jpg')))
s=(p/'guide.html').read_text().replace('%%CUP%%',shot(9)).replace('%%ROOM%%',shot(42)).replace('%%COVERAGE%%',info).replace('%%SETS%%',json.dumps(g,ensure_ascii=False,separators=(',',':')))
assert not re.search('%%[A-Z]+%%',s)
target=o if '--publish' in sys.argv else p/'previewsite'
(target/'使用与制作说明.html').write_text(s)
