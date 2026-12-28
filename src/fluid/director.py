"""Execute independent surface-shot simulations and emit one short receipt per milestone."""
import os,time,subprocess as sub,sys,json,concurrent.futures,datetime
from pathlib import Path
base='tmp/fluid/final/'
jobs={
 'fill25':'cup --warmup 5.375 --sec 4.25 --stop 3.75',
 'pour25':'cup --warmup 6.208333 --stop -.80 --tilt -.55 --sec 4.25',
 'art25':'art --sec 3.5',
 'lab25':'jet --sec 3.5'
}
def event(job,status):
 msg=datetime.datetime.now().isoformat(timespec='seconds')+' '+job+' '+status
 print(msg,flush=True)
 with open('log/microscope.events','a') as f:f.write(msg+'\n')
def execute(args):
 key,arg=args; first,*params=arg.split()
 log=Path('log')/(key+'.log')
 cmd=[sys.executable,'fluid/run.py',first,base+key,'--lib','tmp/fluid/kernel4.so','--dx','.0025','--steps','68','--samples','552','--save','1',*params]
 t=time.time()
 with log.open('w') as fd:
  child=sub.Popen(cmd,stdout=fd,stderr=sub.STDOUT)
 event(key,'launch '+str(child.pid))
 gate=False;warn=False
 while child.poll() is None:
  try:child.wait(timeout=23)
  except sub.TimeoutExpired:pass
  rows=log.read_text().splitlines()
  if rows:
   if not gate and time.time()-t>=61 and child.poll() is None:
    event(key,'steady '+rows[-1]);gate=True
   if (time.time()-log.stat().st_mtime>130 or any(x in rows[-1] for x in ['Traceback','nan','inf','SIGSEGV'])) and not warn:
    event(key,'check '+rows[-1]);warn=True
 if child.returncode!=0:
  event(key,'FAILED '+' '.join(rows[-3:]));return
 d=json.loads((Path(base+key)/'frames.json').read_text())
 m=d[-1]['statistics']
 bad=sum(1 for f in d if f['statistics'][2]!=sum(f['statistics'][1:2]+f['statistics'][3:5]) or max(f['statistics'][17:19])>0)
 event(key,f'done {len(d)} frames n={d[-1]["count"]} cup={m[5]*m[16]*1e6:.2f}mL drained={m[3]*m[16]*1e6:.2f}mL issues={bad} wall={time.time()-t:.0f}s')
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(execute,jobs.items()))
