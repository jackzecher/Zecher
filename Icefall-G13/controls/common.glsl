#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform sampler2D uH;      // R32F bed elevation, 10 m
uniform sampler2D uR,uPond; // spatial index and triangular water heads, or a historical depth field
uniform sampler2D uA;      // RGBA8 20 m: rock erodibility, cohesion, log sediment, rock unit + 8 x kind of ground
uniform sampler2D uB;      // RGBA8 20 m: forest, shrub, grass, wetland
uniform sampler2D uC;      // RGBA8 20 m: sky view, rain, peak ice, scar freshness
uniform sampler2D uG;      // RGBA8 20 m: median grain (log), rounding, snow, wave exposure
uniform vec2 uO;           // world origin of local frame, multiple of 512 m
uniform float uDetail;     // 1 near-surface constitutive detail on
uniform vec4 uJ;           // joint set directions
uniform vec2 uFol;         // foliation dip as gradient
uniform float uSea, uTide;
uniform float CELL; uniform int uN;
float hAt(ivec2 c){ return texelFetch(uH,clamp(c,ivec2(0),ivec2(uN-1)),0).r; }
vec4 cw(float t){ float t2=t*t,t3=t2*t; return vec4(-.5*t+t2-.5*t3,1.-2.5*t2+1.5*t3,.5*t+2.*t2-1.5*t3,-.5*t2+.5*t3); }
vec4 dw(float t){ float t2=t*t; return vec4(-.5+2.*t-1.5*t2,-5.*t+4.5*t2,.5+4.*t-4.5*t2,-t+1.5*t2); }
// Catmull-Rom surface: x height, yz gradient. The same function serves vertices, shading and measurement.
// p is local to uO. World coordinates in 32-bit floats step by 2 mm, which would quantise centimetre slopes, so the origin is split off as integers.
void cellOf(vec2 p,out ivec2 b,out vec2 f){ vec2 o=uO/CELL-.5; vec2 oi=floor(o); vec2 l=p/CELL+(o-oi); vec2 li=floor(l); b=ivec2(oi)+ivec2(li); f=l-li; }
vec3 bed0(vec2 p){ ivec2 b;vec2 f; cellOf(p,b,f); vec4 wx=cw(f.x),wy=cw(f.y),dx=dw(f.x),dy=dw(f.y); vec3 r=vec3(0);
  for(int j=0;j<4;j++){ vec4 q=vec4(hAt(b+ivec2(-1,j-1)),hAt(b+ivec2(0,j-1)),hAt(b+ivec2(1,j-1)),hAt(b+ivec2(2,j-1))); float a=dot(q,wx),d=dot(q,dx); r+=vec3(a*wy[j],d*wy[j],a*dy[j]); }
  return vec3(r.x,r.yz/CELL); }
