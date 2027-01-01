#version 300 es
precision highp float;
in vec3 vN;
in vec4 vC;
in vec3 vW;
in float vL;
in vec3 vLocal;
uniform vec3 uCam,uSun;
out vec4 o;
float h(vec3 p){
    p=fract(p*vec3(.1031,.1030,.0973));
    p+=dot(p,p.yxz+33.33);
    return fract((p.x+p.y)*p.z);
}
void main(){
    float d=length(vW-uCam);
    vec3 n=normalize(vN);
    // Derivatives only attenuate unresolved detail, never change its location.
    float footprint=length(fwidth(vLocal));
    float fine=1.-smoothstep(.028,.154,footprint);
    float broad=1.-smoothstep(.14,.62,footprint);
    vec3 a;
    float ao;
    if(vL>0.){
        // Two inclined frames break alignment between small and broad gaps.
        vec3 q=vLocal+vec3(.49,-.57,.36)*vLocal.yzx;
        float spray=h(floor(q*vec3(3.7,4.2,6.1)));
        float leaf=h(floor((vLocal-.43*vLocal.zxy)*vec3(11.,13.,18.)));
        float g=(spray-.5)*broad;
        if(leaf<(.14-.27*g)*fine || spray<.092*broad) discard;
        a=vC.rgb*(1.+.58*g+.66*(leaf-.5)*fine);
        float warm=.18*g+.09*(vL-.6);
        a*=vec3(1.+warm,1.,1.-warm);
        ao=.35+.65*vL;
    }else{
        // A slow sideways drift breaks the parallelism of bark fissures.
        vec3 p=vLocal*vec3(27.,27.,2.2);
        p.xy+=.52*sin(vLocal.z*vec2(2.,3.9));
        float bark=(h(floor(p))-.5)*fine;
        a=vec3(.23,.20,.17)*(1.+.63*bark);
        ao=.52;
    }
    float L=max(dot(n,uSun),0.)*.75+.12*step(0.,uSun.z);
    vec3 c=a*(vec3(1.18,1.07,.9)*L*1.15+vec3(.45,.54,.60)*(.45+.4*n.z))*ao;
    float fg=1.-exp(-d/38000.);
    c=mix(c,vec3(.62,.72,.8),fg);
    c=c/(1.+c*.22)*1.16;
    o=vec4(pow(c,vec3(1./2.2)),1.);
}
