const KN=['Open sea', 'Lagoon, estuary, lake', 'Tidal flat and salt marsh', 'Beach', 'Dunes', 'River bed', 'Floodplain', 'Swamp and bog', 'Gravel plain and fan', 'Forest ground', 'Scrub and tussock', 'Bare rock and scree','Open grassland'],KH=['#26547c', '#5ca0be', '#96966e', '#f3e2aa', '#e2c478', '#78aacd', '#a8c46e', '#608068', '#c4be96', '#4a7042', '#969860', '#b0aaa4','#e5c364'];
'use strict';
const $=q=>document.querySelector(q),S=Math.SQRT2; const cv=$('#gl'); const gl=cv.getContext('webgl2',{antialias:false,powerPreference:'high-performance',preserveDrawingBuffer:true});
const W=25600,N=2560; let D=null,seed=null,busy=true,need=2,quality=1,scale=1; const store={get(k){try{return localStorage.getItem(k)}catch(e){return null}},set(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
const cam={x:W/2,y:W/2,z:0,d:HD(),yaw:0,pitch:72}; const st={basin:1,basinOn:false,layer:0,bare:1,sun:315,alt:38,mode:'look',hist:-1,mark:null,mark2:null,detail:1,tide:0};
function fail(m){$('#msg').textContent=m;$('#msg').style.display='block'} if(!gl){fail('This browser does not offer WebGL2, which the map needs.');throw 0}
// ---------- unpack
async function unpack(id){ const el=document.getElementById('d'+id); const b=atob(el.textContent.trim()); const u=new Uint8Array(b.length); for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
  const buf=await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); const n=new DataView(buf).getUint32(0,true); const h=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,n))); let o=4+n; const A={};
  for(const f of h.fields){ const c=f.shape.reduce((a,b)=>a*b,1); if(f.enc==='d16'){ const hi=new Uint8Array(buf,o,c),lo=new Uint8Array(buf,o+c,c); const v=new Uint16Array(c); const w=f.shape[f.shape.length-1],pl=f.shape[f.shape.length-2]*w; for(let q=0;q<c;q+=pl)for(let i=0;i<pl;i++){const k=q+i,x=i%w; v[k]=((hi[k]<<8|lo[k])+(x?v[k-1]:0)+(i>=w?v[k-w]:0)-(x&&i>=w?v[k-w-1]:0))&65535;} A[f.name]=v;o+=2*c; }
    else if(f.enc==='d8'){ const s=new Uint8Array(buf,o,c),v=new Uint8Array(c); const w=f.shape[f.shape.length-1],pl=f.shape[f.shape.length-2]*w; for(let q=0;q<c;q+=pl)for(let i=0;i<pl;i++){const k=q+i,x=i%w; v[k]=(s[k]+(x?v[k-1]:0)+(i>=w?v[k-w]:0)-(x&&i>=w?v[k-w-1]:0))&255;} A[f.name]=v;o+=c; }
    else { A[f.name]=new Float32Array(buf.slice(o,o+4*c));o+=4*c; } }
  return {h,A}; }
