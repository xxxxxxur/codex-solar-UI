#version 330

in vec2 uv;
out vec4 pixel;
uniform int cut;
uniform float phase, weight;
uniform sampler2D sky, works, rotor0, rotor1, gallery, performer, polaris, ark;
#ifdef CLIENT
uniform sampler2D nextPose;
uniform float poseWeight;
#endif

const float tau = 6.283185307;
const vec2 aspect = vec2(1.777778, 1.);
const vec2 portal = vec2(.477, .337);
uniform vec2 beacon;
uniform float cropLeft;
uniform bool independent;
const vec3 gold = vec3(1., .634, .294);
float t = tau * phase;
bool moon = cut == 0;
bool earth = cut == 1;
bool sun = cut == 2;
bool gate = cut == 3;
vec3 tint = gate ? vec3(.69, .54, 1.) : sun ? vec3(1., .46, .13) : vec3(.38, .72, 1.);

vec3 over(vec3 base, vec4 layer) {
    return base * (1. - layer.a) + layer.rgb;
}

vec4 premultiply(vec4 layer) {
    return vec4(layer.rgb * layer.a, layer.a);
}

mat2 angle(float a) {
    return mat2(cos(a), sin(a), -sin(a), cos(a));
}

float hash(float p) {
    return fract(sin(p * 51.741) * 4563.728);
}

vec3 glint(vec2 d, vec3 color, float width) {
    d = abs(d) / width;
    float halo = exp(-length(d) * 5.4);
    float rays = .74 * exp(-d.x * 1.9 - d.y * 149.) + .48 * exp(-d.x * 169. - d.y * 6.);
    return color * (halo + rays);
}

#include <vessel>

// The far side of each flight lane is hidden behind the actual Cycles structures.
vec3 convoy(vec3 base) {
    vec2 origin = moon ? vec2(.615,.318) : earth ? vec2(.505,.44) : vec2(.449,.39);
    vec2 end = moon ? vec2(1.08,.247) : earth ? vec2(.977,.312) : vec2(1.07,.19);
    for(int i = 0; i < 7; ++i) {
        float index = float(i);
        float f = fract(phase + .14286 * index + .16);
        vec2 start = origin + vec2(0., (hash(index + 12.) - .5) * .091);
        vec2 dest = end;
        if(gate) {
            start = vec2(1.073, .144 + hash(index + 4.) * .56);
            dest = portal;
        }
        vec2 direction = (dest - start) * aspect;
        float tilt = atan(direction.y, abs(direction.x)) * sign(direction.x);
        float size = (.052 + .092 * hash(index + 31.)) * (gate ? 1.42 - f : .61 + f);
        float gain = smoothstep(.0,.14,f) * (1. - smoothstep(.854,1.,f));
        base = vessel(base, uv, mix(start,dest,f), size, tilt, sign(direction.x), gain * .88);
    }
    return base;
}

vec3 skyLight() {
    vec2 p = uv;
    float low = smoothstep(.49,.87,p.y);
    p.x += (.0017 + .0043 * low) * sin(t);
#ifdef CLIENT
    vec3 c = textureLod(sky,p,.12).rgb;
#else
    vec3 c = textureLod(sky,p,moon ? 1.9 : 1.12).rgb;
#endif
    if(gate) {
        vec2 d = (uv - portal) * aspect;
        float pulse = .6 + .4 * cos(2. * t);
        float wave = .5 + .5 * cos(length(d) * 49. - 4. * t);
        c *= vec3(.82,.79,.906);
        c += glint(d,vec3(.94,.77,1.),.344) * (.34 + .423 * pulse);
        c += tint * (.052 + .079 * wave) * exp(-length(d) * 7.);
    } else if(earth) {
        float limb = .525 + .733 * pow(abs(uv.x - .685),2.);
        c *= mix(vec3(1.),vec3(.85,1.01,1.14),smoothstep(limb-.03,limb+.12,uv.y));
        c += vec3(.3,.81,1.) * .32 * exp(-abs(uv.y - limb) * 34.);
    } else if(moon) {
        c *= vec3(.82,.904,1.03);
    } else {
        c *= vec3(1.016,.91,.79) * (1. + low * .039 * sin(t * 3. + 32. * p.x));
    }
    return convoy(c);
}

