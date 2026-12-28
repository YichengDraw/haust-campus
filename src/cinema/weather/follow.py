"""Wait on the production supervisor's event file. Never interrupts workers."""
import argparse,time,sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('name')
p.add_argument('--after',type=int,default=0)
p.add_argument('--seconds',type=int,default=1650)
a=p.parse_args()
folder=Path(__file__).resolve().parent
events=folder/a.name/'events.txt'
deadline=time.time()+a.seconds
pos=a.after
while True:
    entries=events.read_text().splitlines() if events.exists() else []
    if entries[pos:]:
        triggers=['error','stalled','progress','incomplete','done','stage']
        hits=[x for x in entries[pos:] if any(' '+token+' ' in x for token in triggers)]
        if hits:
            print('\n'.join(hits[-3:]));print('events',len(entries),flush=True);break
        pos=len(entries)
    if time.time()>=deadline:
        print('events',len(entries),'heartbeat',entries[-1] if entries else 'waiting for supervisor',flush=True);break
    time.sleep(min(20,deadline-time.time()))
