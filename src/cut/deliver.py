"""Wait for the new camera rolls and make a definitive edit from the final shots."""
from finish import *
from auditmovie import survey,save
def now():return time.time()
limit=dt.datetime(2026,12,26,10,17,0,tzinfo=dt.timezone.utc).timestamp()
folder=d/'release'
def missing():
 return [r['id'] for r in seq if not final(r).is_file()]+[name for name in ('entry','stairs','landing','keys','scope','willows','threshold','gate','light','balcony','meal') if not (prod/(name+'.upgrade')).is_file()]+([] if (d/'recovery/ready').exists() else ['insert rolls'])
def run():
 last=0
 while now()<limit and missing():
  if now()-last>1200:
   say('Definitive edit pending '+', '.join(missing()))
   last=now()
  time.sleep(14)
 s=save(folder)
 assert s['counts']['native4k']>=1786
 if missing():say('Partial additional inserts '+', '.join(missing()))
 # Keep the original mux when no later shots have changed.
 latest=max(final(r).stat().st_mtime for r in seq)
 if (d/'master.mp4').is_file() and (d/'film.mp4').is_file() and (d/'master.mp4').stat().st_mtime>latest and (d/'film.mp4').stat().st_mtime>(d/'master.mp4').stat().st_mtime:
  for name in ('master.mp4','film.mp4'):
   if not (folder/name).exists():os.link(d/name,folder/name)
  say('All shots already in main master')
 else:
  master=conform(seq,folder)
  verify(master,4092,False)
  proxy(master,s['duration'])
 # Check full audio/video decoding concurrently with the delivery transfer.
 verify(folder/'film.mp4',4092)
 verify(folder/'master.mp4',4092)
 sp.run([sys.executable,'cut/projection.py','release'],check=True)
 n=json.loads((folder/'timeline/result.json').read_text())
 assert not n['missing']
 with (folder/'ready').open('w') as f:f.write(str(now()))
 say('Final master and proxy decoded in full, '+str(s['counts']))
if __name__=='__main__':run()
