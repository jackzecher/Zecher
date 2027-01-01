uniform sampler2D uHydro,uDrain;
uniform int uBasin;
int drain(vec2 w){return int(texture(uDrain,w/25600.).r*255.+.5);}
vec3 scale3(float a,vec3 low,vec3 mid,vec3 high){
    return mix(mix(low,mid,clamp(2.*a,0.,1.)),high,clamp(2.*a-1.,0.,1.));
}
in vec2 vP; in float vZ; in float vPx; out vec4 oC;
uniform vec3 uCam,uSun; uniform float uTime,uPix; uniform int uLayer; uniform float uBare,uQual,uCanopy; uniform vec4 uMark; uniform vec4 uMark2; uniform sampler2D uIce; uniform float uHistOn; uniform vec3 uHole;
vec3 ramp(float t){ t=clamp(t,0.,1.); vec3 a=vec3(.18,.15,.36),b=vec3(.14,.45,.55),c=vec3(.40,.74,.47),d=vec3(.96,.89,.45); return t<.33?mix(a,b,t*3.):t<.66?mix(b,c,t*3.-1.):mix(c,d,t*3.-2.); }
float shadow(vec2 w,float z){ if(uQual<.5) return 1.; vec2 d=normalize(uSun.xy); float tl=uSun.z/length(uSun.xy); float s=1.,t=18.; for(int i=0;i<26;i++){ vec2 q=(w+d*t)/CELL-.5; ivec2 b=ivec2(floor(q));vec2 f=q-vec2(b); if(b.x<0||b.y<0||b.x>2558||b.y>2558) break; float h=mix(mix(hAt(b),hAt(b+ivec2(1,0)),f.x),mix(hAt(b+ivec2(0,1)),hAt(b+ivec2(1,1)),f.x),f.y); float e=z+t*tl-h; s=min(s,e/(t*.055)+.35); if(s<0.) return 0.; t*=1.22; } return clamp(s,0.,1.); }
vec3 sky(vec3 v){ float h=max(v.z,0.); vec3 c=mix(vec3(.70,.78,.84),vec3(.24,.42,.68),pow(h,.55)); float s=max(dot(v,uSun),0.); return c+vec3(1.,.85,.6)*(pow(s,350.)*2.+pow(s,8.)*.12); }
void main(){
  if(uHole.z>0.){ vec2 q=abs(vP-uHole.xy); if(max(q.x,q.y)<uHole.z) discard; }
  vec2 w=uO+vP;
  float dist=length(vec3(vP,vZ)-uCam); float p0=dist*uPix; vec3 nq=normalize(vec3(-bed0(vP).yz,1.)); vec3 vq=normalize(vec3(vP,vZ)-uCam); float px=max(p0*clamp(1./max(abs(dot(nq,vq)),.16),1.,6.)*max(nq.z,.5),.0006); // footprint from the smooth parent surface, so detail level never jumps between triangles 
  Surf s=surf(vP,px); float e=max(px,.002); vec3 nb;
  if(px<2.5){ float ex=max(e*1.6,.0015); float a=surf(vP+vec2(ex,0),px).bed,b=surf(vP+vec2(0,ex),px).bed; nb=normalize(vec3(s.bed-a,s.bed-b,ex)); }
  else { float ex=max(px*.7,5.); vec2 u=vec2(ex,0); nb=normalize(vec3(bed0(vP-u).x-bed0(vP+u).x,bed0(vP-u.yx).x-bed0(vP+u.yx).x,2.*ex)); }
  Mat m=s.m; float sl=length(s.b0.yz); ivec2 c;vec2 f; 
  // ----- colour of materials
  float n1=0.,am=.5,sc=48.; for(int i=0;i<11;i++){ if(sc>px*1.5){cellGrid(vP,sc,c,f); n1+=am*(vn(c,f,500+i)-.5);} am*=i<4?.62:.8; sc*=.36; }
  vec3 rk=m.unit<.5?vec3(.37,.37,.365):m.unit<1.5?vec3(.31,.305,.30):m.unit<2.5?vec3(.47,.45,.435):m.unit<3.5?vec3(.60,.52,.39):m.unit<4.5?vec3(.66,.63,.55):m.unit<5.5?vec3(.42,.41,.38):vec3(.56,.48,.36);
  rk*=1.+n1*.85; rk=mix(rk,rk*vec3(.62,.66,.60),clamp(m.rain/9.,0.,1.)*.45);
  if(px<.004){ // mineral fabric: colour only, no claim of resolved crystal shape
    vec2 fd=normalize(uFol+1e-4); vec2 q=vec2(dot(vP,fd)*1.,dot(vP,vec2(-fd.y,fd.x))*.45); float gs=m.unit<2.5?.0045:.0012; cellGrid(q,gs,c,f); float b1=9.,id=0.; for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec4 r=h4(c+ivec2(i,j),700);float d=length(vec2(i,j)+r.xy-f);if(d<b1){b1=d;id=r.z;}}
    vec3 mn=id<.52?vec3(.72,.71,.68):id<.78?vec3(.15,.16,.15):id<.93?vec3(.60,.60,.60):id<.97?vec3(.38,.18,.16):vec3(.55,.45,.25); rk=mix(rk,rk*.45+mn*.55,smoothstep(.004,.0012,px)); }
  vec3 grav=mix(vec3(.50,.485,.455),vec3(.60,.575,.52),h4(ivec2(int(s.cid*4096.),3),9).x); vec3 sand=vec3(.70,.64,.52); vec3 dirt=mix(vec3(.30,.245,.18),sand,clamp(m.wave*1.4,0.,1.));
  if(s.clast>.5) dirt=mix(rk,grav,.45)*(.62+.45*fract(s.cid*17.3));
  float nearv=smoothstep(430.,170.,dist)*uCanopy; vec3 forest=mix(vec3(.040,.078,.034),vec3(.088,.128,.050),clamp(.5+n1*2.2,0.,1.)),shrub=vec3(.17,.20,.085),grass=mix(vec3(.38,.33,.19),vec3(.29,.285,.15),clamp(m.rain*.12,0.,1.)),marsh=vec3(.22,.24,.12);
  float veg=clamp(m.forest+m.shrub+m.grass+m.wet,0.,1.); vec3 vc=(forest*m.forest+shrub*m.shrub+grass*m.grass+marsh*m.wet)/max(m.forest+m.shrub+m.grass+m.wet,1e-3)*(1.+n1*.7);
  float gap=1.; if(px<2.) { cellGrid(vP,1.7,c,f); gap=smoothstep(.12,.4,veg*1.25-vn(c,f,77)*.35); } 
  vec3 al=mix(dirt,rk,s.rock); float rag=smoothstep(.40,.60,veg+n1*1.3*(1.-abs(2.*veg-1.))); float gc=mix(rag,veg,smoothstep(12.,45.,px))*gap; float steepbare=smoothstep(1.45,2.4,sl); al=mix(al,vc,gc*(1.-s.inch)*(1.-s.clast*.75)*(1.-steepbare)*mix(1.,.90,s.rock)); al=mix(al,vec3(.90,.93,.96),smoothstep(.25,.7,m.snow+n1*.6-sl*.35));
  float sky0=mix(.22,1.,m.sky*m.sky);
  al*=1.-.62*s.crk; if(nearv>0.&&uBare<.5) al=mix(al,mix(vec3(.15,.13,.085),vec3(.13,.17,.07),clamp(.5+n1*2.4,0.,1.))*(1.+n1),nearv*m.forest*.75*(1.-s.clast)*(1.-s.inch)*(1.-s.rock*.6)); vec3 no=nb; if(uBare>.5){ al=vec3(.300,.296,.286); no=normalize(vec3(no.xy*(1.+.7*exp(-dot(no.xy,no.xy)*22.)),no.z)); }
  if(uCanopy>.5&&uBare<.5&&px>.12&&dist>120.&&m.forest>.05){ float cs=9.; float kf=smoothstep(.45,.85,m.forest)*smoothstep(5.,1.2,px)*smoothstep(130.,400.,dist)*(1.-steepbare)*(1.-.8*s.rock); if(kf>.01){ cellGrid(vP+vec2(vn(ivec2(0),vec2(0),1)),cs,c,f); float b1=9.; vec2 bd=vec2(0); float id=0.; for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ vec4 r=h4(c+ivec2(i,j),900); vec2 q=f-vec2(i,j)-.15-.7*r.xy; float dd=dot(q,q)/(.6+.8*r.z); if(dd<b1){b1=dd;bd=q;id=r.w;} } no=normalize(no+vec3(bd*1.05*kf,0.)); al*=mix(1.,(.60+.80*id*id)*(1.08-.55*min(b1*1.6,.8)),kf); } }
  if(uBare<.5&&px>1.5&&m.forest>.05){ float q=0.,a2=.55,s2=130.; for(int i=0;i<4;i++){ if(s2>px*1.3){cellGrid(vP,s2,c,f); q+=a2*(vn(c,f,960+i)-.5);} s2*=.42;a2*=.85; } al*=1.+q*.9*m.forest*(1.-steepbare)*smoothstep(1.5,5.,px); }
  if(uHistOn>.5&&uBare<.5){ float zz=s.b0.x-uSea; al=mix(vec3(.36,.37,.24),vec3(.50,.47,.42),smoothstep(.45,1.0,sl)); al=mix(al,vec3(.56,.54,.50),smoothstep(700.,1400.,zz)); }
  float ice=0.; if(uHistOn>.5&&!beyond(w)){ ice=texture(uIce,w/25600.).r; if(ice>3.){ vec2 u=vec2(90.,0.)/25600.; vec2 t=w/25600.; vec2 gi=vec2(texture(uIce,t+u).r-texture(uIce,t-u).r,texture(uIce,t+u.yx).r-texture(uIce,t-u.yx).r)/180.; no=normalize(vec3(-s.b0.yz-gi,1.)); al=mix(vec3(.80,.87,.92),vec3(.93,.95,.97),clamp(no.z,0.,1.)); s.depth=0.; } }
  // ----- diagnostic layers
  if(uLayer==1){ al=rk*1.35; }
  if(uLayer==2) al=mix(vec3(.42,.38,.36),ramp(log2(m.sed/.1+1.)/9.),smoothstep(.05,.4,m.sed));
  if(uLayer==3) al=ramp(m.rain/13.);
  if(uLayer==4) al=mix(vec3(.55),mix(vec3(.75,.85,.95),vec3(.10,.25,.62),m.ice),step(.02,m.ice));
  if(uLayer==5) al=pow(vec3(.145,.41,.33)*m.forest+vec3(.63,.62,.31)*m.shrub+vec3(.98,.80,.32)*m.grass+vec3(.30,.71,.75)*m.wet+vec3(.68,.63,.59)*(1.-veg),vec3(2.2));
  if(uLayer==8) al=pow(scale3(m.grass,vec3(.12,.22,.26),vec3(.56,.70,.44),vec3(1.,.83,.27)),vec3(2.2));
  if(uLayer>=10&&uLayer<=13) {
    vec4 hyd=texture(uHydro,w/25600.);
    vec3 dry=vec3(.90,.67,.34),mid=vec3(.89,.87,.76),wet=vec3(.07,.41,.53);
    vec3 bg=vec3(.16,.22,.25),sw=vec3(.14,.68,.71);
    if(uLayer==10)al=scale3(hyd.r,wet,mid,dry);
    if(uLayer==11)al=scale3(hyd.g*2.5,bg,sw,vec3(.86,.98,.94));
    if(uLayer==12)al=scale3(hyd.b,wet,mid,dry);
    if(uLayer==13)al=scale3(hyd.a,bg,vec3(.75,.50,.26),vec3(1.,.88,.55));
    al=pow(al,vec3(2.2));
  }
  if(uLayer==14){
    int id=drain(w);
    vec3 tone=id==255||id==0?vec3(.43,.49,.52):vec3(.54,.53,.47)+.19*cos(vec3(.0,2.,4.)+float(id)*2.4);
    al=pow(id==uBasin?vec3(.30,.75,.68):tone,vec3(2.2));
  }
  if(uLayer==7){ vec3 KC[13]=vec3[13](vec3(0.149,0.329,0.486),vec3(0.361,0.627,0.745),vec3(0.588,0.588,0.431),vec3(0.953,0.886,0.667),vec3(0.886,0.769,0.471),vec3(0.471,0.667,0.804),vec3(0.659,0.769,0.431),vec3(0.376,0.502,0.408),vec3(0.769,0.745,0.588),vec3(0.290,0.439,0.259),vec3(0.588,0.596,0.376),vec3(0.690,0.667,0.643),vec3(.898,.765,.392)); al=pow(KC[int(min(12.,floor(texture(uA,(floor(w/20.)+.5)/1280.).w*255./8.+.01)))],vec3(2.2))*.95; no=normalize(vec3(no.xy*(1.+.7*exp(-dot(no.xy,no.xy)*22.)),no.z)); }
  if(uLayer==6) al=ramp(sl<1e-4?0.:atan(sl)/1.31);
  float L=max(dot(no,uSun),0.)*shadow(w,s.bed); vec3 amb=vec3(.36,.43,.53)*sky0*(.62+.38*no.z); vec3 col=al*(vec3(1.18,1.07,.90)*L*1.34+amb);
  if(uLayer>=5&&uLayer!=6) col=mix(al,col,.46);
  // ----- water on the same surface
  vec3 V=normalize(vec3(vP,s.top)-uCam);
  if(s.depth>0.004){ float d=s.depth; float mv=length(s.flow.xy); vec3 nn=vec3(0,0,1); if(px<6.){ float a1=0.,a2=0.,ws=3.; for(int i=0;i<5;i++){ if(ws>px*2.){ cellGrid(vP-(mv>.0?s.flow.xy*uTime:vec2(uTime*.35*sqrt(ws),uTime*.12)),ws,c,f); vec4 r=h4(c,800+i); a1+=(vn(c,f,810+i)-vn(c,f+vec2(0.),820+i))*.16; a2+=(vn(c,f,830+i)-vn(c,f,840+i))*.16; } ws*=.45; } vec2 gradient=mv>0.?s.flow.xy*(s.flow.z/(mv*mv)):vec2(0.);nn=normalize(vec3(-gradient+vec2(a1,a2)*(.35+min(mv,2.)*.6),1.)); }
    float fr=.02+.98*pow(1.-max(dot(-V,nn),0.),5.); vec3 rfl=sky(reflect(V,nn)*vec3(1,1,sign(reflect(V,nn).z))); vec3 ab=exp(-d*(.6+.9/max(abs(V.z),.25))*vec3(.45,.17,.23)); vec3 deep=mix(vec3(.018,.085,.11),vec3(.022,.082,.088),step(uSea+uTide+.4,s.top)); vec3 body=col*ab+deep*(1.-ab)*(uSun.z*.75+.45); if(uBare>.5) body=mix(col,vec3(.10,.20,.27),.62+.3*clamp(d/40.,0.,1.)); 
    vec4 rv=s.reach; float foam=0.; if(rv.z>0.&&s.b0.x>uSea+1.){ float rs=max(0.,-s.flow.z)/max(.01,mv); foam=smoothstep(.16,.75,rs)*smoothstep(.40,.66,.5+n1*1.5+.22*rs)*smoothstep(7.,1.5,px)+smoothstep(.9,1.6,rs)*.75; } if(s.b0.x<uSea+3.&&rv.z<=0.){ float br=.5+n1*1.3; float hb=.5+1.9*m.wave; foam=max(foam,m.wave*smoothstep(12.,2.5,px)*.8*(smoothstep(.55,.0,d)*smoothstep(.25,.6,br)+.8*exp(-pow((d-hb-.9*n1)/(.22*hb+px*.05),2.))*smoothstep(.40,.62,br+.12*sin(uTime*.6+d*4.)))); } vec3 wc=mix(body,rfl,fr*.85); wc=mix(wc,vec3(.86,.90,.92)*(L*.6+.5),clamp(foam,0.,.9)*(1.-uBare)); float cov=1.; if(rv.z>0.&&rv.y>rv.w) cov=clamp(2.*rv.z/px,.0,1.); col=mix(col,wc,smoothstep(.004,.05,d)*cov); if(uLayer>0) col=mix(col,vec3(.12,.24,.33),.8); }
  // optical depth through an exponential atmosphere, scale height 2.6 km
  float zt=max(s.top,0.),zc=max(uCam.z,0.),dz=(zc-zt)/2600.; float od=dist/38000.*(abs(dz)<1e-3?exp(-zt/2600.):exp(-zt/2600.)*(1.-exp(-dz))/dz); float fog=1.-exp(-od*(uBare>.5?.35:1.)); col=mix(col,sky(normalize(vec3(V.xy,.10)))*.94,fog);
  if(uBasin>0&&!beyond(w)){
    int id=drain(w);
    vec2 probeWidth=vec2(max(9.,p0*1.45),0.);
    if(id==uBasin){
       if(uLayer!=14)col=mix(col,vec3(.10,.72,.57),.16);
       if(drain(w+probeWidth)!=id||drain(w-probeWidth)!=id||drain(w+probeWidth.yx)!=id||drain(w-probeWidth.yx)!=id)
         col=vec3(.93,.99,.70);
       vec4 channel=s.reach;
       if(channel.z>0.){
         float center=abs(channel.x);
         float halfWidth=max(channel.z,p0*.8);
         col=mix(col,vec3(.06,.36,.97),1.-smoothstep(halfWidth,halfWidth+max(.1,p0*.85),center));
       }
    }else if(id!=0&&uLayer!=14) col*=.58;
  }
  if(uMark.w>0.){ float r=length(vP-uMark.xy); float q=abs(r-uMark.w)/max(px,1e-5); col=mix(vec3(1.,.82,.25),col,smoothstep(1.,2.2,q)); }
  if(uMark2.w>0.){ vec2 a=uMark.xy,b=uMark2.xy; vec2 ab=b-a; float t=clamp(dot(vP-a,ab)/max(dot(ab,ab),1e-6),0.,1.); float q=length(vP-a-ab*t)/max(px,1e-5); col=mix(vec3(1.,.82,.25),col,smoothstep(.8,1.8,q)); }
  col=col/(1.+col*.22)*1.16; oC=vec4(pow(clamp(col,0.,1.),vec3(1./2.2)),1.); }
