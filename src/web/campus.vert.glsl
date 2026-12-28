in float matId;
in vec2 lightUV;
in vec3 illum;
uniform sampler2D props;
uniform float seconds,wind,vegetation;
uniform vec2 windVel;
uniform highp sampler3D airLattice;
uniform float airScale;
uniform float frost;
out vec2 tex;
out vec3 wp;
flat out vec4 tile;
flat out vec4 params;
#ifndef SHADOWPASS
out vec3 n;
out vec2 lightAt;
in vec3 bounce0,bounce1,bounce2,bounce3;
out vec3 giA,giB,giC,giD;
out vec3 lit;
flat out vec4 pigment;
flat out vec4 surface;
flat out vec4 nTile;
flat out vec4 optical;
#endif
void main(){
 int id=int(matId+.5);
 vec4 p=vec4(position,1.0);
 vec3 nn=normal;
 #ifdef USE_INSTANCING
 p=instanceMatrix*p;
 nn=mat3(instanceMatrix)*nn;
 #endif
 wp=(modelMatrix*p).xyz;
 tile=texelFetch(props,ivec2(2,id),0);
 params=texelFetch(props,ivec2(4,id),0);
 vec4 s=texelFetch(props,ivec2(1,id),0);
 tex=uv;
 if(vegetation>0.5){
   float t=seconds;
   if(vegetation==3.0){
     float k=smoothstep(.0,1.,position.x*.49);
     float a=t*(1.87+3.2*wind)-4.2*position.x+position.z*.38;
     wp.y+=k*(.056+wind*.122)*sin(a)+k*wind*.065*sin(2.712*a-.43*position.x);
     wp.z+=k*wind*.048*cos(1.7*a);
   }else if(vegetation<3.0){
     float w=smoothstep(.25,7.5,position.z);
     vec3 at=(wp-vec3(-55.,-11.25,0.))/vec3(100.,90.,17.5);
     vec2 local=windVel;
     float vertical=0.,eddy=.0;
     if(airScale>=0.&&all(greaterThan(at,vec3(0.)))&&all(lessThan(at,vec3(1.)))){
        vec4 flow=textureLod(airLattice,at,0.)*255.;
        local=(flow.xy-128.)*airScale;
        vertical=(flow.z-128.)*airScale;
        eddy=flow.w*(46./192.)*airScale;
     }
     vec2 D=local/max(.12,length(local));
     vec2 B=vec2(-D.y,D.x);
     float speed=length(local);
     float windGain=clamp(sqrt((speed+eddy*.55)/26.),0.,1.24);
     float mainWind=t*1.83-.38*dot(wp.xy,D)+.146*dot(wp.xy,B)+.18*sin(t*3.7+wp.z*.18);
     float lean=sin(mainWind)+.44*cos(.71*mainWind+wp.z*.87);
     float flutter=sin(2.81*mainWind+wp.x*1.24+wp.z*2.7)*.04;
     float flex=vegetation==2.0?.123:.074;
     float rustle=(s.w==2.0?flutter:0.0);
     float drag=1.-exp(-speed*.089);
     float flexAmp=flex*(1.+.79*drag)*windGain;
     float steady=flex*3.3*drag*drag;
     wp.xy+=w*(D*(steady+flexAmp*lean)+B*flexAmp*.38*cos(mainWind*1.53))+windGain*rustle*(D+B);
     if(vegetation==2. && s.w==2.)wp.xy+=D*.155*drag*(.74+.27*sin(wp.z*8.+mainWind));
     wp.z+=windGain*rustle*.56+w*clamp(vertical*.006,-.089,.094);
   }
 }
 #ifndef SHADOWPASS
 n=normalize(mat3(modelMatrix)*nn);
 pigment=texelFetch(props,ivec2(0,id),0);
 surface=s;
 nTile=texelFetch(props,ivec2(3,id),0);
 optical=texelFetch(props,ivec2(5,id),0);
 lightAt=lightUV;
 lit=illum;
 giA=bounce0;giB=bounce1;giC=bounce2;giD=bounce3;
 #endif
 gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
}
