"""A second spatial resolution for four independent shots. Run from project root.
The first pass uses director.py (2.5 mm). This pass works in a separate folder."""
from director import jobs
import os,time,subprocess as sub,sys,json,concurrent.futures,datetime,threading
from pathlib import Path
base=Path('tmp/fluid/refined')
base.mkdir(exist_ok=True,parents=True)
log=Path('log/refined.events')
lock=threading.Lock()
def event(job,status):
 msg=datetime.datetime.now().isoformat(timespec='seconds')+' '+job+' '+status
 with lock:
  print(msg,flush=True)
  with log.open('a') as f:f.write(msg+'\n')
def execute(args):
 key,arg=args;first,*params=arg.split()
 logfile=Path('log')/(key+'.log')
 cmd=[sys.executable,'fluid/run.py',first,str(base/key),'--lib','tmp/fluid/hires.so','--dx','.00140','--steps','112','--samples','1056','--save','1',*params]
 start=time.time()
 with logfile.open('w') as fd:
  child=sub.Popen(cmd,stdout=fd,stderr=sub.STDOUT)
 event(key,'launch '+str(child.pid))
 gate=False;warn=False;last=start
 while child.poll() is None:
  try:child.wait(timeout=26)
  except sub.TimeoutExpired:pass
  rows=logfile.read_text().splitlines()
  if rows:
   t=time.time()
   if (not gate and t-start>=76 or t-last>=1800) and child.poll() is None:
    event(key,('healthy ' if gate else 'start check ')+rows[-1]);gate=True;last=t
   if (t-logfile.stat().st_mtime>1020 or any(x in rows[-1] for x in ['Traceback','nan','inf','SIGSEGV'])) and not warn:
    event(key,'check '+rows[-1]);warn=True
 if child.returncode!=0:
  event(key,'FAILED '+' '.join(rows[-3:]));raise RuntimeError(key)
 d=json.loads((base/key/'frames.json').read_text())
 m=d[-1]['statistics']
 bad=sum(1 for f in d if f['statistics'][2]!=sum(f['statistics'][1:2]+f['statistics'][3:5]) or max(f['statistics'][17:19])>0)
 event(key,f'done {len(d)} frames n={d[-1]["count"]} cup={m[5]*m[16]*1e6:.2f}mL drained={m[3]*m[16]*1e6:.2f}mL issues={bad} wall={time.time()-start:.0f}s')
if __name__=='__main__':
 sub.run(['clang++','-O3','-ffast-math','-std=c++17','-fPIC','-march=native','-shared','-DHIRES','-DCAP=2160000','-DSLOTS=2250000','fluid/jet.cpp','-o','tmp/fluid/hires.so'],check=True)
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(execute,[(k[:-2]+'14',v) for k,v in jobs.items()]))
 event('all','complete')

