#version 300 es
precision highp float;
layout(location=0) in vec3 aV;
layout(location=1) in vec4 aN;
layout(location=2) in vec4 aI;
layout(location=3) in vec4 aC;
uniform mat4 uVP;
uniform vec3 uCam;
out vec3 vN;
out vec4 vC;
out vec3 vW;
out float vL;
out vec3 vLocal;
void main(){
    float c=cos(aC.w), s=sin(aC.w);
    mat2 r=mat2(c,s,-s,c);
    vec3 q=vec3(r*aV.xy*1.05,aV.z)*aI.w;
    vW=aI.xyz+q;
    vN=vec3(r*aN.xy,aN.z);
    vL=aN.w;
    vC=aC;
    vLocal=aV*aI.w + vec3(1.32,.63,.72)*aC.w;
    gl_Position=uVP*vec4(vW-uCam,1.);
}
