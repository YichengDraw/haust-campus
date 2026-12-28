uniform highp sampler2DArray skyDome;
uniform vec3 sun,skyTint,horizon;
uniform vec4 skyMix;
uniform float exposure,heading,evening,sunWeight;
float sat(float v){return clamp(v,0.,1.);}
vec3 displayRGB(vec3 x){
 x=clamp(x*exposure,0.,48.);
 // Smooth highlight roll-off, then a mild contrast curve in display space.
 vec3 y=x*(x*1.65+.74)/(x*(x*1.62+1.445)+.487);
 y=pow(clamp(y,0.,1.),vec3(.525));
 y=mix(vec3(dot(y,vec3(.2126,.7152,.0722))),y,1.058);
 return clamp(y*1.082-.035,.0,1.);
}
vec3 outdoors(vec3 r,float sharp){
 vec2 q=vec2(.5-(atan(r.y,r.x)-heading)/6.2831853,acos(clamp(r.z,-.06,1.))*.582052);
 vec3 env=vec3(0.);
 if(skyMix.x>.0001)env+=textureLod(skyDome,vec3(q,0.),sharp).rgb*skyMix.x;
 if(skyMix.y>.0001)env+=textureLod(skyDome,vec3(q,1.),sharp).rgb*skyMix.y;
 if(skyMix.z>.0001)env+=textureLod(skyDome,vec3(q,2.),sharp).rgb*skyMix.z;
 if(skyMix.w>.0001)env+=textureLod(skyDome,vec3(q,3.),sharp).rgb*skyMix.w;
 vec3 light=(exp2(env*5.)-1.)/6.;
 float mug=smoothstep(-.045,.1,r.z);
 light=mix(horizon,light*skyTint,mug);
 float disc=clamp(dot(r,sun),0.,1.);
 light+=sunWeight*vec3(1.2,.98,.74)*(.095*pow(disc,34.)+.41*pow(disc,611.)+5.6*pow(disc,15000.));
 return max(light,vec3(.001));
}