// ---------- GL helpers
function tex(i,ifmt,w,h,fmt,type,data,lin){ const t=gl.createTexture(); gl.activeTexture(gl.TEXTURE0+7); gl.bindTexture(gl.TEXTURE_2D,t); gl.pixelStorei(gl.UNPACK_ALIGNMENT,1); gl.texImage2D(gl.TEXTURE_2D,0,ifmt,w,h,0,fmt,type,data); for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,lin?gl.LINEAR:gl.NEAREST); for(const p of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,p,gl.CLAMP_TO_EDGE); return t; }
function prog(v,f){ const p=gl.createProgram(); for(const [t,s] of [[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){ const h=gl.createShader(t); gl.shaderSource(h,s); gl.compileShader(h); if(!gl.getShaderParameter(h,gl.COMPILE_STATUS)){const e=gl.getShaderInfoLog(h);console.error(e);fail('Shader error: '+e.slice(0,300));} gl.attachShader(p,h);} gl.bindAttribLocation(p,0,'aP'); gl.linkProgram(p); if(!gl.getProgramParameter(p,gl.LINK_STATUS))fail('Link: '+gl.getProgramInfoLog(p)); const u={}; const n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS); for(let i=0;i<n;i++){const a=gl.getActiveUniform(p,i);u[a.name]=gl.getUniformLocation(p,a.name);} return {p,u}; }
const src=id=>document.getElementById(id).textContent.trim(); const C=src('s-common'); const P=prog(C+'\n'+src('s-vert'),C+'\n'+src('s-frag'));
const PV='#version 300 es\nin vec2 aP;void main(){gl_Position=vec4(aP.x>0.?3.:-1.,aP.y>0.?3.:-1.,0.,1.);}';
const PR=prog(PV,C+`\nuniform vec2 uQ;uniform float uRef,uPx;uniform int uWhat;out vec4 o;void main(){Surf s=surf(uQ,uPx);float v=uWhat==0?s.top:uWhat==1?s.bed:s.depth+uRef;uint n=uint(clamp((v-uRef+512.)/1024.,0.,1.)*16777215.);o=vec4(n>>16&255u,n>>8&255u,n&255u,255u)/255.;}`);
const M=96; const grid=(()=>{const v=[],ix=[];for(let j=-M;j<=M;j++)for(let i=-M;i<=M;i++)v.push(i,j);const w=2*M+1;for(let j=0;j<2*M;j++)for(let i=0;i<2*M;i++){const a=j*w+i;ix.push(a,a+1,a+w,a+1,a+w+1,a+w);}const va=gl.createVertexArray();gl.bindVertexArray(va);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(v),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);const e=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,e);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(ix),gl.STATIC_DRAW);return{va,n:ix.length}})();
const PS=prog('#version 300 es\nin vec2 aP;out vec2 q;void main(){q=vec2(aP.x>0.?3.:-1.,aP.y>0.?3.:-1.);gl_Position=vec4(q,.99999,1.);}',`#version 300 es
precision highp float;in vec2 q;out vec4 o;uniform vec3 uF,uRt,uUp,uSun;uniform vec2 uT;void main(){vec3 v=normalize(uF+uRt*q.x*uT.x+uUp*q.y*uT.y);float h=max(v.z,.10);vec3 c=mix(vec3(.70,.78,.84),vec3(.24,.42,.68),pow(h,.55));float s=max(dot(v,uSun),0.);c+=vec3(1.,.85,.6)*(pow(s,600.)*3.+pow(s,8.)*.10);c*=.94;c=c/(1.+c*.22)*1.16;o=vec4(pow(clamp(c,0.,1.),vec3(1./2.2)),1.);}`);
const tri=(()=>{const va=gl.createVertexArray();gl.bindVertexArray(va);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);return va})();
const pfb=(()=>{const t=tex(0,gl.RGBA8,1,1,gl.RGBA,gl.UNSIGNED_BYTE,null,false),f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);gl.bindFramebuffer(gl.FRAMEBUFFER,null);return f})();
// ---------- world
const half=new Uint16Array(65536); const f2h=(()=>{const f=new Float32Array(1),i=new Int32Array(f.buffer);return v=>{f[0]=v;const x=i[0],s=x>>16&32768;let e=(x>>23&255)-112,m=x>>12&2047;if(e<=0)return s;if(e>30)return s|31743;return (s|e<<10|m>>1)+(m&1)}})();
let T={};
function H(x,y){ const Z=D.z; let u=x/10-.5,v=y/10-.5; u=Math.max(0,Math.min(N-1.001,u));v=Math.max(0,Math.min(N-1.001,v)); const i=u|0,j=v|0,f=u-i,g=v-j,k=j*N+i; return (Z[k]*(1-f)+Z[k+1]*f)*(1-g)+(Z[k+N]*(1-f)+Z[k+N+1]*f)*g; }
// Exact channel segments, in a spatial index independent of camera and level of detail.
// A bin stores a range of endpoint pairs, never an interpolation of signed distances.
// The 20 m tiles bound a spatial search. Intersection is on the native
// triangles at the requested position. A tile is never an inundation mask.
function pondIndex(A){
  const n=1280,v=A.pondFace,map=new Map(),idx=new Float32Array(n*n*2);
  const tile=x=>Math.min(n-1,Math.max(0,Math.floor(x/20)));
  for(let a=0;a<v.length;a+=12){
    const x0=tile(Math.min(v[a],v[a+4],v[a+8])),x1=tile(Math.max(v[a],v[a+4],v[a+8]));
    const y0=tile(Math.min(v[a+1],v[a+5],v[a+9])),y1=tile(Math.max(v[a+1],v[a+5],v[a+9]));
    for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
      const k=y*n+x; if(!map.has(k))map.set(k,[]);map.get(k).push(a);
    }
  }
  let count=0;
  for(const [key,faces] of map){idx[2*key]=count;idx[2*key+1]=faces.length;count+=faces.length}
  const H=Math.max(1,Math.ceil(count*3/2048)),triangles=new Float32Array(2048*H*4);
  if(H>gl.getParameter(gl.MAX_TEXTURE_SIZE))throw Error('Pond table exceeds GPU texture size');
  let dst=0;
  for(const faces of map.values())for(const a of faces){triangles.set(v.subarray(a,a+12),dst);dst+=12}
  T.r=tex(0,gl.RG32F,n,n,gl.RG,gl.FLOAT,idx,false);
  T.pond=tex(0,gl.RGBA32F,2048,H,gl.RGBA,gl.FLOAT,triangles,false);
  D.pondMap=map;
}
function pondAt(x,y){
  const v=D.A.pondFace,faces=D.pondMap.get(1280*Math.floor(y/20)+Math.floor(x/20)); if(!faces)return -1e5;
  for(const a of faces){
    const X=x-v[a],Y=y-v[a+1],ux=v[a+4]-v[a],uy=v[a+5]-v[a+1],vx=v[a+8]-v[a],vy=v[a+9]-v[a+1];
    const det=ux*vy-uy*vx,u=(X*vy-Y*vx)/det,r=(ux*Y-uy*X)/det,w=1-u-r;
    if(Math.min(u,r,w)>=-1e-6)return w*v[a+2]+u*v[a+6]+r*v[a+10];
  }
  return -1e5;
}
function channelIndex(A){
  const n=1280,cells=n*n,counts=new Uint32Array(cells),idx=new Float32Array(2*cells);
  function visit(emit){
    for(const [first,end] of D.h.rivers)for(let i=first;i<end-1;i++){
      const x=A.rx[i],y=A.ry[i],X=A.rx[i+1],Y=A.ry[i+1],pad=Math.max(12,2.1*Math.max(A.rw[i],A.rw[i+1]));
      const xl=Math.max(0,Math.floor((Math.min(x,X)-pad)/20)),xh=Math.min(n-1,Math.floor((Math.max(x,X)+pad)/20));
      const yl=Math.max(0,Math.floor((Math.min(y,Y)-pad)/20)),yh=Math.min(n-1,Math.floor((Math.max(y,Y)+pad)/20));
      for(let j=yl;j<=yh;j++)for(let k=xl;k<=xh;k++)emit(j*n+k,i);
    }
  }
  visit(k=>counts[k]++);
  let size=0;
  for(let k=0;k<cells;k++){idx[2*k]=size;idx[2*k+1]=counts[k];size+=counts[k];counts[k]=0;}
  const height=Math.max(1,Math.ceil(2*size/2048));
  if(height>gl.getParameter(gl.MAX_TEXTURE_SIZE))throw Error('Stream index exceeds GPU texture size');
  const pairs=new Float32Array(2048*height*4);
  const depths=new Float32Array(2048*height*4), links=new Uint32Array(size);D.spatial={idx,links};
  visit((k,i)=>{
    const ref=idx[k*2]+counts[k]++;links[ref]=i;let offset=8*ref;
    for(let j=i;j<i+2;j++){const off=offset;depths[off]=A.rbank[j];depths[off+1]=A.rmean[j];depths[off+3]=A.rbend[j];
      depths[off+2]=A.ctlOffset[j];pairs[offset++]=A.rx[j];pairs[offset++]=A.ry[j];pairs[offset++]=A.rz[j];pairs[offset++]=A.rw[j];}
  });
  // Each strip shares one control with its successor. The pre-junction flux is held
  // along each donor. The new flux first enters at the receiving segment.
  const nh=Math.max(1,Math.ceil(A.ctlRise.length/2048)),c=new Float32Array(2048*nh*4);
  if(nh>gl.getParameter(gl.MAX_TEXTURE_SIZE))throw Error('Hydraulic observation table is too large');
  for(let i=0;i<A.ctlOffset.length;i++){
    for(let j=A.ctlOffset[i];j<(i+1<A.ctlOffset.length?A.ctlOffset[i+1]:A.ctlRise.length);j++){
      c[4*j]=A.ctlRise[j];c[4*j+1]=A.ctlArea[j];c[4*j+2]=A.rq[i];
    }
  }
  T.control=tex(0,gl.RGBA32F,2048,nh,gl.RGBA,gl.FLOAT,c,false);
  T.depths=tex(0,gl.RGBA32F,2048,height,gl.RGBA,gl.FLOAT,depths,false);
  T.spans=tex(0,gl.RG32F,n,n,gl.RG,gl.FLOAT,idx,false);
  T.endpoints=tex(0,gl.RGBA32F,2048,height,gl.RGBA,gl.FLOAT,pairs,false);
}
async function load(id){
 if(busy&&D)return;busy=true;stopFollow();
 $('#isl').disabled=true;$('#places').disabled=true;$('#secbox').style.display='none';$('#secb').setAttribute('aria-pressed','false');st.mode='look'; $('#load').style.display='flex'; await new Promise(r=>setTimeout(r,30)); const {h,A}=await unpack(id); if(D){for(const t of new Set(Object.values(T)))if(t&&gl.isTexture(t))gl.deleteTexture(t)} D={h,A,id}; seed=id; const z=new Float32Array(N*N); for(let i=0;i<N*N;i++)z[i]=A.hgt[i]*h.zq+h.z0; D.z=z; for(const k in T)gl.deleteTexture(T[k]); T={};
  channelIndex(A); plantKey='';
  T.h=tex(0,gl.R32F,N,N,gl.RED,gl.FLOAT,z,false); pondIndex(A);
  const q=1280,pk=n=>{const a=[0,1,2,3].map(i=>A[n+i]);const o=new Uint8Array(q*q*4);for(let i=0;i<q*q;i++){o[4*i]=a[0][i];o[4*i+1]=a[1][i];o[4*i+2]=a[2][i];o[4*i+3]=a[3][i];}return o}; for(const n of ['a','b','c','g'])T[n]=tex(0,gl.RGBA8,q,q,gl.RGBA,gl.UNSIGNED_BYTE,pk(n),true);
  T.hydro=A.h0?tex(0,gl.RGBA8,q,q,gl.RGBA,gl.UNSIGNED_BYTE,pk('h'),true):tex(0,gl.RGBA8,1,1,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(4),false);
  T.basin=A.basin?tex(0,gl.R8,q,q,gl.RED,gl.UNSIGNED_BYTE,A.basin,false):tex(0,gl.R8,1,1,gl.RED,gl.UNSIGNED_BYTE,new Uint8Array(1),false);
  D.counts=new Uint32Array(256);
  if(A.basin)for(const c of A.basin)D.counts[c]++;
  st.basin=1;st.basinOn=false;st.mark=st.mark2=null;
  $('#card').style.display='none';
  if((st.layer===14&&!A.basin)||(st.layer>=10&&st.layer<=13&&!A.h0)){$('#layer').value=9;st.layer=0}
  const zi=new Uint8Array(4*4); T.i0=tex(0,gl.R16F,1,1,gl.RED,gl.HALF_FLOAT,new Uint16Array(1),false); T.rz=tex(0,gl.RGBA16F,1,1,gl.RGBA,gl.HALF_FLOAT,new Uint16Array(4),false);
  st.hist=-1; updateLayers(); $('#time').max=h.hist.t.length; $('#time').value=h.hist.t.length; timeLabel(); buildPlaces();busy=false;$('#isl').disabled=false;$('#places').disabled=false; $('#load').style.display='none'; need=3; store.set('isl-seed',id); }
