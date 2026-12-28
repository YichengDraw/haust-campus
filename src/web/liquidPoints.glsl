// Ellipsoid splats in camera space. Depth and optical thickness share the
// exact same ray intersection. Linear camera depth is positive into the view.
uniform vec4 screen,crop;
uniform float focal,raster;
#ifdef VERTEX_PASS
in vec4 iPoint;
in vec4 iVel;
uniform vec3 upCam;
flat out vec4 center;
flat out vec4 stretch;
flat out vec3 mass;
void main(){
 float d=-iPoint.z;
 float speed=length(iVel.xyz);
 vec3 axis=speed>.0001?iVel.xyz/speed:vec3(0.,0.,1.);
 float along=1.+smoothstep(.1,2.7,speed)*.91;
 float kernel=1.47*inversesqrt(1.+.32*(along-1.));
 // At the basin floor the particles represent a thin spreading layer.
 // Increase lateral support while preserving integrated optical volume.
 float film=max(0.,iVel.w),spray=clamp(-iVel.w,0.,1.);
 along=mix(along,1.+min(1.73,speed*.0037/iPoint.w),spray);
 kernel=mix(kernel,1.06*inversesqrt(1.+.36*(along-1.)),spray);
 if(iVel.w < -2.){along=-2.-iVel.w;kernel=1.;}
 if(film>.025){
  axis=upCam;
  along=mix(1.,.29,film);
  kernel=mix(1.47,3.87,film);
 }
 float r=max(iPoint.w*kernel,.82*d/(raster*focal));
 float width=r*max(1.,along);
 float extent=width*focal/max(d-width,.002)*(1.+length(iPoint.xy)/d)+1.;
 vec2 xy=screen.xy*.5+iPoint.xy*(focal/d);
 gl_Position=vec4((xy+position.xy*extent-crop.xy)*2./crop.zw-1.,0.,1.);
 center=vec4(iPoint.xyz,r);
 stretch=vec4(axis,1./(along*along)-1.);
 // Preserve the equivalent spherical volume when widening support.
 float ratio=iPoint.w/r;
 mass=vec3(ratio*ratio*ratio/along,speed,film);
}
#else
flat in vec4 center;
flat in vec4 stretch;
flat in vec3 mass;
uniform highp sampler2D backgroundZ;
uniform sampler2D front;
out vec4 result;
void main(){
 vec2 pixel=crop.xy+gl_FragCoord.xy/raster;
 vec3 ray=vec3((pixel-.5*screen.xy)/focal,-1.);
 float d=-center.z;
 vec3 p=ray*d-center.xyz;
 float u=dot(ray,stretch.xyz),v=dot(p,stretch.xyz);
 float a=dot(ray,ray)+stretch.w*u*u;
 float b=dot(p,ray)+stretch.w*v*u;
 float c=dot(p,p)+stretch.w*v*v-center.w*center.w;
 float det=b*b-a*c;
 if(det<=0.)discard;
 float span=sqrt(det)/a;
 float middle=d-b/a;
 float f=middle-span;
 float opaque=texture(backgroundZ,pixel/screen.xy).x;
 float wall=screen.z*screen.w/(screen.w-opaque*(screen.w-screen.z));
 if(f>=wall||f<screen.z)discard;
 #ifdef THICKNESS
 float path=(min(wall,middle+span)-f)*length(ray);
 float amount=path*mass.x;
 float z0=texelFetch(front,ivec2(gl_FragCoord.xy),0).x;
 float connected=1.-smoothstep(3.*center.w,8.*center.w,abs(f-z0));
 result=vec4(amount,connected*amount,connected*mass.y*amount,connected*mass.y*mass.y*amount);
 #else
 gl_FragDepth=(f-screen.z)/(screen.w-screen.z);
 float aa=smoothstep(.00,.66,span*span*focal*raster/(f*center.w));
 result=vec4(f,center.w*mix(1.,.52,mass.z),mass.z,aa);
 #endif
}
#endif
