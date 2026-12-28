"""Combine independent render and conversion watchers into one heartbeat.
Only monitor subprocesses are reaped. Render jobs run separately in tmux.
"""
from pathlib import Path
import argparse,subprocess,sys,time
p=argparse.ArgumentParser()
p.add_argument('--original',action='store_true')
p.add_argument('--sinks',default='')
p.add_argument('--hall',default='')
p.add_argument('--mesh',nargs='+',default=[])
p.add_argument('--heartbeat',type=int,default=1500)
a=p.parse_args()
scripts=Path(__file__).resolve().parent
jobs={}
def start(name,path,*params):
 jobs[name]=subprocess.Popen([sys.executable,str(path),*map(str,params)],
                             text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
if a.original:start('original',scripts.parent/'watch.py','production','--heartbeat',a.heartbeat)
for kind,names in [('sinks',a.sinks),('hall',a.hall)]:
 if names:start(kind,scripts.parent/'watch.py','edition2','--names',names,'--film',kind+'.json','--heartbeat',a.heartbeat)
if a.mesh:start('mesh',scripts/'mesh_watch.py',*a.mesh,'--after',a.heartbeat)
if not jobs:raise ValueError('Select at least one active group')
try:
 start_time=time.monotonic()
 while all(t.poll() is None for t in jobs.values()):time.sleep(4)
 now=time.monotonic()
 if now-start_time>a.heartbeat-2 and all(t.poll() in (0,None) for t in jobs.values()):
  while any(t.poll() is None for t in jobs.values()) and time.monotonic()-now<28:time.sleep(2)
 status=0
 for name,t in jobs.items():
  if t.poll() is None:continue
  print('['+name+'] '+t.communicate()[0].rstrip(),flush=True)
  if t.returncode:status=1
finally:
 for t in jobs.values():
  if t.poll() is None:t.terminate();t.wait()
raise SystemExit(status)
