"""Conform the extra 1.4 mm lab liquid take, preserving the first verified sequence."""
import edit,finish,sys,time,shutil,os,json,subprocess as sp
from pathlib import Path
cut=edit.d
p=cut/'precision'
jet=Path('tmp/liquid/edition2/labfilm')
def log(t):print(time.strftime('%Y-%m-%dT%H:%M:%S'),t,flush=True)
def wait():
 last=0
 while not (Path('tmp/liquid/micro/lab.mp4').is_file() and (cut/'release/ready').exists()):
  t=time.time()
  jobs=len(list(jet.glob('w*.jpg')))
  if t-last>1100:log(f'Waiting for paired 1.4 mm take {jobs}/84 and first master');last=t
  if jobs<84 and not any(sp.call(['tmux','has-session','-t',f'=fxPorcelain{i}'],stderr=sp.DEVNULL)==0 for i in range(6)):raise SystemExit('Stopped before all 84 lab frames were received')
  if not Path('tmp/liquid/micro/lab.mp4').is_file() and sp.call(['tmux','has-session','-t','=fxCompare'],stderr=sp.DEVNULL):raise SystemExit('Check lab comparison')
  if not (cut/'release/ready').exists() and sp.call(['tmux','has-session','-t','=fxMovie'],stderr=sp.DEVNULL):raise SystemExit('Check main release')
  time.sleep(15)
def go():
 wait()
 p.mkdir(exist_ok=True)
 new=p/'segments'
 new.mkdir(exist_ok=True)
 for shot in edit.seq:
  if shot['id']=='basin':
   take=shot
   continue
  f=edit.final(shot)
  dest=new/f.name
  if not dest.is_file():os.link(f,dest)
 match=[json.loads((Path('tmp/liquid')/a).read_text()) for a in ('production/timeline.json','edition2/lab-only.json')]
 for j,o in enumerate(match[-1]):
  f=match[0][246+j]
  assert all(o[k]==f[k] for k in ('id','frame','p','look','lens','aperture','ev','focus'))
 assert len(match[-1])==84 and take['n']==84 and len(list(jet.glob('w*.jpg')))==84
 edit.prod=new
 src=edit.source
 edit.source=lambda q:(jet/'w%04d.jpg',0) if q['id']=='basin' else src(q)
 # update only one shot; keep the other 37 segments byte-identical
 edit.render(take)
 log('New 4K lab image stream inserted; other 37 units preserved.')
 for file in ['frames.json','shots.csv']:shutil.copy2(cut/'release'/file,p/file)
 master=finish.conform(edit.seq,p)
 finish.verify(master,4092,False)
 finish.proxy(master,170.5)
 finish.verify(p/'film.mp4',4092)
 finish.verify(master,4092)
 sp.run([sys.executable,'cut/projection.py','precision'],check=True)
 report=json.loads((p/'timeline/result.json').read_text())
 assert not report['missing'] and not report['repeats']
 (p/'ready').write_text(str(time.time()))
 log('New take done, 84 high-resolution laboratory frames.')
if __name__=='__main__':go()
