"""Conform additional camera samples and full-frame renders into the online edit."""
from edit import *
def upgrade(key,tags,orig=None):
 import cv2
 r=next(o.copy() for o in seq if o['id']==key)
 old=final(r)
 if orig:
  r['src']=orig
  if not available(r):return False
  f,base=source(r)
  if count(f)<r['b']-base+1:raise ValueError(str(f)+' truncated')
 else:
  if not old.exists():return False
  files=[]
  for tag in tags:
   plan=json.loads(Path('lighting/'+tag+'.json').read_text())
   for row in plan:
    s=Path(tag)/(row['id']+'.jpg')
    if not s.exists():s=d/s
    if not s.exists():return False
    k=int(row['id'])
    if r['a']<=k<=r['b']:files.append((s,k))
  assert files
  pattern=source(r)[0]
  for s,k in files:
   dest=Path(str(pattern)%k)
   if not dest.exists():return False
   stage=dest.with_suffix('.fresh.png')
   img=cv2.imread(str(s))
   assert img.shape[:2]==(1024,2048),s
   assert cv2.imwrite(str(stage),img,[cv2.IMWRITE_PNG_COMPRESSION,1])
   stage.replace(dest)
  say(f'New {key} images {len(files)}, source {tags}')
 with open(prod/(r['id']+'.lock'),'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  if old.exists():
   save=prod/'comparison';save.mkdir(exist_ok=True)
   if not (save/old.name).exists():os.link(old,save/old.name)
  render(r)
  (prod/(key+'.upgrade')).write_text(json.dumps(dict(version=orig or tags,time=time.time(),row=r),ensure_ascii=False))
 return True
if __name__=='__main__':
 if len(sys.argv)>1:
  assert upgrade(sys.argv[1],sys.argv[2:])
 else:
  tasks={'entry':(['fixentry','fixdoor'],None),'stairs':([],'mainD'),'landing':([],'mainE')}
  while tasks:
   for tag,args in list(tasks.items()):
    if (prod/(tag+'.upgrade')).exists() or upgrade(tag,*args):del tasks[tag]
   if tasks:time.sleep(22)
  say('Full-frame staircase and entrance inserted')

