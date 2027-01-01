// Position in metres in the local frame. Never interpolate heights across a
// native drainage edge. Barycentric coordinates also give the true gradient.
uniform sampler2D uFaces;
vec4 faceTex(int i){ return texelFetch(uFaces,ivec2(i&2047,i>>11),0); }
vec3 bed0(vec2 p){
    // Use one shared local integer origin for the whole tile query. A
    // subtraction in the far-away camera frame previously rounded different
    // triangle origins differently, leaving cracks along shared edges.
    vec2 localOrigin=floor(p);
    vec2 worldOrigin=uO+localOrigin;
    vec2 residual=p-localOrigin;
    if(uN!=2560||any(lessThan(worldOrigin,vec2(0.)))||any(greaterThanEqual(worldOrigin,vec2(25600.))))
        return bedRaster(p);
    ivec2 span=ivec2(texelFetch(uSpans,ivec2(floor(worldOrigin/20.)),0).zw);
    for(int k=0;k<span.y;k++){
        int id=span.x+k;
        vec4 element=faceTex(id>>2);
        int i=int(element[id&3]);
        vec3 a=faceTex(i).xyz,ab=faceTex(i+1).xyz-a,ac=faceTex(i+2).xyz-a;
        vec2 r=residual-(a.xy-worldOrigin);
        float inv=1./(ab.x*ac.y-ab.y*ac.x);
        float u=(r.x*ac.y-r.y*ac.x)*inv;
        float v=(ab.x*r.y-ab.y*r.x)*inv;
        if(min(1.-u-v,min(u,v))>=-2.e-6){
            vec2 grad=vec2(ab.z*ac.y-ac.z*ab.y,ac.z*ab.x-ab.z*ac.x)*inv;
            return vec3(a.z+u*ab.z+v*ac.z,grad);
        }
    }
    // Poison failed spatial queries, including those used for the observer.
    return vec3(uintBitsToFloat(0x7fc00000u));
}
