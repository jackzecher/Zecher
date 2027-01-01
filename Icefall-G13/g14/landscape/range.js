'use strict';
const $=id=>document.getElementById(id),cv=$('view'),gl=cv.getContext('webgl2',{alpha:false,antialias:true,preserveDrawingBuffer:true});
const programs={},sets={},payload=JSON.parse($('payload').textContent);
$('payload').remove();
const deg=Math.PI/180, clamp=(x,a,b)=>Math.min(b,Math.max(a,x)), sites=META.G13.sites;
const S={id:'G13',x:0,y:0,d:0,a:0,t:0,mode:0,east:false,face:false,site:0};
let ready=false,pending=false,prevDraw=0,frames=0;
const vertex=`#version 300 es
precision highp float;
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec4 sky;
layout(location=3) in vec2 material;
uniform vec3 eye;
uniform mat3 axes;
uniform vec4 lens;
uniform bool ocean;
out vec3 pos,norm;
out vec4 sun;
out vec2 coat;
out float distanceM;
void main(){
  pos=position;norm=normal;sun=sky;coat=material;
  vec3 delta=position-eye;
  if(ocean) delta.z=-eye.z;
  vec3 pt=axes*delta;
  distanceM=length(delta);
  gl_Position=vec4(pt.xy*lens.xy,pt.z*lens.z+lens.w,pt.z);
}`;
const fragment=`#version 300 es
precision highp float;
in vec3 pos,norm;
in vec4 sun;
in vec2 coat;
in float distanceM;
uniform bool east,face,ocean;
uniform int mode;
uniform float haze;
out vec4 color;
vec3 palette(float h){
 vec3 lo=mix(vec3(.34,.535,.42),vec3(.75,.72,.45),smoothstep(0.,160.,h));
 vec3 upl=mix(lo,vec3(.40,.45,.29),smoothstep(160.,470.,h));
 vec3 hi=mix(upl,vec3(.60,.525,.41),smoothstep(460.,800.,h));
 return mix(hi,vec3(.91,.92,.89),smoothstep(780.,1430.,h));
}
void main(){
 vec3 tint;
 vec3 light=normalize(vec3(east?.866:-.866,.50,.56));
 if (ocean) {
   if(pos.z>0. || sun.w<.001) discard;
   float b=max(0.,-pos.z);
   tint=mix(vec3(.04,.19,.26),vec3(.24,.64,.63),exp(-.022*b));
   tint=mix(vec3(.022,.105,.162),tint,exp(-.0025*b));
   tint+=vec3(.18,.19,.14)*exp(-b*.65);
 } else {
   vec3 n=face?normalize(cross(dFdx(pos),dFdy(pos))):normalize(norm);
   if(n.z<0.)n=-n;
   float bare=smoothstep(.06,.54,1.-n.z);
   vec3 albedo=mix(palette(pos.z),vec3(.56,.53,.47),bare*.86);
   if(mode==1){float mixc=clamp(log(1.+30.*max(coat.x,0.))/6.4,0.,1.);
     albedo=mix(mix(vec3(.25,.27,.35),vec3(.65,.52,.34),smoothstep(0.,.52,mixc)),vec3(1.,.90,.63),smoothstep(.5,1.,mixc));}
   if(mode==2){float g=clamp(log(1.+max(coat.y,0.))/2.4,0.,1.);
     albedo=mix(mix(vec3(.22,.40,.38),vec3(.87,.83,.63),smoothstep(0.,.42,g)),vec3(.84,.27,.16),smoothstep(.4,1.,g));}
   if(mode==3)albedo=vec3(.79,.78,.72);
   float dif=max(0.,dot(n,light))*(east?sun.y:sun.x);
   float ao=.23+.77*sun.z;
   vec3 lum=vec3(.18,.258,.36)*ao*(.5+.5*n.z)+
      vec3(1.41,1.29,1.08)*dif + vec3(.066,.067,.076)*max(0.,-dot(n,light));
   tint=albedo*sqrt(lum);
 }
 float f=1.-exp(-haze*distanceM);
 vec3 fog=vec3(.70,.79,.82);
 color=vec4(mix(tint,fog,clamp(f,0.,.92)),1.);
}`;
const bgvert=`#version 300 es
out vec2 coord;
void main(){coord=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);
gl_Position=vec4(coord,.9999,1.);}`;
const bgfrag=`#version 300 es
precision highp float;
in vec2 coord;out vec4 color;
uniform mat3 axes;uniform vec4 lens;uniform vec3 eye;uniform float haze;
void main(){
 vec3 ray=normalize(transpose(axes)*vec3(coord/lens.xy,1.));
 vec3 fog=vec3(.70,.79,.82);
 vec3 col=ray.z>=0.?mix(fog,vec3(.18,.39,.56),smoothstep(0.,.5,ray.z))
   :mix(vec3(.022,.105,.162),fog,1.-exp(-haze*max(0.,eye.z)/max(.0001,-ray.z)));
 color=vec4(col,1.);
}`;
function compile(vs,fs){
 const p=gl.createProgram();
 for (let [type,text] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
  const shader=gl.createShader(type);gl.shaderSource(shader,text);gl.compileShader(shader);
  if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
  gl.attachShader(p,shader);gl.deleteShader(shader);
 }
 gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
 const u={};for(let n of ['eye','axes','lens','mode','face','east','ocean','haze'])u[n]=gl.getUniformLocation(p,n);
 return {p,u};
}
async function decode(key){
 const meta=META[key],n=meta.nodes,m=meta.faces;
 const bytes=Uint8Array.from(atob(payload[key]),c=>c.charCodeAt(0));delete payload[key];
 const ds=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
 const raw=new Uint8Array(await new Response(ds).arrayBuffer());
 if(raw.length!==meta.payload)throw Error('Unexpected terrain length');
 let index=0;
 function column(len,asFloat=false,delta=false){
    const a=new Uint32Array(len);
    for(let bit=0;bit<32;bit+=8)for(let i=0;i<len;i++)a[i]|=raw[index++]<<bit;
    if(delta)for(let i=1;i<len;i++)a[i]+=a[i-1];
    return asFloat?new Float32Array(a.buffer):new Int32Array(a.buffer);
 }
 const x=column(n,false,true),y=column(n,false,true),z=column(n,false,true);
 const s=column(n,true),k=column(n,true),q=column(n,true),other=raw.subarray(index,index+7*n);
 index+=7*n;
 const t=column(m,false,true),d=column(m),e=column(m),faces=new Uint32Array(3*m);
 const group=192,boxes=[];
 for(let first=0;first<m;first+=group){
   let u=1e9,v=1e9,U=-1e9,V=-1e9,Z=-1e9,l=-1e9,wet=0;
   const stop=Math.min(m,first+group);
   for(let i=first;i<stop;i++){
     const a=t[i];faces[3*i]=a;faces[3*i+1]=a+d[i];faces[3*i+2]=a+e[i];
     for(let h=0;h<3;h++){
       const j=faces[3*i+h];if(j>=n)throw Error('Invalid triangle');
       u=Math.min(u,x[j]);v=Math.min(v,y[j]);U=Math.max(U,x[j]);V=Math.max(V,y[j]);
       wet+=Number(other[6*n+j]===3);Z=Math.max(Z,z[j]);l=Math.max(l,-z[j]);
     }
   }
   boxes.push([u,v,U,V,first,stop,Z,-l,wet]);
 }
 if(index!==raw.length)throw Error('Unused data');
 const set={key,n,m,x,y,z,s,k,q,faces,other:other.slice(),boxes};
 for(let [a,b,c] of meta.checks){
   const err=Math.abs(sample(set,a,b).height-c);
   set.maxErr=Math.max(set.maxErr||0,err);
 }
 return set;
}
function sample(set,E,N){
 const {x,y,z,s,k,q,faces,boxes}=set;let u=E*1000,v=N*1000;
 for(let box of boxes){
   if(u<box[0]||v<box[1]||u>box[2]||v>box[3])continue;
   for(let j=3*box[4];j<3*box[5];j+=3){
     const a=faces[j],b=faces[j+1],c=faces[j+2];
     const ex=x[b]-x[a],ey=y[b]-y[a],fx=x[c]-x[a],fy=y[c]-y[a];
     const px=u-x[a],py=v-y[a],den=ex*fy-ey*fx;
     const B=(px*fy-py*fx)/den,C=(ex*py-ey*px)/den,A=1.-B-C;
     if(Math.min(A,B,C)<-1e-9)continue;
     const f=h=>A*h[a]+B*h[b]+C*h[c];
     let n=a,best=Infinity;
     for(let id of [a,b,c]){
       const r=(x[id]-u)**2+(y[id]-v)**2;
       if(r<best){n=id;best=r}
     }
     const marine=A*(set.other[6*set.n+a]===3)+B*(set.other[6*set.n+b]===3)+C*(set.other[6*set.n+c]===3);
     const height=f(z)*.001;
     return {height,surface:marine>=.001?Math.max(height,0):height,cover:f(s),erode:f(k),flow:q[n],node:n,kind:set.other[6*set.n+n],offset:Math.sqrt(best)*.001};
   }
 }
 throw Error('Target outside the registered surface');
}
function send(set){
 const a=gl.createVertexArray();gl.bindVertexArray(a);
 const buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
 const n=set.n,info=new ArrayBuffer(n*28),v=new Float32Array(info),o=new Uint8Array(info);
 for(let i=0;i<n;i++){
   v[i*7]=set.x[i]*.001;v[i*7+1]=set.y[i]*.001;v[i*7+2]=set.z[i]*.001;
   v[i*7+5]=set.s[i];v[i*7+6]=set.k[i];
   for(let p=0;p<6;p++)o[i*28+12+p]=set.other[p*n+i];
   o[i*28+18]=set.other[6*n+i]===3?255:0;
 }
 gl.bufferData(gl.ARRAY_BUFFER,o,gl.STATIC_DRAW);
 function point(id,len,type,norm,start){gl.enableVertexAttribArray(id);gl.vertexAttribPointer(id,len,type,norm,28,start)}
 point(0,3,gl.FLOAT,false,0);point(1,3,gl.BYTE,true,12);point(2,4,gl.UNSIGNED_BYTE,true,15);point(3,2,gl.FLOAT,false,20);
 const el=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,el);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,set.faces,gl.STATIC_DRAW);
 set.array=a;
}
// Maximum height slope toward the eye on a piecewise planar TIN.
// A triangle's clipped sightline has affine elevation. Its ratio of
// rise to distance is monotone, so it suffices to test its endpoints.
// Intersect the sea mask in barycentric space, as in the fragment shader.
function clearance(set,E,N,origin,sin,cos,reach){
 const {x,y,z,faces,boxes,n,other}=set;
 const X=E*1000,Y=N*1000,H=origin*1000;
 const dx=sin*reach*1000,dy=-cos*reach*1000;
 const xl=Math.min(X,X+dx),xr=Math.max(X,X+dx),yb=Math.min(Y,Y+dy),yt=Math.max(Y,Y+dy);
 let rise=0;
 for(const box of boxes){
   if(xl>box[2]||xr<box[0]||yb>box[3]||yt<box[1]||Math.max(box[6],0)<=H)continue;
   const side=(box[0]+box[2]-2*X)*cos+(box[1]+box[3]-2*Y)*sin;
   if(Math.abs(side)>Math.abs(cos)*(box[2]-box[0])+Math.abs(sin)*(box[3]-box[1])+1e-6)continue;
   for(let j=3*box[4];j<3*box[5];j+=3){
     const a=faces[j],b=faces[j+1],c=faces[j+2];
     const ex=x[b]-x[a],ey=y[b]-y[a],fx=x[c]-x[a],fy=y[c]-y[a];
     const px=X-x[a],py=Y-y[a],det=ex*fy-ey*fx;
     const B=(px*fy-py*fx)/det,C=(ex*py-ey*px)/det,A=1-B-C;
     const U=(dx*fy-dy*fx)/det,V=(ex*dy-ey*dx)/det,W=-U-V;
     let left=0,right=1;
     if(U>0)left=Math.max(left,-B/U);else if(U<0)right=Math.min(right,-B/U);else if(B<0)continue;
     if(V>0)left=Math.max(left,-C/V);else if(V<0)right=Math.min(right,-C/V);else if(C<0)continue;
     if(W>0)left=Math.max(left,-A/W);else if(W<0)right=Math.min(right,-A/W);else if(A<0)continue;
     if(right<left||right<=1e-11)continue;
     const base=A*z[a]+B*z[b]+C*z[c]-H,rate=U*(z[b]-z[a])+V*(z[c]-z[a]);
     if(left>1e-11)rise=Math.max(rise,base/left+rate);
     rise=Math.max(rise,base/right+rate);
     if(H<0&&box[8]){
       const u=Number(other[6*n+a]===3),v=Number(other[6*n+b]===3),w=Number(other[6*n+c]===3);
       const m=A*u+B*v+C*w,r=U*(v-u)+V*(w-u);
       if(m+r*left<.001){
          if(r<=0)continue;
          left=(.001-m)/r;
       }
       if(left<=right&&left>1e-11)rise=Math.max(rise,-H/left);
     }
   }
 }
 return rise*.001;
}
function camera(){
 let s=sets[S.id],c=sample(s,S.x,S.y),h=c.surface;
 const a=S.a*deg,t=S.t*deg,co=Math.cos(a),si=Math.sin(a);
 let v=S.d*Math.sin(t),horiz=S.d*Math.cos(t);
 for(const terrain of Object.values(sets)){
   const target=sample(terrain,S.x,S.y);
   v=Math.max(v,clearance(terrain,S.x,S.y,target.surface,si,co,horiz)+S.d*.015);
 }
 // Reduce the horizontal reach after tilting. This can only shorten
 // the checked segment. Preserve orbit range even in a very steep gorge.
 const scale=S.d/Math.hypot(v,horiz);
 v*=scale;horiz*=scale;
 const D=Math.hypot(v,horiz),sn=v/D,cs=horiz/D;
 const eye=[S.x+si*horiz,S.y-co*horiz,h+v],axes=[co,-si*sn,-si*cs,si,co*sn,co*cs,0,cs,-sn];
 const aspect=cv.width/cv.height,sy=1/(.412*Math.max(1,1/aspect)),sx=sy/aspect;
 const near=Math.max(.5,D*.0007),far=160000;
 return {eye,axes,lens:[sx,sy,(far+near)/(far-near),-2*far*near/(far-near)],D,c,h,t:Math.atan2(v,horiz)/deg};
}
function draw(){
 pending=false;if(!ready)return;
 const px=Math.min(devicePixelRatio,2,Math.sqrt(2100000/(innerHeight*innerWidth)));
 const width=Math.round(innerWidth*px),height=Math.round(innerHeight*px);
 if(cv.width!==width||cv.height!==height){cv.width=width;cv.height=height}
 gl.viewport(0,0,width,height);
 let s=sets[S.id];if(!s.array)send(s);
 const {eye,axes,lens,D,c,t}=camera();
 function use({p,u}){
    gl.useProgram(p);gl.uniform3fv(u.eye,eye);gl.uniformMatrix3fv(u.axes,false,axes);
    gl.uniform4fv(u.lens,lens);gl.uniform1f(u.haze,.115/(D+2200));return u;
 }
 gl.disable(gl.DEPTH_TEST);gl.bindVertexArray(null);use(programs.sky);gl.drawArrays(gl.TRIANGLES,0,3);
 gl.clear(gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.bindVertexArray(s.array);
 const u=use(programs.terrain);
 gl.uniform1i(u.east,S.east);gl.uniform1i(u.face,S.face);gl.uniform1i(u.mode,S.mode);
 const planes=[];
 for(let k=0;k<2;k++)for(let sign of [1,-1]){
   const coef=sign*lens[k];
   const a=axes[2]+coef*axes[k],b=axes[5]+coef*axes[3+k],c=axes[8]+coef*axes[6+k];
   planes.push([a,b,c,(a*eye[0]+b*eye[1]+c*eye[2]-1)*1000]);
 }
 drawGroups(s,planes,u);
 const other=S.id==='G13'?'F1':'G13',r=sample(sets[other],S.x,S.y);
 renderStats(c,r,other,t,D);
 prevDraw=performance.now();frames++;
}
function drawGroups(s,planes,u){
 let shown=0;
 for(let pass=0;pass<2;pass++){
   gl.uniform1i(u.ocean,pass);
   let begin=-1,last=0;
   for(let box of s.boxes){
     if(pass?box[8]===0||box[7]>0:box[8]===3*(box[5]-box[4])&&box[6]<0)continue;
     let vis=true;
     for(let [a,b,c,base] of planes){
       if(a*box[a>0?2:0]+b*box[b>0?3:1]+(pass?0:c*box[c>0?6:7])<base){vis=false;break}
     }
     if(!vis)continue;
     if(begin<0)begin=box[4];
     if(box[4]-last>384&&last>begin){
       gl.drawElements(gl.TRIANGLES,3*(last-begin),gl.UNSIGNED_INT,12*begin);
       shown+=last-begin;begin=box[4];
     }
     last=box[5];
   }
   if(begin>=0){
      gl.drawElements(gl.TRIANGLES,3*(last-begin),gl.UNSIGNED_INT,12*begin);
      shown+=last-begin;
   }
 }
 s.drawn=shown;
}
function renderStats(c,r,other,t,D){
 $('height').innerHTML=c.height.toFixed(1)+' m<span>'+c.cover.toFixed(2)+' m cover</span>';
 const diff=c.height-r.height;
 $('spot').textContent='E '+(S.x/1000).toFixed(3)+' km   N '+(S.y/1000).toFixed(3)+' km';
 $('compare').textContent=other+' '+r.height.toFixed(1)+' m  ·  '+(diff>=0?'+':'')+diff.toFixed(1)+' m here  ·  K '+c.erode.toFixed(2);
 const kind=c.kind===3?'Sea':c.kind===1?'Ice':c.kind===2?'Pond':'Land';
 const flux=c.flow>=1?c.flow.toFixed(2)+' m³/s':(c.flow*1000).toFixed(1)+' L/s';
 $('flow').textContent=kind+' vertex '+c.offset.toFixed(1)+' m away'+(c.kind===3?'':'  ·  '+flux+' annual');
 $('north').style.transform='rotate('+(S.a)+'deg)';
 $('dist').textContent='Range '+(D>=1000?(D/1000).toFixed(2)+' km':Math.round(D)+' m')+' · '+Math.round(t)+'° · 1× vertical';
}
function request(){if(!pending){pending=true;requestAnimationFrame(draw)}}
function pulse(){for(let b of $('presets').children)b.setAttribute('aria-pressed',Number(b.dataset.id)===S.site)}
function site(i){let [name,x,y,d,a,t]=sites[i];Object.assign(S,{site:i,x,y,d,a,t});pulse();request()}
function choose(id){S.id=id;$('stock').setAttribute('aria-pressed',id==='G13');$('test').setAttribute('aria-pressed',id==='F1');request()}
function legend(){
 S.mode=$('mode').selectedIndex;
 const [a,b,c]=[['#6b8f5e,#c1bd80,#737d57,#877864,#e8ebe3','0 m','1,430 m+'],['#404559,#a68557,#ffe69f','0 m','20 m+'],['#38665f,#ded4a1,#d64529','K 0','K 10+'],['','','']][S.mode];
 $('legend').hidden=!a;$('scale').style.background='linear-gradient(90deg,'+a+')';
 $('ends').innerHTML='<span>'+b+'</span><span>'+c+'</span>';request();
}
function focus(x,y){
 S.x=clamp(x,-17200,17200);S.y=clamp(y,-17200,17200);S.site=-1;pulse();request();
}
function pan(dx,dy){
 const a=S.a*deg,k=S.d*.824/Math.min(innerWidth,innerHeight),c=Math.cos(a),s=Math.sin(a);
 let e=-k*dx,n=k*dy/Math.max(.4,Math.sin(S.t*deg));
 focus(S.x+c*e-s*n,S.y+s*e+c*n);
}
function zoom(z){S.d=clamp(S.d*z,175,44600);request()}
function center(mx,my){
 const {axes:b,eye:E,lens}=camera(),a=(2*mx/innerWidth-1)/lens[0],c=(1-2*my/innerHeight)/lens[1];
 const u=b[0]*a+b[1]*c+b[2],v=b[3]*a+b[4]*c+b[5],w=b[6]*a+b[7]*c+b[8];
 const {x,y,z,faces,boxes}=sets[S.id];let best=Infinity;
 const [ox,oy,oz]=E.map(h=>h*1000);
 for(let box of boxes){
   const lo=(box[0]-ox)/u,hi=(box[2]-ox)/u,A=(box[1]-oy)/v,B=(box[3]-oy)/v;
   if(Math.max(0,Math.min(lo,hi),Math.min(A,B))>Math.min(best,Math.max(lo,hi),Math.max(A,B)))continue;
   for(let f=box[4]*3;f<box[5]*3;f+=3){
      const i=faces[f],j=faces[f+1],k=faces[f+2];
      const dx=x[j]-x[i],dy=y[j]-y[i],dz=z[j]-z[i],ex=x[k]-x[i],ey=y[k]-y[i],ez=z[k]-z[i];
      const px=v*ez-w*ey,py=w*ex-u*ez,pz=u*ey-v*ex;
      const det=dx*px+dy*py+dz*pz;if(det<=0)continue;
      const tx=ox-x[i],ty=oy-y[i],tz=oz-z[i],h=tx*px+ty*py+tz*pz;
      if(h<0||h>det)continue;
      const qx=ty*dz-tz*dy,qy=tz*dx-tx*dz,qz=tx*dy-ty*dx;
      const g=qx*u+qy*v+qz*w;if(g<0||g+h>det)continue;
      const t=(ex*qx+ey*qy+ez*qz)/det;
      if(t>=0&&t<best)best=t;
   }
 }
 if(best<Infinity){
    if(w<0&&oz+w*best<0){
      const tx=(ox-oz*u/w)*.001,ty=(oy-oz*v/w)*.001;
      if(Math.max(Math.abs(tx),Math.abs(ty))<19199&&sample(sets[S.id],tx,ty).surface===0)best=-oz/w;
    }
    focus((ox+best*u)*.001,(oy+best*v)*.001);
 }
}
function events(){
 const touches=new Map();let tap,lastTap,multi=false;
 function pair(){let [a,b]=[...touches.values()];return [(a.x+b.x)/2,(a.y+b.y)/2,Math.hypot(a.x-b.x,a.y-b.y)]}
 cv.onpointerdown=e=>{
   cv.setPointerCapture(e.pointerId);touches.set(e.pointerId,e);
   if(touches.size===1){tap=e;multi=false}else multi=true;
 };
 cv.onpointermove=e=>{
   const a=touches.get(e.pointerId);if(!a)return;
   if(touches.size>1){
      const p=pair();touches.set(e.pointerId,e);const q=pair();pan(q[0]-p[0],q[1]-p[1]);if(q[2]>4)zoom(p[2]/q[2]);
   }else{
      let dx=e.x-a.x,dy=e.y-a.y;touches.set(e.pointerId,e);
      if(e.shiftKey||e.buttons===2)pan(dx,dy);
      else{S.a=(S.a-.32*dx)%360;S.t=clamp(S.t+.25*dy,9,89.9);request()}
   }
 };
 cv.onpointerup=e=>{
    touches.delete(e.pointerId);
    if(!multi&&tap&&Math.hypot(e.x-tap.x,e.y-tap.y)<7&&e.timeStamp-tap.timeStamp<300){
       if(lastTap&&e.timeStamp-lastTap.timeStamp<430&&Math.hypot(e.x-lastTap.x,e.y-lastTap.y)<24){
          center(e.x,e.y);lastTap=null
       }else lastTap=e;
    }
 };
 cv.onlostpointercapture=cv.onpointercancel=e=>touches.delete(e.pointerId);
 cv.onwheel=e=>{e.preventDefault();zoom(Math.exp(clamp(.0012*e.deltaY,-.45,.45)))};
 cv.oncontextmenu=e=>e.preventDefault();
 window.onresize=request;
 window.onkeydown=e=>{
   if($('help').open||e.target.tagName==='SELECT')return;
   const arrows={ArrowUp:[0,32],ArrowDown:[0,-32],ArrowLeft:[32,0],ArrowRight:[-32,0]};
   if(arrows[e.key]){e.preventDefault();pan(...arrows[e.key])}
   if(e.key==='+'||e.key==='=')zoom(.72);if(e.key==='-')zoom(1.4);
 };
 $('stock').onclick=()=>choose('G13');$('test').onclick=()=>choose('F1');
 $('guide').onclick=()=>$('help').showModal();$('mode').onchange=legend;
 $('light').onclick=()=>{S.east=!S.east;$('light').textContent=S.east?'NE':'NW';request()};
 $('faces').onclick=()=>{S.face=!S.face;$('faces').setAttribute('aria-pressed',S.face);request()};
 $('plus').onclick=()=>zoom(.68);$('minus').onclick=()=>zoom(1/.68);
 $('north').onclick=()=>{S.a=0;request()};
 sites.forEach(([label],i)=>{
  const b=document.createElement('button');b.textContent=label;b.dataset.id=i;b.onclick=()=>site(i);$('presets').appendChild(b);
 });
 $('credits').textContent=Object.keys(META).map(k=>k+' · '+META[k].nodes.toLocaleString('en-US')+' vertices').join(' / ');
}
async function main(){
 if(!gl)throw Error('This relief viewer needs WebGL 2.');
 programs.terrain=compile(vertex,fragment);programs.sky=compile(bgvert,bgfrag);
 for(let id of ['G13','F1']){
   $('loading').textContent='Preparing '+id+' terrain…';sets[id]=await decode(id);
 }
 events();ready=true;legend();site(0);$('loading').hidden=true;
 cv.onwebglcontextlost=()=>{$('loading').hidden=false;$('loading').textContent='Graphics memory was lost. Reload to restore both meshes.'};
}
main().catch(err=>{$('loading').hidden=false;$('loading').textContent=String(err);console.error(err)});
