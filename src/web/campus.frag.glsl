in vec3 n;
in vec3 lit;
in vec2 lightAt;
flat in vec4 pigment;
flat in vec4 surface;
flat in vec4 nTile;
flat in vec4 optical;
uniform sampler2D lightField,transfer1,transfer2,transfer3;
uniform float transport,lodge,roomGain,sunWest;
uniform vec3 lampTint;
uniform vec4 solarBands;
in vec3 giA,giB,giC,giD;
uniform sampler2DShadow shadowFar,shadowNear;
uniform mat4 lightProjFar,lightProjNear;
uniform vec2 invShadow;
uniform vec3 sunColor,ambientColor;
uniform float fog,vegetation,activeSun,readNear;
uniform vec4 objectState;
uniform float clipFloor;
uniform vec4 projection;
uniform vec3 projectDir;
uniform float lamps[26];
uniform float reflectMix;
uniform vec4 wetPatch[4];
uniform float wetCount;
uniform sampler2D reflection;
uniform mat4 reflectionProj;
/*probe*/
float occlusion(sampler2DShadow shadow,vec4 p,vec3 N,float resolution,float radius,float bias){
 vec3 l=.5+.5*p.xyz/p.w;
 if(any(lessThan(l,vec3(.001)))||any(greaterThan(l,vec3(.999))))return 1.;
 float d=sat(dot(N,sun));
 l.z-=bias*(.185+1.04*min(1.,sqrt(1.-d*d)/max(.08,d)));
 vec2 t=vec2(resolution*radius,0.);
 vec2 u=vec2(0.,resolution*radius);
 float a=texture(shadow,l);
 a+=texture(shadow,l+vec3(t*.846+u*.41,0.));
 a+=texture(shadow,l+vec3(-t*.41+u*.846,0.));
 a+=texture(shadow,l-vec3(t*.846+u*.41,0.));
 a+=texture(shadow,l-vec3(-t*.41+u*.846,0.));
 return a*.20;
}
float sunlight(vec3 N,float dist){
 if(activeSun<.5)return 0.;
 float litFar;
 float close=0.;
 if(readNear>.1&&dist<18.0){
  vec4 q=lightProjNear*vec4(wp+N*.010,1.);
  float edge=max(abs(q.x),abs(q.y));
  if(edge<.998){
   close=occlusion(shadowNear,q,N,invShadow.y,1.103,.000123);
   if(edge<.86)return close;
   close=mix(close,-1.,smoothstep(.86,1.,edge));
  }else close=-1.;
 }else close=-1.;
 litFar=occlusion(shadowFar,lightProjFar*vec4(wp+N*.022,1.),N,invShadow.x,1.08,.000272);
 if(close>=0.)return close;
 return litFar;
}
vec3 normalFromMap(vec3 N,vec3 P,vec2 uv,vec2 b){
 vec3 p1=dFdx(P),p2=dFdy(P);
 vec2 u1=dFdx(uv),u2=dFdy(uv);
 vec3 a=cross(p2,N),c=cross(N,p1);
 vec3 X=a*u1.x+c*u2.x,Y=a*u1.y+c*u2.y;
 float scale=max(dot(X,X),dot(Y,Y));
 return normalize(N+(X*b.x+Y*b.y)*inversesqrt(max(scale,1.e-14)));
}
vec3 fresnel(vec3 f,float cosI){float a=1.-cosI;return f+(1.-f)*a*a*a*a*a;}
vec3 sunGloss(vec3 N,vec3 V,vec3 L,float rough,vec3 f){
 vec3 H=normalize(V+L);
 float h=sat(dot(N,H)),ndv=max(dot(N,V),.001),ndl=max(dot(N,L),.001);
 float a=max(rough*rough,.015),b=a*a;
 float dn=h*h*(b-1.)+1.;
 float D=min(37.,b/max(1.e-6,dn*dn));
 float k=(rough+1.)*(rough+1.)*.125;
 float G=.25/((ndv*(1.-k)+k)*(ndl*(1.-k)+k));
 return fresnel(f,sat(dot(H,V)))*D*G;
}
int roomIndex(vec3 p){
 if(p.z<.302||p.z>7.49||abs(p.x)>37.89||p.y<47.71||p.y>65.86)return -1;
 int a=p.z>=3.89?13:0;
 if(p.y>58.16)return a+clamp(int(floor((p.x+37.8)/8.4)),0,8);
 if(p.y<55.32&&abs(p.x)>16.8)return a+(p.x<0.?(p.x< -21.?9:10):(p.x>21.?12:11));
 return -1;
}
float indoorFactor(vec3 p){
 if(p.y>47.67&&p.y<65.975&&p.z<7.64&&abs(p.x)<37.96){
  if(p.y>=55.373)return abs(p.x)<12.58&&p.y<58.08?.592:1.;
  if(abs(p.x)>12.612)return 1.;
 }
 if(p.x>3.91&&p.x<7.17&&p.y>.49&&p.y<4.44&&p.z<3.04)return 1.;
 if(p.x< -42.21&&p.x> -45.072&&p.y>36.89&&p.y<41.99&&p.z<2.49)return 1.;
 return 0.;
}
void main(){
 if(wp.z<clipFloor||wp.y<clipY)discard;
 if((vegetation==2.||isPlaneTree>.5)&&surface.w==2.&&frost>.71)discard;
 vec4 px=pixels();
 if(px.a<params.w)discard;
 vec3 v=cameraPosition-wp;
 float dist=length(v);vec3 V=v/max(.0001,dist);
 vec3 N=normalize(n)*(gl_FrontFacing?1.:-1.);
 vec3 base=pigment.rgb*(px.rgb*(px.rgb*(px.rgb*.305306011+.682171111)+.012522878));
 float rough=surface.x;float metal=surface.y;float emit=surface.z;
 bool leaf=surface.w==2.;
 bool glass=surface.w==1.;
 bool mirror=surface.w==3.;
 float mask=pigment.a*px.a;
 if(params.y>0.&&dist<49.){
   vec3 nm=readTile(layer4,nTile,tex).rgb;
   float fade=1.-smoothstep(22.,49.,dist);
   N=normalFromMap(N,wp,tex,(nm.xy*2.-1.)*(params.y*fade));
   if(params.z>.001)rough=mix(rough,nm.b*params.z,fade);
 }
 float interior=indoorFactor(wp);
 int ri=objectState.w>=0.?int(objectState.w):roomIndex(wp);
 if(ri>=0)interior=1.;
 if(vegetation>.5)ri=-1;
 bool inLodge=wp.x>3.75&&wp.x<7.36&&wp.y>.21&&wp.y<4.63&&wp.z<3.26;
 float power=(inLodge?lodge:ri<0?1.:lamps[clamp(ri,0,25)]);
 float wet=0.,standing=0.,frozen=0.,drops=0.;
 vec2 ripples=vec2(0.);
 bool greens=vegetation>.5;
 bool frontWindow=glass && ((abs(wp.x)>37.56&&abs(wp.x)<38.12)||(wp.y>65.69&&wp.y<66.09)||(wp.y<47.8&&wp.y>47.44)||(wp.y<55.35&&abs(abs(wp.x)-12.6)<.18));
 if(hydroLive>.5&&(!glass||frontWindow)){
   vec2 ground=wp.xy/128.+vec2(.5,.1875);
   vec4 cover=texture(roofMap,ground);
   float roofHeight=dot(cover.rg,vec2(256.,1.))*.255;
   bool top=wp.z>roofHeight-.05&&interior<.25;
   if(top||greens){
    bool local=wp.z<.6&&abs(wp.z-roofHeight)<.083;
    vec4 map=texture(waterMap,clamp(ground,vec2(.00196),vec2(.99804))*vec2(1.,.5));
    float pool=local?map.r:0.;
    float accum=local?map.b:depthHint;
    float moisture=local?map.g:wetness;
    float up=smoothstep(.18,.81,N.z);
    vec2 fine=wp.xy+vec2(.73,.47)*wp.z;
    float wear=surfaceNoise(fine*1.92)*.74+surfaceNoise(fine*11.13)*.26;
    float micro=.00006+.00188*wear;
    wet=moisture*(.93*up+.07)+rain*sat(dot(N,normalize(vec3(-.44*windVel,7.))))*.154;
    wet=sat(wet);
    if(pool>0.00002&&up>.01){
     standing=up*cover.b*smoothstep(micro*.32,.00062+micro*1.41,pool);
     ripples=wetGradient(wp.xy,dist,map.a);
     N=normalize(mix(N,vec3(ripples,1.),standing*.928));
    }
    if(accum>.00005){
     frozen=smoothstep(.0004,.004+wear*.007,accum)*smoothstep(.02+wear*.12,.64,N.z+.16*wear);
     if(greens)frozen*=.68+.26*wear;
     wet*=1.-frozen;standing*=1.-frozen;
    }
    if(wet>.0){
     base*=1.-wet*(.245+.16*wear+.12*standing);
     rough=mix(rough,.265+.075*wear,wet*.89);
     rough=mix(rough,.072+.053*rain,standing);
    }
    if(frozen>.0){
     float white=.841-.082*wear+.036*surfaceNoise(fine*47.);
     base=mix(base,white*vec3(.905,.941,1.),frozen);
     metal*=1.-frozen;
     rough=mix(rough,.761,frozen);
     N=normalize(mix(N,vec3(N.xy*.28,1.),frozen*.78));
    }
   }
   if(frontWindow&&dist<14.&&rain>.01){
    vec2 tangent=abs(N.x)>.5?wp.yz:wp.xz;
    vec3 D=beads(tangent*vec2(10.,6.),seconds*.68)+.75*beads(tangent*vec2(22.,17.)+.3,seconds*.545);
    drops=rain*D.z*(1.-smoothstep(5.,14.,dist));
    N=normalize(N+drops*vec3(vec2(N.y,-N.x)*D.x,D.y)*.38);
   }
 }
 float spillSurface=0.;
 if(wetCount>.5&&N.z>.72&&dist<24.&&metal<.5&&!glass&&!greens){
  for(int k=0;k<4;k++){
   if(float(k)>=wetCount)break;
   vec4 anchor=wetPatch[k];
   vec2 q=(wp.xy-anchor.xy)*anchor.w+.5;
   if(abs(wp.z-anchor.z)>.012||any(lessThan(q,vec2(.004)))||any(greaterThan(q,vec2(.996))))continue;
   vec4 layer=textureLod(waterMap,(q+vec2(float(k%2),float(k/2)+2.))*vec2(.5,.25),0.);
   float D=layer.r;
   if(D<.000002)continue;
   float wear=.000035+.000112*(surfaceNoise(wp.xy*71.)*.46+surfaceNoise(wp.xy*18.)*.54);
   float edge=smoothstep(wear*.08,wear,D),pond=smoothstep(.00002,.00040,D);
   base*=1.-edge*.38;
   N=normalize(mix(N,vec3(layer.gb*(.95+layer.a*.68),1.),pond*.947));
   rough=mix(rough,.226,edge);
   rough=mix(rough,.071,pond);wet=max(wet,edge);
   standing=max(standing,pond);
   spillSurface=max(spillSurface,edge);
  }
 }
 rough=clamp(rough,.065,.993);
 bool mapped=lightAt.x>.000001;
 vec3 occ=mapped?texture(lightField,lightAt).rgb:lit;
 vec3 skyResponse=vec3(.0),lampResponse=vec3(.0);
 float sunResponse=.0,localPower=0.;
 bool gi=transport>.5;
 if(gi){
  skyResponse=mapped?occ:giA;
  skyResponse=skyResponse*skyResponse/.97;
  lampResponse=mapped?texture(transfer1,lightAt).rgb:giB;
  lampResponse=lampResponse*lampResponse/.284;
  vec3 b=mapped?texture(transfer2,lightAt).rgb:giC;
  vec3 e=mapped?texture(transfer3,lightAt).rgb:giD;
  sunResponse=(dot(vec4(b*b,e.x*e.x),solarBands)+sunWest*e.y*e.y)/1.68;
  localPower=smoothstep(.023,.977,e.z);
  // The diffuse result already accounts for contact and room cavities.
  // Use a separate visibility estimate on the reflected lobe only.
  float open=sqrt(sat(.84*skyResponse.g+.15*lampResponse.g+.24*sunResponse));
  occ=vec3(mapped?mix(.41,.985,smoothstep(.006,.33,open)):lit.r,sqrt(sat(skyResponse.g)),lit.b);
 }
 float ao=smoothstep(.0,1.2,occ.x*1.26);
 float sky=occ.y*occ.y;
 float lamp=occ.z;
 if(vegetation>.5){
  ao=.862;sky=.79;lamp=.88;interior=0.;
  if(leaf){ao=mix(.46,.99,smoothstep(.15,10.,wp.z));sky=.56+.34*ao;}
 }
 float nl=sat(dot(N,sun));
 float ndv=sat(dot(N,V));
 float through=leaf?optical.y*sat(-dot(N,sun)):0.;
 float shadow=(nl+through)>.0001&&sunWeight>.001?sunlight(N,dist):0.;
 if(wp.y>55.25&&wp.y<58.13&&wp.z<7.6&&wp.x>17.67&&wp.x<18.64){
   ao=max(ao,.485);sky=max(sky,.079);lamp=max(lamp,.18);
 }
 float side=.76+.24*N.z;
 float indoorBoost=1.+.23*interior;
 vec3 diffuse=ambientColor*(.08+.185*ao+1.34*sky)*side*indoorBoost*mix(.99,.57,interior);
 diffuse*=.326+.674*ao;
 vec3 artificial=vec3(1.,.928,.796)*power*interior*(.074+.20*lamp+.086*max(0.,N.z))*(.2+.8*ao);
 if(ri<0)artificial*=.607;
 if(interior<.3&&evening>.025){
   float row=min(length(wp.xy-vec2(-3.09,8.82)),length(wp.xy-vec2(3.35,14.12)));
   row=min(row,min(length(wp.xy-vec2(-3.07,25.86)),length(wp.xy-vec2(3.39,31.67))));
   artificial+=evening*vec3(.843,.518,.24)*exp(-.115*row*row)*sat(N.z+.21)*exp(-.05*wp.z*wp.z);
 }
 if(gi){
  vec3 chroma=(skyResponse+.004)/(dot(skyResponse,vec3(.2126,.7152,.0722))+.004);
  chroma=clamp(chroma,vec3(.57),vec3(1.55));
  vec3 skyIndirect=skyResponse*ambientColor;
  vec3 bouncedSun=sunResponse*sunColor*sunWeight*mix(vec3(1.),chroma,.53);
  float inroom=ri>=0||inLodge?1.:0.;
  float adapt=mix(1.12,1.79,inroom);
  diffuse=(skyIndirect*1.25+bouncedSun*1.13)*adapt;
  // The corridor remains lit when an adjacent room is switched off.
  float siteLamps=mix(.33,.89,(1.-smoothstep(3.,19.,abs(wp.x))));
  if(wp.y<5.)siteLamps=.41;
  float outsideGain=wp.y<47.45&&!inLodge?mix(.001,siteLamps,evening):mix(.089,.213,evening);
  float sw=power*.101*roomGain;
  artificial=lampResponse*lampTint*mix(outsideGain,sw,localPower);
  if(inroom>.5)artificial*=mix(.48,1.,localPower);
  if(ri>=0&&projection.w>.01){
    vec3 h=wp-projection.xyz;
    float facing=dot(projectDir,h);
    if(facing>.01&&dot(h,h)<48.){
      float dd=dot(h,h)+.27;
      float cone=facing*max(0.,-dot(N,h))/(dd*(dd+1.5));
      artificial+=vec3(.157,.177,.193)*cone*projection.w;
    }
  }
 }
 vec3 direct=sunColor*(shadow*sunWeight);
 vec3 diffuseLight=diffuse+artificial+direct*(nl+through);
 if(!gi&&ri>=0&&!glass)diffuseLight*=.46;
 vec3 f0=mix(vec3(.075*optical.z),base,metal);
 f0=mix(f0,vec3(.02041),standing);
 vec3 spec=sunGloss(N,V,sun,rough,f0)*direct*nl;
 vec3 R=reflect(-V,N);
 vec3 reflected=mix(horizon*(.54+.23*side),ambientColor*1.24,sat(R.z*.79+.48));
 if(rough<.425||metal>.29||glass||mirror){
  vec3 outdoorsLight=outdoors(R,rough*6.);
  reflected=mix(base*.107+ambientColor*.137,outdoorsLight,smoothstep(-.19,.1,R.z));
  reflected*=mix(.27,1.05,sqrt(sky));
  if(glass)reflected=mix(reflected,outdoorsLight,.5*(1.-interior));
  if(hasProbe>.5&&dist<34.){
    vec3 cache=probeLight(wp,R,ri,rough);
    float share=(ri>=0?.85:glass?.76:.66)*(1.-smoothstep(22.,34.,dist));
    reflected=mix(reflected,cache,share);
  }
  if(metal>.5)reflected+=artificial*.7;
 }
 vec3 fr=fresnel(f0,ndv);
 float fresnelRough=1.-rough*.74;
 vec3 env=reflected*fr*fresnelRough*(.42+.58*ao);
 if(rough<.41||metal>.37)env+=artificial*fr*.38;
 if(gi)env*=mix(1.,.48+.52*power,interior);
 if(ri>=0&&metal<.21&&!glass)env*=.67;
 vec3 col=base*(1.-metal*.914)*diffuseLight+spec+env;
 col*=gi?1.:mix(.68,1.015,ao);
 if(objectState.y>.5&&objectState.x<.1&&emit>.0){
  if(objectState.y>1.5)col=vec3(.725)*diffuseLight;
  else col=vec3(.008,.011,.016)+env;
 }
 if(emit>.0){
  float brightness=emit*objectState.x;
  if(optical.x==-1.)brightness=wp.y<47.?mix(.033,4.15,evening):mix(.69,2.81,evening);
  if(optical.x==-2.)brightness=mix(.18,7.2,evening);
  if(optical.x==-4.)brightness*=.09+1.61*evening;
  if(optical.x==-5.)brightness*=max(.04,roomGain);
  col+=base*brightness*(optical.x==-5.?lampTint:optical.x==-2.?vec3(1.,.657,.315):vec3(1.));
 }
 if(vegetation>0.&&leaf)col+=base*(.029+.084*sky)*mix(1.,.026,evening);
 if(optical.x==-3.&&evening>.04){
   float id=floor(wp.z/3.02)*7.63+dot(floor(wp.xy*.27),vec2(3.21,.449));
   float room=fract(sin(id)*73.283);
   float occupied=smoothstep(.65,.696,room);
   col+=base*vec3(1.15,.792,.459)*evening*occupied*(.87+.18*room);
 }
 if(glass){
  mask=clamp(.19*drops+.58*mask+.05+.74*pow(1.-ndv,4.),.04,.92);
  col=mix(.14*base*(ambientColor+artificial),reflected,.58)+spec+.138*vec3(drops);
 }
 if(objectState.z>.01)col+=objectState.z*(vec3(.0012,.0029,.0018)+vec3(.036,.043,.033)*pow(1.-ndv,3.));
 float originIn=indoorFactor(cameraPosition);
 float pathLength=max(0.,dist-min(dist*.88,6.8*originIn+2.9*interior));
 float weatherMist=weatherFog*pathLength*(1.-.65*interior*originIn)*(.71+.29*exp(-.073*max(0.,wp.z)));
 float mist=1.-exp(-weatherMist-fog*mix(1.,.28,interior)*(.025*dist+.194*max(0.,dist-22.)+.91*max(0.,dist-78.))*max(.52,1.-wp.z*.0037));
 vec3 scattering=horizon*(.96+.22*sat(dot(sun,-V)));
 col=mix(col,scattering,mist);
 vec3 screen=displayRGB(col);
 if(reflectMix>.0 && reflectOutside>.5 && standing>.011 && wp.z<.06 && !greens){
   vec4 rp=reflectionProj*vec4(wp.xy,.008,1.);
   vec2 at=.5+.5*rp.xy/max(.02,rp.w);
   at+=N.xy*(.022+ndv*.024);
   float edge=sat(18.*min(min(at.x,at.y),min(1.-at.x,1.-at.y)));
   float factor=(.118+.814*pow(1.-ndv,3.5));
   float weight=standing*factor*edge*(1.-mist*.64);
   screen=mix(screen,textureLod(reflection,at,1.12+rough*5.).rgb,weight);
 }
 if(spillSurface>.0&&reflectOutside<.5){
   vec3 shine=displayRGB(reflected*mix(.59,1.07,standing)+spec);
   screen=mix(screen,shine,spillSurface*(.064+.64*pow(1.-ndv,3.)));
 }
 if(mirror&&verticalMirror>.5&&reflectMix>.5){
   vec4 rp=reflectionProj*vec4(wp,1.);
   vec2 at=.5+.5*rp.xy/rp.w;
   if(all(greaterThanEqual(at,vec2(.001)))&&all(lessThanEqual(at,vec2(.999))))screen=mix(screen,textureLod(reflection,at,.7).rgb,.944);
 }
 if(reflectMix>.0 && verticalMirror<.5 && reflectOutside<.5 && wp.z>.05 && wp.z<4.04&&N.z>.904&&(abs(wp.z-.36)<.002||abs(wp.z-4.01)<.002)){
   vec4 rp=reflectionProj*vec4(wp,1.);
   vec2 at=.5+.5*rp.xy/rp.w;
   at+=N.xy*.021;
   float edge=sat(16.*min(min(at.x,at.y),min(1.-at.x,1.-at.y)));
   float amount=reflectMix*edge*(.078+.46*pow(1.-ndv,3.))*(1.-smoothstep(.16,.63,rough));
   if(optical.x==-7.)amount*=.73;
   screen=mix(screen,textureLod(reflection,at,rough*6.).rgb,amount);
 }
 outputPixel=vec4(screen,mask);
}
