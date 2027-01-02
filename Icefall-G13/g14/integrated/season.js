'use strict';
// Water mode uses the fixed survey and the moving, independently balanced
// calendar. All indexing is by the actual vertex, including sites off rivers.
const calendarState={empty:false,day:0,timer:null,index:null,largest:-1,uploaded:-1};
function gauged(v){
  if(!v)return 0;
  if(v<16384)return .008*(v-.5)/16383;
  const f=((v&16383)+.5)/16384;
  return v<32768?.008+.022*f:v<49152?.03+.27*f:.3*Math.exp(f*Math.log(4096/.3));
}

function waterOverview(){
  // Fit the actual projected silhouette between the controls. Pan only
  // on Home and the first switch from the unmodified whole-island view.
  const b=basis();
  const header=document.querySelector('header').getBoundingClientRect();
  const box=$('context').getBoundingClientRect();
  const top=header.bottom+15,bottom=box.top-16;
  const left=24,right=w-75;
  if(bottom-top<160||right-left<120)return;
  let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity;
  for(let i=0;i<M.n;i++)if(D.state[i]!==3){
    const u=D.x[i]*b.right[0]+D.y[i]*b.right[1];
    const v=D.x[i]*b.up[0]+D.y[i]*b.up[1]+(D.z[i]+D.wIce[i]-cam.z)*b.up[2];
    x0=Math.min(u,x0);x1=Math.max(u,x1);y0=Math.min(v,y0);y1=Math.max(v,y1);
  }
  const unit=1.06*Math.max((x1-x0)/(right-left),(y1-y0)/(bottom-top));
  const cx=(x1+x0+(w-right-left)*unit)/2;
  const cy=(y1+y0+(top+bottom-h)*unit)/(2*Math.sin(cam.elev*rad));
  cam.span=w*unit;
  cam.x=cx*b.right[0]+cy*Math.sin(cam.yaw*rad);
  cam.y=cx*b.right[1]+cy*Math.cos(cam.yaw*rad);
}
function poolIndex(i){return i<0?-1:D.wMember[i]-1}
function dailyAt(i,d){
  const k=poolIndex(i);
  if(k>=0)return D.wRelease[d*M.hydro.pools+k];
  const j=i>=0?calendarState.index[i]:-1;
  return j<0||D.state[i]===3?null:gauged(D.wQ[d*M.hydro.stations+j]);
}
function wetDate(d){
  const months=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const m=M.hydro.month[d];let a=d;
  while(a>0&&M.hydro.month[a-1]===m)a--;
  return months[m-1]+' '+(d-a+1)+' · Y'+M.hydro.year;
}
function waterBuffers(n){
  const vao=gl.createVertexArray(),buf=gl.createBuffer();
  gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,buf);
  gl.bufferData(gl.ARRAY_BUFFER,n*16,gl.DYNAMIC_DRAW);
  gl.vertexAttribPointer(0,3,gl.FLOAT,false,16,0);gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(6,1,gl.FLOAT,false,16,12);gl.enableVertexAttribArray(6);
  return {vao,buf,vertices:new Float32Array(4*n),used:0};
}
function uploadDrains(){
  const t=calendarState,d=t.day;
  if(t.uploaded===d)return;
  const lines=t.lines,surface=t.surface;
  const Q=D.wQ.subarray(d*M.hydro.stations,(d+1)*M.hydro.stations);
  const off=d*M.hydro.pools;
  let a=0;
  for(let j=0;j<Q.length;j++){
    const i=D.wGauge[j],k=D.rec[i];
    // No downstream outflow through a pool member. Only the surveyed
    // sill may discharge. A tributary reaches the pool at its own bed.
    if(Q[j]<32768||D.state[i]===3||D.state[i]===1||D.wMember[i]||D.state[k]===1)continue;
    for(const v of [i,k]){
      lines.vertices[a++]=D.x[v];lines.vertices[a++]=D.y[v];
      lines.vertices[a++]=D.state[v]===3?0:D.z[v]+D.wIce[v];
      lines.vertices[a++]=0;
    }
  }
  lines.used=a/4;
  let b=0;
  for(let j=0;j<t.groups.length;j++){
    const k=off+t.groups[j];
    if(!D.wStock[k])continue;
    for(let q=0;q<3;q++){
      const v=t.faces[3*j+q];
      surface.vertices[b++]=D.x[v];surface.vertices[b++]=D.y[v];
      surface.vertices[b++]=D.z[v]+D.wIce[v];surface.vertices[b++]=D.wLevel[k];
    }
  }
  surface.used=b/4;
  for(const s of [lines,surface]){
    gl.bindBuffer(gl.ARRAY_BUFFER,s.buf);
    if(s.used)gl.bufferSubData(gl.ARRAY_BUFFER,0,s.vertices,0,s.used*4);
  }
  t.uploaded=d;
}
function paintWater(){
  uploadDrains();
  for(const [s,p,type] of [[calendarState.surface,4,gl.TRIANGLES],[calendarState.lines,2,gl.LINES]]){
    gl.uniform1i(loc('pass'),p);gl.bindVertexArray(s.vao);
    if(s.used)gl.drawArrays(type,0,s.used);
  }
  gl.bindVertexArray(modern.vao);
}
function pauseWater(){
  clearInterval(calendarState.timer);
  calendarState.timer=null;$('runYear').textContent='Play';
}
function setWaterDay(d){
  calendarState.day=clamp(Math.round(d),0,M.hydro.count-1);
  $('day').value=calendarState.day;
  readout();schedule();
}
function monitor(){
  const t=calendarState,d=t.day;
  const i=selected<0?M.outlet:selected;
  const k=poolIndex(i);
  const pool=k>=0;
  const daily=dailyAt(i,d);
  const no=daily===null;
  const j=d*M.hydro.pools+k;
  const text=v=>v===0?'Zero':v<1.e-6?'<0.001 L/s':flowText(v);
  $('calendar').textContent=wetDate(d);
  $('dailyName').textContent=no?'No daily gauge here':pool?'Pool '+(k+1)+' · spill':(i===M.outlet?'Main outlet':'Vertex '+i);
  if(pool&&M.leak&&M.leak.deficit[k]>0)$('dailyName').textContent='Pool '+(k+1)+' · leak risk';
  $('dailyRate').textContent=no?'Pick a blue reach':text(daily);
  $('dailyRain').textContent=number(D.wRain[d],1)+' mm over land';
  $('dailySea').textContent=flowText(D.wSea[d])+' to sea';
  $('caption').textContent=pool?'STORAGE · POOL '+(k+1):'WATER YEAR · '+i;
  $('stats').innerHTML=pool?
    metric(mText(D.wLevel[j]),'Mapped stage')+metric(text(daily),'Spill rate'):
    metric(mText(D.z[i]),'Bed elevation')+metric(no?'—':text(daily),'Daily mean');
  if(pool){
    const extra=Math.max(0,(D.wStock[j]-D.wCap[k])/D.wArea[k]);
    const status=D.wStock[j]===0?'Empty':D.wLevel[j]<=D.z[i]+D.wIce[i]?'Exposed here':'Inundated here';
    $('hint').textContent=status+' · '+number(D.wStock[j])+' m³ stored'+(extra>0?' · '+number(extra,3)+' m above sill in rating':'');
  }else $('hint').textContent=no?'Unobserved on this calendar. Choose a marked reach.':'Annual estimate '+flowText(D.flow[i])+' · '+(i===M.outlet?'Primary outlet':M.rock_names[D.rock[i]]);
  $('wettest').disabled=$('driest').disabled=no;
  $('more').textContent='Inspect';
}
function waterChart(){
  const canvas=$('series'),p=canvas.getContext('2d');
  const r=canvas.getBoundingClientRect(),width=Math.round(r.width*ratio),height=Math.round(r.height*ratio);
  if(!width||!height)return;
  if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height}
  p.setTransform(1,0,0,1,0,0);p.clearRect(0,0,width,height);
  const d=calendarState.day,i=selected<0?M.outlet:selected,n=M.hydro.count;
  if(dailyAt(i,d)===null)return;
  const series=Array.from({length:n},(_,j)=>dailyAt(i,j));
  const top=Math.max(...series);
  const x=j=>5*ratio+j*(width-10*ratio)/Math.max(1,n-1);
  const y=v=>height-6*ratio-(height-13*ratio)*v/(top||1);
  p.lineWidth=ratio;p.strokeStyle='#badcd932';p.beginPath();
  for(let j=1;j<n;j++)if(M.hydro.month[j]!==M.hydro.month[j-1]){p.moveTo(x(j),2);p.lineTo(x(j),height)}
  p.moveTo(0,y(0));p.lineTo(width,y(0));p.stroke();
  p.beginPath();p.moveTo(x(0),y(series[0]));
  for(let j=1;j<n;j++)p.lineTo(x(j),y(series[j]));
  p.strokeStyle='#8fe7ee';p.lineWidth=1.35*ratio;p.stroke();
  p.lineTo(x(n-1),y(0));p.lineTo(x(0),y(0));p.closePath();p.fillStyle='#5bdfe82d';p.fill();
  p.strokeStyle='#f7cd79';p.beginPath();p.moveTo(x(d),0);p.lineTo(x(d),height);p.stroke();
  p.fillStyle='#fbd992';p.beginPath();p.arc(x(d),y(series[d]),3.1*ratio,0,2*PI);p.fill();
}
function initialFill(empty){
  const t=calendarState;
  pauseWater();
  if(t.empty===empty)return;
  for(const k of ['Stock','Release','Level','Sea']){
    const a=D['w'+k];D['w'+k]=D['d'+k];D['d'+k]=a;
  }
  for(let j=0;j<M.twin.changed;j++){
    const i=D.dIndex[j],v=D.wQ[i]+(empty?1:-1)*D.dShift[j];
    if(v<0||v>65535||!Number.isInteger(v))throw Error('Invalid paired gauge');
    D.wQ[i]=v;
  }
  t.uploaded=-1;t.empty=empty;
  $('filled').setAttribute('aria-pressed',String(!empty));$('empty').setAttribute('aria-pressed',String(empty));
  setWaterDay(t.day);
}
function seasonEvents(){
  if(!M.hydro)return;
  const t=calendarState,n=M.hydro.count;
  if(M.hydro.id!==M.id||M.hydro.stations!==D.wGauge.length||
     n*D.wGauge.length!==D.wQ.length||M.hydro.pools*n!==D.wLevel.length)throw Error('Water calendar mismatch');
  document.body.dataset.water='yes';
  $('waterMode').hidden=false;
  t.index=new Int32Array(M.n).fill(-1);
  D.wGauge.forEach((i,j)=>{if(i>=M.n||i<0||t.index[i]>=0)throw Error('Station identity');t.index[i]=j});
  const faces=[],groups=[];
  let largest=0;
  for(let j=1;j<D.wCap.length;j++)if(D.wCap[j]>D.wCap[largest])largest=j;
  for(let i=0;i<M.n;i++)if(poolIndex(i)===largest&&(t.largest<0||D.z[i]<D.z[t.largest]))t.largest=i;
  for(let j=0;j<M.faces;j++){
    const a=D.a[j],b=D.b[j],c=D.c[j];
    const k=D.wMember[a]||D.wMember[b]||D.wMember[c];
    if(!k)continue;
    for(const i of [a,b,c])if(D.wMember[i]&&D.wMember[i]!==k)throw Error('Overlapping pools');
    faces.push(a,b,c);groups.push(k-1);
  }
  if(groups.length!==M.hydro.stage.faces)throw Error('Missing shoreline faces');
  t.faces=new Uint32Array(faces);t.groups=new Uint32Array(groups);
  t.lines=waterBuffers(2*D.wGauge.length);
  t.surface=waterBuffers(faces.length);
  gl.bindVertexArray(modern.vao);
  if(M.twin){
    if(D.dStock.length!==D.wStock.length||D.dLevel.length!==D.wLevel.length||
       D.dRelease.length!==D.wRelease.length||D.dSea.length!==n||
       (M.twin.changed&&(D.dIndex.length!==M.twin.changed||D.dShift.length!==M.twin.changed)))throw Error('Invalid water comparison');
    $('twin').hidden=false;
    $('filled').onclick=()=>initialFill(false);
    $('empty').onclick=()=>initialFill(true);
    $('gap').disabled=M.twin.worst===0;
    if($('gap').disabled)$('gap').textContent='No flow gap';
    $('gap').onclick=()=>{
      pauseWater();
      const station=t.index[M.twin.peak];
      let best=0,maxGap=-1;
      for(let k=0;k<M.twin.changed;k++){
        const j=D.dIndex[k];
        if(j%M.hydro.stations!==station)continue;
        const v=D.wQ[j],other=v+(t.empty?-1:1)*D.dShift[k];
        const gap=Math.abs(gauged(v)-gauged(other));
        if(gap>maxGap){maxGap=gap;best=Math.floor(j/M.hydro.stations)}
      }
      focus(M.twin.peak,1200);setWaterDay(best);
    };
  }
  $('day').max=n-1;
  $('day').oninput=e=>{pauseWater();setWaterDay(+e.target.value)};
  $('mainGauge').onclick=()=>focus(M.outlet,7400);
  $('firstGauge').onclick=()=>focus(M.hydro.top,1400);
  $('lakeGauge').onclick=()=>focus(t.largest,Math.max(500,5*Math.sqrt(D.wArea[largest])));
  for(const [id,sign] of [['wettest',1],['driest',-1]])$(id).onclick=()=>{
    pauseWater();
    let best=0;
    const i=selected<0?M.outlet:selected;
    for(let j=1;j<n;j++)if(sign*(dailyAt(i,j)-dailyAt(i,best))>0)best=j;
    setWaterDay(best);
  };
  $('runYear').onclick=()=>{
    if(t.timer){pauseWater();return}
    if(t.day===n-1)setWaterDay(0);
    $('runYear').textContent='Pause';
    t.timer=setInterval(()=>{if(t.day+1>=n){pauseWater();return}if(!dirty)setWaterDay(t.day+1)},225);
  };
  const chart=$('series');
  function scrub(e){
    pauseWater();
    const r=chart.getBoundingClientRect();
    setWaterDay((n-1)*(e.clientX-r.left-5)/Math.max(1,r.width-10));
  }
  chart.onpointerdown=e=>{chart.setPointerCapture(e.pointerId);scrub(e)};
  chart.onpointermove=e=>{if(e.buttons)scrub(e)};
  $('methodGauge').onclick=()=>{
    pauseWater();
    let more='';
    const i=selected<0?M.outlet:selected,k=poolIndex(i);
    if(k>=0){
      const j=t.day*M.hydro.pools+k;
      more=dl([['Stored',number(D.wStock[j])+' m³'],['Mapped stage',mText(D.wLevel[j])],['Sill',mText(D.wSpill[k])],
        ['Sill vertex',D.wSill[k]],['Rating above sill',number(Math.max(0,(D.wStock[j]-D.wCap[k])/D.wArea[k]),3)+' m']]);
    }
    if(M.leak){
      if(k>=0)more+=dl([['Full-lake shortfall',number(M.leak.deficit[k],1)+' m³/year']]);
      more+='<p>In a separate annual test, '+M.leak.failed+' of '+M.hydro.pools+' pools lack enough water to stay full when allowed to leak. The calendar holds groundwater at the original lake boundary and permits only inward flow. Treat stored volumes with care. A positive annual balance cannot establish perennial water.</p>';
    }
    if(M.twin){
      more+='<h3>How much does the starting lake level matter?</h3><p>All lakes began '+(t.empty?'empty':'full')+' in year 1. Switch the starting volume to compare the same days and weather. Groundwater and lake edges stay fixed. The difference persists at '+M.twin.sites[2]+' monitored channels across the 30 L/s threshold on at least one day. The maximum channel difference is '+flowText(M.twin.worst)+'. Biggest gap visits that channel on the day with the largest displayed difference.</p>';
    }
    legend('Water year',more+'<p>'+n+' consecutive days of synthetic weather on a fixed island. Y'+M.hydro.year+' is the modeled year. The island average includes rain and snow. Each plot starts at zero and scales to its own maximum. Vertical lines mark months.</p>'+
    '<p>Blue segments are drainage links with a daily mean of at least 30 L/s at archived stations. Color carries no depth or width information. White gaps may be unmonitored. Ice routes and submerged internal links are omitted. A positive daily mean can mask interruptions.</p>'+
    '<p>The first flow button visits the largest first visible vertex under the annual 8 L/s rule. The main outlet is fixed by annual discharge. Wettest and lowest days are taken from the selected gauge.</p>'+
    '<p>Teal areas show a common pool level computed from daily storage. Where the rating exceeds the sill, only the surveyed basin is drawn. A pool graph records release at its outlet, including when the selected point is exposed. No inside-pool current, inundation beyond the rim or free jet is resolved.</p>');
  };
}
