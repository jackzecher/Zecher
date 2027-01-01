"use strict";
const $=id=>document.getElementById(id);
const archive=JSON.parse($("archive").textContent);
$("archive").remove();
const scene=$("view"),ctx=scene.getContext("2d",{alpha:false});
const plot=$("plot"),graph=plot.getContext("2d");
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
const fmt=(x,n=2)=>x.toLocaleString("en-US",{minimumFractionDigits:n,maximumFractionDigits:n});
const signed=x=>(x>0?"+":"")+fmt(x);
const put=(id,x)=>$(id).textContent=x;
const distance=(i,j)=>Math.hypot(data.xy[2*i]-data.xy[2*j],data.xy[2*i+1]-data.xy[2*j+1]);
let data=null,epoch=0,station=0,auto=true,route=[],pos=[],selected=0;
let W,H,dp,scale,zoom=1,cx=19200,cy=19200,fitScale=1;
let pending=0,meshCache=null,frame=null,light=1,hover=-1;
let currentBasin=-1,profileX=[],localView=false,profileStart=0;
async function unpack(str){
 let bytes;
 if(Uint8Array.fromBase64)bytes=Uint8Array.fromBase64(str);
 else{
  const src=atob(str);
  bytes=new Uint8Array(src.length);
  for(let i=0;i<src.length;i++)bytes[i]=src.charCodeAt(i)
 }
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
 return new Response(stream).arrayBuffer()
}
let alternate=4,reading=null,reference=null;
async function load(reset=false){
 const tick=++epoch,seed=$("seed").value,src=archive[seed];
 const version=+$("model").value,idx=+$("moment").value;
 const atlas=src.frames[idx],st=version===0?atlas:src.versions[version-1][idx];
 if(version)alternate=version;
 document.body.dataset.ready="0";put("wait","Reading the terrain…");
 try{
  const n=src.n;
  if(!meshCache||meshCache.seed!==seed){
   const m=await unpack(src.mesh);
   if(tick!==epoch)return;
   let off=0;
   function take(T,k=n){const a=new T(m,off,k);off+=a.byteLength;return a}
   const xy=take(Float32Array,2*n),area=take(Float32Array),tri=take(Uint16Array,3*src.triangles);
   const bed0=take(Int32Array),sed0=take(Int32Array);
   if(off!==m.byteLength)throw Error("Mesh length");
   meshCache={seed,n,xy,area,tri,bed0,sed0}
  }
  if(!reference||reference.atlas!==atlas){
   const control=await unpack(atlas.data);
   if(tick!==epoch)return;
   const proc=await unpack(atlas.process);
   if(tick!==epoch)return;
   reference={atlas,control,proc}
  }
  const {control,proc}=reference;
  const bytes=version===0?control:await unpack(st.data);
  if(tick!==epoch)return;
  let offset=0;
  function read(T){const a=new T(bytes,offset,n);offset+=a.byteLength;return a}
  const cm=()=>Float64Array.from(read(Int32Array),v=>v*.01);
  const fields=new Int32Array(proc);
  if(fields.length!==n*25)throw Error("Process count");
  const fine=Float64Array.from(fields.subarray(24*n),v=>v*.01);
  const change=cm(),sed=cm(),uplift=cm(),coast=cm(),incision=cm(),ice=cm();
  const q=read(Float32Array),basin=read(Float32Array),pond=cm(),capacity=cm();
  const rec=read(Uint16Array),old=read(Uint16Array),bits=read(Uint8Array);
  const z=Float64Array.from(meshCache.bed0,(v,i)=>v*.01+change[i]);
  if(offset!==bytes.byteLength)throw Error("Terrain length");
  const drain=rec.slice(),donor=new Int32Array(n).fill(-1);
  let count=0;
  for(let i=0;i<n;i++){
   const j=rec[i];
   if(j>=n||old[i]>=n||((i===j)!==Boolean(bits[i]&1)))throw Error("Receiver");
   if(i!==j&&q[i]>0&&(donor[j]===-1||q[i]>q[donor[j]]))donor[j]=i;
   if(bits[i]&2)count++
  }
  for(let k=1;k<n;k*=2)for(let i=0;i<n;i++)drain[i]=drain[drain[i]];
  if(count!==st.bad||drain.some(i=>rec[i]!==i))throw Error("Route integrity");
  const sourceBed=new Int32Array(control,0,n),offsets=Float64Array.from(sourceBed,(v,i)=>change[i]-v*.01);
  data={...meshCache,st,atlas,fields,version,fine,offsets,change,sed,uplift,coast,incision,ice,q,basin,pond,capacity,rec,old,bits,z,drain,donor};
  frame=null;currentBasin=-1;
  if(reset)auto=true;
  computeExtent();
  if(reset)fit();
  if(reading!==null){selected=reading;auto=false;reading=null}
  choose(auto?st.source:selected,auto);
  if(auto&&route.join()!==st.path.join())throw Error("Stem changed");
  put("age",fmt(st.age,3)+" Ma");
  put("dateinfo",fmt(st.land,1)+" km² of land · Summit "+fmt(st.peak,0)+" m · Sea "+signed(st.sea)+" m");
  $("earlier").disabled=st.k===320;$("later").disabled=st.k===332;
  put("wait","");draw();document.body.dataset.ready="1"
 }catch(e){
  put("wait","Cannot display this state. "+e.message);document.body.dataset.ready="error";throw e
 }
}
function choose(i,main=false){
 const {rec,bits,donor,st,drain,n}=data;
 auto=main;selected=i;localView=false;
 let a=i;
 if(main)a=st.source;
 else while(donor[a]!==-1)a=donor[a];
 route=[a];pos=[0];
 while(rec[a]!==a){
  const next=rec[a];
  pos.push(pos.at(-1)+distance(a,next));
  route.push(next);a=next;
  if(route.length>n)throw Error("Cyclic path")
 }
 if(currentBasin!==drain[i]){frame=null;currentBasin=drain[i]}
 station=main?Math.floor(route.length*.56):Math.max(0,route.indexOf(i));
 $("cursor").max=route.length-1;$("cursor").disabled=route.length<=1;
 panel();queue()
}
const palette=[
 [-4000,9,34,55],[-1000,21,64,91],[-220,33,103,127],[-35,57,155,162],[-1,130,198,180],
 [0,216,202,152],[30,189,185,127],[115,135,160,100],[280,93,137,86],[510,59,103,75],
 [720,69,95,75],[960,135,131,99],[1200,171,156,132],[1500,227,218,202],[1750,255,252,242]
];
const ramp=new Uint8ClampedArray(6001*3);
for(let v=-4000,i=0;v<=2000;v++){
 while(i+2<palette.length&&palette[i+1][0]<=v)i++;
 const a=palette[i],b=palette[i+1],t=clamp((v-a[0])/(b[0]-a[0]),0,1);
 for(let k=0;k<3;k++)ramp[(v+4000)*3+k]=a[k+1]*(1-t)+b[k+1]*t
}
const camera=()=>($("tilt").checked?[.76,.649923,3]:[1,0,1]);
function render(){
 const canvas=document.createElement("canvas");canvas.width=W;canvas.height=H;
 const c=canvas.getContext("2d");
 const {n,xy,z:b,tri,st,drain,bits,sed,change}=data;
 const mode=$("layer").value,basin=$("basin").checked;
 const compareField=data.version?data.offsets:data.fine;
 const [ct,sn,ex]=camera();
 const cap=st.sea;
 const x=new Float32Array(n),y=new Float32Array(n),depth=new Float32Array(n);
 const shade=new Float32Array(n),nx=new Float32Array(n),ny=new Float32Array(n),nz=new Float32Array(n);
 for(let i=0;i<n;i++){
  const h=b[i]-cap,alt=h<0?h/6:h;
  x[i]=(xy[2*i]-cx)*scale+W/2;
  y[i]=H/2-((xy[2*i+1]-cy)*ct+alt*ex*sn)*scale;
  depth[i]=-(xy[2*i+1]-cy)*sn+alt*ex*ct
 }
 for(let t=0;t<tri.length;t+=3){
  const i=tri[t],j=tri[t+1],k=tri[t+2];
  const dx=xy[2*j]-xy[2*i],dy=xy[2*j+1]-xy[2*i+1],u=xy[2*k]-xy[2*i],v=xy[2*k+1]-xy[2*i+1];
  const r=(b[j]-b[i]),s=(b[k]-b[i]),den=dx*v-u*dy;
  if(Math.abs(den)<1.e-8)continue;
  const ix=(r*v-s*dy)/den,iy=(dx*s-u*r)/den;
  for(const p of [i,j,k]){nx[p]+=ix;ny[p]+=iy;nz[p]++}
 }
 for(let i=0;i<n;i++){
  const slope=(b[i]<cap?.95:3.6)/Math.max(1,nz[i]);
  const a=nx[i]*slope,h=ny[i]*slope;
  shade[i]=clamp(.51+(light*.54*a-light*.64*h+.52)/Math.sqrt(1+a*a+h*h),.42,1.5)
 }
 const pixels=c.createImageData(W,H),rgb=pixels.data;
 for(let p=0;p<rgb.length;p+=4){rgb[p]=12;rgb[p+1]=48;rgb[p+2]=65;rgb[p+3]=255}
 const watershed=Array.from({length:n},(_,i)=>{const j=drain[i];return [127+76*Math.cos(j*5.123),145+53*Math.sin(j*3.789),134+68*Math.cos(j*1.345)]});
 const depthAt=new Float32Array(W*H).fill(-Infinity);
 const closest=new Int32Array(W*H).fill(-1);
 for(let t=0;t<tri.length;t+=3){
  const i=tri[t],j=tri[t+1],k=tri[t+2];
  const ax=x[i],ay=y[i],bx=x[j],by=y[j],dx=x[k],dy=y[k];
  const l=Math.max(0,Math.ceil(Math.min(ax,bx,dx))),r=Math.min(W-1,Math.floor(Math.max(ax,bx,dx)));
  const top=Math.max(0,Math.ceil(Math.min(ay,by,dy))),bot=Math.min(H-1,Math.floor(Math.max(ay,by,dy)));
  if(r<l||bot<top)continue;
  const det=(by-dy)*(ax-dx)+(dx-bx)*(ay-dy);
  if(Math.abs(det)<1e-9)continue;
  const ux=(by-dy)/det,uy=(dx-bx)/det,vx=(dy-ay)/det,vy=(ax-dx)/det;
  for(let row=top;row<=bot;row++){
   let u=ux*(l-dx)+uy*(row-dy),v=vx*(l-dx)+vy*(row-dy);
   for(let col=l;col<=r;col++,u+=ux,v+=vx){
    const w=1-u-v;
    if(Math.min(u,v,w)<-1.e-6)continue;
    const p=row*W+col,depth0=u*depth[i]+v*depth[j]+w*depth[k];
    if(depth0<=depthAt[p])continue;
    depthAt[p]=depth0;
    closest[p]=u>v?(u>w?i:k):(v>w?j:k);
    const h=u*b[i]+v*b[j]+w*b[k]-cap;
    const level=3*clamp(Math.floor(h)+4000,0,6000);
    let f=u*shade[i]+v*shade[j]+w*shade[k];
    if(h<0)f=.62+.38*f;
    const id=closest[p];
    let R=ramp[level],G=ramp[level+1],B=ramp[level+2];
    if(h>=0){
     if(mode==="plain"){R=189;G=187;B=168}
     else if(mode==="basins"){[R,G,B]=watershed[id]}
     else if(mode==="sed"){
      const s=clamp(Math.log1p(u*sed[i]+v*sed[j]+w*sed[k])/Math.log(51),0,1);
      R=84+158*s;G=104+86*s;B=110-19*s
     }else if(mode==="change"){
      const a=u*change[i]+v*change[j]+w*change[k],s=clamp(Math.abs(a)/80,0,1);
      R=224-(a<0?174:25)*s;G=218-(a<0?96:136)*s;B=197-(a<0?38:160)*s
     }
     if(bits[id]&128){R=218;G=242;B=244}
     if(basin&&drain[id]===currentBasin){R=.82*R+45;G=.83*G+36;B=.86*B+15}
    }
    if(mode==="compare"){
     const a=u*compareField[i]+v*compareField[j]+w*compareField[k],s=clamp(Math.abs(a)/25,0,1);
     R=224-(a<0?174:25)*s;G=218-(a<0?96:136)*s;B=197-(a<0?38:160)*s;
     if(h<0)f*=.75
    }
    rgb[4*p]=R*f;rgb[4*p+1]=G*f;rgb[4*p+2]=B*f;rgb[4*p+3]=255
   }
  }
 }
 c.putImageData(pixels,0,0);
 const {rec,old,q}=data;
 const visible=i=>{
  const col=Math.round(x[i]),row=Math.round(y[i]);
  return col>=0&&col<W&&row>=0&&row<H&&(!sn||depth[i]+Math.max(15,2/scale)>=depthAt[row*W+col])
 };
 c.lineCap="round";
 if($("streams").checked)for(let a=0;a<3;a++){
  c.beginPath();
  for(let i=0;i<n;i++){
   if(q[i]<.06||rec[i]===i||!visible(i)||(q[i]<.25?0:q[i]<1?1:2)!==a)continue;
   const j=rec[i];
   if(sn&&!visible(j))continue;
   c.moveTo(x[i],y[i]);c.lineTo(x[j],y[j])
  }
  const width=dp*(.58+.46*a)*Math.min(2.1,Math.sqrt(zoom));
  c.lineWidth=width+dp*.8;c.strokeStyle="#0e455c75";c.stroke();
  c.lineWidth=width;c.strokeStyle="#9defefde";c.stroke()
 }
 if(basin){
  c.beginPath();
  for(let k=0;k<tri.length;k+=3){
   let i=tri[k],j=tri[k+1],m=tri[k+2];
   const a=drain[i]===currentBasin,b=drain[j]===currentBasin,d=drain[m]===currentBasin;
   if((a===b&&b===d)||(!visible(i)&&!visible(j)&&!visible(m)))continue;
   if(a===b)[i,m]=[m,i];else if(a===d)[i,j]=[j,i];
   c.moveTo((x[i]+x[j])*.5,(y[i]+y[j])*.5);c.lineTo((x[i]+x[m])*.5,(y[i]+y[m])*.5)
  }
  c.lineWidth=2.5*dp;c.strokeStyle="#34281d90";c.stroke();
  c.lineWidth=1.3*dp;c.strokeStyle="#ffeba1";c.stroke()
 }
 if($("alerts").checked){
  c.beginPath();
  for(let i=0;i<n;i++)if((bits[i]&2)&&visible(i)){
   c.moveTo(x[i],y[i]);c.lineTo(x[old[i]],y[old[i]])
  }
  c.strokeStyle="#642708";c.lineWidth=3.5*dp;c.stroke();
  c.strokeStyle="#ff9342";c.lineWidth=2*dp;c.stroke()
 }
 return {canvas,x,y,closest,visible}
}
function computeExtent(){
 const {xy,n,bits}=data;
 let l=Infinity,r=-Infinity,t=-Infinity,b=Infinity;
 for(let i=0;i<n;i++)if(!(bits[i]&1)){
  const x=xy[2*i],y=xy[2*i+1];
  l=Math.min(l,x);r=Math.max(r,x);b=Math.min(b,y);t=Math.max(t,y)
 }
 data.bounds={l,r,t,b}
}
function fit(){
 const {l,r,t,b}=data.bounds;
 cx=(l+r)*.5;cy=(t+b)*.5;zoom=1;frame=null;queue()
}
function focusRoute(){
 const {xy}=data;
 const x=route.map(i=>xy[2*i]),y=route.map(i=>xy[2*i+1]);
 const w=Math.max(...x)-Math.min(...x),h=Math.max(...y)-Math.min(...y);
 cx=(Math.max(...x)+Math.min(...x))*.5;cy=(Math.max(...y)+Math.min(...y))*.5;
 zoom=clamp(.73*Math.min(W/Math.max(w,100),H/Math.max(h,100))/fitScale,1,16);
 frame=null;queue()
}
function zoomHere(){
 const {xy,z,st}=data,i=route[station];
 cx=xy[2*i];cy=xy[2*i+1];
 const [c,s,e]=camera(),alt=z[i]-st.sea;
 cy+=(alt<0?alt/6:alt*e)*s/c;
 zoom=Math.max(6,zoom);frame=null;queue()
}
function queue(){if(!pending)pending=requestAnimationFrame(draw)}
function draw(){
 if(pending)cancelAnimationFrame(pending);pending=0;
 if(!data)return;
 const rect=scene.getBoundingClientRect();
 if(rect.width<2||rect.height<2)return;
 dp=Math.min(1.8,devicePixelRatio,Math.sqrt(2600000/(rect.width*rect.height)));
 const w=Math.round(rect.width*dp),h=Math.round(rect.height*dp);
 if(W!==w||H!==h){
  scene.width=W=w;scene.height=H=h;frame=null
 }
 const box=data.bounds;
 fitScale=Math.min(W/(box.r-box.l),H/(box.t-box.b))*.86;
 scale=fitScale*zoom;
 cx=clamp(cx,2000,36400);cy=clamp(cy,2000,36400);
 if(!frame)frame=render();
 const {canvas,x,y,visible}=frame;
 ctx.drawImage(canvas,0,0);
 ctx.lineCap="round";ctx.lineJoin="round";
 function path(predicate){
  ctx.beginPath();
  for(let k=1;k<route.length;k++){
   const i=route[k-1],j=route[k];
   if(!predicate(i)||(!visible(i)&&!visible(j)))continue;
   ctx.moveTo(x[i],y[i]);ctx.lineTo(x[j],y[j])
  }
 }
 const stroke=(color,w)=>{ctx.strokeStyle=color;ctx.lineWidth=w*dp;ctx.stroke()};
 path(()=>true);stroke("#112e3cdd",5.7);stroke("#d9ffff",3.6);stroke("#02a5dc",1.95);
 path(i=>data.bits[i]&32);ctx.setLineDash([3*dp,3*dp]);stroke("#174876",3);ctx.setLineDash([]);
 path(i=>data.bits[i]&128);stroke("#bc91ff",3);
 path(i=>data.bits[i]&4);stroke("#ff4f89",4);
 function dot(i,r,fill,edge){
  if(!visible(i))return;
  ctx.fillStyle=fill;ctx.beginPath();ctx.arc(x[i],y[i],r*dp,0,Math.PI*2);ctx.fill();stroke(edge,1.6)
 }
 dot(route[0],4,"#f4e896","#162e38");dot(route.at(-1),4,"#fff","#162e38");
 dot(route[station],7,"#112f3d","#fff");dot(route[station],3.6,"#ffc354","#ffc354");
 const m=[100,200,500,1000,2000,5000,10000].filter(v=>v*scale/dp<Math.min(110,rect.width*.29)).pop()||50;
 put("scale",m>=1000?m/1000+" km":m+" m");$("scale").style.width=m*scale/dp+"px";
 const key={relief:["0","1,700 m","#d8ca98,#678b50,#365744,#a29878,#fff9ef"],
 compare:["−25 m","+25 m","#327a9f,#e0dac5,#c75225"],plain:["Bare relief","","#606259,#f5f2db"],basins:["Outlet basins","","#ecb899,#a9c692,#c28ba4,#95bbd3"],
 sed:["0","50+ m","#54686e,#f2be5b"],change:["−80 m","+80 m","#327a9f,#e0dac5,#c75225"]}[$("layer").value];
 $("key").innerHTML='<i style="background:linear-gradient(90deg,'+key[2]+')"></i>'+key[0]+(key[1]?" &nbsp; &nbsp; &nbsp; "+key[1]:"")+($("tilt").checked?" · 3×":"");
 profile()
}
const rows=a=>a.map(([label,value])=>'<div class="row"><span>'+label+'</span><b>'+value+'</b></div>').join("");
function panel(){
 const {st,bits,rec,q,basin,pond,capacity,z,ice,sed,change,coast,incision,uplift,sed0,old}=data;
 const end=route.at(-1),i=route[station],j=rec[i],sea=!!(bits[i]&1),none=route.length===1;
 const count=mask=>route.slice(0,-1).filter(a=>bits[a]&mask).length;
 const up=count(8),gaps=count(4),pools=count(32);
 put("rivername",none?"Open sea":auto?"Largest outlet":"Selected river");
 put("length",none?"Offshore":fmt(pos.at(-1)/1000,2)+" km to sea");
 put("area",fmt(basin[end],2)+" km²");
 put("flow",fmt(q[end],2)+" m³/s");
 put("test",none?"Select a land point on the map.":up+" bed "+(up===1?"rise":"rises")+" over 8 cm · "+pools+" pond "+(pools===1?"point":"points")+" · "+gaps+" annual water "+(gaps===1?"gap":"gaps"));
 put("station",none?"Marine point":"Station "+(station+1)+" of "+route.length);
 $("cursor").value=station;
 $("follow").disabled=none;
 $("rise").disabled=!up;$("reach").disabled=none;
 put("reach",localView?"Whole profile":"Local profile");
 $("at").innerHTML="<span>"+(none?"Sea floor":fmt(pos[station]/1000)+" km")+"</span><span>"+fmt(z[i]-st.sea,1)+" m</span>";
 $("details").innerHTML=rows([["Upstream area",fmt(basin[i],3)+" km²"],["Mean supply",fmt(q[i]*1000,1)+" L/s"],
  ["Sediment thickness",fmt(sed[i])+" m"],["Rock above sea",fmt(z[i]-sed[i]-st.sea)+" m"],
  ["One-year pond depth",sea?"—":fmt(pond[i])+" m"],["Depth at spill",sea?"—":fmt(capacity[i])+" m"]]);
 const notes=[];
 if(sea)notes.push(none?"This point is connected to the sea.":"First marine point on this route.");
 else{
  notes.push((bits[j]&1?"Last reach to sea":(bits[i]&8)?"Bed rises "+fmt(z[j]-z[i])+" m":(z[i]>=z[j]?"Bed falls "+fmt(z[i]-z[j])+" m":"Small bed rise"))+".");
  if(bits[i]&128)notes.push(fmt(ice[i],1)+" m of ice.");
  if(bits[i]&4)notes.push("One year of water falls short of the next bed.");
  else if(bits[i]&8)notes.push("Annual head reaches the next bed.");
  if(bits[i]&16)notes.push("Depth depends on the choice between equal passes.");
 }
 if(bits[i]&2)notes.push("The old route rose "+fmt(z[old[i]]-z[i])+" m.");
 put("condition",notes.join(" "));$("condition").classList.toggle("alert",!!(bits[i]&30));
 $("change").innerHTML=rows([["Bed elevation",signed(change[i])+" m"],["Sediment thickness",signed(sed[i]-sed0[i]/100)+" m"],
  ["Tectonic motion",signed(uplift[i])+" m"],["River and bank change",signed(-incision[i])+" m"],["Coastal change",signed(coast[i])+" m"]]);
 inspect(i);
 put("audit","Last update · "+fmt(st.warn)+"% of flow on the old inland links ended on adverse slopes over 8 cm. "+fmt(st.bad,0)+" links flagged. Point "+i+" · Step "+st.k+".");
}
function profile(){
 const g=graph,box=plot.getBoundingClientRect(),w=box.width,h=box.height;
 if(w<2||h<2)return;
 const ratio=Math.min(2,devicePixelRatio);
 plot.width=Math.round(w*ratio);plot.height=Math.round(h*ratio);
 g.scale(ratio,ratio);
 if(route.length<=1){profileX=[];return}
 const {z,sed,pond,bits,st,ice}=data;
 profileStart=localView?Math.max(station-5,0):0;
 const list=route.slice(profileStart,localView?station+6:route.length);
 const start=pos[profileStart],end=pos[profileStart+list.length-1];
 const top=list.map(i=>z[i]-st.sea),rock=list.map(i=>z[i]-sed[i]-st.sea);
 const face=list.map((i,k)=>bits[i]&1?0:top[k]+ice[i]+pond[i]);
 const lo=Math.min(...rock),hi=Math.max(...top,...face,lo+.01);
 const X=k=>8+(w-16)*(pos[k+profileStart]-start)/(end-start);
 const Y=a=>h-21-(a-lo)/(hi-lo)*(h-42);
 profileX=list.map((_,k)=>X(k));
 g.font="11px system-ui";g.fillStyle="#466463";g.textAlign="left";
 g.fillText(fmt(hi,localView?2:0)+" m",2,12);g.textAlign="right";
 g.fillText(localView?fmt(end/1000)+" km":"Sea",w-3,h-3);
 g.textAlign="left";g.fillText(localView?fmt(start/1000)+" km":"Headwaters",2,h-3);
 g.strokeStyle="#a5b8ac";g.setLineDash([3,4]);g.beginPath();g.moveTo(0,Y(0));g.lineTo(w,Y(0));g.stroke();g.setLineDash([]);
 function band(a,color,edge){
  g.beginPath();g.moveTo(X(0),h-20);a.forEach((v,k)=>g.lineTo(X(k),Y(v)));
  g.lineTo(X(a.length-1),h-20);g.closePath();g.fillStyle=color;g.fill();
  g.beginPath();a.forEach((v,k)=>g.lineTo(X(k),Y(v)));g.strokeStyle=edge;g.lineWidth=1.5;g.stroke()
 }
 band(top,"#e4c389","#996630");band(rock,"#9bb6a2","#537864");
 for(let k=1;k<list.length;k++){
  const i=list[k-1],j=list[k];
  if(ice[i]+ice[j]+pond[i]+pond[j]===0)continue;
  g.strokeStyle=ice[i]+ice[j]>0?"#8054a2":"#007daf";g.lineWidth=2;
  g.beginPath();g.moveTo(X(k-1),Y(face[k-1]));g.lineTo(X(k),Y(face[k]));g.stroke()
 }
 for(let k=0;k<list.length;k++){
  const i=list[k],flag=bits[i];
  if(!(flag&172))continue;
  g.fillStyle=flag&4?"#df3d6b":flag&128?"#814893":flag&8?"#af4d21":"#067c95";
  g.beginPath();g.arc(X(k),Y(top[k]),flag&8?3.1:2.1,0,2*Math.PI);g.fill()
 }
 g.strokeStyle="#123e43";g.beginPath();g.moveTo(X(station-profileStart),h-18);g.lineTo(X(station-profileStart),15);g.stroke();
 g.beginPath();g.arc(X(station-profileStart),Y(top[station-profileStart]),4.8,0,2*Math.PI);
 g.fillStyle="#ffcd5b";g.fill();g.stroke()
}
function moveTo(k){
 station=clamp(k,0,route.length-1);
 selected=route[station];auto=false;panel();
 if(!frame||!frame.visible(selected))zoomHere();
 else queue()
}
function zoomBy(f,x=W/2,y=H/2){
 if(!frame)return;
 const next=clamp(zoom*f,.68,24),ratio=zoom/next;
 cx+=(x-W/2)*(1-ratio)/scale;cy-=(y-H/2)*(1-ratio)/scale/camera()[0];
 zoom=next;frame=null;queue()
}
const touches=new Map();
let pressed=null,didMove=false;
function coords(e){
 const r=scene.getBoundingClientRect();
 return [(e.clientX-r.left)*dp,(e.clientY-r.top)*dp]
}
function fingers(){
 const [[ax,ay],[bx,by]]=[...touches.values()];
 return [Math.hypot(ax-bx,ay-by),(ax+bx)/2,(ay+by)/2]
}
scene.addEventListener("pointerdown",e=>{
 if(!data||!frame)return;
 scene.setPointerCapture(e.pointerId);
 touches.set(e.pointerId,coords(e));
 if(touches.size===1){pressed=coords(e);didMove=false}else didMove=true;
});
scene.addEventListener("pointermove",e=>{
 if(!touches.has(e.pointerId))return;
 const [x,y]=coords(e),[a,b]=touches.get(e.pointerId);
 const two=touches.size===2,prev=two?fingers():null;
 if(!didMove&&Math.hypot(pressed[0]-x,pressed[1]-y)<5*dp)return;
 didMove=true;scene.classList.add("pan");touches.set(e.pointerId,[x,y]);
 if(two){
  const [d,xx,yy]=fingers();zoomBy(d/Math.max(prev[0],1),xx,yy)
 }else if(touches.size===1){
  cx-=(x-a)/scale;cy+=(y-b)/scale/camera()[0];frame=null;queue()
 }
});
function release(e){
 if(!touches.has(e.pointerId))return;
 touches.delete(e.pointerId);
 if(!touches.size)scene.classList.remove("pan");
 if(!didMove&&e.type==="pointerup"&&frame){
  const [x,y]=coords(e),i=frame.closest[Math.floor(y)*W+Math.floor(x)];
  if(i>=0)choose(i)
 }
}
for(const name of ["pointerup","pointercancel","lostpointercapture"])scene.addEventListener(name,release);
scene.addEventListener("wheel",e=>{
 e.preventDefault();zoomBy(Math.exp(-clamp(e.deltaY,-200,200)*.0025),...coords(e))
},{passive:false});
plot.addEventListener("click",e=>{
 if(!profileX.length)return;
 const x=e.clientX-plot.getBoundingClientRect().left;
 let k=0;profileX.forEach((v,j)=>{if(Math.abs(v-x)<Math.abs(profileX[k]-x))k=j});
 moveTo(k+profileStart)
});
$("cursor").oninput=e=>moveTo(+e.target.value);
$("seed").onchange=()=>{reading=null;load(true)};
$("moment").oninput=()=>load();
for(const id of ["tilt","basin","streams","alerts","layer"])$(id).onchange=()=>{frame=null;queue()};
$("earlier").onclick=()=>{$("moment").stepDown();load()};
$("later").onclick=()=>{$("moment").stepUp();load()};
$("in").onclick=()=>zoomBy(1.45);$("out").onclick=()=>zoomBy(1/1.45);
$("fit").onclick=fit;
$("follow").onclick=focusRoute;
$("locate").onclick=zoomHere;
$("reset").onclick=()=>{choose(data.st.source,true);fit()};
$("lighting").onclick=()=>{light=-light;put("lighting",light===1?"NW light":"SE light");frame=null;queue()};
$("guide").onclick=()=>$("help").showModal();
new ResizeObserver(queue).observe(scene);
window.addEventListener("resize",queue);
const labels=["Uplift","Channels","Ice deposits","Bank erosion","Debris flows","Shallow slips","Creep","Landslides","Loose slopes","Wave cutting","Delivery","Spreading"];
function inspect(i){
 const {xy,version,fields,atlas,n,offsets,fine,z}=data;
 const ref=z[i]-offsets[i];
 put("where","Point "+i+" · "+fmt(xy[2*i]/1000,3)+" E · "+fmt(xy[2*i+1]/1000,3)+" N km");
 $("side").innerHTML=rows([["Atlas bed",fmt(ref)+" m"],[version?"Change from atlas":"Finer step − atlas",signed(version?offsets[i]:fine[i])+" m"]]);
 put("selection","Largest change from halving the atlas time step."+(version>=1&&version<=3?" Experimental limit. The assumed wave clearing rate may be too slow.":""));
 put("swap",version?"See atlas":"Compare");
 const a=labels.map((label,k)=>({label,d:fields[k*n+i]/100,e:fields[(k+12)*n+i]/100}));
 a.sort((u,v)=>Math.max(Math.abs(v.d),Math.abs(v.e))-Math.max(Math.abs(u.d),Math.abs(u.e)));
 $("causes").innerHTML='<div class="ledger head"><span>Atlas · metres</span><span>Change</span><span>Finer − atlas</span></div>'+
   a.map(r=>'<div class="ledger"><span>'+r.label+'</span>'+[r.d,r.e].map(v=>'<b class="'+(v>0?'plus':v<0?'minus':'muted')+'">'+(v?signed(v):'0')+'</b>').join("")+'</div>').join("")+
   '<div class="ledger total"><span>Net bed</span><b>'+signed(ref-data.bed0[i]/100)+'</b><b>'+signed(fine[i])+'</b></div>'+
   '<p>Atlas only. The last column shows how the contribution changed at 1,562.5 years per step. Values rounded to 1 cm.</p>';
 if(atlas.names.length!==labels.length)throw Error("Process labels")
}
function remember(){
 const code=[data.st.seed,data.version,$("moment").value,route[station]];
 location.hash=code.join("-");
 put("pin","Pinned");setTimeout(()=>put("pin","Pin station"),1350);
}
function restorePoint(){
 const h=location.hash.slice(1).split("-").map(Number);
 if(h.length===4&&h.every(Number.isInteger)&&archive[h[0]]&&h[1]>=0&&h[1]<=4&&h[2]>=0&&h[2]<4&&h[3]>=0&&h[3]<archive[h[0]].n){
  $("seed").value=h[0];$("model").value=h[1];$("moment").value=h[2];reading=h[3]
 }
}

function hold(){
 if(!data)return;
 selected=route[station];auto=false;load()
}
$("model").onchange=hold;
$("swap").onclick=()=>{$("model").value=data.version?0:alternate;hold()};
$("pin").onclick=remember;
$("jump").onclick=()=>{const i=data.atlas.sites[+$("worst").value];choose(i);zoomHere()};
restorePoint();
load(true);
$("rise").onclick=()=>{
 for(let d=1;d<=route.length;d++){
  const k=(station+d)%route.length;
  if(data.bits[route[k]]&8){
   localView=true;moveTo(k);zoomHere();break
  }
 }
};
$("reach").onclick=()=>{localView=!localView;panel();queue()};