// ---------- probe exact surface (same function the picture uses)
function org(x,y){return [Math.floor(x/512)*512,Math.floor(y/512)*512]}
function common(u,O){ const b=(n,t,i)=>{gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,t);if(u[n]!==undefined)gl.uniform1i(u[n],i)}; const hs=st.hist>=0; b('uH',hs?T.hh:T.h,0);b('uR',hs?T.hr:T.r,1);b('uA',T.a,2);b('uB',T.b,3);b('uC',T.c,4);b('uG',T.g,5);b('uIce',hs?T.hi:T.i0,6);b('uHydro',T.hydro,8);b('uDrain',T.basin,9);b('uSpans',T.spans,10);b('uEndpoints',T.endpoints,11);b('uSections',T.depths,12);b('uControl',T.control,14);b('uPond',T.pond,15); gl.uniform1f(u.CELL,hs?80:10);gl.uniform1i(u.uN,hs?320:N); gl.uniform2f(u.uO,O[0],O[1]); gl.uniform1f(u.uDetail,hs?0:st.detail); const j=D.h.joints; gl.uniform4f(u.uJ,j[0],j[1],j[2],j[3]); gl.uniform2f(u.uFol,D.h.fol[0],D.h.fol[1]); gl.uniform1f(u.uSea,hs?D.h.hist.sea[st.hist]:(D.h.sea||0));gl.uniform1f(u.uTide,st.tide); }
function probe(x,y,what=0,px=.01){ const O=org(x,y),ref=Math.round(st.hist>=0?D.hz[Math.min(319,Math.max(0,y/80|0))*320+Math.min(319,Math.max(0,x/80|0))]:H(x,y)); gl.useProgram(PR.p); common(PR.u,O); gl.uniform2f(PR.u.uQ,x-O[0],y-O[1]);gl.uniform1f(PR.u.uRef,ref);gl.uniform1f(PR.u.uPx,px);gl.uniform1i(PR.u.uWhat,what); gl.bindFramebuffer(gl.FRAMEBUFFER,pfb);gl.viewport(0,0,1,1);gl.disable(gl.DEPTH_TEST);gl.bindVertexArray(tri);gl.drawArrays(gl.TRIANGLES,0,3);const o=new Uint8Array(4);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,o);gl.bindFramebuffer(gl.FRAMEBUFFER,null); const v=((o[0]<<16)+(o[1]<<8)+o[2])/16777215*1024-512; return what===2?v:v+ref; }
// ---------- plants: positions are fixed to the ground by the same cell hash idea, density comes from the plant model
const mul32=(a,b)=>Math.imul(a,b); const hu=x=>{x^=x>>>16;x=mul32(x,0x7feb352d);x^=x>>>15;x=mul32(x,0x846ca68b);x^=x>>>16;return x>>>0}; const hs=(x,y,s)=>hu((hu(mul32(x,0x9e3779b1)>>>0)^hu((mul32(y,0x85ebca77)^mul32(s,0xc2b2ae3d))>>>0))>>>0); const rnd=s=>()=>{s=hu(s+0x9e3779b9>>>0);return s/4294967296};
function treeMesh(seed,cl,sub){
  // All dimensions are in fractions of instance height. Each leaf mass grows
  // from a stem or twig endpoint. The basal segment stays at the plant anchor.
  const R=rnd(seed),v=[],ix=[],TAU=Math.PI*2;
  const add=(a,b,t=1)=>a.map((x,i)=>x+t*b[i]), minus=(a,b)=>add(a,b,-1);
  const unit=a=>a.map(x=>x/Math.hypot(...a));
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const radial=(a,r,z)=>[r*Math.cos(a),r*Math.sin(a),z];
  const join=(b,n)=>{for(let i=0;i<n;i++){
    const p=b+i,q=b+(i+1)%n;
    ix.push(p,q,p+n,q,q+n,p+n);
  }};
  function wood(path,rr,n){
    const b=v.length/7;
    const lift=unit(minus(path[path.length-1],path[0]));
    const ref=Math.abs(lift[0])<.78?[1,0,0]:[0,1,0];
    let frame=unit(cross(lift,ref));
    path.forEach((p,k)=>{
      const up=unit(minus(path[Math.min(path.length-1,k+1)],path[Math.max(0,k-1)]));
      const left=unit(cross(up,frame));
      frame=cross(left,up);
      for(let i=0;i<n;i++){
        const a=TAU*i/n, dir=add(frame.map(x=>x*Math.cos(a)),left,Math.sin(a));
        const r=rr[k]*(k===1&&n===7?(i%2?1.24:.91):1);
        v.push(...add(p,dir,r),...unit(add(dir,up,.035)),0);
      }
      if(k)join(b+(k-1)*n,n);
    });
  }
  // Staggered irregular rings avoid the latitude seams of stacked spheres.
  function tuft(center,turn,r,w,h,detail){
    const b=v.length/7,n=detail?6:4,c=Math.cos(turn),s=Math.sin(turn);
    const rotate=([x,y,z])=>[x*c-y*s,x*s+y*c,z];
    const put=([x,y,z])=>{
      const gain=detail?.82+.34*R():1;
      const off=rotate([x*r*gain+.26*r*z,y*w*gain,h*z*gain]);
      const norm=unit(add(rotate([x*h/r,y*h/w,z]),[center[0],center[1],.16]));
      v.push(...add(center,off),...norm,.27+.67*center[2]+.16*z);
    };
    if(detail){
      for(let k=0;k<2;k++)for(let i=0;i<n;i++){
        put(radial(TAU*(i+.50*k)/n,k?.89:.96,k?.44:-.36));
      }
      join(b,n);
    }else for(let i=0;i<n;i++)put(radial(TAU*i/n,1,0));
    const top=v.length/7,m=b+(detail?n:0);
    put([0,0,1]);put([0,0,-1]);
    for(let i=0;i<n;i++){
      const j=(i+1)%n;
      ix.push(m+i,m+j,top,b+j,b+i,top+1);
    }
  }
  if(!sub){
    wood([[0,0,-.06],[.012,.012,.76]],[.024,.006],4);
    // One continuous off-axis shell for the distance mesh. Three overlapping
    // crowns would spend the same budget on mostly hidden interior faces.
    const b=v.length/7,n=8;
    for(let j=0;j<2;j++){
      const z=[.444,.797][j],radius=[.272,.235][j];
      const middle=radial(2.4*j,.042,z);
      for(let i=0;i<n;i++){
        const a=TAU*(i+.46*j)/n,r=radius*(.88+.26*R());
        const p=add(middle,radial(a,r,(R()-.5)*.102));
        v.push(...p,...unit(radial(a,1,[-.38,.55][j])),.26+.74*p[2]);
      }
      if(j)join(b+(j-1)*n,n);
    }
    const top=v.length/7;
    v.push(.04,-.018,1,0,0,1,1.07,0,0,.275,0,0,-1,.315);
    for(let i=0;i<n;i++){
      const j=(i+1)%n;
      ix.push(top-n+i,top-n+j,top,b+j,b+i,top+1);
    }
  }else{
    const trunk=[[0,0,-.06],[0,0,0],[0,0,.105]];
    const lean=radial(TAU*R(),.012+.033*R(),0);
    for(const z of [.27,.43,.59,.735,.855]){
      trunk.push(add(radial(TAU*R(),.004+.014*R(),z),lean,z));
    }
    wood(trunk,[.03,.029,.019,.015,.011,.008,.005,.002],7);
    const phase=TAU*R();
    for(let i=0;i<7;i++){
      const t=i/6,a=phase+i*2.4+.47*(R()-.5);
      const along=.06+3.16*t+.25*R(),k=3+Math.floor(along);
      const origin=add(trunk[k],minus(trunk[k+1],trunk[k]),along%1);
      const reach=(.155+.065*R())*(1-.49*t*t);
      const rise=(.119+.124*R())*(1-.39*t);
      const elbow=add(origin,radial(a+.25*(R()-.5),reach*.57,rise*.36));
      const tip=add(origin,radial(a,reach,rise));
      const fork=a+(R()<.5?1:-1)*(.88+.61*R());
      const spur=add(elbow,radial(fork,reach*.52,.062+.055*R()));
      wood([origin,elbow,tip],[.009-.004*t,.005-.002*t,.0018],4);
      wood([elbow,spur],[.0038,.0012],3);
      const size=(.12+.043*R())*(1-.18*t);
      tuft(tip,a,1.12*size,size,.84*size,true);
      tuft(spur,fork,.94*size,.85*size,.71*size,true);
      if(i%2===0 || i===3)tuft(elbow,a,.064,.077,.072,false);
    }
    tuft(trunk[7],phase,.128,.135,.147,true);
    tuft(trunk[6],phase+2,.152,.157,.129,true);
  }
  const va=gl.createVertexArray();gl.bindVertexArray(va);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(v),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,28,0);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,4,gl.FLOAT,false,28,12);const e=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,e);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(ix),gl.STATIC_DRAW);const ib=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,ib);for(const [l,o] of [[2,0],[3,16]]){gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,4,gl.FLOAT,false,32,o);gl.vertexAttribDivisor(l,1);}return{va,n:ix.length,ib,c:0}; }
