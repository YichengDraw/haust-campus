"""Procedural stereo sink, enamel cup, overflow and slosh, driven by 24 Hz fluid ledgers."""
from pathlib import Path
from subprocess import run
import json
import numpy as np
from scipy import signal, ndimage
from scipy.io import wavfile
root=Path(__file__).resolve().parent
data=json.loads((root/'events.json').read_text())
fs=48000
step=fs//24
N=len(data)*step
dt=1./fs
pi=np.pi
gen=np.random.default_rng(2026122617)
U=gen.uniform
def noise(n):return gen.standard_normal(n)
def unit(y):return y/max(np.std(y),1.e-12)
def colour(y,lo,hi):return signal.sosfilt(signal.butter(2,[lo,hi],fs=fs,output='sos',btype='bandpass'),y,axis=0)
def band(n,lo,hi):return unit(colour(noise(n),lo,hi))
def stereo(y,p):
    return np.column_stack((y*np.sqrt(1-p),y*np.sqrt(1+p)))
def point(y,where,s,pan):
    for ch,sign in [(0,-1),(1,1)]:
        a=int(where+max(0,-sign*pan)*24)
        b=min(len(y),a+len(s))
        if b>a:y[a:b,ch]+=s[:b-a]*np.sqrt(1+sign*pan)
def ramp(x):
    x=np.clip(x,0.,1.)
    return x*x*(3-2*x)
def drift(n,scale,v):
    h=round(scale*fs)
    t=np.arange(-h,n+h,h)
    return np.interp(np.arange(n),t,U(1-v,1+v,len(t)))
def room(y,decay):
    result=y.copy()
    for ch in range(2):
        t=np.arange(int(fs*decay))*dt
        ir=band(len(t),180,5250)*np.exp(-6.9*t/decay)*ramp((t-.006)/.014)
        ir/=np.linalg.norm(ir)
        for lag,amp in ((.007,.72),(.012,.6),(.019,.54),(.032,.38),(.048,.24)):
            ir[int(fs*(lag+U(-.0015,.0015)))]+=amp
        result[:,ch]+=.172*signal.oaconvolve(ir,.7*y[:,ch]+.3*y[:,1-ch])[:len(y)]
    return result
def rattle(dst,at,gain,pan,kind):
    # Very short mechanical pressure and spring responses of the valve.
    t=np.arange(round(.158*fs))*dt
    modes=[(319,25),(945,47),(1423,74),(2871,92),(5118,127)] if kind=='metal' else [(219,37),(682,52),(1910,66),(3853,93)]
    s=.48*band(len(t),630,11500)*np.exp(-t*510)
    for k,(f,bw) in enumerate(modes):
        s+=np.sin(2*pi*f*t)*np.exp(-t*bw)*(.47/(k+1)**.48)
    point(dst,round(at*fs),s*gain,pan)
def body(src,modes):
    # Excite damped modes of the basin with stochastic impacts.
    y=0
    for f,q,amp in modes:
        a,b=signal.iirpeak(f,q,fs=fs)
        y=y+signal.lfilter(a,b,src,axis=0)*amp
    return y
def bubbles(dst,env,size,speed,pan,width,level,rho,sigma):
    # Randomly entrained bubbles. Their free oscillation depends on radius,
    # local water properties and atmospheric pressure. Radii in millimetres.
    n=len(env)
    dense=max(.01,float(env.max()))
    candidates=gen.integers(0,n,size=gen.poisson(n*dt*speed*dense))
    idx=candidates[U(0,dense,len(candidates))<env[candidates]]
    for i in idx:
        r=np.clip(gen.lognormal(np.log(size),.49),.265,5.9)*.001
        f0=np.sqrt((3*1.39*101325+(3*1.39-1)*2*sigma/r)/rho)/(2*pi*r)
        tau=U(.001,.0028)*(r/.001)**.68
        t=np.arange(int(5.5*tau*fs))*dt
        # Positive chirp as a freshly pinched cavity relaxes.
        eta=U(.08,.46)
        ph=2*pi*f0*(t-eta*tau*(1-np.exp(-t/tau)))
        s=np.sin(ph)*np.exp(-t/tau)*(1-np.exp(-t*14300))
        s+=.28*noise(len(t))*np.exp(-3.9*t/tau)
        s*=level*(r/.001)**.23*U(.42,1.45)*(.38+.62*env[i]**.6)
        point(dst,i,s,np.clip(pan+U(-width,width),-.9,.9))
    return len(idx)
