uniform sampler2D probeAtlas;
uniform vec4 probePoint[56],roomBox[26];
uniform float hasProbe,clipY,verticalMirror;
uniform float isPlaneTree;
int exteriorSample(vec3 p){
 if(p.x>3.75&&p.x<7.29&&p.y>.28&&p.y<4.7&&p.z<3.25)return 35;
 if(p.x< -41.9&&p.y>36.4&&p.y<42.2)return 36;
 if(p.y>54.8&&p.y<66.7&&p.z<7.8&&abs(p.x)<38.4)
   return (p.z>3.95?46:37)+clamp(int(floor((p.x+35.)/7.87)),0,8);
 if(p.y>46.7)return 31;
 if(p.y>39.2)return 30;
 if(p.y>34.)return 29;
 if(p.x< -4.4)return 32;
 if(p.x>30.)return 34;
 if(p.x>7.4)return 33;
 return p.y>17.?28:p.y>2.5?27:26;
}
vec3 probeLight(vec3 p,vec3 r,int ri,float roughness){
 int id=ri<0?exteriorSample(p):ri;
 vec4 basis=probePoint[id];
 if(ri>=0){
  // Box projection inside a room. The floor and ceiling can intercept
  // a reflected ray before it reaches the wall.
  vec4 b=roomBox[ri];
  float z=ri>=13?4.01:.36;
  vec3 lo=vec3(b.xy,z),hi=vec3(b.zw,z+3.45);
  vec3 invR=1./(abs(r)+vec3(.000001));
  vec3 boxHit=max((hi-p)*sign(r),(lo-p)*sign(r))*invR;
  float hit=min(min(boxHit.x,boxHit.y),boxHit.z);
  r=normalize(mix(r,normalize(p+r*max(0.,hit)-basis.xyz),.75*smoothstep(.0,.34,hit)));
 }
 float mip=clamp(roughness*5.6-.12,0.,5.);
 float edge=exp2(ceil(mip))*.57/256.;
 vec2 uv=clamp(vec2(.5+atan(r.x,r.y)/6.2831853,acos(clamp(r.z,-1.,1.))/3.14159265),vec2(edge*.5,edge),vec2(1.-edge*.5,1.-edge));
 vec2 tile=vec2(float(id%7),float(id/7));
 vec3 c=textureLod(probeAtlas,(tile+uv)/vec2(7.,8.),mip).rgb;
 c=c*c*(.94+.26*c);
 float inside=float(ri>=0);
 vec3 tint=mix(skyTint,lampTint*.64,inside*.61);
 float illuminated=ri<0?1.:lamps[clamp(ri,0,25)];
 float exposureComp=1.02*exp2(.82*(1.33-basis.w));
 float interiorGain=mix(.42,.87,illuminated)*mix(1.,mix(.21,1.,illuminated),evening);
 return c*tint*(exposureComp*mix(.89,interiorGain,inside));
}
