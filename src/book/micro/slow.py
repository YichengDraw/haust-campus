from pathlib import Path
import json,base64,sys,shutil
p=Path(__file__).resolve().parent
root=p.parents[2]
out=root/'outputs' if '--publish' in sys.argv else p.parent/'previewsite'
def build():
 sections=[]
 for f,title,code,spot,desc in [
 ('art','美术室清洗池','209','wash','看水柱的下缘。水流打在钢槽里，薄薄的水膜沿槽底展开，边缘溅出小水珠。'),
 ('lab','实验室水槽','210','lab','注意水柱落点和排水口之间的波纹。釉面水槽里的水沿着坡度向排水口汇集。')]:
  if not (p/(f+'.mp4')).is_file():continue
  data=json.loads((p/(f+'.json')).read_text())
  assert all(len(data['series'][k])==84 for k in ('25','14'))
  assert all(abs(a-b-c-d)<.003 for a,b,c,d in (r[1:] for track in data['series'].values() for r in track))
  encoded=base64.b64encode((p/(f+'.mp4')).read_bytes()).decode()
  data.update(title=title,code=code,link='Campus.html#'+spot,description=desc,file=title+'水量.csv',movie='data:video/mp4;base64,'+encoded)
  sections.append(data)
  if '--publish' in sys.argv:
   shutil.copy2(p/(f+'.csv'),out/'制作工程'/data['file'])
 h=(p/'motion.html').read_text().replace('%%DATA%%',json.dumps(sections,ensure_ascii=False,separators=(',',':')))
 assert sections
 if '--publish' in sys.argv:assert len(sections)==2
 (out/'水流慢镜.html').write_text(h)
 print(len(sections),len(h))
build()