const PT=(()=>{const v=`#version 300 es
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
`,f=`#version 300 es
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
`; const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const q=gl.createShader(t);gl.shaderSource(q,s);gl.compileShader(q);if(!gl.getShaderParameter(q,gl.COMPILE_STATUS))console.error(gl.getShaderInfoLog(q));gl.attachShader(p,q)}gl.linkProgram(p);const u={};for(const n of['uVP','uCam','uSun'])u[n]=gl.getUniformLocation(p,n);return{p,u}})();
const near3=[11,23,37].map(s=>treeMesh(s,24,1)),far1=[treeMesh(5,4,0)]; let plantKey='';
function plants(e){ const key=[seed,Math.round(e[0]/12),Math.round(e[1]/12),Math.round(cam.d/60)].join(); if(key===plantKey)return; plantKey=key; const A=D.A,L=[[],[],[]],Fr=[]; const Rm=430,Rn=95; const put=(cell,R0,fld,s,hmin,hmax,pw,col)=>{ const x0=Math.floor((e[0]-R0)/cell),x1=Math.floor((e[0]+R0)/cell),y0=Math.floor((e[1]-R0)/cell),y1=Math.floor((e[1]+R0)/cell); for(let j=y0;j<=y1;j++)for(let i=x0;i<=x1;i++){ const h=hs(i,j,s),h2=hu(h+77>>>0),h3=hu(h2+13>>>0); const x=(i+.1+.8*(h&65535)/65535)*cell,y=(j+.1+.8*(h>>>16)/65535)*cell; const d=Math.hypot(x-e[0],y-e[1]); if(d>R0*(.42+.58*((h3>>>16)/65535))||x<20||y<20||x>W-20||y>W-20)continue; const k=(y/20|0)*1280+(x/20|0); const dn=A[fld][k]/255; if(dn<.07)continue; const cl=.5*(1+Math.sin(x*.071+3*Math.sin(y*.023))*Math.sin(y*.083+3*Math.sin(x*.019))),dc=dn>.75?dn:dn*Math.min(1.35,Math.max(0,(cl-(1-dn)*.62)*2.6)); if((h2&65535)/65535>Math.pow(dc,pw)*.92)continue; const z=H(x,y); if(z<1.2)continue; const sx=(H(x+5,y)-H(x-5,y))/10,sy=(H(x,y+5)-H(x,y-5))/10; if(sx*sx+sy*sy>2.4)continue; const r=nearW(x,y); if(r)continue; const u=(h2>>>16)/65535,alt=Math.max(.35,Math.min(1,(1080-z)/520)); const q=(h3&65535)/65535,sz=(hmin+(hmax-hmin)*u*u*(q>.93?1.35:1))*(fld==='b0'?alt:1); const o=(d<Rn*(sz>5?1:.38)?L[h3%3]:Fr); o.push(x,y,z-.2-.1*sz*Math.min(1,Math.hypot(sx,sy)*.3),sz,col[0]*(.75+.5*q),col[1]*(.78+.42*q),col[2]*(.7+.5*u),q*6.28); } };
  if(e[2]-Math.max(0,H(e[0],e[1]))<520){ put(5.0,Rm,'b0',1,8,23,1.15,[.078,.120,.048]); put(3.1,170,'b1',2,.8,3.2,1.2,[.16,.19,.08]); if(cam.d<400){put(.95,30,'b0',3,.45,1.5,.6,[.15,.24,.07]);put(1.4,34,'b3',4,.3,.8,.7,[.27,.32,.13]);} } near3.forEach((m,i)=>up3(m,L[i])); up3(far1[0],Fr); }
function up3(m,a){ m.c=a.length/8; gl.bindBuffer(gl.ARRAY_BUFFER,m.ib); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(a),gl.DYNAMIC_DRAW); }
function nearW(x,y){
  const k=(y/20|0)*1280+(x/20|0),A=D.A,{idx,links}=D.spatial;
  if(pondAt(x,y)>H(x,y))return true;
  for(let j=idx[2*k];j<idx[2*k]+idx[2*k+1];j++){
    const i=links[j],dx=A.rx[i+1]-A.rx[i],dy=A.ry[i+1]-A.ry[i],px=x-A.rx[i],py=y-A.ry[i],t=Math.max(0,Math.min(1,(px*dx+py*dy)/Math.max(.0001,dx*dx+dy*dy)));
    if(Math.hypot(px-t*dx,py-t*dy)<(A.rw[i]+t*(A.rw[i+1]-A.rw[i]))*1.25+.6)return true;
  }return false;
}
const h2f=h=>{const s=h&32768?-1:1,e=h>>10&31,m=h&1023;return e===0?s*m*Math.pow(2,-24):s*(1+m/1024)*Math.pow(2,e-15)};
function drawPlants(e,mm,sun){ if(st.hist>=0||st.bare||st.layer||e[2]>D.z[0]+4000)return; plants(e); if(!near3[0].c&&!far1[0].c&&!near3[1].c)return; gl.useProgram(PT.p); const O=org(cam.x,cam.y); const m=new Float32Array(mm.m); gl.uniformMatrix4fv(PT.u.uVP,false,m); gl.uniform3f(PT.u.uCam,e[0],e[1],e[2]); gl.uniform3f(PT.u.uSun,...sun); for(const t of [...near3,...far1]){ if(!t.c)continue; gl.bindVertexArray(t.va); gl.drawElementsInstanced(gl.TRIANGLES,t.n,gl.UNSIGNED_SHORT,0,t.c); } }
// ---------- exact surface patches for measurement (n x n samples, dx apart, centred at x,y)
const PG=prog(PV,C+`\nuniform vec2 uQ;uniform float uRef,uPx;uniform int uWhat;out vec4 o;void main(){vec2 q=uQ+(gl_FragCoord.xy-.5)*uPx;Surf s=surf(q,uPx);float v=uWhat==0?s.top:uWhat==1?s.bed:uWhat==2?s.depth+uRef:s.b0.x;uint n=uint(clamp((v-uRef+1024.)/2048.,0.,1.)*16777215.);o=vec4(n>>16&255u,n>>8&255u,n&255u,255u)/255.;}`);
function patch(x,y,n,dx,what=1){ const O=org(x,y),ref=Math.round(H(x,y)); const t=tex(0,gl.RGBA8,n,n,gl.RGBA,gl.UNSIGNED_BYTE,null,false),f=gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0); gl.useProgram(PG.p);common(PG.u,O);gl.uniform2f(PG.u.uQ,x-O[0]-(n-1)/2*dx,y-O[1]-(n-1)/2*dx);gl.uniform1f(PG.u.uRef,ref);gl.uniform1f(PG.u.uPx,dx);gl.uniform1i(PG.u.uWhat,what);gl.viewport(0,0,n,n);gl.disable(gl.DEPTH_TEST);gl.bindVertexArray(tri);gl.drawArrays(gl.TRIANGLES,0,3);const b=new Uint8Array(n*n*4);gl.readPixels(0,0,n,n,gl.RGBA,gl.UNSIGNED_BYTE,b);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(f);gl.deleteTexture(t);const r=new Float32Array(n*n);for(let i=0;i<n*n;i++)r[i]=((b[4*i]<<16)+(b[4*i+1]<<8)+b[4*i+2])/16777215*2048-1024+(what===2?0:ref);return r;}
// ---------- camera
const rad=Math.PI/180; function eye(){ const p=cam.pitch*rad,y=cam.yaw*rad; return [cam.x-Math.sin(y)*Math.cos(p)*cam.d, cam.y-Math.cos(y)*Math.cos(p)*cam.d, cam.z+Math.sin(p)*cam.d]; }
function mats(e,asp){ const p=cam.pitch*rad,y=cam.yaw*rad; const f=[Math.sin(y)*Math.cos(p),Math.cos(y)*Math.cos(p),-Math.sin(p)],r=[Math.cos(y),-Math.sin(y),0],u=[r[1]*f[2]-r[2]*f[1],r[2]*f[0]-r[0]*f[2],r[0]*f[1]-r[1]*f[0]]; const h=Math.tan(FOV()/2),n=Math.max(.004,cam.d*.02),F=Math.max(90000,cam.d*4),a=1/(h*asp),b=1/h,c=-(F+n)/(F-n),d=-2*F*n/(F-n);
  return {f,r,u,h,m:new Float32Array([r[0]*a,u[0]*b,-f[0]*c,f[0], r[1]*a,u[1]*b,-f[1]*c,f[1], r[2]*a,u[2]*b,-f[2]*c,f[2], 0,0,d,0])}; }
