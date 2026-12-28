// NOAA GML General Solar Position Calculations, non-leap calendar, UTC+8.
// azimuth is clockwise from true north. Local +Y follows the campus avenue.
const rad=Math.PI/180,lat=34.666*rad,lon=112.37,yaw=18.25*rad
const {sin,cos,atan2,asin,ceil,floor,min,max}=Math
const clamp=x=>min(max(x,0),1)
const curve=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)}
const plus=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t)
const multiply=(a,t)=>a.map(v=>v*t)
export function solarPosition(day,minutes){
 const a=2*Math.PI/365*(day-1+(minutes-720)/1440)
 const e=229.18*(.000075+.001868*cos(a)-.032077*sin(a)-.014615*cos(2*a)-.040849*sin(2*a))
 const d=.006918-.399912*cos(a)+.070257*sin(a)-.006758*cos(2*a)+.000907*sin(2*a)-.002697*cos(3*a)+.00148*sin(3*a)
 const h=((minutes+e+4*lon-480)/4-180)*rad
 const east=-cos(d)*sin(h)
 const north=sin(d)*cos(lat)-cos(d)*sin(lat)*cos(h)
 const up=sin(d)*sin(lat)+cos(d)*cos(lat)*cos(h)
 const angle=atan2(north,east)+yaw
 const altitude=asin(up)
 const H=Math.acos(clamp((-.014538-sin(d)*sin(lat))/(cos(lat)*cos(d))*.5+.5)*2-1)/rad*4
 const noon=720-e-4*lon+480
 return {elevation:altitude/rad,bearing:(atan2(east,north)/rad+360)%360,angle,
  vector:[east*cos(yaw)-north*sin(yaw),east*sin(yaw)+north*cos(yaw),up],
  noon,sunrise:noon-H,sunset:noon+H}
}
export const hhmm=m=>{let j=Math.round(m+1440)%1440;return String(floor(j/60)).padStart(2,'0')+':'+String(j%60).padStart(2,'0')}
export const monthAndDay=day=>{let d=new Date(Date.UTC(2026,0,day));return (d.getUTCMonth()+1)+' 月 '+d.getUTCDate()+' 日'}
export function daylight(day,minute,overcast){
 const result=solarPosition(day,minute)
 const h=result.elevation,b=result.vector[2]
 const dark=curve(2,-8.5,h),daylight=curve(-5,9,h),high=curve(4,33,h)
 const dusk=(1-high)*daylight,daytime=high*daylight
 const cover=clamp(overcast)
 const light=daylight*(.61+.39*curve(0,59,h))
 const twilight=1-daylight
 const opticalMass=1/(max(0,b)+.50572*(6.07995+max(0,h))**-1.6364)
 const beam=curve(-.5,5,h)*(1-cover*.96)
 const sun=multiply([.088,.155,.29].map((k,i)=>[1.285,1.267,1.32][i]*Math.exp(-k*opticalMass)),1-.2*cover)
 const ambient=plus(plus([.007,.014,.036],[.134,.175,.302],1-dark),plus([.378,.328,.311],[.31,.392,.523],high),light)
 const haze=plus([.041,.069,.151],[.289,.321,.447],1-dark)
 const sky=plus(plus([.044,.073,.181],[.317,.362,.532],1-dark),plus([1.14,.77,.57],[1.,1.,1.015],high),light)
 const color=plus(plus(haze,[.978,.577,.319],dusk),[.792,.864,.964],daytime)
 const tint=multiply(plus([.861,.901,.97],[1.,1.,1.],cover),.88+.12*high)
 return Object.assign(result,{sun,ambient:plus(ambient,multiply([.48,.51,.55],light+.027),cover),
  tint:plus(sky,multiply(tint,light+.056),cover),horizon:plus(color,multiply([.801,.86,.94],light+.055),cover),
  skyMix:[daytime*(1-cover),daylight*cover+(1-daylight)*cover*.14,dusk*(1-cover),twilight*(1-cover*.14)],
  power:beam,evening:curve(5.7,-3.3,h),fog:.007+.012*cover+.009*twilight,comp:1.02+.16*(1-high)+.075*dark})
}
// Relative radiance at three broad bands, referenced to 6500 K, tempered
// by partial chromatic adaptation. A separate dimmer preserves hue.
export function warmLight(temperature){
 const t=max(2100,min(8200,temperature))
 const r=[620,542,453].map(nm=>Math.expm1(14387769/(nm*6500))/Math.expm1(14387769/(nm*t)))
 const y=r[0]*.2126+r[1]*.7152+r[2]*.0722
 return r.map(v=>Math.pow(v/y,.72))
}