uniform sampler2D uSpans,uEndpoints,uSections,uControl;
vec4 reachEnd(int i){return texelFetch(uEndpoints,ivec2(i & 2047,i >> 11),0);}
vec4 channelAt(vec2 p,out vec3 section,out vec3 current){
  section=vec3(0.);current=vec3(0.);
  ivec2 b;vec2 f;cellOf(p,b,f);
  if(b.x<0||b.y<0||b.x>=uN-1||b.y>=uN-1)return vec4(0,0,0,-1e5);
  vec4 m=vec4(0.,0.,0.,-1e5);
  if(uN==2560){
    ivec2 tile=ivec2(floor((p+uO)/20.));
    ivec2 wet=ivec2(texelFetch(uR,tile,0).xy);
    for(int f0=0;f0<wet.y;f0++){
      int ix=3*(wet.x+f0);
      vec3 a=texelFetch(uPond,ivec2(ix&2047,ix>>11),0).xyz;
      vec3 b1=texelFetch(uPond,ivec2((ix+1)&2047,(ix+1)>>11),0).xyz;
      vec3 c1=texelFetch(uPond,ivec2((ix+2)&2047,(ix+2)>>11),0).xyz;
      vec2 d=p-(a.xy-uO),l=b1.xy-a.xy,r=c1.xy-a.xy;
      float inv=1./(l.x*r.y-l.y*r.x);
      vec2 t=vec2(d.x*r.y-d.y*r.x,l.x*d.y-l.y*d.x)*inv;
      float w=1.-t.x-t.y;
      if(min(w,min(t.x,t.y))>=-1.e-6){
         m.w=w*a.z+t.x*b1.z+t.y*c1.z;
         break;
      }
    }
    ivec2 span=ivec2(texelFetch(uSpans,tile,0).xy);
    float best=1e15;
    for(int k=0;k<span.y;k++){
      int j=(span.x+k)*2;
      vec4 v=reachEnd(j),endpt=reachEnd(j+1);
      vec2 dxy=endpt.xy-v.xy;
      float len2=dot(dxy,dxy);
      if(len2<1.e-6)continue;
      vec2 rel=p-(v.xy-uO);
      float t=clamp(dot(rel,dxy)/len2,0.,1.);
      vec2 delta=rel-t*dxy;
      float width=mix(v.w,endpt.w,t);
      float score=dot(delta,delta)/max(.0001,width*width);
      if(score<best){
        best=score;
        m.xyz=vec3(length(delta),mix(v.z,endpt.z,t),width);
        vec4 hl=texelFetch(uSections,ivec2(j&2047,j>>11),0);
        vec4 hr=texelFetch(uSections,ivec2((j+1)&2047,(j+1)>>11),0);
        vec4 hydro=mix(hl,hr,t);
        int n=int(hr.z-hl.z);
        float tc=t*float(n);
        int ia=min(n-1,int(tc)),ix=int(hl.z)+ia;
        vec3 lo=texelFetch(uControl,ivec2(ix&2047,ix>>11),0).xyz;
        vec3 hi=texelFetch(uControl,ivec2((ix+1)&2047,(ix+1)>>11),0).xyz;
        vec2 control=mix(lo.xy,hi.xy,tc-float(ia));
        m.y+=control.x;
        hydro.y+=control.x;
        hydro.z=lo.z/max(.0000001,control.y);
        float across=(dxy.x*delta.y-dxy.y*delta.x)*inversesqrt(len2);
        section=vec3(hydro.xy,hydro.w*(across<0.?-1.:1.));
        current=vec3(dxy, endpt.z-v.z+float(n)*(hi.x-lo.x))*inversesqrt(len2)*hydro.z;
      }
    }
    if(best>=4.){m.xyz=vec3(0.);section=vec3(0.);current=vec3(0.);}
  }else{
    // History frames carry no modern channels.
    ivec2 h=b+ivec2(step(vec2(.5),f));
    float d=texelFetch(uR,h,0).w;
    if(d>0.)m.w=hAt(h)+d;
  }
  return m;
}
vec4 river(vec2 p){vec3 h;vec3 v;return channelAt(p,h,v);}
uint hu(uint x){ x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; x^=x>>16; return x; }
uint h2(ivec2 p,int s){ return hu(uint(p.x)*0x9e3779b1u ^ hu(uint(p.y)*0x85ebca77u ^ uint(s)*0xc2b2ae3du)); }
vec4 h4(ivec2 p,int s){ uint a=h2(p,s),b=hu(a+0x9e3779b9u); return vec4(a&65535u,a>>16,b&65535u,b>>16)/65535.; }
float vn(ivec2 b,vec2 f,int s){ f=f*f*(3.-2.*f); return mix(mix(h4(b,s).x,h4(b+ivec2(1,0),s).x,f.x),mix(h4(b+ivec2(0,1),s).x,h4(b+ivec2(1,1),s).x,f.x),f.y); }
// world-anchored cell lookup: integer part from the exact origin, fraction from the local coordinate
void cellAt(vec2 p,float s,vec2 ax,out ivec2 c,out vec2 f){ vec2 ay=vec2(-ax.y,ax.x); vec2 o=vec2(dot(uO,ax),dot(uO,ay))/s; vec2 oi=floor(o); vec2 l=vec2(dot(p,ax),dot(p,ay))/s+(o-oi); vec2 li=floor(l); c=ivec2(oi)+ivec2(li); f=l-li; }
void cellGrid(vec2 p,float s,out ivec2 c,out vec2 f){ vec2 o=uO/s; vec2 oi=floor(o); vec2 l=p/s+(o-oi); vec2 li=floor(l); c=ivec2(oi)+ivec2(li); f=l-li; }
struct Mat{ float rock,sed,k,coh,unit,d50,round_,wave,forest,shrub,grass,wet,scar,ice,sky,rain,snow,kind; };
// Classes have no in-between values, so the edge between two 20 m cells is drawn along a wandering line instead of a straight one
float kn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);ivec2 c=ivec2(i);return mix(mix(h4(c,77).x,h4(c+ivec2(1,0),77).x,f.x),mix(h4(c+ivec2(0,1),77).x,h4(c+ivec2(1,1),77).x,f.x),f.y);}
Mat mat(vec2 w){ vec2 t=w/25600.; vec4 a=texture(uA,t),b=texture(uB,t),c=texture(uC,t),g=texture(uG,t); Mat m; m.k=a.x*9.;m.coh=a.y;m.sed=exp2(a.z*12.)*.02-.02;vec2 kg=t*1280.-.5,kf=fract(kg);kg=floor(kg+.5);float uk=floor(texelFetch(uA,ivec2(clamp(kg,0.,1279.)),0).w*255.+.5);m.unit=mod(uk,8.);m.kind=floor(uk/8.);
  m.d50=exp2(g.x*14.-13.);m.round_=g.y;m.snow=g.z;m.wave=g.w;m.forest=b.x;m.shrub=b.y;m.grass=b.z;m.wet=b.w;m.sky=c.x;m.rain=c.y*13.5;m.ice=c.z;m.scar=c.w; m.rock=1.; return m; }