function HD(){ return Math.min(58000,Math.max(36900,24900/(2*Math.tan(FOV()/2)*innerWidth/innerHeight))); }
function FOV(){ return (innerWidth<innerHeight?50:40)*Math.PI/180; }
function clampCam(){ cam.d=Math.max(.12,Math.min(60000,cam.d)); cam.pitch=Math.max(cam.d>4000?12:4,Math.min(89.5,cam.pitch)); cam.x=Math.max(50,Math.min(W-50,cam.x));cam.y=Math.max(50,Math.min(W-50,cam.y)); }
function settle(){ cam.z=probe(cam.x,cam.y,0,Math.max(.005,cam.d*.002)); if(cam.d<6000){ for(let k=0;k<6;k++){ const e=eye(); const g=probe(e[0],e[1],0,Math.max(.01,cam.d*.004)); if(e[2]>g+Math.min(1.6,cam.d*.12))break; cam.pitch=Math.min(89,cam.pitch+4); } } }
let t0=performance.now(),ft=[];
function draw(sc=1){ const w=cv.width,h=cv.height; const e=eye(),mm=mats(e,w/h),O=org(cam.x,cam.y); gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,w,h);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.clearColor(.62,.72,.80,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT); {const a=st.sun*rad,b=st.alt*rad;gl.useProgram(PS.p);gl.depthMask(false);gl.uniform3f(PS.u.uF,...mm.f);gl.uniform3f(PS.u.uRt,...mm.r);gl.uniform3f(PS.u.uUp,...mm.u);gl.uniform3f(PS.u.uSun,Math.sin(a)*Math.cos(b),Math.cos(a)*Math.cos(b),Math.sin(b));gl.uniform2f(PS.u.uT,mm.h*w/h,mm.h);gl.bindVertexArray(tri);gl.drawArrays(gl.TRIANGLES,0,3);gl.depthMask(true);} gl.useProgram(P.p); const u=P.u; common(u,O); gl.uniformMatrix4fv(u.uVP,false,mm.m); gl.uniform3f(u.uCam,e[0]-O[0],e[1]-O[1],e[2]); const a=st.sun*rad,b=st.alt*rad; gl.uniform3f(u.uSun,Math.sin(a)*Math.cos(b),Math.cos(a)*Math.cos(b),Math.sin(b)); gl.uniform1f(u.uTime,(performance.now()-t0)/1000%600); gl.uniform1f(u.uPix,2*mm.h/h); gl.uniform1i(u.uLayer,st.hist>=0?0:st.layer);gl.uniform1i(u.uBasin,st.hist<0&&(st.basinOn||st.layer===14)?st.basin:0);gl.uniform1f(u.uBare,st.bare);gl.uniform1f(u.uQual,quality);gl.uniform1f(u.uCanopy,1);gl.uniform1f(u.uVE,1);gl.uniform1f(u.uHistOn,st.hist>=0?1:0);gl.uniform1f(u.uHalf,M);
  const k=st.mark; gl.uniform4f(u.uMark,k?k[0]-O[0]:0,k?k[1]-O[1]:0,0,k&&!st.mark2?Math.max(.02,cam.d*.012):0); const k2=st.mark2; gl.uniform4f(u.uMark2,k2?k2[0]-O[0]:0,k2?k2[1]-O[1]:0,0,k2?1:0);
  gl.bindVertexArray(grid.va); let lv=Math.max(-9,Math.floor(Math.log2(cam.d*.0024))); const top=11; let hole=[0,0,0]; for(let L=lv;L<=top;L++){ const s=Math.pow(2,L); const cx=Math.round(cam.x/(2*s))*2*s-O[0],cy=Math.round(cam.y/(2*s))*2*s-O[1]; gl.uniform1f(u.uS,s);gl.uniform2f(u.uSnap,cx,cy);gl.uniform2f(u.uCtr,cx,cy);gl.uniform3f(u.uHole,hole[0],hole[1],hole[2]); gl.drawElements(gl.TRIANGLES,grid.n,gl.UNSIGNED_SHORT,0); hole=[cx,cy,s*(M-1.5)]; if(s*M>120000)break; } drawPlants(e,mm,[Math.sin(a)*Math.cos(b),Math.cos(a)*Math.cos(b),Math.sin(b)]); }
