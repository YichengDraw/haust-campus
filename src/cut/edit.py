"""Conform each source in its own colour range, with native and interleaved frames.
Uses each physical camera move in edit.json exactly once in the master.
"""
import sys,time,math,os,re,shlex,statistics,datetime as dt,json,subprocess as sp,fcntl
from pathlib import Path
d=Path('output/delivery/cut')
prod=d/'online'
prod.mkdir(exist_ok=True,parents=True)
rounds=json.loads(Path('cut/edit.json').read_text())
def say(x):
 msg=dt.datetime.now().isoformat(timespec='seconds')+' '+x
 print(msg,flush=True)
 with open(prod/'progress','a') as f:f.write(msg+'\n')
def record(id,src,a,b,offset,t):
 return dict(id=id,src=src,a=a,b=b,n=b-a+1,offset=offset,title=t)
def sources():
 result=[]
 for row in rounds:
  src,a,b,title,id,off=map(row.get,('src','start','end','title','id','offset'))
  if src=='rise':
   spans=[('crane','native',1,40),('approach','rise',41,238),('gate','rise',239,436),('threshold','rise',437,634),('willows','rise',635,792)]
  elif src=='main' and a<=900 and b>900:
   spans=[(id+'A','mainA',a,900),(id+'B','mainB',901,b)]
  elif src=='main':spans=[(id,'mainA' if b<=900 else 'mainB' if b<=1062 else 'mainC',a,b)]
  else:spans=[(id,src,a,b)]
  for key,src,x,y in spans:result.append(record(key,src,x,y,off+x-a,title))
 assert sum(r['n'] for r in result)==4092
 return result
seq=sources()
def source(r):
 k,a,b=r['src'],r['a'],r['b']
 if k.startswith('main'):
  f=d/(k+'.mp4');return f,{'mainA':1,'mainB':901,'mainC':1063,'mainD':1237,'mainE':1345}[k]
 if k=='native':return d.parent/'feature'/'%06d.png',0
 if k in ('rise','cross','coda'):return d/'flow'/k/'%06d.png',0
 if k=='water':
  directory=Path('tmp/liquid/edition2/frames' if r['id']=='wash' else 'tmp/liquid/production/frames')
  return directory/'w%04d.jpg',0
 if k=='weather':return d/'weather'/'%06d.jpg',0
 raise KeyError(k)
def final(r):return prod/(r['id']+'.mp4')
def available(r):
 path,base=source(r)
 if base:return path.is_file()
 return all(Path(str(path)%j).exists() for j in range(r['a'],r['b']+1))
def textline(txt,font,size,x,y,alp,color='fffdf5',shadow=3):
 return "drawtext=fontfile="+font+":text='"+txt+"':fontsize="+str(size)+":x='"+x+"':y='"+str(y)+"':fontcolor=0x"+color+":shadowcolor=black@0.42:shadowx="+str(shadow)+":shadowy="+str(shadow*2)+":alpha='"+alp+"'"
def titles(id):
 v=[];centre='(w-tw)/2'
 brush='cc/MaShanZheng.ttf';serif='/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'
 latin='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
 if id=='approach':
  def alpha(start,opacity):return f'{opacity}*min(clip((t-{start})/1.34,0,1),clip((7.54-t)/1.22,0,1))'
  dark=serif.replace('Regular','Bold')
  for j,word in enumerate('柳荫深处'):
   v.append(textline(word,brush,236,str(1920+(j-2)*271+15),'786-8*clip(t/7.5,0,1)',alpha(.37+j*.135,1),'fffdf5',4))
  v.append(textline('洛 阳    ·    河 南 科 技 大 学 附 属 小 学',dark,49,centre,'1100-8*clip(t/7.5,0,1)',alpha(1.15,.98),'fffae8',2))
  v.append(textline('B E N E A T H     T H E     W I L L O W S',latin,29,centre,'700-8*clip(t/7.5,0,1)',alpha(1.32,.94),'fff7d6',1))
 if id=='return':
  v+=['fade=t=out:st=2.95:d=3.06:color=0x070e0c']
  a='min(clip((t-3.45)/1.15,0,1),clip((6.96-t)/.80,0,1))'
  v.append(textline('柳 荫 深 处',brush,119,centre,790,a,'fff5df',1))
  v.append(textline('河南科技大学附属小学   ·   三维复原影像',serif,46,centre,988,a,'f0ecd9',1))
  v.append(textline('取材于公开影像，部分空间按照片推演',serif,34,centre,1087,a,'c4cebf',1))
 return v
