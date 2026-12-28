"""Replace interpolated frames with new photographic renders and verify exact edit length."""
from upgrade import *
import cv2
from concurrent.futures import ThreadPoolExecutor
plan=json.loads(Path('lighting/finalpass.json').read_text())
deps={'gate':'highrun','threshold':'behind','meal':'cafewindow'}
notes=d/'recovery';notes.mkdir(exist_ok=True)
def find(item):
 tag=item['name'];files={}
 for k in item['ids']:
  for root in (d,Path('.')):
   f=root/tag/(k+'.jpg')
   if f.is_file() and f.stat().st_size>20000:files[int(k)]=f;break
 return files
def marker(k):
 p=prod/(k+'.upgrade')
 return json.loads(p.read_text())['version'] if p.exists() else []
def apply(k,files):
 r=next(o for o in seq if o['id']==k)
 if not final(r).exists():return False
 if k in deps and deps[k] not in marker(k):return False
 if not files:return False
 before=notes/(k+'.json')
 if before.exists() and len(json.loads(before.read_text()))==len(files):return True
 fpattern=source(r)[0]
 cv2.setNumThreads(1)
 def copy(k):
  dest=Path(str(fpattern)%k)
  assert dest.is_file(),str(dest)
  im=cv2.imread(str(files[k]))
  assert im.shape[:2]==(1024,2048),str(files[k])
  stage=dest.with_suffix('.opt.png')
  assert cv2.imwrite(str(stage),im,[cv2.IMWRITE_PNG_COMPRESSION,1])
  stage.replace(dest)
 with ThreadPoolExecutor(6) as pool:list(pool.map(copy,sorted(files)))
 with open(prod/(k+'.lock'),'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  save=prod/'comparison';save.mkdir(exist_ok=True)
  if not (save/final(r).name).exists():os.link(final(r),save/final(r).name)
  render(r)
  before.write_text(json.dumps(sorted(files)))
 say('Conformed '+k+' additional frames '+str(len(files))+'/'+str(len(plan[k]['ids'])))
 return True
def jobs():
 return {k:len(find(item)) for k,item in plan.items()}
def progress():
 missing=[];total=0
 for k,v in plan.items():
  f=notes/(k+'.json');n=len(json.loads(f.read_text())) if f.exists() else 0
  if n<len(v['ids']):missing.append(k+' '+str(len(find(v)))+'/'+str(len(v['ids'])))
  total+=n
 return total,missing
def report():
 n,missing=progress()
 print('Real-frame inserts',n,'of 999. Remaining',', '.join(missing))
 print('Rolls',[(key,marker(key)) for key in ('threshold','gate','willows','entry','stairs','landing','meal','scope','keys','light','balcony')])
if __name__=='__main__':
 if 'status' in sys.argv:report()
 else:
  last=0
  end=dt.datetime(2026,12,26,10,16,0,tzinfo=dt.timezone.utc).timestamp()
  pending=dict(plan)
  while pending:
   fulfill=time.time()>=end
   for k,item in list(pending.items()):
    files=find(item)
    if len(files)==len(item['ids']) or fulfill:
     ok=apply(k,files)
     if ok or fulfill:del pending[k]
   if not pending:break
   if time.time()-last>1000:
    n,missing=progress()
    say('Remaining '+str(999-n)+' new camera frames, '+', '.join(missing))
    last=time.time()
   time.sleep(19)
  report()
  (notes/'ready').write_text(str(time.time()))
