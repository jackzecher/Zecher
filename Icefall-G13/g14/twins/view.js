'use strict';
const $=id=>document.getElementById(id), W=$('a').width, N=W*W;
const db=JSON.parse($('payload').textContent);
$('payload').remove();
let busy=0,zoom=true,diff=false,current=null,locked=null,playing=false,timer;
const fmt=(v,d=1)=>v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const signed=v=>(v>0?'+':'')+fmt(v)+' m';
const sea=[[-3900,6,20,38],[-1500,11,35,55],[-450,18,57,78],[-140,24,83,105],[-35,46,126,137],[0,118,184,163]];
const land=[[0,221,208,151],[80,157,182,125],[225,105,150,114],[410,75,122,113],[670,143,150,112],[920,173,143,100],[1270,184,176,163],[1750,242,234,221]];
const gamut=new Uint8Array(7001*3);
function ramp(stops,x){
 let k=1;while(k<stops.length-1&&stops[k][0]<x)k++;
 const a=stops[k-1],b=stops[k],t=Math.min(1,Math.max(0,(x-a[0])/(b[0]-a[0])));
 return [1,2,3].map(l=>Math.round((1-t)*a[l]+t*b[l]));
}
for(let i=-4300;i<=2700;i++)gamut.set(ramp(i<0?sea:land,i),3*(i+4300));