def filters(r):
 s=r['src']
 if s.startswith('main'):
  v=['format=yuv420p10le']
 else:
  rgb=s!='weather' and s!='water'
  v=['scale=3840:1920:flags=lanczos+accurate_rnd+full_chroma_int:in_range=full:out_range=tv:out_color_matrix=bt709'+('' if rgb else ':in_color_matrix=bt601'),'format=yuv420p10le']
 # Preserve the toe and shoulder of the AgX render. The 2K material takes a
 # mild local contrast lift after the denoiser. Avoid enlarging foliage edges.
 if s in ('rise','cross','coda'):
  v+=['unsharp=5:5:0.29:3:3:0.0']
 if r['id']=='crane':v+=['fade=t=in:st=0:d=1.12:color=0x060907']
 v+=titles(r['id'])
 return ','.join(v)
def inp(r):
 p,base=source(r)
 z=['ffmpeg','-nostdin','-v','error','-hide_banner','-y','-filter_threads','5','-threads','5']
 if base:return z+['-ss',f"{(r['a']-base)/24:.8f}",'-i',str(p)]
 return z+['-framerate','24','-start_number',str(r['a']),'-i',str(p)]
def count(p):
 return int(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(p)]).strip())
def render(r):
 dst=final(r);tmp=dst.with_suffix('.draft.mp4')
 st=time.time()
 v=filters(r)
 cmd=inp(r)+['-an','-sn','-frames:v',str(r['n']),'-vf',v,'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-pix_fmt','yuv420p10le','-c:v','libx265','-preset','fast','-crf','16.3','-x265-params','pools=24:frame-threads=4:log-level=error:vbv-maxrate=50000:vbv-bufsize=66000:keyint=48:scenecut=0:repeat-headers=1','-tag:v','hvc1','-video_track_timescale','24000',str(tmp)]
 with dst.with_suffix('.log').open('w') as file:
  print(shlex.join(cmd),file=file,flush=True)
  sp.run(cmd,check=True,stdout=file,stderr=sp.STDOUT)
 n=count(tmp)
 if n!=r['n']:raise ValueError('duration '+str((r,n)))
 tmp.replace(dst)
 say(f"{r['id']} {n} frames {dst.stat().st_size/1e6:.1f}MB {n/(time.time()-st):.2f}fps {sum(x['n'] for x in seq if final(x).is_file())}/4092")
def deliver(only):
 beat=time.time()
 while True:
  more=False
  for o in seq:
   if only and o['id'] not in only:continue
   if final(o).exists():continue
   more=True
   if not available(o):continue
   with open(prod/(o['id']+'.lock'),'a+') as lock:
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:continue
    if not final(o).exists():render(o)
  if not more:return
  if time.time()-beat>1300:
   say('awaiting '+','.join(o['id'] for o in seq if not final(o).exists()))
   beat=time.time()
  time.sleep(21)
if __name__=='__main__':
 (prod/'segments.json').write_text(json.dumps(seq,ensure_ascii=False,indent=1))
 if sys.argv[1]=='run':deliver(sys.argv[2:])
 if sys.argv[1]=='check':
  print([(o['id'],o['n']) for o in seq if not final(o).exists()])
 if sys.argv[1]=='screen':
  for tag,t in [('approach',3.2),('stairs',.41),('axis',2.2),('passage',2.7),('lodging',1.1)]:
   o=next(x for x in seq if x['id']==tag)
   v=filters(o)+",select='eq(n,"+str(int(t*24))+")',scale=1280:640:flags=lanczos"
   if available(o) or tag=='approach':
    sp.run(inp(o)+['-an','-vf',v,'-frames:v','1','-q:v','2',str(prod/(tag+'.jpg'))],check=True)
