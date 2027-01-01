in vec2 aP; // grid index -N..N
uniform mat4 uVP; uniform vec2 uSnap; uniform float uS; uniform vec3 uCam; uniform vec2 uCtr; uniform float uHalf; uniform float uVE; uniform sampler2D uIce; uniform float uHistOn;
out vec2 vP; out float vZ; out float vPx;
void main(){ vec2 p=uSnap+aP*uS; 
  // collapse the outer band onto the next coarser lattice so neighbouring rings share exactly the same samples
  vec2 a=abs(p-uCtr)/(uHalf*uS); float m=smoothstep(.72,.93,max(a.x,a.y)); vec2 g=aP*uS+uSnap+uO; vec2 od=mod(floor(g/uS+.5),2.); p-=od*uS*m; float px=uS*(1.+m);
  vec2 w=uO+p; float z=surf(p,px).top;
  if(uHistOn>.5&&!beyond(w)){ float ic=texture(uIce,w/25600.).r; if(ic>3.) z=max(z,bed0(p).x+ic); }
  vP=p; vZ=z; vPx=px; gl_Position=uVP*vec4(p-uCam.xy,(z-uCam.z)*uVE,1.); }
