"""Cut-list conform. Encode a full-size ten-bit master and an AVC viewing copy."""
from edit import *
import argparse
chapters=[(0,'西苑上空'),(33,'走过球场'),(60.5,'走进教室'),(90.75,'楼梯转角'),(111,'水的去向'),(136.25,'雨来'),(146.75,'晚琴')]
fps=24
def ff(*args):
 s=time.time()
 p=['ffmpeg','-loglevel','warning','-y','-nostdin','-hide_banner',*map(str,args)]
 sp.run(p,check=True)
 say('wrote '+str(args[-1])+' in %.1fs'%(time.time()-s))
def lengths(rows):
 z=sum(r['n'] for r in rows)
 return z,z/fps
def conform(rows,folder,proof=False):
 total,dur=lengths(rows)
 folder.mkdir(parents=True,exist_ok=True)
 m=folder/'chapters.ffmeta'
 txt=[';FFMETADATA1','title=河南科技大学附属小学','album=河南科技大学附属小学','artist=洛阳 · 三维校园影像','comment=取材于公开影像，部分空间按照片推演。']
 for (start,c),(stop,_) in zip(chapters,chapters[1:]+[(dur,'')]):
  if start>=dur:break
  txt+=['[CHAPTER]','TIMEBASE=1/24000',f'START={int(start*24000)}',f'END={int(min(dur,stop)*24000)}','title='+c]
 m.write_text('\n'.join(txt)+'\n')
 listing=folder/'final.ffconcat'
 lines=['ffconcat version 1.0']
 tm=0
 for q in rows:
  f=final(q).resolve()
  assert f.exists(),f
  assert count(f)==q['n'],(f,count(f),q['n'])
  end=tm+q['n']
  us=round(end*1000000/fps)-round(tm*1000000/fps)
  lines += ["file '"+str(f)+"'",f'duration {us/1e6:.6f}']
  tm=end
 assert proof or tm==4092
 listing.write_text('\n'.join(lines)+'\n')
 dst=folder/'master.mp4';tmp=dst.with_suffix('.building.mp4')
 mux=['-map','0:v:0','-map','1:a:0','-map_metadata','2','-map_chapters','2','-c:v','copy','-tag:v','hvc1','-video_track_timescale','24000','-c:a','aac','-b:a','320k','-ar','48000','-disposition:a:0','default','-movflags','+faststart','-t',str(dur)]
 ff('-f','concat','-safe','0','-i',listing,'-i',d/'mix.wav','-i',m,*mux,tmp)
 assert count(tmp)==total
 tmp.replace(dst)
 return dst
def proxy(master,dur):
 p=master.with_name('film.mp4')
 tmp=p.with_suffix('.building.mp4')
 ff('-threads','12','-filter_threads','6','-i',master,'-map','0:v:0','-map','0:a:0','-map_chapters','0','-vf','scale=1920:960:flags=lanczos+accurate_rnd:in_color_matrix=bt709:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','24','-preset','fast','-crf','16.8','-maxrate','21500k','-bufsize','30000k','-profile:v','high','-level','4.1','-g','48','-force_key_frames',','.join(str(t) for t,k in chapters if t<dur),'-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-video_track_timescale','24000','-c:a','copy','-movflags','+faststart',tmp)
 assert count(tmp)==round(dur*fps)
 tmp.replace(p)
 return p
def verify(p,frames,full=True):
 report=json.loads(sp.check_output(['ffprobe','-v','error','-show_chapters','-show_streams','-of','json',str(p)]))
 v,a=report['streams'][:2]
 assert a['codec_name']=='aac'
 assert int(v['nb_frames'])==frames
 assert abs(float(a['duration'])-frames/24)<.022
 assert len(report['chapters'])==sum(t<frames/24 for t,s in chapters)
 data=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts,dts','-of','json',str(p)]))['packets']
 report['timestamps']={'frames':len(data),'maxDeviation':max(abs(v-j*1000) for j,v in enumerate(sorted(x['pts'] for x in data))),'monoDts':all(a['dts']<b['dts'] for a,b in zip(data,data[1:]))}
 assert report['timestamps']['maxDeviation']<2 and report['timestamps']['monoDts'],report['timestamps']
 if full:
  sp.run(['ffmpeg','-v','error','-xerror','-nostdin','-threads','16','-i',str(p),'-map','0:v:0','-map','0:a:0','-f','null','-'],check=True)
  report['decoded']=True
 p.with_suffix('.qc.json').write_text(json.dumps(report,ensure_ascii=False,indent=1))
 say(f"{p.stem} {v['codec_tag_string']} {v['width']}×{v['height']} {frames} frames {a['duration']}s {round(p.stat().st_size/1e6,2)}MB {report['timestamps']}")
def main():
 parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['run','proof','go','check','both']);parser.add_argument('--force',action='store_true');args=parser.parse_args()
 proof=args.mode=='proof'
 folder=d/('proof' if proof else '')
 rows=seq
 if proof:
  rows=[r for r in rows if final(r).is_file()][:9]
  if not rows:raise ValueError('no sources ready')
 if args.mode=='run':
  def missing():
   return [r['id'] for r in seq if not final(r).is_file()]+[k+' upgrade' for k in ['entry','stairs','landing'] if not (prod/(k+'.upgrade')).exists()]
  log=time.time()-2000
  while missing():
   if time.time()-log>1240:say('waiting on '+', '.join(missing()));log=time.time()
   time.sleep(20)
 total,dur=lengths(rows)
 if args.mode not in ['check','both']:
  master=conform(rows,folder,proof)
  verify(master,total,False)
  p=proxy(master,dur)
  verify(p,total,True)
  verify(master,total,True)
 elif args.mode=='both':
  for path in [folder/'master.mp4',folder/'film.mp4']:verify(path,total,True)
 else:print(','.join(r['id'] for r in seq if not final(r).exists()))
if __name__=='__main__':main()