def layer(dst,env,spec,pan,width):
    n=len(env)
    a=sum(g*band(n,l,h) for l,h,g in spec)
    z=band(n,650,7100)
    dst+=stereo(a*env*drift(n,.051,.19)*drift(n,.18,.21),pan)
    dst+=np.column_stack((z,-z))*(width*env)[:,None]
def render(scene):
    folder=scene[0]['folder']
    n=len(scene)*step
    t=np.arange(n)*dt
    pos=np.arange(len(scene))/24
    def v(name):return np.array([a[name] for a in scene])
    def env(d,width=.67):
        return np.interp(t,pos,ndimage.gaussian_filter1d(d,width,mode='nearest'))
    def rate(nm):return 24*np.gradient(v(nm))
    def flux(d,ref):return np.clip(env(d)/ref,0,1.42)**.58
    def scatter(s,e,r,q,p,w,g):
        return bubbles(s,e,r,q,p,w,g,scene[0]['density'],scene[0]['tension'])
    direct=np.zeros((n,2)); wet=np.zeros_like(direct)
    inlet=flux(v('inlet'),110)
    drain=flux(rate('drain'),118.)
    near=np.clip(1.+.23*t/t[-1],1.,1.23)
    contact=np.flatnonzero(v('airGap')<.0004)
    onset=pos[contact[0]] if len(contact) else 0
    count=0
    if folder in ('art25','lab25'):
        lab=folder=='lab25'
        pan=.037 if lab else -.048
        modes=[(278,5.1,1.7),(678,4,1.55),(1322,8,1.1)] if lab else [(183,8,2.1),(364,10,1.43),(728,12,1.5),(1681,8,1)]
        flow=inlet*ramp((t+.005)/.065)
        rattle(direct,.012,.71 if lab else .91,pan,'ceramic' if lab else 'metal')
        rattle(direct,.085 if lab else .056,.39,-.11,'metal' if lab else 'ceramic')
        layer(direct,flow,[(76,165,.051),(310,920,.035),(1680,4400,.038),(6000,13000,.02)],pan,.013)
        onset+=.011
        hit=flow*ramp((t-onset)/.027)*near
        wetness=np.clip(env(v('inlet')*pos-v('drain'))/215,0,1.)
        power=hit*(1.17-.32*wetness)*drift(n,.14,.18)
        rolling=hit*(.13+.84*wetness)*drift(n,.22,.56)*drift(n,.061,.27)
        # A spreading thin film increasingly damps the basin.
        layer(wet,power,[(175,532,.067),(665,2600,.08),(2850,6830,.061),(6500,13700,.036)],pan,.033)
        count+=scatter(wet,hit,.69 if not lab else .94,1280,pan,.21,.153)
        count+=scatter(wet,hit*(.5+.58*wetness),1.96 if lab else 1.62,332,pan,.27,.31)
        count+=scatter(wet,rolling,3.46 if lab else 2.92,135,-.081,.27,.36)
        count+=scatter(wet,drain*drift(n,.086,.65),4.06,157,.24,.14,.46)
        layer(wet,drain,[(136,475,.115),(896,1950,.066),(2810,6270,.048)],.19,.04)
        wet+=body(wet,modes)*(1.29-.58*wetness[:,None])
    elif folder=='fill25':
        # The cup starts partly full. Use the measured change in free
        # volume to shift its air-column resonance as it reaches the lip.
        frac=np.clip((env(v('cup'))-302.)/71.,0,1)
        lip=flux(v('inlet')-rate('cup'),75.)
        jet=np.interp(t-.065,t,inlet)
        layer(direct,inlet,[(130,325,.049),(900,3200,.041),(4170,9900,.049)],.05,.011)
        ringing=np.zeros(n)
        for f,mid in [(1100,0),(1720,.37),(2450,.68),(3020,1)]:
            ringing+=band(n,.68*f,1.39*f)*np.exp(-((mid-frac)/.23)**2)
        wet+=stereo(.122*ringing*jet,.06)
        count+=scatter(wet,jet,1.78,928,.04,.085,.241)
        count+=scatter(wet,jet*frac,.695,1500,.017,.11,.132)
        layer(wet,jet,[(323,720,.117),(1160,2670,.085),(5020,11600,.059)],.021,.03)
        count+=scatter(wet,lip,.67,1140,-.05,.49,.158)
        count+=scatter(wet,drain*drift(n,.168,.45),1.96,560,-.02,.36,.281)
        layer(wet,drain,[(405,1250,.14),(2040,5540,.109),(6280,12700,.07)],-.04,.052)
        wet+=body(wet,[(406,6,1),(1207,11,1.4),(3111,12,.77)])
        stop=np.flatnonzero(v('inlet')<1)[0]/24
        rattle(direct,stop-.034,1.17,.16,'metal')
        rattle(direct,stop+.009,.78,.16,'ceramic')
        onset=0
    else:
        # Independent tilt shot. Rim flow and the grille impact are
        # separated by measured travel time, then by the last small drips.
        lip=flux(-rate('cup'),315)
        peak=flux(rate('drain'),388)
        roll=(.05+.29*lip)*ramp(t/.31)*ramp((t[-1]-t)/.48)
        layer(direct,roll,[(120,332,.181),(429,1300,.143)],.24,.026)
        count+=scatter(wet,lip,2.76,221,.18,.14,.428)
        count+=scatter(wet,peak,1.04,1820,-.21,.25,.185)
        count+=scatter(wet,peak,3.19,241,-.24,.34,.312)
        layer(wet,lip,[(173,651,.068),(881,1367,.094),(2638,8520,.088)],.19,.045)
        layer(wet,peak,[(182,680,.086),(751,2140,.145),(2231,6660,.113),(5300,12100,.074)],-.17,.048)
        wet+=body(wet,[(287,5,1.1),(562,9,1.23),(1392,8,1.09)])
        onset=float(pos[np.flatnonzero(-rate('cup')>6)[0]])
    out=room(direct+wet*(.77 if folder=='lab25' else 1),.42 if folder in ('fill25','pour25') else .55)
    out*=ramp(t/.007)[:,None]*ramp((t[-1]-t)/.033)[:,None]
    return out,dict(source=folder,t=scene[0]['seconds'],impulse_start=scene[0]['seconds']+onset,bubbles=count,rms=float(np.std(out)))
