'use strict';
const $=id=>document.getElementById(id),M=$('map'),{n,watch,stats}=meta,colors=['#91f2ff','#ff9a51'];
const cap=(x,l,u)=>Math.max(l,Math.min(u,x));
const fmt=(x,k=3)=>x.toLocaleString('en-US',{maximumSignificantDigits:k});
const dist=x=>x>=1000?fmt(x/1000,4)+' km':fmt(x,4)+' m';
const discharge=x=>x>=1?fmt(x)+' m³/s':fmt(x*1000)+' L/s';
const bytes=v=>Uint8Array.from(atob(v),x=>x.charCodeAt(0));
let id,X,Y,arms=[],flag,marked,common,img,site,cut=.5,L=0,cx=0,cy=0,K=1,initial,w,h,tracks,mark=-1,frame;
async function read(){
 const input=bytes($('graph').textContent);$('graph').remove();
 const raw=await new Response(new Blob([input]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 if(raw.byteLength!==n*44+Math.ceil(n/8))throw Error('invalid graph');
 let off=0;
 function col(delta=true,cls=Int32Array){
  const a=new cls(raw,off,n);off+=n*4;
  if(delta)for(let i=1;i<n;i++)a[i]+=a[i-1];
  return a;
 }
 id=col();X=col();Y=col();
 for(let v=0;v<2;v++){
  const z=col(),s=col(),r=col(false),q=col(false,Float32Array),visible=[];
  for(let i=0;i<n;i++){
   if(r[i]===-meta.count){r[i]=-1;continue}
   r[i]+=i;
   if(r[i]<0||r[i]>=n)throw Error('invalid receiver');
   if(q[i]>=.03)visible.push(i);
  }
  arms.push({z,s,r,q,visible});
 }
 flag=new Uint8Array(raw,off);marked=[];common=[];
 for(let i=0;i<n;i++){
  if(arms[0].r[i]>=0&&arms[1].r[i]>=0)common.push(i);
  if(flag[i>>3]&(1<<(i&7)))marked.push(i);
 }
 const images=JSON.parse($('pictures').textContent);$('pictures').remove();
 img=await Promise.all(images.map(async v=>{let a=new Image();a.src='data:image/webp;base64,'+v;await a.decode();return a}));
}
function pathOf(i,v){
 const a=arms[v],list=[i],m=[0];
 while(a.r[i]>=0){
  const j=a.r[i];m.push(m[m.length-1]+Math.hypot(X[i]-X[j],Y[i]-Y[j])/1000);
  i=j;list.push(i);if(list.length>n)throw Error('loop');
 }
 return {a,list,m,total:m.at(-1),end:i};
}
function separation(t){let a=t[0].end,b=t[1].end;return Math.hypot(X[a]-X[b],Y[a]-Y[b])/1000}
function metrics(i){
 site=i;tracks=[pathOf(site,0),pathOf(site,1)];mark=-1;
 $('site').textContent='Vertex '+id[site]+' · '+fmt(X[i]/1e6,4)+' E, '+fmt(Y[i]/1e6,4)+' N km';
 const gap=separation(tracks);
 $('distance').textContent=dist(gap);
 $('sub').textContent=gap>0?'between marine endpoints':'Both paths end at the same marine vertex.';
 $('metrics').innerHTML=[['Elevation',t=>fmt(t.a.z[i]/1000,5)+' m'],['Loose cover',t=>fmt(t.a.s[i]/1000,4)+' m'],
  ['Flow',t=>discharge(t.a.q[i])],['Path length',t=>dist(t.total)],['Outlet ID',t=>id[t.end]]]
  .map(([label,f])=>'<tr><td>'+label+'</td>'+tracks.map(t=>'<td>'+f(t)+'</td>').join('')+'</tr>').join('');
 $('status').textContent='Each line follows the final drainage graph. The faint network shows flows of at least 30 L/s. Flow is a modeled average, not a daily observation.';
 refresh();profile();
}
function canvas(el){
 let c=el.getContext('2d'),a=el.clientWidth,b=el.clientHeight,k=Math.min(devicePixelRatio||1,2);
 if(el.width!==Math.round(a*k)||el.height!==Math.round(b*k)){el.width=Math.round(a*k);el.height=Math.round(b*k)}
 c.setTransform(k,0,0,k,0,0);c.clearRect(0,0,a,b);return [c,a,b];
}
const px=i=>w/2+(X[i]/1000-cx)*K,py=i=>h/2+(cy-Y[i]/1000)*K;
function refresh(){if(!frame)frame=requestAnimationFrame(draw)}
function circle(c,x,y,r,fill,edge,width){
 c.beginPath();c.arc(x,y,r,0,Math.PI*2);c.fillStyle=fill;c.fill();if(edge){c.strokeStyle=edge;c.lineWidth=width;c.stroke()}
}
function atMark(t){
 let i=0;while(i<t.m.length-1&&Math.abs(t.m[i+1]-mark)<Math.abs(t.m[i]-mark))i++;return t.list[i];
}
function draw(){
 frame=null;
 const [c]=canvas(M);c.fillStyle='#081b2a';c.fillRect(0,0,w,h);c.lineJoin='round';c.lineCap='round';
 for(let a=0;a<2;a++){
  if(cut===a)continue;
  c.save();c.beginPath();c.rect(a?w*cut:0,0,a?w*(1-cut):w*cut,h);c.clip();
  c.drawImage(img[2*L+a],w/2-K*(12800+cx),h/2-K*(12800-cy),25600*K,25600*K);
  if($('rivers').checked){
   let t=arms[a];c.beginPath();
   for(let i of t.visible){
    const x=px(i),y=py(i);if(x< -100*K||x>w+100*K||y< -100*K||y>h+100*K)continue;
    c.moveTo(x,y);c.lineTo(px(t.r[i]),py(t.r[i]));
   }
   c.strokeStyle='rgba(9,68,104,.65)';c.lineWidth=cap(.98*Math.pow(K/initial,.2),1.05,3.1);c.stroke();
   c.strokeStyle='rgba(164,232,241,.80)';c.lineWidth*=.54;c.stroke();
  }
  c.restore();
 }
 if($('shift').checked){
  c.fillStyle='rgba(253,108,151,.78)';
  const d=cap(14*K,1.8,8);
  for(let i of marked){let x=px(i),y=py(i);if(x>=0&&x<w&&y>=0&&y<h)c.fillRect(x-d*.5,y-d*.5,d,d)}
 }
 const paths=tracks.map(t=>{const p=new Path2D();p.moveTo(px(site),py(site));for(let i of t.list)p.lineTo(px(i),py(i));return p});
 for(let p of paths){c.strokeStyle='#052333c0';c.lineWidth=5.5;c.stroke(p)}
 for(let a=0;a<2;a++){
  let t=tracks[a];c.strokeStyle=colors[a];c.lineWidth=3;c.setLineDash(a?[7,5]:[]);c.stroke(paths[a]);c.setLineDash([]);
  circle(c,px(t.end),py(t.end),6-a*2,colors[a],'#082735',1.5);
  if(mark>=0&&mark<=t.total){let j=atMark(t);circle(c,px(j),py(j),5,colors[a],'white',2)}
 }
 circle(c,px(site),py(site),6,'white','#102e3a',2.2);
 const m=74/K,b=Math.pow(10,Math.floor(Math.log10(m))),step=[5,2,1].find(v=>m>=v*b)*b;
 c.save();c.translate(17,h-70);c.shadowColor='#001825';c.shadowBlur=4;c.strokeStyle='#fff';c.lineWidth=1.7;
 c.beginPath();c.moveTo(0,-4);c.lineTo(0,0);c.lineTo(step*K,0);c.lineTo(step*K,-4);c.stroke();
 c.fillStyle='#fff';c.font='12px system-ui';c.fillText(dist(step),0,-8);c.restore();
 const x=w-26,y=92;c.fillStyle='white';c.font='600 12px system-ui';c.textAlign='center';c.fillText('N',x,y-19);
 c.beginPath();c.moveTo(x,y-14);c.lineTo(x-5,y+5);c.lineTo(x,y+1);c.lineTo(x+5,y+5);c.fill();
}
function profile(){
 const [c,W,H]=canvas($('profile')),z=tracks.flatMap(t=>t.list.map(i=>t.a.z[i]/1000)),low=Math.min(...z),high=Math.max(...z);
 const total=Math.max(...tracks.map(t=>t.total)),x=d=>54+(W-64)*d/total,y=v=>10+(H-36)*(high-v)/Math.max(high-low,.001);
 c.font='10px system-ui';c.textAlign='right';
 for(let k=0;k<=2;k++){const v=low+(high-low)*k/2;c.fillStyle='#54676e';c.fillText(fmt(v,3)+' m',48,y(v)+3);c.strokeStyle='#dce4e1';c.beginPath();c.moveTo(54,y(v));c.lineTo(W-10,y(v));c.stroke()}
 for(let a=0;a<2;a++){
  const t=tracks[a];c.strokeStyle=a?'#ae4b17':'#00657c';c.lineWidth=2;c.setLineDash(a?[5,4]:[]);c.beginPath();
  t.list.forEach((i,j)=>c.lineTo(x(t.m[j]),y(t.a.z[i]/1000)));c.stroke();c.setLineDash([]);
 }
 c.fillStyle='#506369';c.fillText(dist(total),W-10,H-6);c.textAlign='left';c.fillText('0',53,H-6);
 if(mark>=0){c.strokeStyle='#274550';c.lineWidth=1;c.beginPath();c.moveTo(x(mark),5);c.lineTo(x(mark),H-21);c.stroke()}
}
function divide(v){
 cut=cap(v,0,1);$('drag').style.left=(cut*100)+'%';$('drag').setAttribute('aria-valuenow',Math.round(100*cut));
 $('west').hidden=cut<.24;$('east').hidden=cut>.76;
 for(let [k,active] of [['left',cut===1],['right',cut===0],['split',cut>0&&cut<1]])$(k).classList.toggle('on',active);
 refresh();
}
function constrain(){
 K=cap(K,initial,initial*190);cx=cap(cx,-12300,12300);cy=cap(cy,-12300,12300);refresh()
}
function home(){cx=cy=0;K=initial;refresh()}
function routes(){
 const a=tracks.flatMap(t=>t.list),x=a.map(i=>X[i]/1000),y=a.map(i=>Y[i]/1000),l=Math.min(...x),r=Math.max(...x),t=Math.max(...y),b=Math.min(...y);
 cx=(l+r)/2;cy=(b+t)/2;K=Math.min((w-98)/Math.max(200,r-l),(h-172)/Math.max(200,t-b));constrain();
}
function resize(){
 const ratio=initial?K/initial:1;w=M.clientWidth;h=M.clientHeight;initial=Math.min(w,h)/21700;K=ratio*initial;refresh();profile()
}
function locate(x,y){
 x=cx+(x-w/2)/K;y=cy-(y-h/2)/K;let best=-1,d=Infinity;
 for(let i of common){
  let dx=X[i]/1000-x,dy=Y[i]/1000-y,r=dx*dx+dy*dy;
  if(r<d){d=r;best=i}
 }
 if(Math.sqrt(d)>Math.max(55,25/K)){$('guide').textContent='Pick ground shared by both islands';return}
 $('watch').value='-1';metrics(best);
 $('guide').textContent='Vertex '+id[best]+'  ·  Outlets '+dist(separation(tracks))+' apart';
}
function zoom(f,x=w/2,y=h/2){
 let old=K;K=cap(K*f,initial,initial*190);
 cx+=(x-w/2)*(1/old-1/K);cy-=(y-h/2)*(1/old-1/K);constrain();
}
function events(){
 $('left').onclick=()=>divide(1);$('right').onclick=()=>divide(0);$('split').onclick=()=>divide(.5);
 $('watch').onchange=e=>{metrics(id.indexOf(watch[+e.target.value]));routes();$('guide').textContent='Vertex '+id[site]+' · Drag the divider to compare'};
 $('home').onclick=home;$('up').onclick=()=>zoom(1.7);$('minus').onclick=()=>zoom(1/1.7);
 $('fit').onclick=routes;$('inspect').onclick=()=>{cx=X[site]/1000;cy=Y[site]/1000;K=Math.min(w,h)/740;constrain()};
 for(let i of ['relief','mantle'])$(i).onclick=()=>{L=+(i==='mantle');$('depth').hidden=!L;for(let k of ['relief','mantle'])$(k).classList.toggle('on',k===i);refresh()};
 $('rivers').onchange=refresh;$('shift').onchange=()=>{$('guide').textContent=$('shift').checked?'Pink · outlets moved more than 250 m':'Pick any point on land to trace both paths';refresh()};
 const drag=$('drag'),move=e=>divide((e.clientX-M.getBoundingClientRect().left)/w);
 drag.onpointerdown=e=>{drag.setPointerCapture(e.pointerId);move(e)};
 drag.onpointermove=e=>{if(drag.hasPointerCapture(e.pointerId))move(e)};
 drag.onkeydown=e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();divide(cut+(e.key==='ArrowLeft'?-.05:.05))}};
 const touches=new Map();let tap;
 M.onpointerdown=e=>{M.setPointerCapture(e.pointerId);touches.set(e.pointerId,[e.offsetX,e.offsetY]);tap=touches.size===1?[e.offsetX,e.offsetY]:null};
 M.onpointermove=e=>{
  if(!touches.has(e.pointerId))return;
  const [ox,oy]=touches.get(e.pointerId),x=e.offsetX,y=e.offsetY;
  if(tap&&Math.hypot(tap[0]-x,tap[1]-y)>4)tap=null;
  if(touches.size===2){
   let [u,v]=[...touches].find(([key])=>key!==e.pointerId)[1];
   zoom(Math.max(1,Math.hypot(x-u,y-v))/Math.max(1,Math.hypot(ox-u,oy-v)),u,v);
  }else if(!tap){cx-=(x-ox)/K;cy+=(y-oy)/K;constrain()}
  touches.set(e.pointerId,[x,y]);
 };
 M.onpointerup=e=>{if(tap&&touches.size===1)locate(...tap);touches.delete(e.pointerId);tap=null};
 M.onpointercancel=e=>{touches.delete(e.pointerId);tap=null};
 M.onwheel=e=>{e.preventDefault();zoom(Math.exp(cap(-e.deltaY*.0018,-1,1)),e.offsetX,e.offsetY)};
 M.onkeydown=e=>{
  if(e.key==='Enter'){locate(w/2,h/2);return}
  const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];
  if(d){e.preventDefault();cx+=d[0]*60/K;cy+=d[1]*60/K;constrain()}
 };
 $('profile').onpointermove=e=>{mark=cap((e.offsetX-54)/($('profile').clientWidth-64),0,1)*Math.max(...tracks.map(t=>t.total));profile();refresh()};
 $('profile').onpointerleave=()=>{mark=-1;profile();refresh()};
 window.addEventListener('resize',resize);
}
async function start(){
 await read();$('all').hidden=false;$('load').hidden=true;
 $('seed').textContent=$('smallseed').textContent=meta.seed;
 $('intro').textContent='Recomputing where sediment could move changed which way water drains. Across '+fmt(stats.shifted_250m_km2,3)+' km² of shared land, the two paths to the sea end over 250 m apart.';
 metrics(id.indexOf(watch[1]));resize();divide(.5);events();draw();
 document.documentElement.dataset.ready='true';
}
start().catch(e=>{$('load').hidden=false;$('load').textContent='The comparison failed to open. Use a recent browser with offline gzip support. '+e;console.error(e)});
