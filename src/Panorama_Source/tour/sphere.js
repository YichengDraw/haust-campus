/* All angles are in world coordinates. +X right, +Y forward, +Z up.
   Canvas rendering is demand-driven, and retains a single full-resolution panorama. */
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v)),rad=Math.PI/180,deg=180/Math.PI;
const $=id=>document.getElementById(id);
function direction(yaw,pitch){
 const c=Math.cos(yaw*rad),s=Math.sin(yaw*rad),v=Math.cos(pitch*rad),u=Math.sin(pitch*rad);
 return [[c,-s,0],[-s*u,-c*u,v],[s*v,c*v,u]];
}
function lensSize(w,h,fov){
 const d=Math.tan(fov*rad*.5),wide=w>=h;
 return [d*(wide?1:w/h),d*(wide?h/w:1)];
}
function scaleBitmap(img,limit){
 if((img.naturalWidth||img.width)<=limit)return img;
 const cv=document.createElement('canvas');cv.width=limit;cv.height=limit/2;
 const c=cv.getContext('2d',{alpha:false});c.imageSmoothingQuality='high';c.drawImage(img,0,0,limit,limit/2);return cv;
}
function glView(cv,gl){
 function shader(type,src){
  const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);
  if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));
  return sh;
 }
 const vs=shader(gl.VERTEX_SHADER,`#version 300 es
 precision highp float;
 out vec2 uv;
 void main(){
   uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;
   gl_Position=vec4(uv,0.,1.);
 }`);
 const fs=shader(gl.FRAGMENT_SHADER,`#version 300 es
 precision highp float;
 precision highp sampler2D;
 uniform vec2 extent;
 uniform mat3 axes;
 uniform sampler2D tex;
 in vec2 uv;
 out vec4 color;
 void main(){
   vec3 ray=normalize(axes*vec3(uv*extent,1.));
   vec2 tc=vec2(.5+atan(ray.x,ray.y)*.159154943091895, .5-asin(clamp(ray.z,-1.,1.))*.318309886183791);
   vec2 dx=dFdx(tc),dy=dFdy(tc);
   dx.x-=round(dx.x);dy.x-=round(dy.x);
   color=textureGrad(tex,tc,dx,dy);
 }`);
 const program=gl.createProgram();
 gl.attachShader(program,vs);gl.attachShader(program,fs);gl.linkProgram(program);
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);gl.deleteShader(vs);gl.deleteShader(fs);
 const uAxes=gl.getUniformLocation(program,'axes'),uExtent=gl.getUniformLocation(program,'extent');
 let texture=null,ready=false;
 const ext=gl.getExtension('EXT_texture_filter_anisotropic');
 const cap=gl.getParameter(gl.MAX_TEXTURE_SIZE);
 const upload=(img)=>{
  ready=false;
  if(texture)gl.deleteTexture(texture);
  texture=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,texture);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  if(ext)gl.texParameterf(gl.TEXTURE_2D,ext.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(4,gl.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  const source=scaleBitmap(img,Math.min(cap,8192));
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,source);
  gl.generateMipmap(gl.TEXTURE_2D);
  if(gl.getError()!==gl.NO_ERROR)throw Error('显卡纹理上传失败');
  ready=true;
 };
 return {upload,type:'WebGL 2',render(axes,extent,fast,w,h){
  if(!ready)return;
  const ratio=Math.min(devicePixelRatio||1,Math.sqrt((fast?5400000:9400000)/(w*h)));
  const cw=Math.round(w*ratio),ch=Math.round(h*ratio);
  if(cw!==cv.width||ch!==cv.height){cv.width=cw;cv.height=ch;gl.viewport(0,0,cw,ch)}
  gl.uniformMatrix3fv(uAxes,false,axes.flat());gl.uniform2fv(uExtent,extent);gl.drawArrays(gl.TRIANGLES,0,3);
 }};
}
/* A self-contained perspective viewer for browsers where 3D acceleration is disabled. */
function softwareView(cv){
 const ctx=cv.getContext('2d',{alpha:false});let source,width,height,frame;
 const upload=(img)=>{
  const tmp=document.createElement('canvas');
  width=tmp.width=Math.min(img.naturalWidth||img.width,4096);height=tmp.height=width/2;
  const c=tmp.getContext('2d',{alpha:false,willReadFrequently:true});
  c.drawImage(img,0,0,width,height);source=c.getImageData(0,0,width,height).data;
  tmp.width=tmp.height=1;
 };
 return {upload,type:'Canvas',render(axes,ext,fast,w,h){
  if(!source)return;
  const ratio=Math.min(devicePixelRatio||1,Math.sqrt((fast?212000:2073600)/(w*h)));
  const ww=Math.round(w*ratio),hh=Math.round(h*ratio);
  if(!frame||cv.width!==ww||cv.height!==hh){
   cv.width=ww;cv.height=hh;frame=ctx.createImageData(ww,hh);
  }
  const [r,u,f]=axes,A=width/(2*Math.PI),B=height/Math.PI;
  const dx=r[0]*ext[0]*2/ww,dy=r[1]*ext[0]*2/ww;
  const dst=frame.data;
  for(let j=0,o=0;j<hh;j++){
   const top=ext[1]*(1-(2*j+1)/hh);
   const z=f[2]+top*u[2];
   let x=f[0]+top*u[0]-(ww-1)*.5*dx,y=f[1]+top*u[1]-(ww-1)*.5*dy;
   for(let i=0;i<ww;i++,o+=4,x+=dx,y+=dy){
    const a=width*.5+A*Math.atan2(x,y)-.5,b=clamp(height*.5-B*Math.atan2(z,Math.sqrt(x*x+y*y))-.5,0,height-1.001);
    const t=Math.floor(a),k=b|0,p=a-t,q=b-k;
    const l=(t+width)%width,m=(l+1)%width;
    const a1=(k*width+l)*4,a2=(k*width+m)*4;
    for(let c=0;c<3;c++){
     const left=source[a1+c]*(1-q)+source[a1+c+4*width]*q;
     const right=source[a2+c]*(1-q)+source[a2+c+4*width]*q;
     dst[o+c]=left*(1-p)+right*p;
    }
    dst[o+3]=255;
   }
  }
  ctx.putImageData(frame,0,0);
 }};
}
function makeView(force=false){
 const canvas=$('sphere');
 try{
  const gl=!force&&canvas.getContext('webgl2',{alpha:false,stencil:false,depth:false,antialias:false,desynchronized:false,powerPreference:'low-power'});
  if(gl)return glView(canvas,gl);
 }catch(e){console.warn(e.message)}
 const next=canvas.cloneNode();canvas.replaceWith(next);return softwareView(next);
}