shots=[]
mix=[]
for name in dict.fromkeys(q['folder'] for q in data):
    x,info=render([d for d in data if d['folder']==name])
    shots.append(info)
    mix.append(x)
x=np.concatenate(mix)
# Quiet shared room tone across cuts.
layer(x,np.ones(N),[(50,135,.019),(170,443,.011),(640,2250,.004)],0,.003)
x=colour(x,44,16500)
x=2.31*np.tanh(x/2.31)
x[:600]*=ramp(np.arange(600)/600)[:,None]
x[-6600:]*=ramp(np.arange(6600)[::-1]/6600)[:,None]
assert x.shape==(660000,2) and np.isfinite(x).all()
raw=root/'sink_float.wav'
wavfile.write(raw,fs,x.astype('float32'))
def measure(path):
    s=run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-af','loudnorm=print_format=json','-f','null','-'],check=True,text=True,capture_output=True).stderr
    o=json.loads(s[s.rindex('{'):s.rindex('}')+1])
    return {k:float(o[k]) for k in ('input_i','input_tp','input_lra')}
st=measure(raw)
g=min(-20-st['input_i'],-2.1-st['input_tp'])
target=root/'water.wav'
run(['ffmpeg','-loglevel','error','-y','-i',str(raw),'-af',f'volume={g}dB','-c:a','pcm_s24le','-ar','48000',str(target)],check=True)
audit=measure(target)
audit.update(rate=fs,frames=N,channels=2,seconds=N/fs,gain_db=g,clips=shots)
(root/'water.json').write_text(json.dumps(audit,indent=2))
print(json.dumps(audit))
