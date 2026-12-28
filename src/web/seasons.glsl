// Local water depth, wet fraction, snow cover, and surface speed. Campus
// coordinates and metres match the rain-shadow raster and hydraulic grid.
uniform sampler2D waterMap,roofMap;
uniform float seconds,rain,snow,wetness,depthHint,weatherFog,haze,hydroLive,frost,reflectOutside;
uniform vec2 windVel;
float dropHash(vec2 p){
 vec3 q=fract(p.xyx*vec3(.1031,.17313,.1099));
 q+=dot(q,q.yzx+33.33);
 return fract((q.x+q.y)*q.z);
}
float surfaceNoise(vec2 p){
 vec2 a=floor(p),u=fract(p);
 u=u*u*(3.-2.*u);
 return mix(mix(dropHash(a),dropHash(a+vec2(1,0)),u.x),
            mix(dropHash(a+vec2(0,1)),dropHash(a+vec2(1)),u.x),u.y);
}
vec2 impact(vec2 p,float t){
 vec2 c=floor(p),d=fract(p)-.5;
 float shift=dropHash(c),ang=shift*42.;
 d-=vec2(sin(ang),cos(ang))*.115;
 float radius=length(d),age=fract(t+shift*15.);
 float delta=radius-.49*age;
 float attenuation=(1.-age)*(1.-smoothstep(.245,.376,radius))*smoothstep(0.,.033,radius);
 return d/max(radius,.001)*(sin(delta*84.)*exp(-275.*delta*delta))*attenuation;
}
vec2 wetGradient(vec2 xy,float dist,float speed){
 float strength=clamp(length(windVel)*.036,0.,1.);
 vec2 p=xy-(windVel*.018+vec2(.073,-.031))*seconds;
 vec2 slope=vec2(sin(15.*p.x-6.*p.y),cos(27.*p.y+3.*p.x))*(.002+.014*strength+.014*min(1.,speed*4.));
 if(rain>.015&&dist<13.){
  float k=1.-smoothstep(3.,13.,dist);
  vec2 waves=impact(4.51*xy,seconds*1.76)+.72*impact(6.22*xy+.44,seconds*2.34);
  slope+=waves*(.087*rain*k);
 }
 return slope;
}
vec3 beads(vec2 p,float t){
 vec2 cell=floor(p);
 float seed=dropHash(cell),a=fract(t*(.41+.96*seed)+seed*72.3);
 vec2 d=fract(p)-vec2(.21+.58*seed,.67-.46*a);
 d.y*=.72;
 float r=length(d),k=smoothstep(.01,.16,a)*(1.-smoothstep(.87,1.,a));
 return vec3(d*7.2,1.)*k*(1.-smoothstep(.055,.132,r))*smoothstep(.09,.4,seed);
}
