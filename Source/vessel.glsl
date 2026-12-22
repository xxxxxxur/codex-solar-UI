vec3 vessel(vec3 c,vec2 p,vec2 pos,float scale,float tilt,float direction,float intensity){
    vec2 q=angle(-tilt)*((p-pos)*aspect);
    q.x*=direction;
    vec2 st=q/scale;
    if(abs(st.y)>.124 || st.x>.199 || st.x<-.512)return c;
    vec4 ship=textureLod(ark,st/aspect+.5,max(.1,log2(1.38/scale)));
    vec2 tail=st+vec2(.112,.0);
    float plume=exp(-abs(tail.x)*8.-abs(tail.y)*185.)*(1.-smoothstep(-.01,.002,tail.x));
    vec3 engine=sun?gold:vec3(.27,.67,1.);
    c=over(c,ship*intensity);
    c+=engine*(glint(tail,vec3(1.),.099).r+.58*plume)*intensity;
    return c;
}
