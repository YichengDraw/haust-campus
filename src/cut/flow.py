"""Generate only missing in-between frames, using both ends within each shot.
Reads complete files published by the render workers with atomic renames.
"""
from pathlib import Path
import os,sys,subprocess as sp,time,shutil,datetime as dt,json,math,statistics
base=Path('output/delivery/cut').resolve()
bin=next((base.parent/'interpolation').glob('rife*ubuntu'))
fpath=base/'flow'
fpath.mkdir(exist_ok=True)
ed=json.loads(Path('cut/edit.json').read_text())
gpu=os.environ.get('IFGPU','0')
log=(fpath/'events.log')
def msg(s):
 k=dt.datetime.now().isoformat(timespec='seconds')+' '+s
 print(k,flush=True)
 with log.open('a') as f:f.write(k+'\n')
def make_plan():
 for t in ed:
  src=t['src']
  if src not in ['rise','cross','coda']:continue
  dest=fpath/src;dest.mkdir(exist_ok=True)
  start=max(40,t['start']) if src=='rise' else t['start']
  stop=t['end']
  stride=3 if src=='rise' else 4
  cols=list(range(start,stop,stride))+[stop]
  length=22 if src=='rise' else len(cols)
  for offset in range(0,len(cols)-1,length):
   keys=cols[offset:offset+length+1]
   yield {'tag':t['id']+str(keys[0]),'src':src,'start':keys[0],'end':keys[-1],'keys':keys,'stride':stride}
def original(t,k):
 name=f'{k:06d}.jpg'
 if t['src']=='rise':return Path('rise')/name
 return base/t['src']/name
def complete(t):
 return (fpath/(t['tag']+'.done')).exists()
def ready(t):
 return all(original(t,k).exists() and original(t,k).stat().st_size>15000 for k in t['keys'])
def frame(dir,k):return dir/f'{k:06}.png'
def convert(t):
 src,dest,keys,step=t['src'],fpath/t['src'],t['keys'],t['stride']
 piece=fpath/('part_'+t['tag']);piece.mkdir(exist_ok=True)
 i=piece/'in';o=piece/'out'
 i.mkdir(exist_ok=True);o.mkdir(exist_ok=True)
 for k in keys:
  a=original(t,k)
  b=i/a.name
  if b.exists():continue
  try:os.link(a,b)
  except OSError:shutil.copyfile(a,b)
 started=time.time()
 cmd=['./rife-ncnn-vulkan','-i',str(i),'-o',str(o),'-n',str(len(keys)*step),'-f','%06d.png','-m','rife-v4.6','-g',gpu,'-j','2:1:4']
 with open(piece/'log','w') as file:
  sp.run(cmd,cwd=bin,stdout=file,stderr=sp.STDOUT,check=True,timeout=480)
 for j,(a,b) in enumerate(zip(keys[:-1],keys[1:])):
  for k in range(a,b):
   number=j*step+round((k-a)*step/(b-a))+1
   output=frame(dest,k)
   if not output.is_file():os.link(frame(o,number),output)
 k=keys[-1]
 if not frame(dest,k).exists():os.link(frame(o,(len(keys)-1)*step+1),frame(dest,k))
 (fpath/(t['tag']+'.done')).write_text(json.dumps(t))
 shutil.rmtree(piece)
 msg('%s %d-%d ready in %.1fs'%(t['tag'],keys[0],keys[-1],time.time()-started))
def main():
 todo=list(make_plan())
 now=beat=time.time()
 while True:
  todo=[t for t in todo if not complete(t)]
  if not todo:
   msg('all done');return
  queued=[t for t in todo if ready(t)]
  if not queued:
   if time.time()-beat>1300:
    beat=time.time()
    msg('awaiting %d blocks, next %s'%(len(todo),todo[0]['tag']))
   time.sleep(20);continue
  for t in queued:convert(t)
if __name__=='__main__':main()

