"""Original procedural location sound for the eight-shot, 24fps weather reel.
No samples, music, microphones or external audio sources.
"""
from pathlib import Path
from subprocess import run
import numpy as np
from scipy import signal, interpolate
from scipy.io import wavfile
import argparse, json, sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(__file__).parent.parent))
from story import frames

parser=argparse.ArgumentParser()
parser.add_argument('--lufs',type=float,default=-20.)
parser.add_argument('--name',default='weather')
a=parser.parse_args()

SR=48000
timeline=frames()
N=len(timeline)*(SR//24)
D=N/SR
T=np.arange(N)/SR
rng=np.random.default_rng(26720)
pi=np.pi
uniform=rng.uniform

def noise(n):
    return rng.normal(size=n)
def unit(x):
    return x/np.sqrt(np.mean(x*x)+1e-18)
def band(x,lo,hi,order=2):
    if lo<=0:kind='lowpass';cut=hi
    elif hi>=SR/2:kind='highpass';cut=lo
    else:kind='bandpass';cut=(lo,hi)
    sos=signal.butter(order,cut,btype=kind,fs=SR,output='sos')
    return signal.sosfilt(sos,x,axis=0)
def slow(tick,amount):
    x=np.arange(-tick,D+tick*2,tick)
    v=interpolate.PchipInterpolator(x,uniform(1-amount,1+amount,len(x)))
    return v(T)
def curve(nodes):
    t,g=zip(*nodes)
    return interpolate.PchipInterpolator(t,g,extrapolate=True)(T)
def stereo(lo,hi,width=.8,texture=.0):
    # Independent diffuse and coherent components.
    a=unit(band(noise(N),lo,hi));b=unit(band(noise(N),lo,hi))
    if texture:
        a*=slow(.29,texture)
        b*=slow(.32,texture)
    return np.column_stack([a+b*width,a-b*width])/np.sqrt(1.+width**2)
def mod(x,amp):
    return x*amp[:,None]
def point(dest,t,x,amp,pan):
    # Equal-power panning with a small interaural lag.
    p=np.clip(pan,-1.,1.)
    for ch,sign in [(0,-1),(1,1)]:
        at=int(round(t*SR+max(0,-sign*p)*25))
        j0,j1=max(at,0),min(at+len(x),len(dest))
        if j1>j0:dest[j0:j1,ch]+=x[j0-at:j1-at]*(amp*np.sqrt(1.+sign*p))
def reflect(x,tail=.50,level=.155):
    y=np.zeros_like(x)
    for ch in range(2):
        t=np.arange(round(tail*SR))/SR
        ir=band(noise(len(t)),170.,4200.)*np.exp(-6.71*t/tail)*np.minimum(1.,np.maximum(0.,(t-.016)/.024))
        ir/=np.linalg.norm(ir)+1e-8
        for lag,g in ((.027,.45),(.054,.32),(.078,.23),(.106,.16)):
            ir[round((lag+uniform(-.004,.004))*SR)]+=g
        y[:,ch]=signal.oaconvolve(.71*x[:,ch]+.29*x[:,1-ch],ir)[:N]
    return x+y*level

# Gate, wind passing the trees, distant traffic and winter morning air.
air_env=curve([(0,.39),(1.82,.74),(3.3,.63),(5.7,1.02),(8.4,1.),(8.62,.46),(11.4,.46),(11.7,.77),
    (14.73,.78),(15.17,.24),(18.86,.26),(19.42,.149),(22.16,.135),(22.62,.44),
    (24.81,.56),(26.25,.42),(27.1,.52),(29.43,.63),(31.31,.48),(32.,.41)])
air=mod(.36*stereo(43,122,.34)+.47*stereo(115,335,.49)+.23*stereo(284,892,.73)+.094*stereo(828,2630,.76),
        air_env*slow(1.07,.29))
rustle_env=curve([(0,.1),(2.4,.26),(3.8,.32),(4.53,.55),(6.12,.47),(8.36,.47),(8.71,.13),
        (12.7,.093),(14.7,.16),(15.22,.004),(22.19,.004),(22.6,.044),(24.93,.082),(26.5,.055),(29.2,.028),(32.,.01)])
trees=mod(.40*stereo(620,2120,.85,.55)+.22*stereo(1780,4810,.84,.43)+.077*stereo(4900,11500,.9,.61),rustle_env*slow(.53,.52))
# Remote pass on the opposite side of the street. Low, with a subtle lateral sweep.
t=T-1.16
vehicle=band(noise(N),65,319)+.24*band(noise(N),503,1900)
p=np.tanh(t*.74)*.59
road=.09*mod(np.column_stack([vehicle*(1-p),vehicle*(1+p)]),np.exp(-(t/1.45)**2))/np.std(vehicle)
room=mod(.075*stereo(77,189,.39)+.083*stereo(178,459,.52)+.031*stereo(611,1786,.38),
         curve([(0.,0.),(14.75,0.),(15.14,1.),(18.69,.92),(19.38,1.),(22.10,.98),(22.48,0.),(32.,0.)]))

# A couple of distant short contact calls in the damp courtyard.
birds=np.zeros_like(air)
for t,d,f,pan in [(1.38,.127,3120,-.46),(1.695,.086,3290,-.48),(23.73,.14,2700,.55)]:
    q=np.arange(round(d*SR))/SR
    u=q/d
    f0=f*(.86+.27*np.sin((u+.03)*pi)-.17*u+.014*np.sin(q*358.))
    ph=2*pi*np.cumsum(f0)/SR
    call=np.sin(pi*u)**1.8*(np.sin(ph)+.13*np.sin(ph*2.)+.028*noise(len(u)))
    point(birds,t,call,.168 if t<4 else .056,pan)
birds=reflect(birds,.72,.53)

# Rain strikes a large number of small leaves, paving joints and hard surfaces.
# First synthesize many independent miniature responses as a reusable bank.
def drop(base,kind):
    span={'pool':.069,'leaf':.052,'stone':.035,'glass':.042,'fine':.016}[kind]
    t=np.arange(int(span*SR))/SR
    dry=band(noise(len(t)),base*.4,min(17200.,base*3.1))
    dry=unit(dry)
    dur=uniform(.78,1.34)
    amp=(1.-np.exp(-t*18400.))
    if kind=='pool':
        # A short pressure spike followed by a chirping air cavity.
        go=np.maximum(0.,t-uniform(.0005,.0033))
        freq=base*uniform(.73,1.24)*(1.-.33*np.exp(-go*178.))
        chirp=np.sin(2*pi*np.cumsum(freq)/SR)*(1.-np.exp(-go*1850.))*np.exp(-go*uniform(253.,463.)/dur)
        x=.42*dry*np.exp(-t*791./dur)+.71*chirp+.15*dry*np.exp(-t*188./dur)
        x+=.26*unit(band(noise(len(t)),300.,900.))*np.exp(-t*196.)
    elif kind=='leaf':
        x=(dry*.38+.22*np.sin(2*pi*t*base))*np.exp(-t*414./dur)
        x+=.13*unit(band(noise(len(t)),610,1962))*np.exp(-t*119./dur)
    elif kind=='glass':
        x=.51*dry*np.exp(-t*705./dur)
        x+=.34*np.sin(2*pi*t*base)*np.exp(-t*466./dur)
        x+=.21*np.sin(2*pi*t*base*.417)*np.exp(-t*263./dur)
    elif kind=='fine':
        x=dry*.28*np.exp(-t*1091./dur)
    else:
        x=.43*dry*np.exp(-t*788./dur)+.19*np.sin(2*pi*t*base*.52)*np.exp(-t*404./dur)
    return x*amp
bank={}
for key,lo,hi in [('pool',940.,3360.),('stone',1870.,5250.),('leaf',1030.,3970.),('glass',1120.,3260.),('fine',3080.,6500.)]:
    bank[key]=[drop(uniform(lo,hi),key) for i in range(74)]
def tap(dest,key,at,amp,pan):
    point(dest,at,bank[key][rng.integers(len(bank[key]))],amp,pan)
def shower(dest,key,start,end,rate,level):
    n=rng.poisson((end-start)*rate)
    for t,g,p in zip(uniform(start,end,n),rng.lognormal(-.43,.59,n).clip(.2,2.5),uniform(-1.,1.,n)):
        tap(dest,key,t,g*level,p)

raincloud=curve([(0.,0.),(3.72,0.),(4.10,.97),(5.9,1.04),(7.84,.90),(8.75,1.13),
                 (10.7,1.07),(11.72,.89),(13.24,1.03),(14.88,.89),(15.10,.0),(32.,0.)])
wash=mod(.194*stereo(138,614,.62,.13)+.149*stereo(521,1810,.86,.10)+.109*stereo(1620,4710,.87,.09)+
         .052*stereo(4760,13600,.89,.091),slow(.62,.065))
rain=np.zeros_like(air)
shower(rain,'fine',3.46,19.26,1430,.56)
shower(rain,'stone',3.42,19.26,303,.60)
shower(rain,'pool',3.4,19.26,126,.53)
shower(rain,'leaf',3.64,8.51,318,.64)
shower(rain,'stone',11.5,15.05,184,.57)

# Resolve individual crown events near the lens on the court. This repeats
# the geometry seed, spacing and cycle used for the impact close-up.
def foreground(dest):
    shots=[v for v in timeline if v['case']=='impact']
    origin=np.array(shots[0]['origin'])
    generator=np.random.default_rng(72518)
    count=3150
    touchdown=generator.uniform(-6.,6.,(count,3))+origin
    generator.random(count)
    period=generator.uniform(.318,.514,count)
    offset=generator.random(count)
    picked=[]
    for cycle in range(1,11):
        sec=(cycle-offset)*period
        x=touchdown[:,0]+.11*np.sin(26*cycle+touchdown[:,1]*46)
        y=touchdown[:,1]+.13*np.cos(17*cycle+x*21)
        near=(sec>=0.)&(sec<len(shots)/24.)&(np.abs(x-origin[0])<2.0)&(y>origin[1])&(y<origin[1]+3.2)
        for i in np.flatnonzero(near):
            sh=shots[int(np.floor(sec[i]*24))]
            eye=np.array(sh['p']);f=np.array(sh['look'])-eye
            f/=np.linalg.norm(f)
            r=np.cross(f,[0.,0.,1.]);r/=np.linalg.norm(r)
            p=np.array([x[i],y[i],.018])-eye
            d=p@f
            if d<.65:continue
            pan=(p@r)*sh['lens']/(18.*d)
            if abs(pan)>1.:continue
            at=shots[0]['secs']+sec[i]+np.linalg.norm(p)/343.
            scale=.56+.246*np.sin(x[i]*21.38)
            vol=scale**2*uniform(.63,1.37)*2.48/(.29+d)
            if vol>.68:
                # The largest near impacts produce several secondary bubbles.
                q=np.arange(2940)/SR
                hz=uniform(676.,1420.)*(1-.27*np.exp(-q/.0061))
                pop=np.sin(2*pi*np.cumsum(hz)/SR)*(1-np.exp(-q/.00052))*np.exp(-q/.0058)
                point(dest,at+.002,pop,vol*.68,pan*.92)
            tap(dest,'pool',at,vol*1.12,pan*.91)
            for j in range(3):
                tap(dest,'fine',at+uniform(.013,.057),vol*uniform(.14,.39),pan*.92)
            picked.append([round(at,5),round(pan,3),round(vol,4)])
    (HERE/'nearby.json').write_text(json.dumps(sorted(picked),ensure_ascii=False))
    return len(picked)
close=np.zeros_like(air)
total=foreground(close)
print('Crown events',total)
open_rain=mod(reflect(rain+wash,.42,.27),raincloud)
close=reflect(close,.40,.19)
drips=np.zeros_like(air)
for t,p in [(4.531,.46),(4.91,-.46),(5.812,-.66),(6.693,.91),(6.86,.84),(7.38,-.13),
            (8.14,.58),(8.795,-.38),(9.219,.56),(10.115,-.36),(10.23,-.43),
            (10.859,.51),(11.094,-.83),(12.716,.56),(13.671,-.75),(14.48,.16)]:
    q=np.arange(3570)/SR
    f=uniform(660.,1430.)*(1.-.46*np.exp(-q/.0037))
    env=(1.-np.exp(-q/.00026))*np.exp(-q/.0073)
    water=env*(np.sin(2*pi*np.cumsum(f)/SR)+.51*unit(band(noise(len(q)),1700.,5520.)))
    point(drips,t,water,uniform(.64,1.03),p)
    tap(drips,'fine',t+.033,1.39,p*.98)
close+=reflect(drips,.47,.28)

# Behind the closed glass, suppress treble, reduce width and retain the
# short taps hitting the pane itself. Leave just room tone after the cut.
pane=np.zeros_like(air)
shower(pane,'glass',14.94,18.99,27,.70)
shower(pane,'fine',15.0,18.99,178,.29)
behind=band(rain+wash,82.,1320.,2)
behind=.65*behind+.35*behind.mean(axis=1,keepdims=True)
indoor=reflect(.49*behind+.36*band(pane,190.,4440.),.36,.21)
window_gain=curve([(0.,0.),(14.81,0.),(15.08,.95),(16.75,1.08),(18.83,.96),(19.03,.19),(19.34,0.),(32.,0.)])
inside=mod(indoor,window_gain)

# Winter gusts over the bare branches, occasional soft flakes shaking loose.
winter=np.zeros_like(air)
for t,pan,strength in [(22.68,-.71,.092),(24.19,.68,.107),(25.72,.09,.044)]:
    q=np.arange(SR//3)/SR
    sigh=unit(band(noise(len(q)),880.,4204.))*(1.-np.exp(-q*76.))*np.exp(-q*14.)
    point(winter,t,sigh,strength,pan)
    for k in range(23):tap(winter,'leaf',t+uniform(0.,.27),uniform(.012,.065),pan+uniform(-.18,.18))

# A changing broad-band resonance in the wind, most audible high over the roofs.
# Keep it quiet and inharmonic, with no fixed pitched component.
gust=stereo(142.,287.,.42,.31)
g=curve([(0.,.017),(1.1,.028),(3.72,.011),(4.38,0.),(22.12,0.),(22.77,.014),
         (24.6,.04),(26.28,.012),(27.11,.048),(28.6,.016),(30.18,.061),(32.,.0)])
gust=mod(gust,g*slow(.86,.51))
out=air*.507+trees*.69+room*.66+road+birds*.784+open_rain+close+inside+winter*.64+gust
out=band(out,36.,17800.,2)
edge=curve([(0.,0.),(.36,1.),(30.65,1.),(32.,0.)])
out=mod(out,edge)
# Shape only the highest transients, then apply a single loudness gain.
out=3.29*np.tanh(out/3.29)
assert out.shape==(1536000,2) and np.isfinite(out).all()
wavfile.write(HERE/'mix_float.wav',SR,out.astype('float32'))
def measure(file):
    f=run(['ffmpeg','-hide_banner','-nostats','-i',str(file),'-af','loudnorm=print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
    data=json.loads(f.stderr[f.stderr.rindex('{'):f.stderr.rindex('}')+1])
    return {key:float(data[key]) for key in ('input_i','input_tp','input_lra')}
stats=measure(HERE/'mix_float.wav')
gain=min(a.lufs-stats['input_i'],-2.1-stats['input_tp'])
wav=HERE/(a.name+'.wav')
run(['ffmpeg','-loglevel','error','-y','-i',str(HERE/'mix_float.wav'),'-af',f'volume={gain}dB','-c:a','pcm_s24le','-ar','48000',str(wav)],check=True)
audit=measure(wav)
levels=[]
for shot in sorted({s['shot'] for s in timeline}):
    ids=[v['frame'] for v in timeline if v['shot']==shot]
    y=out[(ids[0]-1)*2000:ids[-1]*2000]
    levels.append([shot,round(float(20*np.log10(np.std(y)))+gain,2),round(float(np.corrcoef(y.T)[0,1]),3)])
audit.update(gain_db=gain,crowns=total,levels_dbfs_correlation=levels,frames=N,rate=SR,seconds=D)
print(json.dumps(audit,indent=2))
(HERE/(a.name+'.json')).write_text(json.dumps(audit,indent=2))
