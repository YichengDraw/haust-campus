"""Build a frame-locked two-view H.264 stream and volume ledger from water results."""
import subprocess as sp,sys,json,csv,datetime,time
from pathlib import Path
from statistics import median
import cv2
base=Path('tmp/liquid')
output=base/'micro';output.mkdir(parents=True,exist_ok=True)
def build(key):
 begin=0 if key=='art' else 246
 results=[]
 data=[]
 sources=[]
 end='frames' if key=='art' else 'labfilm'
 for variant,dirname,name in [('25','production','frames'),('14','edition2',end)]:
  root=base/dirname
  src=root/name
  log=json.loads((root/(key+variant)/'frames.json').read_text())
  assert len(log)==84
  for j,r in enumerate(log):
   x=r['statistics']
   assert x[1]+x[3]+x[4]==x[2] and not max(x[17:19]) and j==r['frame'] and x[1]==r['count']
   v=x[16]*1e6
   data.append([key,variant,j+1,j/24,x[0],int(x[1]),x[2]*v,x[1]*v,x[3]*v,x[4]*v,int(x[2]),int(x[3]),int(x[4]),v,x[9],x[10],x[11]])
  results.append([round(r['rate']*60*1000,3) for r in log])
  sources.append(src)
 with (output/(key+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['水槽','网格编号','帧号','展示入点_s','求解时刻_s','在域粒子数','累计入流_mL','域内水_mL','累计排出_mL','累计逸出_mL','入流粒子数','已排出粒子数','已逸出粒子数','单粒子体积_mL','投影前散度','投影后散度','CFL']);w.writerows(data)
 assert results[0]==results[1]
 frames={}
 for i in range(84):
  for j,variant in enumerate(['25','14']):
   frames.setdefault(variant,[]).append([round(x,3) for x in data[i+84*j][5:10]])
 (output/(key+'.json')).write_text(json.dumps({'series':frames,'flow':results[0][0]},ensure_ascii=False,separators=(',',':')))
 print(datetime.datetime.now(),key,'averages',results[0][0],'L/min at 18°C','counts close in both solves',flush=True)
 want=[src/f'w{n:04d}.jpg' for n in range(begin,begin+84) for src in sources]
 while not all(f.exists() for f in want):
  if key!='lab' or not any(sp.call(['tmux','has-session','-t',f'=fxPorcelain{i}'],stderr=sp.DEVNULL)==0 for i in range(6)):
   raise RuntimeError(('incomplete',list(map(str,[f for f in want if not f.exists()]))[:4]))
  time.sleep(16)
 cmd=['ffmpeg','-v','error','-hide_banner','-y','-nostdin']
 for src in sources:cmd+=['-threads','4','-framerate','24','-start_number',str(begin),'-i',str(src/'w%04d.jpg')]
 fn=output/(key+'.tmp.mp4')
 scale='scale=1920:960:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p'
 cmd+=['-filter_complex_threads','8','-filter_complex','[0:v]'+scale+'[a];[1:v]'+scale+'[b];[a][b]vstack=inputs=2[v]','-map','[v]','-an','-frames:v','84','-threads','16','-c:v','libx264','-crf','14','-preset','fast','-tune','film','-bf','0','-g','6','-color_trc','bt709','-colorspace','bt709','-color_primaries','bt709','-movflags','faststart',str(fn)]
 sp.run(cmd,check=True)
 cap=cv2.VideoCapture(str(fn))
 values=[]
 while True:
  ok,img=cap.read()
  if not ok:break
  assert img.shape==(1920,1920,3)
  avg=[round(float(cv2.mean(cv2.cvtColor(img[j*960:(j+1)*960],cv2.COLOR_BGR2GRAY))[0]),3) for j in (0,1)]
  assert all(12<v<247 for v in avg)
  values.append(avg)
  if len(values) in (11,43,58,80):
   cv2.imwrite(str(output/(key+str(len(values))+'.jpg')),cv2.resize(img,(720,720),interpolation=cv2.INTER_AREA))
 cap.release()
 assert len(values)==84,len(values)
 print(datetime.datetime.now(),key,len(values),len(want),max([abs(x[c]-y[c]) for x,y in zip(values,values[1:]) for c in (0,1)]),fn.stat().st_size,flush=True)
 (output/(key+'.luma')).write_text(json.dumps(values))
 fn.replace(output/(key+'.mp4'))
for k in sys.argv[1:]:build(k)