// Constitutive near-surface relief. Rock is a stack of joint-bounded blocks released along foliation; loose ground carries
// clasts whose size and rounding come from the simulated sediment. px = sample spacing: only resolvable sizes contribute.
float relief(vec2 p,vec2 w,vec3 b0,Mat m,float px,float chan,out float rockv,out float clast,out float cid,out float crk,out float lag){
  lag=0.;
  clast=0.;cid=0.; float sl=length(b0.yz); float expo=smoothstep(.55,.95,sl)*(1.-smoothstep(.5,3.,m.sed))+ (1.-smoothstep(.0,.35,m.sed)); expo=clamp(max(expo,chan*(1.-smoothstep(.1,1.2,m.sed))),0.,1.); rockv=expo; crk=0.;
  if(uDetail<.5) return 0.; float h=0.; vec2 g=b0.yz;
  // Block sizes are fixed lengths. Rock strength only decides how strongly each size is expressed; a spacing that varied in space would scramble the pattern.
  float base=11.3;
  crk=0.; if(expo>.02){ float s=base; for(int k=0;k<9;k++){ if(s<px*2.5) break; float fade=smoothstep(2.5,6.,s/px)*expo*(k==0?smoothstep(.15,.7,m.coh):1.)*mix(1.,.7,step(2.5,m.unit)); vec2 ax=k%3==0?uJ.xy:k%3==1?uJ.zw:normalize(uJ.xy+uJ.zw*.6); vec2 ay=vec2(-ax.y,ax.x);
      // jointed rock: long parallel partings with shorter cross joints that stop against them
      float asp=2.1; ivec2 wc;vec2 wf; cellGrid(p,s*4.3,wc,wf); vec2 wv=(vec2(vn(wc,wf,90+k),vn(wc,wf,95+k))-.5)*1.7;
      vec2 o=vec2(dot(uO,ax)/asp,dot(uO,ay))/s; vec2 oi=floor(o); vec2 l=vec2(dot(p,ax)/asp,dot(p,ay))/s+(o-oi)+wv; float ly=floor(l.y),fy=l.y-ly; int ro=int(oi.y)+int(ly);
      float j0=h4(ivec2(ro,77),100+k).x*.62-.31,j1=h4(ivec2(ro+1,77),100+k).x*.62-.31; float lo=j0,up=1.+j1; if(fy<lo){ ro-=1; up=lo; lo=h4(ivec2(ro,77),100+k).x*.62-1.31; } else if(fy>up){ ro+=1; lo=up; up=h4(ivec2(ro+1,77),100+k).x*.62+1.69; }
      float lx=l.x+h4(ivec2(ro,78),100+k).y; float fl=floor(lx),fx=lx-fl; int co=int(oi.x)+int(fl); float c0=h4(ivec2(co,ro),110+k).x*.66-.33,c1=1.+h4(ivec2(co+1,ro),110+k).x*.66-.33; if(fx<c0){ co-=1;c1=c0;c0=h4(ivec2(co,ro),110+k).x*.66-1.33; } else if(fx>c1){ co+=1;c0=c1;c1=2.+h4(ivec2(co+1,ro),110+k).x*.66-.33; }
      ivec2 bc=ivec2(co,ro); vec2 bd=vec2(fx-.5*(c0+c1),fy-.5*(lo+up)); float edge=min(min(fy-lo,up-fy),min(fx-c0,c1-fx)*asp)*s; vec4 r2=h4(bc,140+k); float w_=smoothstep(0.,.30*s,edge);
      if(r2.x<.62){ vec2 d=(ax*bd.x*asp+ay*bd.y)*s; // released faces lean toward the foliation (ledge) or steepen (riser)
        float t=(r2.y-.40)*.95; vec2 dg=(uFol-g)*t+(vec2(r2.z,r2.w)-.5)*.34; float e=clamp(dot(dg,d),-.15*s,.15*s)*w_ + (r2.y>.8?-.07*s*w_:0.); h+=e*fade; g+=clamp(dg,-.45,.45)*fade*.7*w_; }
      crk=max(crk,(1.-smoothstep(.002*s,min(.02*s,.035)+px*.8,edge))*step(r2.w,.6)*smoothstep(38.,90.,s/px));
      s*=.47; } }
  float loose=1.-expo; float ground=max(loose,.0);
  // organic and creep microtopography
  // forest floor: overturned trees leave mounds and hollows with up to 1 m of relief (New Zealand beech catchment, J. R. Soc. NZ 1986)
  { float a=mix(.16,.34,m.forest)*ground*(1.-m.wave)*(1.-chan); float s=5.3; for(int k=0;k<10;k++){ if(s<px*2.) break; ivec2 c;vec2 f; cellGrid(p,s,c,f); h+=a*(vn(c,f,200+k)-.5)*2.*smoothstep(2.,4.,s/px); s*=.45;a*=.5; } }
  { float ta=m.grass*(1.-chan)*ground; float s=.62; if(ta>.05&&s>px*3.){ ivec2 c;vec2 f; cellGrid(p,s,c,f); vec4 r=h4(c,260); vec2 q=(f-.5-(r.xy-.5)*.62)*(2.6+2.2*r.w); float t=max(0.,1.-dot(q,q)); t*=t*(1.6-.6*t); if(r.z<ta*.8) h+=t*(.08+.20*r.w)*smoothstep(3.,8.,s/px); } }
  // clasts, one per cell and size class; larger ones dominate where they overlap, always partly embedded
  // Physical obstacles in a flow section have the same 5 cm observation
  // scale as the conveyance calculation, even when the camera pulls back.
  // Only finer grains are added when the footprint falls below that scale.
  float lagPx=chan>=1.?min(px,.05):mix(px,min(px,.05),chan);
  float veg=clamp(m.forest+m.shrub+m.grass+m.wet,0.,1.); float cover=(1.-.93*veg*(1.-chan))*clamp(max(chan,max(m.scar*.8,smoothstep(.45,.8,sl)))*smoothstep(.02,.3,m.sed)+m.wave*.8*smoothstep(.05,.5,m.sed),0.,1.); float mxs=0.; float s=8.;
  for(int k=0;k<10;k++){ if(s<lagPx*2.6) break; float z=log2(s*.55/max(m.d50,1e-4)); float n=exp(-.5*z*z/(1.35*1.35)); n=clamp(n*1.15,0.,.96)*cover; ivec2 c;vec2 f; cellGrid(p,s,c,f); vec4 r=h4(c,300+k);
    if(r.x<n){ vec4 r2=h4(c,340+k); float R=s*(.17+.27*r.y*r.y); vec2 ct=vec2(.5)+(r2.xy-.5)*(1.-2.*R/s*1.02); vec2 d=(f-ct)*s; float an=r2.z*6.283; vec2 e=vec2(cos(an)*d.x+sin(an)*d.y,-sin(an)*d.x+cos(an)*d.y); e.y*=1.25; float q; 
      float ro=length(e)/R; vec2 ae=abs(e)/R; float bx=max(max(ae.x*1.06,ae.y*1.02),(ae.x+ae.y)*.74); q=mix(bx,ro,m.round_); float dome=mix(1.-smoothstep(.72,1.,q)*1.,sqrt(max(0.,1.-min(q*q,1.))),mix(.35,1.,m.round_)); dome+=(1.-m.round_)*dot(e/R,(r2.xw-.5))*.5*step(q,1.); float t=R*(.35+.75*r.z*r2.w+.15)*dome-R*(.06+.22*r.y); t*=smoothstep(2.6,5.,s/lagPx); if(q<1.&&t>mxs){mxs=t;clast=1.;cid=r2.w;} }
    s*=.5; }
  crk*=(1.-clast)*smoothstep(.6,.95,expo); lag=mxs;return h; }
