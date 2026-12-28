from bank import *
from datetime import datetime
import fcntl,os,signal
from contextlib import contextmanager
fine=base/'ensemble'
fine.mkdir(parents=True,exist_ok=True)
log=fine/'events.log'
def event(text):
 line=datetime.now().isoformat(timespec='seconds')+' '+text
 print(line,flush=True)
 with log.open('a') as f:f.write(line+'\n')
def field(name,first=False):
 return np.memmap(fine/(name+'.f32'+('.first' if first else '')),dtype='<f4',mode='r',shape=shape+(4,))
def stats(name):
 x=sample(field(name))
 a=sample(field(name,True))
 solid=material(re.match('[a-z]+',name)[0])
 fluid=np.linalg.norm(x[...,:3],axis=-1)>.001
 def norm(y):return np.linalg.norm(y[...,:3],axis=-1)[fluid]
 sp=norm(x);err=norm(a-x)
 assert np.isfinite(x).all() and np.isfinite(a).all() and sp.max()<3.85 and np.abs(field(name)[:28][solid[:28]==255]).max()==0
 cp=np.memmap(fine/(name+'.f32.cp'),dtype='<f4',mode='r',shape=shape)
 assert np.isfinite(cp).all()
 # Domain averages suppress rapidly changing wakes; ground level is reported separately.
 v=x[:3,:,:,:3]
 delta=v-a[:3,:,:,:3]
 return dict(peak=float(sp.max()),speed=float(np.mean(sp)),rmsHalf=float(np.sqrt(np.mean(err**2))),rmsLow=float(np.sqrt(np.sum(delta**2,axis=-1).mean())),cp=np.percentile(cp,[.1,1,50,99,99.9]).round(4).tolist())
def run(name,angle,warm=12768,mean=23040):
 season=re.match('[a-z]+',name)[0];start=time.time()
 p=fine/(name+'.out')
 cmd=[str(base/'canopy'),str(base/(season+'.u8')),str(fine/(name+'.f32')),str(angle),str(warm),str(mean),str(mean//2)]
 with p.open('w') as report:
  sub=subprocess.Popen(cmd,stdout=report,stderr=subprocess.STDOUT)
  warning=False
  while sub.poll() is None:
   try:sub.wait(timeout=26)
   except subprocess.TimeoutExpired:pass
   if not warning and time.time()-p.stat().st_mtime>165:
    event(name+' no update for 165s');warning=True
 if sub.returncode:raise RuntimeError(f'{name} {sub.returncode} '+p.read_text()[-200:])
 rec=dict(angle=angle,wall=time.time()-start,spin=warm,steps=mean,key=name,**stats(name))
 (fine/(name+'.json')).write_text(json.dumps(rec))
 return rec
def compare(query,l,r):
 for f in [True,False]:
  t=sample(field(query,f))[...,:3]
  d=.5*(sample(field(l,f))+sample(field(r,f)))[...,:3]-t
  use=np.linalg.norm(t,axis=-1)>.001
  e=np.linalg.norm(d,axis=-1)
  print(query,l,r,'half' if f else 'full','RMS',np.sqrt(np.mean(e[use]**2)).round(4),'p95',np.percentile(e[use],95).round(4),'ground',np.sqrt(np.mean(e[:3]**2)).round(4))
def tune():
 for num in [42,41,43,40,44]:
  key=f'summer{num:03}'
  if (fine/(key+'.json')).is_file():continue
  rec=run(key,num*5.625)
  event('pilot '+key+' %.1fs speed %.3f half %.3f low %.3f peak %.3f'%(rec['wall'],rec['speed'],rec['rmsHalf'],rec['rmsLow'],rec['peak']))
 compare('summer042','summer041','summer043')
 compare('summer042','summer040','summer044')
 event('pilot done')
if __name__=='__main__':
 try:tune()
 except Exception as e:event('error '+repr(e));raise

