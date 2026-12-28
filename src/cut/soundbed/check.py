"""One fixed-gain trim and a fresh EBU R128 measurement on the 24-bit file."""
import re, subprocess, json
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile

def measure(w):
    result=subprocess.run(['ffmpeg','-hide_banner','-nostdin','-i',str(w),'-af','ebur128=peak=true:framelog=verbose','-f','null','-'],capture_output=True,text=True,check=True)
    summary=result.stderr.split('Summary:')[-1]
    def value(label):return float(re.search(label+r':\s*([.0-9+-]+)',summary).group(1))
    return dict(LUFS=value('I'),LRA_LU=value('LRA'),dBTP=value('Peak'))
def db(x):return round(float(20*np.log10(x+1e-12)),2)
def metrics(y):
    v=y.astype('d')
    return dict(rms_dbfs=db(np.sqrt(np.mean(v*v))),sample_peak_dbfs=db(abs(v).max()),LR=round(float(np.corrcoef(v.T)[0,1]),3))
raw=measure('base.wav')
gain=round(-32-raw['LUFS'],2)
final=Path('campus_bed_48k.wav')
temp=Path('campus_bed_tmp.wav')
subprocess.run(['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-y','-i','base.wav','-af',f'volume={gain}dB','-c:a','pcm_s24le',str(temp)],check=True)
actual=measure(temp)
sr,x=wavfile.read(temp)
assert sr==48000 and x.shape==(8184000,2)
x=x.astype('f')/(2.0**31)
assert np.isfinite(x).all() and abs(x).max()<1 and abs(actual['LUFS']+32)<.25
result=dict(file=str(final),seconds=len(x)/sr,rate=sr,format='pcm_s24le',channels=2,frames=len(x),pre=raw,static_gain_db=gain,master=actual,**metrics(x),dc_dbfs=db(abs(np.mean(x,axis=0,dtype='d')).max()))
boundaries=[0,18,24,33,36.25,60.5,70.25,87,90.75,118.25,136.25,146.75,158.75,170.5]
sample=lambda start,end:x[round(start*sr):round(end*sr)]
result['sections']=[dict(start=s,end=e,**metrics(sample(s,e))) for s,e in zip(boundaries,boundaries[1:])]
windows=[(2,4.2),(12.9,16.3),(18.1,23.65),(26.47,32.0),(36.36,38.9),(54,55.8),(70.3,71.8),(75.42,77.0),(79.3,80.7),(88,89.1),(104.1,105.4),(116.05,117),(138,139),(155.7,156.9),(160.6,162.5),(165.9,169.7)]
clips=[]
for s,e in windows:
    a=sample(s,e).copy()
    window=np.sin(np.linspace(0,np.pi/2,round(.035*sr)))[:,None]**2
    a[:len(window)]*=window
    a[-len(window):]*=window[::-1]
    clips.append(a)
stitch=signal.resample_poly(np.concatenate(clips,axis=0),1,2,axis=0)
boost=10**(-1/20)/abs(stitch).max()
wavfile.write('ear.wav',sr//2,np.rint(32767*boost*stitch).astype('i2'))
result['qa_only']={'windows':windows,'boost_db':db(boost)}
temp.replace(final)
Path('report.json').write_text(json.dumps(result,indent=2)+'\n')
print({k:v for k,v in result.items() if k not in ['sections','qa_only']})
