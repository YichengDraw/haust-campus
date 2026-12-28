"""Create the approved 10.5-second lead-in to the sunny campus cut."""
from pathlib import Path
import json,subprocess
import numpy as np
from scipy.io import wavfile
from scipy import signal
root=Path(__file__).resolve().parent
dst=root/'selected'
dst.mkdir(exist_ok=True)
fs,data=wavfile.read(root/'weather.wav')
assert fs==48000 and data.shape==(1536000,2)
data=data.astype(float)/2**31
frame_numbers=list(range(25,277))
(dst/'frames.json').write_text(json.dumps(frame_numbers))
(dst/'frames.txt').write_text(''.join(f'{i:06d}.jpg\n' for i in frame_numbers))
ranges=[('gate',25,96),('willow',97,204),('impact',205,276)]
step=fs//24
y=data[(frame_numbers[0]-1)*step:frame_numbers[-1]*step].copy()
assert y.shape==(504000,2)
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
t=np.arange(len(y))/fs
# Crossfade rain into drier late-morning leaves; use independent parts of
# the air bed. Keep the water impacts aligned with the original geometry.
u=smooth((t-9.54)/.94)
start=int(9.54*fs)
dry=np.zeros_like(y)
n=len(y)-start
dry[start:]=data[int(2.61*fs):int(2.61*fs)+n,::-1]*1.27
rng=np.random.default_rng(65342)
air=signal.sosfilt(signal.butter(2,[560,3470],fs=fs,btype='bandpass',output='sos'),rng.normal(size=(n,2)),axis=0)
dry[start:]+=air*(.014+.007*np.sin(np.linspace(-1.41,4.71,n)))[:,None]
# One distant short unsampled bird call to carry across the cut.
q=np.arange(round(fs*.138))/fs
z=q/q[-1]
phase=np.cumsum(2*np.pi*2530*(1+.182*np.sin(np.pi*z)-.204*z+.017*np.sin(229*q))/fs)
call=np.sin(np.pi*z)**1.71*(np.sin(phase)+.115*np.sin(2*phase))*.024
k=int(fs*10.185)
dry[k:k+len(call),0]+=call
dry[k+9:k+9+len(call),1]+=call*.7
y=y*np.cos(u[:,None]*np.pi/2)+dry*np.sin(u[:,None]*np.pi/2)
y*=smooth(t/.145)[:,None]*smooth((10.5-t)/.074)[:,None]
def measure(path):
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-af','loudnorm=print_format=json','-f','null','-'],capture_output=True,text=True,check=True).stderr
    result=json.loads(r[r.rindex('{'):r.rindex('}')+1])
    return {k:float(result[k]) for k in ('input_i','input_tp','input_lra')}
raw=root/'short_float.wav'
wavfile.write(raw,fs,y.astype('float32'))
a=measure(raw)
gain=min(-20-a['input_i'],-2.1-a['input_tp'])
out=dst/'selected.wav'
subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(raw),'-af',f'volume={gain}dB','-c:a','pcm_s24le','-ar','48000',str(out)],check=True)
stats=measure(out)
stats.update(fps=24,frames=len(frame_numbers),seconds=len(y)/fs,samplerate=fs,samples=len(y),channels=2,frame_ranges_inclusive=ranges,
             source='tmp/cinema/weather/sequence/%06d.jpg',final_transition=[9.54,10.48])
print(stats)
(dst/'selected.json').write_text(json.dumps(stats,indent=2))