// One parabolic cross-section at each actual reach knot. No random lowering of the bed.
float carve(vec3 profile,vec4 rv,float z,out float depth,out float inch){
  depth=0.; inch=0.;
  if(rv.z<=0.||profile.x<=0.)return z;
  float x=abs(rv.x)/rv.z;
  if(x>=2.)return z;
  float bottom=rv.y-profile.y;
  float a=profile.z;
  float u=x<=1.?2.*(x-a)/(1.+sqrt(max(0.,1.-4.*a*(x-a)))):x;
  float ground=bottom+profile.x*u*u;
  inch=1.-smoothstep(1.,2.,x);
  // Incision cannot manufacture sediment. A deeper natural trough retains
  // its depth. The nominal section is an upper envelope of the cut.
  float result=mix(z,min(z,ground),inch);
  // Water can overtop either flank. Resolve inundation against the actual bank.
  if(profile.y>profile.x||x<=1.)depth=max(0.,rv.y-result);
  return result;
}
struct Surf{ vec4 reach; vec3 flow; float incident,lag,bed,top,depth,rock,clast,cid,inch,crk; vec3 b0; Mat m; };
bool beyond(vec2 w){ return w.x<0.||w.y<0.||w.x>25600.||w.y>25600.; }
Surf surf(vec2 p,float px){ vec2 w=uO+p; Surf s; s.b0=bed0(p); if(beyond(w)) s.b0=vec3(uSea-300.,0.,0.); s.m=mat(w); vec3 section;vec4 rv=channelAt(p,section,s.flow);s.reach=rv; float dep; float z=carve(section,rv,s.b0.x,dep,s.inch); float lev=-1e4; if(dep>0.) lev=rv.y;
  // Substrate relief precedes incision. Loose clasts are deposited on that
  // eroded bed and can obstruct it. Never extrude a block through the flow
  // after solving the section as if it had never been cut.
  float lag;
  float r=relief(p,w,s.b0,s.m,px,s.inch,s.rock,s.clast,s.cid,s.crk,lag);
  if(s.b0.x<uSea-15.) {r*=.3;lag*=.3;}
  s.incident=s.b0.x;
  s.lag=lag;s.bed=z+(1.-s.inch)*r+lag; lev=max(lev,rv.w); if(s.b0.x<uSea+3.) lev=max(lev,uSea+uTide); s.depth=max(0.,lev-s.bed); s.top=max(s.bed,lev); return s; }
