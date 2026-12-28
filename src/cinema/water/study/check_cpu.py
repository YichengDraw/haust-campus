"""One-shot event monitor for the CPU still and tail workers."""
import argparse,subprocess,time,re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('base',type=Path);p.add_argument('names',nargs='+')
p.add_argument('--after',type=int,default=1500)
a=p.parse_args();t=time.monotonic()
while True:
 done=0;lines=[];fail=False
 for name in a.names:
  log=a.base/'log'/(name+'.log')
  pid=log.with_suffix('.pid').read_text().strip()
  data=log.read_text(errors='ignore')
  ep=log.with_suffix('.exit')
  times=re.findall(r'FINISH (w\d+) ([\d.]+)s',data)
  end=ep.exists() and ep.read_text().strip()=='0' and 'MACRO COMPLETE' in data
  if end:done+=1;stat='done'
  elif ep.exists() or not Path('/proc',pid).exists() or time.time()-log.stat().st_mtime>1100 or any(e in data for e in ('Traceback','Out of memory','CUDA error','Error:')):
   stat='failed';fail=True
   lines.append('\n'.join(data.splitlines()[-6:]))
  else:
   result=subprocess.run(['ps','--ppid',pid,'-o','pcpu='],capture_output=True,text=True)
   stat='CPU '+result.stdout.strip()+'%'
  recent=times[-6:];dt=sum(float(v) for _,v in recent)/max(len(recent),1)
  lines.append(f'{name} {stat} {len(times)} frames {dt:.1f}s/frame')
 if done==len(a.names) or time.monotonic()-t>=a.after or fail:
  print(*lines,sep='\n');raise SystemExit(int(fail))
 time.sleep(25)
