"""Report CPU mesh events across simultaneous phases."""
import sys,time,re,datetime,argparse
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('groups',nargs='+')
p.add_argument('--after',type=int,default=1500)
a=p.parse_args();start=time.monotonic()
zone=datetime.timezone(datetime.timedelta(hours=8))
def check():
 results=[];failed=False;all_done=True
 for name in a.groups:
  log=Path('edition2/log')/(name+'.log')
  rows=log.read_text(errors='ignore').splitlines()
  stop=log.with_suffix('.exit')
  pid=log.with_suffix('.pid').read_text().strip()
  marks=[line.split() for line in rows if line.startswith('COMMIT ')]
  done=stop.exists() and stop.read_text().strip()=='0' and 'MESH COMPLETE' in rows
  if not done:all_done=False
  if not done and (not Path('/proc',pid).exists() or time.time()-log.stat().st_mtime>280 or any(re.search(r'Traceback|Killed|MemoryError|nan%',s) for s in rows)):
   failed=True;print(*rows[-8:],sep='\n')
  rate='starting'
  if marks:
   _,_,stage,progress,rate=marks[-1];elapsed=float(rate.split('s')[0]);i,n=map(int,progress.split('/'))
   eta=datetime.datetime.now(zone)+datetime.timedelta(seconds=(n-i)*elapsed)
   rate=f'{stage} {progress} {rate} {eta:%H:%M:%S}'
  results.append(f'{name} {"done" if done else "active"} {rate}')
 if failed or all_done or time.monotonic()-start>=a.after:
  print(*results,sep='\n');return int(failed)
while True:
 status=check()
 if status is not None:raise SystemExit(status)
 time.sleep(20.)