function size(full){ const r=Math.min(devicePixelRatio||1,2)*(full?1:scale); const w=Math.max(2,Math.round(cv.clientWidth*r)),h=Math.max(2,Math.round(cv.clientHeight*r)); if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;} }
let moving=0,last=0; function frame(t){ requestAnimationFrame(frame); if(busy||!D||fly)return void(fly&&step(t)); if(need>0||moving>0||(!st.bare&&cam.d<1000&&st.hist<0&&document.visibilityState==="visible")){ if(moving>0){moving--; if(!moving)need=2;} const full=moving===0; size(full); const a=performance.now(); draw(); if(!full){ gl.finish&&0; const dt=t-last; if(dt<200){ft.push(dt);if(ft.length>12){ft.sort((a,b)=>a-b);const m=ft[6];ft=[];if(m>26&&scale>.4)scale*=.85;else if(m<18&&scale<1)scale=Math.min(1,scale*1.1);}} } if(need>0)need--; hud(); } last=t; }
let fly=null; function step(t){ const f=fly; if(!f.t0)f.t0=t; let k=Math.min(1,(t-f.t0)/f.ms); const q=k*k*(3-2*k); const lift=Math.sin(Math.PI*q)*f.lift; for(const n of ['x','y','yaw','pitch'])cam[n]=f.a[n]+(f.b[n]-f.a[n])*q; cam.d=Math.exp(Math.log(f.a.d)+(Math.log(f.b.d)-Math.log(f.a.d))*q+lift); settle(); size(false); draw(); hud(); if(k>=1){fly=null;Object.assign(cam,f.b);settle();need=2; f.done&&f.done();} }
function go(b,ms=1600,done){ b=Object.assign({},cam,b); let dy=((b.yaw-cam.yaw+540)%360)-180; b.yaw=cam.yaw+dy; const dist=Math.hypot(b.x-cam.x,b.y-cam.y); fly={a:Object.assign({},cam),b,ms:matchMedia('(prefers-reduced-motion:reduce)').matches?1:ms,lift:Math.min(3.5,Math.log(1+dist/Math.max(cam.d,b.d)/2)),done}; }
function touch(){moving=10}
// ---------- input
const pts=new Map(); let g0=null,downAt=null; cv.addEventListener('pointerdown',e=>{if(busy)return;stopFollow();cv.setPointerCapture(e.pointerId);pts.set(e.pointerId,[e.clientX,e.clientY]);g0=null;downAt=pts.size===1?[e.clientX,e.clientY,performance.now(),e.button,e.shiftKey]:null;fly=null;});
function gest(){const p=[...pts.values()];const cx=(p[0][0]+p[1][0])/2,cy=(p[0][1]+p[1][1])/2;return{cx,cy,l:Math.hypot(p[0][0]-p[1][0],p[0][1]-p[1][1]),a:Math.atan2(p[1][1]-p[0][1],p[1][0]-p[0][0])}}
cv.addEventListener('pointermove',e=>{ if(!pts.has(e.pointerId)||busy)return; const q=pts.get(e.pointerId),dx=e.clientX-q[0],dy=e.clientY-q[1]; pts.set(e.pointerId,[e.clientX,e.clientY]); if(pts.size===1){ if(downAt&&(downAt[3]===2||downAt[4]||e.ctrlKey)){cam.yaw+=dx*.3;cam.pitch+=dy*.25;} else { const k=cam.d*2*Math.tan(FOV()/2)/cv.clientHeight,y=cam.yaw*rad; const mx=-dx*k,my=dy*k/Math.max(.25,Math.sin(cam.pitch*rad)); cam.x+=mx*Math.cos(y)+my*Math.sin(y);cam.y+=-mx*Math.sin(y)+my*Math.cos(y);} } else if(pts.size===2){ const g=gest(); if(g0){ cam.d*=g0.l/Math.max(g.l,1); let da=(g.a-g0.a)/rad; da=((da+540)%360)-180; cam.yaw-=da; cam.pitch+=(g.cy-g0.cy)*.22; } g0=g; } clampCam();settle();touch(); });
const up=e=>{ const was=pts.size; pts.delete(e.pointerId); g0=null; if(was===1&&downAt&&Math.hypot(e.clientX-downAt[0],e.clientY-downAt[1])<8&&performance.now()-downAt[2]<450) tap(e.clientX,e.clientY); downAt=null; }; cv.addEventListener('pointerup',up); cv.addEventListener('pointercancel',e=>{pts.delete(e.pointerId);g0=null}); cv.addEventListener('contextmenu',e=>e.preventDefault());
cv.addEventListener('wheel',e=>{e.preventDefault();cam.d*=Math.exp(e.deltaY*.0014);clampCam();settle();touch();},{passive:false});
addEventListener('keydown',e=>{ if(e.target.tagName==='INPUT'||e.target.tagName==='SELECT')return; const k=e.key; const s=cam.d*.08,y=cam.yaw*rad; if(k==='ArrowUp'){cam.x+=Math.sin(y)*s;cam.y+=Math.cos(y)*s}else if(k==='ArrowDown'){cam.x-=Math.sin(y)*s;cam.y-=Math.cos(y)*s}else if(k==='ArrowLeft'){cam.x-=Math.cos(y)*s;cam.y+=Math.sin(y)*s}else if(k==='ArrowRight'){cam.x+=Math.cos(y)*s;cam.y-=Math.sin(y)*s}else if(k==='+'||k==='=')cam.d/=1.25;else if(k==='-')cam.d*=1.25;else if(k==='q')cam.yaw-=8;else if(k==='e')cam.yaw+=8;else if(k==='r')cam.pitch+=4;else if(k==='f')cam.pitch-=4;else return; e.preventDefault();clampCam();settle();touch(); });
addEventListener('resize',()=>need=2);
function pick(cx,cy){ const r=cv.getBoundingClientRect(),e=eye(),m=mats(e,r.width/r.height); const a=((cx-r.left)/r.width*2-1)*m.h*r.width/r.height,b=(1-(cy-r.top)/r.height*2)*m.h; const v=[0,1,2].map(i=>m.f[i]+m.r[i]*a+m.u[i]*b); const L=Math.hypot(...v); v.forEach((_,i)=>v[i]/=L); let t=cam.d*.02,pt=0; const sz=(x,y)=>cam.d<400?probe(x,y,0,Math.max(.005,cam.d*.003)):Math.max(H(x,y),0); const hgt=(x,y)=>st.hist>=0?cam.z:sz(x,y); for(let i=0;i<220;i++){ const x=e[0]+v[0]*t,y=e[1]+v[1]*t,z=e[2]+v[2]*t; const g=z-Math.max(hgt(x,y),-20); if(g<cam.d*.0008){ let lo=pt,hi=t; for(let k=0;k<14;k++){const q=(lo+hi)/2;(e[2]+v[2]*q>hgt(e[0]+v[0]*q,e[1]+v[1]*q))?lo=q:hi=q;} return [e[0]+v[0]*hi,e[1]+v[1]*hi]; } pt=t; t+=Math.max(g*.35,cam.d*.006); if(t>cam.d*60+3000)break; } return null; }
// ---------- information
const fmt=(v,u='')=>(Math.abs(v)>=1000?Math.round(v).toLocaleString():Math.abs(v)>=100?Math.round(v):Math.abs(v)>=10?v.toFixed(1):v.toFixed(2))+u; const len=m=>m>=1000?(m/1000).toFixed(m>=10000?0:1)+' km':m>=1?fmt(m,' m'):fmt(m*100,' cm');
const UN=['Orthogneiss','Schist and paragneiss','Granite','Sandstone, basal','Limestone','Mudstone','Sandstone, upper'];
function info(x,y){ const A=D.A,k=Math.min(1279,y/20|0)*1280+Math.min(1279,x/20|0); const g=(n)=>A[n][k]; const z=probe(x,y,1,.02),dep=probe(x,y,2,.02); const e=12,sx=(H(x+e,y)-H(x-e,y))/(2*e),sy=(H(x,y+e)-H(x,y-e))/(2*e); const sl=Math.atan(Math.hypot(sx,sy))/rad; const r=nearRiver(x,y,Math.max(30,Math.min(200,cam.d*.02))); const v=[['Forest',g('b0')],['Shrub',g('b1')],['Grass',g('b2')],['Wetland',g('b3')]].sort((a,b)=>b[1]-a[1]); const sed=Math.pow(2,g('a2')/255*12)*.02-.02,d50=Math.pow(2,g('g0')/255*14-13); return {x,y,z,dep,sl,unit:UN[g('a3')&7]||'',kind:KN[g('a3')>>3]||'',sed,d50,rain:g('c1')/255*13.5,ice:g('c2')/255*D.h.icemax,veg:v[0][1]>40?v[0][0]:'Bare ground', grass:g('b2')/255,
    basin:A.basin?.[k],hydro:A.h0?{depth:(2**(g('h0')/255*6)-1)/10,
    days:365*(g('h1')/255)**2,stress:g('h2')/255,deposit:(2**(g('h3')/255*12)-1)/100}:null,r}; }
function nearRiver(x,y,R){ const X=D.A.rx,Y=D.A.ry; let b=R*R,o=null; for(const r of D.h.rivers)for(let i=r[0];i<r[1];i++){const d=(X[i]-x)**2+(Y[i]-y)**2;if(d<b){b=d;o={i,r,dist:Math.sqrt(d)}}} return o; }
function tap(cx,cy){ const p=pick(cx,cy); if(!p||p[0]<0||p[1]<0||p[0]>W||p[1]>W)return; if(st.hist>=0){return} if(st.mode==='section'){ if(!st.mark||st.mark2){st.mark=p;st.mark2=null;$('#hint').textContent='Tap the other end';} else {st.mark2=p;section(st.mark,p);} need=2;return; } if(D.A.basin&&(st.basinOn||st.layer===14)){
    const b=D.A.basin[(p[1]/20|0)*1280+(p[0]/20|0)];
    if(b>0&&b<255){st.basin=b;showKey();need=2}
  }
  st.mark=p;st.mark2=null; card(p[0],p[1]); need=2; }
function card(x,y){ const q=info(x,y); const o=$('#card'); const E=x-W/2,Nn=y-W/2; let s=`<b>${q.dep>.02?(q.z+q.dep<.8?'Sea':'Water')+', '+len(q.dep)+' deep':fmt(q.z,' m')+' above sea'}</b><button class="x" id="cx" aria-label="Close">×</button><dl><dt>Ground slope</dt><dd>${q.sl.toFixed(0)}°</dd><dt>Rock</dt><dd>${q.unit}</dd><dt>Loose cover</dt><dd>${q.sed<.05?'none':len(q.sed)}${q.sed>.2?', median grain '+(q.d50>=.001?len(q.d50):(q.d50*1000).toFixed(1)+' mm'):''}</dd><dt>Kind of ground</dt><dd>${q.kind}</dd><dt>Rain</dt><dd>${q.rain.toFixed(1)} m a year</dd><dt>Late ice</dt><dd>${q.ice<8?'none':len(q.ice)}</dd>`; if(q.basin>0&&q.basin<255)s+=`<dt>Watershed</dt><dd>${q.basin} · ${(D.counts[q.basin]*.0004).toFixed(2)} km²</dd>`;
  if(q.dep<.05 && q.z>0){
    s+=`<dt>Potential cover</dt><dd>${q.veg} · ${Math.round(100*q.grass)}% grass</dd>`;
    if(q.hydro){
      const h=q.hydro;
      s+=`<dt>Water table</dt><dd>${h.depth>=6.299?'≥6.3 m':len(h.depth)} below bed</dd>
      <dt>Flood exposure</dt><dd>${h.days.toFixed(1)} days per year</dd>
      <dt>Water stress</dt><dd>${Math.round(100*h.stress)}%</dd>
      <dt>Overbank total</dt><dd>${h.deposit>40.94?'≥41 m':len(h.deposit)}</dd>`;
    }
  }
  if(q.r)s+=`<dt>Nearest river sample</dt><dd>${len(q.r.dist)} away</dd><dt>At sample</dt><dd>${fmt(D.A.rq[q.r.i])} m³/s mean flow, ${fmt(D.A.rw[q.r.i]*2)} m bank width</dd>`+ (D.A.rmean?`<dt>Normal depth</dt><dd>${fmt(D.A.rmean[q.r.i])} m · estimated</dd>`:'') +``; s+=`<dt>Position</dt><dd>${fmt(Math.abs(E),' m')} ${E<0?'W':'E'}, ${fmt(Math.abs(Nn),' m')} ${Nn<0?'S':'N'} of centre</dd></dl><div class="row"><button id="c1">Go closer</button>${q.r?'<button id="c2">Follow downstream</button><button id="c3">Follow upstream</button>':''}<button id="c4">Save place</button></div>`; o.innerHTML=s;o.style.display='block'; $('#cx').onclick=()=>{o.style.display='none';st.mark=null;need=2}; $('#c1').onclick=()=>go({x,y,d:Math.max(.25,cam.d/6),pitch:Math.max(18,Math.min(cam.pitch,42))}); if(q.r){$('#c2').onclick=()=>follow(q.r,1);$('#c3').onclick=()=>follow(q.r,-1)} $('#c4').onclick=()=>{ const l=JSON.parse(store.get('isl-pl')||'[]'); l.push({s:seed,n:`Saved ${l.length+1} (${Math.round(q.z)} m)`,c:{x,y,d:cam.d,yaw:cam.yaw,pitch:cam.pitch}}); const val=JSON.stringify(l);store.set('isl-pl',val);buildPlaces();$('#c4').textContent=store.get('isl-pl')===val?'Saved':'Storage unavailable'; }; }
