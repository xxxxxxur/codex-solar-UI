#version 330
in vec2 uv;
out vec4 pixel;
uniform int cut;
uniform vec2 hand,head,feet;
uniform float phase,weight;
uniform sampler2D nebula,stars,horizon,works,ark,bridge,silhouette,flight,silk,apron;
uniform sampler2D rotor0,rotor1;
const float tau=6.283185307;
const vec2 aspect=vec2(1.777778,1.0);
float t=tau*phase;
bool moon=cut==0;
bool earth=cut==1;
bool sun=cut==2;
bool gate=cut==3;
vec3 tint=gate?vec3(.62,.45,1.):sun?vec3(1.,.34,.081):vec3(.35,.67,1.);
vec3 gold=vec3(1.,.62,.29);
vec3 over(vec3 c,vec4 v){return c*(1.-v.a)+v.rgb;}
float sq(vec2 d){return dot(d,d);}
float gauss(vec2 p){return exp(-sq(p));}
mat2 angle(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float hash(float p){return fract(sin(p*51.741)*4563.728);}
vec3 glint(vec2 d,vec3 dye,float width){
    d=abs(d)/width;
    return dye*(exp(-length(d)*6.)+.78*exp(-d.x*1.9-d.y*143.)+.5*exp(-d.x*176.-d.y*6.));
}

vec3 backdrop(vec2 p){
    vec2 sky=p;
    if(gate)sky=(sky-.5)*.891+.5-vec2(.047,.028);
    vec3 c=textureLod(nebula,sky,moon?2.6:1.25).rgb;
    vec4 night=textureLod(stars,p+vec2(.009*cos(t),0.),moon?2.25:.72);
    night*=.97+.41*sin(3.*t+dot(p,vec2(192.,78.)));
    c+=night.rgb;
    vec2 position=p;
    if(moon)position.x=1.-position.x;
    if(sun)position=angle(.27925)*((p-vec2(.5,.47))*aspect)/aspect+vec2(.5,.47);
    if(earth || sun){
        float weather=smoothstep(.55,.84,position.y);
        position.x+=weather*(.009*sin(t)+.0016*sin(2.*t+position.y*31.));
        position.y+=weather*.0011*sin(position.x*55.+t*3.);
    }
    vec4 land=textureLod(horizon,position,moon?3.42:1.54);
    float scatter=textureLod(horizon,position,6.7).a;
    if(sun){
        land.rgb*=.9+.044*sin(3.*t+p.x*34.+p.y*78.);
        land.rgb*=vec3(1.12,.88,.69);
    }
    if(moon)land.rgb*=vec3(.61,.69,.86);
    if(gate)land.rgb*=.47;
    c=over(c,land);
    c+=tint*(scatter*(1.-scatter))*(gate?.21:sun?1.84:1.31);
    if(gate){
        vec2 portal=(p-hand)*aspect;
        c*=.735;
        float a=atan(portal.y,portal.x);
        float r=length(portal);
        float wash=.5+.5*sin(29.*r-3.*t);
        float wave=.45+.55*pow(.5+.5*cos(t),5.);
        c+=vec3(.82,.69,1.)*(.32+.16*wash)*exp(-r*14.)*wave;
        c+=glint(portal,vec3(.81,.64,1.),.285)*wave*1.54;
        c+=vec3(.46,.53,.97)*pow(.5+.5*sin(47.*a+t*2.+sin(a*14.)),10.)*exp(-r*14.)*wave;
    }
    return c;
}

// Colony ships depart in waves. The smaller trailing vessels use the same
// vanishing point and are occluded by the near side of the observation deck.
#include <vessel>

vec3 convoy(vec3 c,vec2 p){
    if(gate){
        for(int j=0;j<12;j++){
            float k=float(j);
            float side=j%2==0?-1.:1.;
            float f=fract(phase+.18*k+.24);
            float depth=(1.-f)*(1.-f);
            vec2 start=vec2(side*(1.22+.18*hash(k)),(hash(k+7.)-.52)*.82);
            vec2 pos=hand+depth*start/aspect;
            float gain=smoothstep(.0,.14,f)*(1.-smoothstep(.756,.88,f));
            float tilt=atan(-start.y,abs(start.x))*(-side);
            c=vessel(c,p,pos,.018+.9*depth,tilt,-side,gain);
        }
    }else{
        vec2 origin=moon?vec2(.548,.401):earth?vec2(.563,.323):vec2(.381,.259);
        float dir=earth?-1.:1.;
        float tilt=earth?.229:moon?-.198:-.33;
        for(int i=0;i<8;i++){
            float k=float(i);
            float f=fract(phase+.145*k+.39);
            float shift=(f-.5)*.67;
            vec2 offset=vec2(dir*shift,(hash(k+6.)-.5)*.119);
            vec2 pos=origin+angle(tilt)*offset/aspect;
            float gain=smoothstep(.01,.18,f)*(1.-smoothstep(.85,1.,f));
            float scale=(i==0?.502:.12+.176*hash(k+4.));
            c=vessel(c,p,pos,scale,tilt,dir,gain);
        }
    }
    return c;
}

vec3 infrastructure(vec3 c,vec2 p){
    vec4 distant=textureLod(works,p,moon?1.55:0.);
    distant.rgb=mix(distant.rgb,(.145*tint+.046)*distant.a,moon?.26:.102);
    c=over(c,distant);
    // Sample adjacent physical Cycles phases. Slight optical diffusion keeps
    // tiny rotating windows from strobing as they pass a pixel boundary.
    vec4 wheel=vec4(0.);
    float blur=moon?1.28:earth?1.03:gate?.81:.93;
    for(int i=0;i<9;i++){
        vec2 delta=vec2(i%3-1,i/3-1)*blur/vec2(1920.,1080.);
        vec4 a=texture(rotor0,p+delta);
        vec4 b=texture(rotor1,p+delta);
        wheel+=mix(vec4(a.rgb*a.a,a.a),vec4(b.rgb*b.a,b.a),weight)/9.;
    }
    wheel.rgb*=sun?vec3(.83,.81,.78):vec3(.923,.94,1.);
    wheel.rgb+=tint*wheel.a*(moon?.064:.023);
    c=over(c,wheel);
    vec2 center=moon?vec2(.853,.205):earth?vec2(.048,.369):sun?vec2(.703,.36):vec2(.5,.382);
    vec2 rel=(p-center)*aspect;
    float sweep=pow(.5+.5*cos(3.*atan(rel.y,rel.x)+t*2.),22.);
    c+=sweep*wheel.rgb*wheel.rgb*tint*.71;
    c+=vec3(.162,.19,.28)*pow(max(.0,1.-abs(p.y-.48)),9.)*.33;
    if(sun){
        c+=glint((p-vec2(.725,.44))*aspect,gold,.56)*.87;
        c+=.17*gold*gauss((p-vec2(.69,.452))*aspect/.4);
    }
    if(earth)c+=glint((p-vec2(.439,.478))*aspect,vec3(.55,.72,1.),.29)*1.28;
    if(moon)c+=glint((p-vec2(.61,.562))*aspect,vec3(1.,.76,.51),.396)*.752;
    return c;
}

vec3 guide(vec3 c,vec2 p){
    vec2 q=(p-hand-vec2(.0017*sin(t*2.),.006*cos(3.*t)))*aspect;
    float r=length(q);
    float f=.81+.17*cos(4.*t);
    float size=moon?1.31:.92;
    q/=size;
    vec2 ellipse=angle(-.17-.15*sin(t))*q;
    ellipse.y*=3.4;
    float orbit=exp(-abs(length(ellipse)-.031)*1110.);
    c+=gold*orbit*(.57+.26*sin(atan(ellipse.y,ellipse.x)*3.-t*2.));
    c+=glint(q,vec3(1.,.731,.372),.076)*f*1.37;
    c+=vec3(.92,.87,1.)*exp(-sqrt(abs(q.x*q.y))*190.-r*49.)*1.23;
    if(r<.126){
        for(int i=0;i<31;i++){
            float k=float(i);
            vec2 dust=angle(hash(k)*tau+t)*vec2(.016+.047*hash(k+.12),0.);
            c+=gold*gauss((q-dust)*vec2(1640.,996.))*(.66+.34*sin(t*4.+k));
        }
    }
    return c;
}

vec3 character(vec3 c,vec2 p){
    vec2 body=p;
    float h=feet.y-head.y;
    float loc=(p.y-head.y)/h;
    float reach=(p.x-head.x)*aspect.x/h;
    float breath=sin(3.*t);
    body.y+=h*.006*breath*(1.-smoothstep(.1,.93,loc));
    body.x+=h*.0018*cos(3.*t)*(1.-smoothstep(.1,.99,loc));
    float wind=sin(2.*t-6.*loc)+.37*sin(4.*t-10.*loc+reach);
    vec2 train=body;
    float fabric=smoothstep(.17,.76,loc)*(1.-smoothstep(.84,.977,loc));
    float fringe=smoothstep(.075,.48,abs(reach));
    train.x+=h*fabric*wind*(.009+.012*fringe);
    train.y+=h*fabric*fringe*.023*cos(2.*t+reach*6.);
    vec4 cloth=texture(silhouette,train);
    vec2 tail=body;
    float tip=smoothstep(.078,.528,abs(reach));
    tail.y+=h*(.019*tip*cos(2.*t+reach*3.)+.021*smoothstep(.41,.91,loc)*wind);
    tail.x+=h*wind*.014*smoothstep(.12,.78,loc);
    vec4 wings=texture(flight,tail);
    vec2 hair=body;
    float freeEnd=smoothstep(.027,.39,loc+.32*abs(reach));
    float cascade=sin(3.*t-loc*6.2+reach*4.2)+.43*sin(5.*t-11.*loc+reach*9.);
    hair.x+=h*freeEnd*.013*cascade;
    hair.y+=h*freeEnd*(.028*cos(2.*t-5.*loc+reach*7.)+.009*cascade);
    vec4 strands=texture(silk,hair);
    strands.rgb*=1.+.073*sin(3.*t-9.*loc);
    vec3 glow=gold*exp(-length((body-hand)*aspect)*16.)*(.22+.06*cos(4.*t));
    if(gate)glow=vec3(.53,.39,.91)*exp(-length((body-hand)*aspect)*13.)*.29;
    if(moon){
        cloth.rgb*=vec3(.805,.8,.865);
        strands.rgb*=vec3(.869,.864,.94);
    }
    cloth.rgb+=glow*cloth.a;
    strands.rgb+=glow*strands.a;
    c=over(over(over(c,cloth),wings),strands);
    return c;
}

void main(){
    vec2 drift=vec2(.007*sin(t),.003*cos(t));
    vec2 p=(uv-.5)*(.966+.006*cos(t))+.5;
    vec3 c=backdrop(p+drift*.18);
    c=infrastructure(c,p+drift*.59);
    c=convoy(c,p+drift*.81);
    vec2 inside=p+drift;
    vec4 deck=texture(bridge,inside);
    deck.rgb*=1.+.066*cos(3.*t+12.*p.x);
    c=over(c,deck);
    c=character(c,inside);
    if(!gate)c=guide(c,inside);
    vec4 nearFrame=textureLod(apron,p+drift*1.76,1.65);
    nearFrame.rgb*=.28;
    c=over(c,nearFrame);
    // Alpha stores a highlight mask for the downsampled lens pyramid.
    pixel=vec4(c,pow(clamp(dot(c,vec3(.23,.68,.09))-.62,0.,.84),1.48));
}
