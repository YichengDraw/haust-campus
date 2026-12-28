from upgrade import *
def full(job):
 frames=json.loads(Path('lighting/'+job+'.json').read_text())
 return all(any((root/job/(r['id']+'.jpg')).is_file() for root in (d,Path('.'))) for r in frames)
links={'glide':'threshold','green':'willows','ivory':'keys','glass':'scope','goldrail':'balcony','leaves':'light'}
pending={job:links[job] for job in sys.argv[1:]}
while pending:
 for job,key in list(pending.items()):
  if full(job) and (prod/(key+'.mp4')).is_file():
   if upgrade(key,[job]):del pending[job]
 if pending:time.sleep(25)
say('inserts completed: '+','.join(sys.argv[1:]))