async function decompress(src){
 const bin=atob(src),u=new Uint8Array(bin.length);
 for(let i=0;i<u.length;i++)u[i]=bin.charCodeAt(i);
 const stream=new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'));
 return new Response(stream).arrayBuffer()
}
function prepare(m,size){
 const xy=m.xy,tri=m.tri;
 const idx=new Int32Array(N).fill(-1),wu=new Float32Array(N),wv=new Float32Array(N);
 const X=i=>((xy[2*i]-19200)/size+.5)*W-.5,Y=i=>((19200-xy[2*i+1])/size+.5)*W-.5;
 for(let q=0;q<tri.length;q+=3){
   const a=tri[q],b=tri[q+1],c=tri[q+2],x=X(a),y=Y(a),bx=X(b),by=Y(b),cx=X(c),cy=Y(c);
   const x0=Math.max(0,Math.ceil(Math.min(x,bx,cx))),x1=Math.min(W-1,Math.floor(Math.max(x,bx,cx)));
   const y0=Math.max(0,Math.ceil(Math.min(y,by,cy))),y1=Math.min(W-1,Math.floor(Math.max(y,by,cy)));
   const ux=bx-x,uy=by-y,vx=cx-x,vy=cy-y,r=1/(ux*vy-uy*vx);
   for(let j=y0;j<=y1;j++)for(let i=x0;i<=x1;i++){
     const u=((i-x)*vy-(j-y)*vx)*r,v=(ux*(j-y)-uy*(i-x))*r;
     if(u>=-1e-6&&v>=-1e-6&&u+v<=1.000001){let k=j*W+i;idx[k]=q;wu[k]=u;wv[k]=v}
   }
 }
 if(idx.includes(-1)) throw Error('A display pixel has no mesh support');
 return {idx,wu,wv,size}
}
function sample(m,v){
 const r=m.loc,tri=m.tri,z=new Float32Array(N);
 for(let k=0;k<N;k++){
    let q=r.idx[k],a=v[tri[q]];
    z[k]=a+(v[tri[q+1]]-a)*r.wu[k]+(v[tri[q+2]]-a)*r.wv[k]
 }
 return z
}
function colour(z,ref,size){
 const img=new ImageData(W,W),out=img.data,scale=W/(2*size);
 for(let j=0,k=0;j<W;j++)for(let i=0;i<W;i++,k++){
   let x=scale*(z[i<W-1?k+1:k]-z[i?k-1:k]),y=scale*(z[j<W-1?k+W:k]-z[j?k-W:k]);
   const lit=(.72+.56*x+.41*y)/Math.sqrt(1+x*x+y*y);
   const h=z[k],u=4*k;
   if(ref){
      const e=h-ref[k],f=Math.min(1,Math.log1p(Math.abs(e))/Math.log(201));
      const l=.95+.2*(lit-.72);
      out[u]=(22+f*(e>0?233:35))*l;out[u+1]=(43+f*(e>0?124:173))*l;out[u+2]=(56+f*(e>0?14:172))*l;
   }else{
      const p=3*(4300+Math.min(2700,Math.max(-4300,Math.floor(h))));
      const l=Math.max(.24,1+(lit-.72)*(h<0?.55:1.28)),cool=Math.max(0,1-l);
      out[u]=gamut[p]*l;out[u+1]=gamut[p+1]*l+18*cool;out[u+2]=gamut[p+2]*l+36*cool;
   }
   out[u+3]=255
 }
 return img
}
function stamp(){
 const {m,v,w,step,stat,size}=current, node=locked??stat[2];
 const worldX=m.xy[2*node]-19200,worldY=m.xy[2*node+1]-19200;
 const x=(worldX/size+.5)*W,y=(.5-worldY/size)*W;
 for(const id of ['a','b']){
   const g=$(id).getContext('2d');
   g.putImageData(current[id],0,0);
   g.save();g.shadowBlur=4;g.shadowColor='#0b1822';g.strokeStyle='#fffbe4';g.lineWidth=2;
   if(x>=0&&x<W&&y>=0&&y<W){
    g.beginPath();g.arc(x,y,10,0,2*Math.PI);g.stroke();
    g.fillStyle='#fff';g.beginPath();g.arc(x,y,2.6,0,2*Math.PI);g.fill();
    for(let k=0;k<4;k++){g.beginPath();g.moveTo(x+15*Math.cos(k*Math.PI/2),y+15*Math.sin(k*Math.PI/2));g.lineTo(x+25*Math.cos(k*Math.PI/2),y+25*Math.sin(k*Math.PI/2));g.stroke()}
   }
   const L=5000*W/size;
   g.beginPath();g.moveTo(23,W-34);g.lineTo(23,W-26);g.lineTo(23+L,W-26);g.lineTo(23+L,W-34);g.stroke();
   g.fillStyle='#e0eee6';g.font='16px monospace';g.fillText('5 km',24,W-41);
   g.fillText('+y ↑',W-63,W-27);g.restore()
 }
 $('aZ').textContent=fmt(v[node]+step.sea)+' m';
 $('bZ').textContent=diff?signed(w[node]-v[node]):fmt(w[node]+step.sea)+' m';
 $('dz').textContent='Δ '+signed(w[node]-v[node]);
 $('where').textContent='#'+node+'  ·  '+fmt(worldX/1000,2)+', '+fmt(worldY/1000,2)+' km'+(x<0||y<0||x>W||y>W?' · outside crop':'');
 $('pin').textContent=locked===null?'Tracking peak':'Find largest change';
}
function graph(series,step){
 const c=$('chart'),g=c.getContext('2d'),L=c.width,H=c.height;
 g.clearRect(0,0,L,H);
 let max=Math.max(1,...series.map(s=>s[1]));
 const X=i=>1+(L-2)*i/(series.length-1),Y=z=>H-5-(H-16)*Math.log1p(z)/Math.log1p(max);
 g.lineWidth=1.8;g.strokeStyle='#40545a';g.setLineDash([7,9]);
 for(let t=1;t<=max;t*=10){g.beginPath();g.moveTo(0,Y(t));g.lineTo(L,Y(t));g.stroke()}
 g.setLineDash([]);g.strokeStyle='#91d8bc';g.lineWidth=3;
 g.beginPath();for(let i=0;i<series.length;i++)g.lineTo(X(i),Y(series[i][1]));g.stroke();
 g.lineTo(L,H);g.lineTo(0,H);g.closePath();g.fillStyle='#69bf972b';g.fill();
 let x=X(step-1);g.strokeStyle='#ffd497';g.lineWidth=4;g.beginPath();g.moveTo(x,0);g.lineTo(x,H);g.stroke();
 g.fillStyle='#ffd497';g.beginPath();g.arc(x,Y(series[step-1][1]),6,0,Math.PI*2);g.fill();
}
async function render(){
 const key=++busy;
 document.body.dataset.ready='0';
 const m=db[$('seed').value],s=m.frames[+$('frame').value],pair=$('pair').value;
 const [i,j]=pair.split('.').map(Number),stats=m.stats[pair],stat=stats[s.step-1],size=zoom?32000:38400;
 if(!m.xy){
    const raw=await decompress(m.mesh);
    m.xy=new Float32Array(raw,0,2*m.n);m.tri=new Uint16Array(raw,8*m.n);
 }
 if(!s.q)s.q=new Int16Array(await decompress(s.data));
 if(key!==busy)return;
 if(s.q.length!==m.n*m.count)throw Error('Incomplete data');
 if(m.loc?.size!==size)m.loc=prepare(m,size);
 const data=k=>Float64Array.from(s.q.subarray(k*m.n,(k+1)*m.n),n=>n/10+s.origin-s.sea);
 const v=data(i),w=data(j),left=sample(m,v),right=sample(m,w);
 current={m,v,w,step:s,stat,size,a:colour(left,null,size),b:colour(right,diff?left:null,size)};
 const labels=['Reference','Reference','Finite cover','Finite cover','Layer model','Layer model'];
 const names=k=>labels[k]+(k%2?' · portable':' · native');
 $('aTitle').textContent=names(i);$('bTitle').textContent=diff?'Change in bed':names(j);
 $('age').textContent=(11-s.step*.025).toFixed(3)+' Ma';
 $('meta').textContent='Step '+s.step+' · sea '+signed(s.sea);
 $('lede').textContent=(j%2?'How far can a change in arithmetic move a mountain?':'How much does a change in the material law reshape this island?');
 $('peak').textContent=stat[1]>0&&stat[1]<.01?'<0.01 m':fmt(stat[1],2)+' m';
 $('avg').textContent=stat[0]>0&&stat[0]<.01?'<0.01 m':fmt(stat[0],2)+' m';
 $('count').textContent=fmt(stat[3],0);
 const first=stats.findIndex(q=>q[1]>1);
 $('first').textContent=first<0?'Never':'Step '+(first+1);
 $('here').textContent='Step '+s.step+' / 332';
 $('scale').textContent=zoom?'Full frame':'Center 32 km';
 $('rel').setAttribute('aria-pressed',!diff);$('diff').setAttribute('aria-pressed',diff);
 $('legend').innerHTML=diff?'−200 m <i class="ramp change"></i> +200 m · log scale':'Sea level <i class="ramp"></i> +1,750 m';
 stamp();graph(stats,s.step);
 document.body.dataset.ready='1'
}
function fail(e){$('error').textContent=e.message+' · Use a modern browser with gzip decompression.';console.error(e);stop()}
function paint(){return render().catch(fail)}
function stop(){playing=false;clearTimeout(timer);$('run').textContent='▶︎ Play'}
function setFrame(i){$('frame').value=Math.max(0,Math.min(+$('frame').max,i));return paint()}
async function tick(){
 if(!playing)return;
 const i=+$('frame').value;
 await setFrame(i===+$('frame').max?0:i+1);
 if(+$('frame').value===+$('frame').max)stop();
 if(playing)timer=setTimeout(tick,550)
}
$('run').onclick=()=>{if(playing)return stop();playing=true;$('run').textContent='Ⅱ Stop';tick()};
$('prev').onclick=()=>{stop();setFrame(+$('frame').value-1)};
$('next').onclick=()=>{stop();setFrame(+$('frame').value+1)};
$('frame').oninput=()=>{stop();paint()};
$('seed').onchange=()=>{locked=null;paint()};$('pair').onchange=()=>paint();
$('rel').onclick=()=>{diff=false;paint()};$('diff').onclick=()=>{diff=true;paint()};
$('scale').onclick=()=>{zoom=!zoom;paint()};
$('pin').onclick=()=>{locked=null;stamp()};
$('chart').onclick=e=>{
 stop();const rect=e.target.getBoundingClientRect(),target=1+331*(e.clientX-rect.left)/rect.width;
 const f=current.m.frames;let nearest=0;
 for(let i=1;i<f.length;i++)if(Math.abs(f[i].step-target)<Math.abs(f[nearest].step-target))nearest=i;
 setFrame(nearest)
};
for(let id of ['a','b'])$(id).onclick=e=>{
 if(!current)return;
 const p=e.target.getBoundingClientRect(),{m,size}=current;
 const x=19200+size*((e.clientX-p.left)/p.width-.5),y=19200+size*(.5-(e.clientY-p.top)/p.height);
 let best=Infinity;
 for(let j=0;j<m.n;j++){
   const cost=(x-m.xy[2*j])**2+(y-m.xy[2*j+1])**2;
   if(cost<best){locked=j;best=cost}
 }
 stamp()
};
$('frame').max=db['281115'].frames.length-1;
if(db['281115'].count===4)for(const key of ['4.5','2.4'])$('pair').querySelector('option[value="'+key+'"]').remove();
$('frame').value=$('frame').max;
$('pair').value='0.2';paint();