// Integrate the aperture at the resolution of the moving plates. Sampling
// associated colour here keeps bright edges out of the transparent background.
vec4 machineryLayer() {
    vec4 sum = vec4(0.);
    float total = 0.;
    vec2 stepSize = vec2(independent && earth ? .71 : 1.39) / vec2(textureSize(rotor0,0));
    for(int i = -2; i <= 2; ++i) {
        for(int j = -2; j <= 2; ++j) {
            vec2 samplePos = uv + vec2(i,j) * stepSize;
            float tap = exp(-.388 * float(i*i + j*j));
            vec4 a = premultiply(texture(rotor0,samplePos));
            vec4 b = premultiply(texture(rotor1,samplePos));
            sum += tap * mix(a,b,weight);
            total += tap;
        }
    }
    return sum / total;
}

vec3 outside() {
    vec3 c = skyLight();
#ifdef CLIENT
    vec4 station = textureLod(works,uv,.18);
#else
    vec4 station = textureLod(works,uv,1.18);
#endif
    station.rgb += station.a * (.014 + .042 * tint);
    c = over(c,station);
    vec4 machinery = machineryLayer();
    vec2 hub = moon ? vec2(.638,.366) : earth ? vec2(.059,.304) : sun ? vec2(.186,.506) : portal;
    vec2 rel = (uv - hub) * aspect;
    float sweep = pow(.5 + .5 * cos(3. * atan(rel.y,rel.x) + t * 2.), 19.);
    machinery.rgb += machinery.a * (.014 + tint * .033);
    machinery.rgb += sweep * machinery.rgb * machinery.rgb * tint * .53;
    c = over(c,machinery);
    if(sun) {
        c += glint(rel,gold,.52) * 1.12;
        vec2 limb = independent ? vec2(.669,.593) : vec2(.561,.552);
        c += glint((uv-limb)*aspect,vec3(1.,.74,.43),.67) * .66;
        if(independent) {
            vec2 halo = (uv - vec2(.733,.554)) * aspect;
            c += vec3(1.,.463,.103) * (.18+.033*cos(2.*t)) * exp(-length(halo)*11.);
        }
    }
    if(earth) {
        vec2 center = independent ? vec2(.274,.308) : vec2(.48,.305);
        c += glint((uv-center)*aspect,tint,.264) * (.61+.13*sin(2.*t));
    }
    if(moon) c += glint(rel-vec2(.018,.005)*sin(t),vec3(.74,.9,1.),.205)*.58;
    return c;
}

void main() {
    vec3 c = outside();
    vec4 room = texture(gallery,uv);
    room.rgb *= 1. + .04 * cos(3. * t + 9. * uv.x);
    c = over(c,room);
#ifdef CLIENT
    vec2 crop = (uv - vec2(cropLeft,.35)) / vec2(.325,.55);
    vec4 actor = mix(premultiply(texture(performer,crop)),premultiply(texture(nextPose,crop)),poseWeight);
#else
    // Place the native 960x1080 camera crop, without deforming the 3D performance.
    vec2 crop = (uv - vec2(cropLeft,.375)) / vec2(.25,.5);
    vec4 actor = premultiply(texture(performer,crop));
#endif
    // Later performances already contain shot-specific Cycles lighting.
    if(!independent) {
        if(sun) actor.rgb = actor.rgb * vec3(1.19,.92,.74) + gold * .036 * actor.a;
        if(moon) actor.rgb *= vec3(.93,.989,1.07);
        if(gate) actor.rgb *= vec3(1.05,.94,1.12);
    }
    vec2 local = (uv - beacon) * aspect;
    float pulse = .8 + .18 * sin(t * 3.);
    actor.rgb += actor.a * gold * pulse * .19 * exp(-length(local) * 12.);
    c = over(c,actor);
    vec2 offset = vec2(.0019 * sin(2.*t), .005 * sin(3.*t));
    vec4 light = texture(polaris,uv-offset);
    light.rgb *= vec3(1.,.915,.762);
    c = over(c,light);
    c += glint(local-offset*aspect,vec3(1.,.775,.49),.139) * pulse;
    float brightness = dot(c,vec3(.23,.68,.09));
    pixel = vec4(c,pow(clamp(brightness-.613,0.,.84),1.48));
}
