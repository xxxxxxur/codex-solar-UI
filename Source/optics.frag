#version 330
in vec2 uv;
out vec4 pixel;
uniform sampler2D image;
uniform float phase;
uniform vec2 head;
uniform int cut;
const float tau=6.2831853;

float spread(vec2 p,float lod){
    vec2 s=exp2(lod)*.78/vec2(textureSize(image,0));
    vec4 taps=vec4(textureLod(image,p+s,lod).a,textureLod(image,p-s,lod).a,
        textureLod(image,p+vec2(s.x,-s.y),lod).a,textureLod(image,p-vec2(s.x,-s.y),lod).a);
    return dot(taps,vec4(.25));
}

void main(){
    vec2 edge=uv-.5;
    float r2=dot(edge,edge);
    vec3 c=textureLod(image,uv,0.).rgb;
    float lod=log2(float(textureSize(image,0).x)/1920.);
    float light=.61*spread(uv,lod+2.)+.74*spread(uv,lod+4.)+.84*spread(uv,lod+5.8);
    vec3 tint=cut==2?vec3(1.,.53,.21):cut==3?vec3(.69,.53,1.):vec3(.53,.73,1.);
    float streak=0.;
    for(int i=-8;i<=8;i++){
        float d=float(i)/8.;
        vec2 pos=uv+vec2(d*abs(d)*.082,0.);
        streak+=textureLod(image,pos,lod+2.).a*(1.-abs(d));
    }
    vec3 bloom=tint*(light+.053*streak);
    float t=phase*tau;
    vec2 rel=(uv-head)*vec2(1.78,1.);
    c+=mix(tint,vec3(1.,.704,.56),.57)*.067*exp(-dot(rel,rel)*44.)*(1.+.14*cos(3.*t));
    float luminance=dot(c,vec3(.272,.62,.108));
    c=mix(vec3(luminance),c,1.083);
    vec3 shadows=cut==2?vec3(.044,.014,.032):vec3(.014,.024,.06);
    c=c*1.075-.038+shadows*(1.-smoothstep(.0,.53,luminance));
    c+=bloom*(1.-.68*clamp(luminance,0.,1.));
    c+=.025*tint;
    // A gentle highlight shoulder leaves room for a flare above white panels.
    c=min(c,.73)+.288*(1.-exp(-max(c-.73,vec3(0.))*3.53));
    c*=1.-.49*smoothstep(.103,.54,r2);
    float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))));
    pixel=vec4(c+.009*(grain-.5),1.);
}
