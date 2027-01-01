const rivers=/*RIVERS*/;
let subset=[],at=0;
const routeLabel=r=>r.total===4?'yes':r.total===0?'no':'some';
function region(){
  let d=rivers[seed];at=0;
  $$('[id=which] option').forEach(o=>o.disabled=o.value!=='all'&&!d.cases.some(r=>routeLabel(r)===o.value));
  if($('#which').selectedOptions[0].disabled)$('#which').value='all';
  subset=d.cases.filter(r=>$('#which').value==='all'||routeLabel(r)===$('#which').value);
  showCross()
}
function showCross(){
  let r=subset[at],c=$('#wetmap'),ctx=c.getContext('2d'),m=r.m,n=r.n;
  let bytes=Uint8Array.from(atob(r.buf),b=>b.charCodeAt(0));
  const src=document.createElement('canvas');src.width=m;src.height=n;
  const sc=src.getContext('2d'),arr=sc.createImageData(m,n);
  for(let i=0;i<m*n;i++)arr.data.set((bytes[i>>3]&(128>>(i%8)))?[39,155,193,255]:[72,63,52,255],4*i);
  sc.putImageData(arr,0,0);c.width=900;c.height=Math.round(900*n/m);
  ctx.imageSmoothingEnabled=false;ctx.drawImage(src,0,0,c.width,c.height);
  ctx.strokeStyle='#fff';ctx.lineWidth=3;ctx.setLineDash([12,9]);
  const hw=900*r.w/(m*.025);
  for(let x of [450-hw,450+hw]){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,c.height);ctx.stroke()}
  ctx.fillStyle='#ffad3d';for(let x of [450-hw-34,450+hw])ctx.fillRect(x,c.height/2-5,34,10);
  $('#position').textContent=(at+1)+' / '+subset.length;
  $('#spans').textContent=((m-1)*.025).toFixed(2)+' m across · 2.40 m along flow';
  $('#routeResult').textContent='Island '+seed+'  ·  Site '+r.order;
  $('#routeTitle').textContent=['No local path in four checks','One check found a path','Two checks found a path','Three checks found a path','A local path in all four checks'][r.total];
  $('#routeText').textContent=r.total?(r.inner+' of 4 checks found a path that also starts and ends inside the expected channel width.'):(r.both?'Water reaches both ends of the survey, but no sampled path links them.':'At least one check found no water at one end of the survey.');
  $('#reading').textContent='Nominal width '+(2*r.w).toFixed(2)+' m  ·  Mean flow '+(r.q*1000).toFixed(1)+' L/s  ·  Sampled every 2.5 cm in this image.';
}
function locate(r){
 pos=[Math.floor((r.x-7680)/60),383-Math.floor((r.y-7680)/60)];
 mark();$('#c1').scrollIntoView({block:'center'})
}
function showFlight(){
  const r=rivers[seed].falls[+$('#fall').value],f=$('#flight');
  f.replaceChildren();
  const bars=[['Reach loss',r.drop,'#8e6940'],['Flight at 1 m',r.h[0],'#24678a'],['Flight at 50 cm',r.h[1],'#24678a'],['Flight at 25 cm',r.h[2],'#24678a']];
  for(const [label,h,color] of bars){
    let div=row('div','bar',''),bg=row('div','',''),fg=row('div','','');
    fg.style.cssText='height:13px;background:'+color+';width:'+100*(h||0)/Math.max(30,r.drop,...r.h)+'%';
    bg.append(fg);div.append(row('span','',label),bg,row('strong','',h==null?'—':h.toFixed(2)+' m'));f.append(div)
  }
  $('#detailFlight').textContent='Island '+seed+'  ·  Mean flow '+(r.q*1000).toFixed(1)+' L/s. The reach covers up to 40 m along the channel. The three flight estimates use different terrain spacings. '+(r.agree?'The launch and impact locations agree within the test tolerance.':'A common trajectory could not be confirmed across all spacings.')
}
function refreshRivers(){
 region();
 $('#fall').replaceChildren(...rivers[seed].falls.map((r,i)=>new Option('Reach '+(i+1)+' · '+r.drop.toFixed(1)+' m loss',i)));showFlight()
}
$('#prev').onclick=()=>{at=(at+subset.length-1)%subset.length;showCross()};
$('#next').onclick=()=>{at=(at+1)%subset.length;showCross()};
$('#which').onchange=region;$('#locate').onclick=()=>locate(subset[at]);
$('#fall').onchange=showFlight;$('#locateFall').onclick=()=>locate(rivers[seed].falls[+$('#fall').value]);
refreshRivers()