let fol=null; function follow(q,dir){ const A=D.A,R=D.h.rivers; $('#card').style.display='none'; let r=q.r,i=q.i,path=[]; const seen=new Set();while(!seen.has(r)){seen.add(r); if(dir>0){ for(;i<r[1];i++)path.push(i); if(r[2]<0)break; i=r[2]; r=R.find(a=>i>=a[0]&&i<a[1]); if(!r)break; } else { for(;i>=r[0];i--)path.push(i); let b=null; for(const a of R)if(a[2]===r[0]&&(!b||A.rq[a[1]-2]>A.rq[b[1]-2]))b=a; if(!b)break; r=b;i=b[1]-1; } } if(path.length<3)return; stopFollow(); fol={path,s:0,dir}; $('#stop').style.display='block'; const dist=Math.max(60,Math.min(900,cam.d)); const run=()=>{ if(!fol)return; const k=Math.min(fol.path.length-1,fol.s+Math.max(2,Math.round(dist/28))); const a=fol.path[k],b=fol.path[Math.min(fol.path.length-1,k+Math.round(dist/10)+3)]; const yaw=Math.atan2(A.rx[b]-A.rx[a],A.ry[b]-A.ry[a])/rad; fol.s=k; go({x:A.rx[a],y:A.ry[a],d:dist,pitch:24,yaw:Math.hypot(A.rx[b]-A.rx[a],A.ry[b]-A.ry[a])>5?yaw:cam.yaw},1100,()=>{ if(fol&&fol.s<fol.path.length-1)run(); else stopFollow(); }); if(fly)fly.lift=0; $('#hint').textContent=`${fmt(A.rq[a])} m³/s, ${fmt(A.rz[a],' m')} above sea`; }; run(); }
function stopFollow(){fol=null;fly=null;$('#stop').style.display='none';$('#hint').textContent='';need=2}
// Query the actual surface once per location, preserving the 32-bit results.
let queryProgram;
function survey(xy,px,origin,substrate=false){
 if(!xy.length)return new Float32Array();
 if(!queryProgram) queryProgram=prog(PV,C+`
 uniform sampler2D sites;uniform float pitch;uniform int substrate;
 layout(location=0)out highp uvec4 values;
 void main(){vec2 p=texelFetch(sites,ivec2(gl_FragCoord.xy),0).xy;
   Surf s=surf(p,pitch);
   values=floatBitsToUint(vec4(s.bed,s.top,substrate==1?s.incident:s.depth,s.lag));}`);
 const width=Math.min(xy.length/2,1024),height=Math.ceil(xy.length/(width*2));
 if(height>gl.getParameter(gl.MAX_TEXTURE_SIZE))throw Error('Too many survey points');
 // Subtract in double precision before any texture upload. Absolute coordinates
 // round samples separated by less than roughly two millimetres together near 25 km.
 const O=origin||org(cam.x,cam.y);
 const a=new Float32Array(width*height*2);for(let j=0;j<xy.length;j++)a[j]=xy[j]-O[j&1];
 const input=tex(0,gl.RG32F,width,height,gl.RG,gl.FLOAT,a,false);
 const output=tex(0,gl.RGBA32UI,width,height,gl.RGBA_INTEGER,gl.UNSIGNED_INT,null,false);
 const f=gl.createFramebuffer(),data=new Uint32Array(width*height*4);
 try{
  gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,output,0);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Integer surface queries unavailable');
  const u=queryProgram.u;gl.useProgram(queryProgram.p);common(u,O);
  gl.uniform1i(u.substrate,substrate?1:0);gl.uniform1f(u.pitch,px);gl.activeTexture(gl.TEXTURE0+13);gl.bindTexture(gl.TEXTURE_2D,input);gl.uniform1i(u.sites,13);
  gl.viewport(0,0,width,height);gl.disable(gl.DEPTH_TEST);gl.bindVertexArray(tri);gl.drawArrays(gl.TRIANGLES,0,3);
  gl.readPixels(0,0,width,height,gl.RGBA_INTEGER,gl.UNSIGNED_INT,data);
  if(gl.getError()!==gl.NO_ERROR)throw Error('Surface survey failed');
 }finally{gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(f);gl.deleteTexture(input);gl.deleteTexture(output)}
 return new Float32Array(data.buffer,0,xy.length*2);
}
function section(a,b){
 const n=480,L=Math.hypot(b[0]-a[0],b[1]-a[1]); if(L<.01){$('#hint').textContent='Choose two distinct locations';st.mark=st.mark2=null;return}
 const z=[],s=[],w=[],xy=new Float64Array(2*(n+1)); const px=Math.max(.005,L/n);
 for(let i=0;i<=n;i++){xy[2*i]=a[0]+(b[0]-a[0])*i/n;xy[2*i+1]=a[1]+(b[1]-a[1])*i/n}
 const measurements=survey(xy,px);
 for(let i=0;i<=n;i++){
   const x=xy[2*i],y=xy[2*i+1],bed=measurements[4*i];
   const k=Math.min(1279,y/20|0)*1280+Math.min(1279,x/20|0);
   const sd=Math.pow(2,D.A.a2[k]/255*12)*.02-.02;
   z.push(bed); s.push(bed-sd); w.push(measurements[4*i+1]);
 }
 $('#secbox').style.display='block';
 const lo=Math.min(...s),hi=Math.max(...w);
const c=$('#sec'),g=c.getContext('2d'); const cw=c.width=c.clientWidth*2,ch=c.height=c.clientHeight*2; g.clearRect(0,0,cw,ch); const pad=[16,14,40,84],X=i=>pad[3]+(cw-pad[3]-pad[1])*i/n,Y=v=>ch-pad[2]-(ch-pad[0]-pad[2])*(v-lo)/Math.max(hi-lo,1e-3); const poly=(t,u,f)=>{g.beginPath();t.forEach((v,i)=>i?g.lineTo(X(i),Y(v)):g.moveTo(X(i),Y(v)));for(let i=n;i>=0;i--)g.lineTo(X(i),u?Y(u[i]):ch-pad[2]);g.closePath();g.fillStyle=f;g.fill()}; poly(w.map((v,i)=>isNaN(v)?z[i]:Math.max(v,z[i])),z,'#4b8fb5'); poly(z,s,'#c9a668'); poly(s,null,'#6d7278'); g.strokeStyle='#f3efe6';g.lineWidth=2;g.beginPath();z.forEach((v,i)=>i?g.lineTo(X(i),Y(v)):g.moveTo(X(i),Y(v)));g.stroke(); g.fillStyle='#d8d4ca';g.font='22px system-ui';g.textAlign='right';for(const v of [lo,(lo+hi)/2,hi])g.fillText(fmt(v,' m'),pad[3]-8,Y(v)+7);g.textAlign='left';g.fillText('0',pad[3],ch-12);g.textAlign='right';g.fillText(len(L),cw-pad[1],ch-12); $('#secbox').style.display='block'; $('#sect').textContent=`Section ${len(L)} long, vertical stretch ${fmt((ch-56)/Math.max(hi-lo,.001)/((cw-98)/L))}×`; $('#hint').textContent=''; }
function hud(){ const k=cam.d*2*Math.tan(FOV()/2)/cv.clientHeight; const raw=k*90; const p=Math.pow(10,Math.floor(Math.log10(raw))); const v=[1,2,5,10].map(a=>a*p).filter(a=>a<=raw*1.35).pop(); $('#bar').style.width=(v/k)+'px'; $('#sc').textContent=v>=1?len(v).replace(/\.0+ /,' ').replace('.00',''):Math.round(v*1000)>=10?Math.round(v*100)+' cm':Math.round(v*1000)+' mm'; $('#nd').style.transform=`rotate(${-cam.yaw}deg)`; }
function timeLabel(){ const h=D.h.hist,i=+$('#time').value; $('#tl').textContent=i>=h.t.length?'Today':(a=>a>=1e6?(a/1e6).toFixed(1)+' million years ago':Math.round(a/1000)+',000 years ago')(-h.t[i])+`, sea ${Math.round(h.sea[i])} m`; }
function setTime(i){stopFollow();const h=D.h.hist; timeLabel(); if(i>=h.t.length){st.hist=-1;updateLayers();settle();return} const c=320*320,z=new Float32Array(c),ic=new Uint16Array(c),r=new Uint16Array(c*4); const b=D.A.hbed.subarray(i*c,(i+1)*c),q=D.A.hice.subarray(i*c,(i+1)*c),pd=D.A.hpond.subarray(i*c,(i+1)*c); for(let k=0;k<c;k++){z[k]=b[k]*D.h.zq+D.h.z0;ic[k]=f2h(q[k]*4);r[4*k+3]=pd[k]>5?f2h(pd[k]*.5):0} D.hz=z; for(const n of ['hh','hi','hr'])T[n]&&gl.deleteTexture(T[n]); T.hh=tex(0,gl.R32F,320,320,gl.RED,gl.FLOAT,z,false);T.hi=tex(0,gl.R16F,320,320,gl.RED,gl.HALF_FLOAT,ic,true);T.hr=tex(0,gl.RGBA16F,320,320,gl.RGBA,gl.HALF_FLOAT,r,false); st.hist=i;updateLayers(); if(cam.d<1500){cam.d=9000;} $('#card').style.display='none';st.mark=null; settle();need=3; }
function buildPlaces(){ const s=$('#places'); s.innerHTML='<option value="">Places</option>'; const add=(l,a)=>{const g=document.createElement('optgroup');g.label=l;for(const p of a){const o=document.createElement('option');o.textContent=p.n;o.value=JSON.stringify(p.c);g.appendChild(o)}s.appendChild(g)}; for(const g of D.h.places)add(g.g,g.p); const l=JSON.parse(store.get('isl-pl')||'[]').filter(a=>a.s===seed); if(l.length)add('Saved on this device',l); }
$('#places').onchange=e=>{if(e.target.value){stopFollow(); if(st.hist>=0){$('#time').value=D.h.hist.t.length;setTime(D.h.hist.t.length)} const c=JSON.parse(e.target.value);go(c,2200,()=>{st.mark=[c.x,c.y];need=2});e.target.value=''}}; $('#isl').onchange=async e=>{await load(e.target.value);cam.x=cam.y=W/2;cam.d=HD();cam.pitch=62;cam.yaw=0;clampCam();settle();need=3}; $('#layer').value='9'; const swatches=(names,hex)=>names.map((n,i)=>`<span class="chip"><i style="background:${hex[i]}"></i>${n}</span>`).join('');
function showKey(){
  if(!D)return;
  if(st.hist>=0){$('#leg').textContent='Past relief · Return to today for field maps';return}
  const a=st.layer;
  const aqua=['#12347b','#639979','#ede568'];
  const table=['#126988','#e3dec2','#e6ab57'];
  const labels={
    2:['Loose cover',['0.1 m','2 m','51 m+'],aqua],
    3:['Yearly rain',['0','6.5','13 m'],aqua],
    4:['Peak simulated ice',['Thin','Thick'],['#e0eff7','#5082cf']],
    6:['Slope',['0°','37°','75°+'],aqua],
    8:['Potential grass fraction',['0%','50%','100%'],['#1f3842','#8fb370','#ffd445']],
    10:['Effective water table depth',['0','0.7 m','6.3 m+'],table],
    11:['Time flooded per year',['0','15 days','58+ days'],['#293840','#24adb5','#dbfaef']],
    12:['Water stress',['0%','50%','100%'],table],
    13:['Cumulative overbank sediment',['0','0.63 m','41 m+'],['#293840','#bf8042','#ffe08c']]
  };
  let l='';
  if(a===5)l='Potential cover<br>'+swatches(['Forest','Shrub','Grass','Wetland','Bare'],['#256954','#a19e4f','#facc52','#4db5bf','#ada196']);
  if(a===7)l=swatches(KN,KH);
  if(labels[a]){
    const [title,ticks,colors]=labels[a];
    l=`<div style="min-width:min(225px,55vw)">${title}<div class="grad" style="background:linear-gradient(to right,${colors.join(',')})"></div><div class="ticks">${ticks.map(t=>'<span>'+t+'</span>').join('')}</div></div>`;
  }
  if((a===14||st.basinOn)&&D.A.basin){
    l+=`<div class="basinKey">Basin ${st.basin} · ${(D.counts[st.basin]*.0004).toFixed(2)} km² · blue streams</div><div>Tap land to select a watershed.${a===14?' Gray groups small outlets.':''}</div>`;
  }
  $('#leg').innerHTML=l;
}
function updateLayers(){
  const inPast=st.hist>=0;
  const has=!!D.A.basin;
  $('#layer').disabled=inPast;
  $('#catchment').hidden=!has;
  $('#catchment').disabled=inPast;
  $('#catchment').setAttribute('aria-pressed',!!(st.basinOn||st.layer===14));
  $('[data-basin]').hidden=!has;
  $('[data-hydro]').hidden=!D.A.h0;
  showKey();need=1;
}
function chooseLayer(){
  const v=+$('#layer').value;st.bare=v===15?0:1;st.layer=v===9||v===15?0:v;
  updateLayers();
}
$('#catchment').onclick=()=>{
  if(st.layer===14){$('#layer').value=9;st.basinOn=false;chooseLayer()}
  else {st.basinOn=!st.basinOn;updateLayers()}
};
$('#layer').onchange=chooseLayer; $('#time').oninput=timeLabel; $('#time').onchange=e=>setTime(+e.target.value); $('#sun').oninput=e=>{st.sun=+e.target.value;touch()}; $('#home').onclick=()=>go({x:W/2,y:W/2,d:HD(),pitch:72,yaw:0},1800); $('#secb').onclick=()=>{st.mode=st.mode==='section'?'look':'section';$('#secb').setAttribute('aria-pressed',st.mode==='section');$('#hint').textContent=st.mode==='section'?'Tap one end of the section':'';st.mark=st.mark2=null;$('#secbox').style.display='none';$('#card').style.display='none';need=2}; $('#sx').onclick=()=>{$('#secbox').style.display='none';st.mark=st.mark2=null;need=2}; $('#stop').onclick=stopFollow; $('#zi').onclick=()=>go({d:cam.d/2.2},500);$('#zo').onclick=()=>go({d:Math.min(60000,cam.d*2.2)},500);$('#tu').onclick=()=>go({pitch:cam.pitch>50?28:72},600);
window.ISL={card,survey,patch,cam,st,go,load,probe,info,settle,clampCam,H,follow,nearRiver,setTime,section,render(w,h){cv.style.width=w+'px';cv.style.height=h+'px';cv.width=w;cv.height=h;draw();hud();gl.finish()},get D(){return D},get ready(){return !busy},set need(v){need=v},stat(){return{scale}}};
const ids=[...document.querySelectorAll('script[type="text/plain"][id^="d"]')].map(e=>e.id.slice(1)); $('#isl').innerHTML=ids.map(i=>`<option>${i}</option>`).join(''); const first=ids.includes(store.get('isl-seed'))?store.get('isl-seed'):ids[0]; $('#isl').value=first; load(first).then(()=>{clampCam();settle();requestAnimationFrame(frame)}).catch(e=>{console.error(e);fail('Could not open the island: '+e.message)});
