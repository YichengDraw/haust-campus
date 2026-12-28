"""48 kHz stereo mix. Durations and offsets in whole samples, 2,000 per film frame."""
from pathlib import Path
import subprocess as sp,sys,json,math
d=Path('output/delivery/cut')
c=Path('tmp/cinema/weather/ambience')
tracks=[next(Path('score').glob('music*.wav')),d/'soundbed/campus_bed_48k.wav',c/'water/water.wav',c/'selected/selected.wav']
ed={s['id']:s for s in json.loads(Path('cut/edit.json').read_text())}
first=lambda k:2000*ed[k]['offset']
db=['-i']
args=['ffmpeg','-y','-v','error','-nostdin']
for t in tracks:args+=['-i',str(t)]
# Mix at original sample rate, retaining the original recording and the two
# conformed water cues in a separate source folder.
fx=f"""
[0:a]atrim=end_sample=8184000,volume=0dB[m];
[1:a]atrim=end_sample=8184000,highpass=f=54,volume=-4.6dB[room];
[2:a]asplit=2[la][ar];
[la]atrim=start_sample=492000:end_sample=660000,asetpts=N/SR/TB,afade=t=in:ns=1344,afade=t=out:ss=161760:ns=6240,volume=-10.6dB,adelay={first('basin')}S:all=1[lab];
[ar]atrim=end_sample=492000,asetpts=N/SR/TB,afade=t=in:ns=960,afade=t=out:ss=485760:ns=6240,volume=-9.8dB,adelay={first('wash')}S:all=1[cup];
[3:a]atrim=end_sample=504000,afade=t=in:ns=4224,volume=-9.6dB,adelay={first('weather')}S:all=1[weather];
[m][room][lab][cup][weather]amix=inputs=5:duration=first:normalize=0,afade=t=out:ss=8148000:ns=36000,aresample=48000[a]"""
sp.run(args+['-filter_complex',fx,'-map','[a]','-c:a','pcm_f32le',str(d/'premix.wav')],check=True)
def meter(p):
 s=sp.run(['ffmpeg','-hide_banner','-nostats','-i',str(p),'-af','loudnorm=I=-16.5:LRA=13:TP=-1.5:print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
 a=json.loads(s.stderr[s.stderr.rindex('{'):]);print(p,a['input_i'],a['input_tp'],a['input_lra'])
 return a
r=meter(d/'premix.wav')
gain=min(-16.4-float(r['input_i']),-1.36-float(r['input_tp']))
sp.run(['ffmpeg','-y','-v','error','-i',str(d/'premix.wav'),'-af',f'volume={gain}dB','-c:a','pcm_s24le',str(d/'mix.wav')],check=True)
out=meter(d/'mix.wav')
(d/'mix.json').write_text(json.dumps(dict(gain=gain,filter=fx,master=out),indent=2))
sp.run(['ffmpeg','-v','error','-i',str(d/'mix.wav'),'-ac','1','-ar','24000','-y',str(d/'ref.wav')],check=True)
