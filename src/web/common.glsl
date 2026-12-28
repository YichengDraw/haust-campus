precision highp sampler2DShadow;
uniform sampler2D layer0,layer1,layer2,layer3,layer4;
in vec2 tex;
in vec3 wp;
flat in vec4 tile;
flat in vec4 params;
out vec4 outputPixel;
vec4 readTile(sampler2D image,vec4 r,vec2 u){
 vec2 coord=vec2(u.x,1.-u.y);
 vec2 a=dFdx(coord)*r.zw,b=dFdy(coord)*r.zw;
 float limit=max(dot(a,a),dot(b,b));
 float factor=min(1.,.0085*inversesqrt(max(limit,1.e-10)));
 return textureGrad(image,r.xy+r.zw*fract(coord),a*factor,b*factor);
}
vec4 pixels(){
 if(params.x<-.5)return vec4(1.);
 if(params.x<.5)return readTile(layer0,tile,tex);
 if(params.x<1.5)return readTile(layer1,tile,tex);
 if(params.x<2.5)return readTile(layer2,tile,tex);
 return readTile(layer3,tile,tex);
}
