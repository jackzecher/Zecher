'use strict';
const cut={pending:null,points:[],length:0,chosen:0,at:0,cache:null,screen:null};
function cutSection(a,b){
  const dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy);
  if(len<20)throw Error('Choose points at least 20 m apart.');
  const ux=dx/len,uy=dy/len,across=new Float64Array(M.n),along=new Float64Array(M.n);
  for(let i=0;i<M.n;i++){
    const x=D.x[i]-a[0],y=D.y[i]-a[1];
    across[i]=x*uy-y*ux;along[i]=x*ux+y*uy;
  }
  const spans=[];
  function knot(i,j){
    const t=across[i]/(across[i]-across[j]);
    const mix=q=>q[i]+t*(q[j]-q[i]);
    return [mix(along),mix(D.z),mix(D.rockHead),mix(D.basementTop),D.sheetZero?mix(D.sheetZero):0];
  }
  for(let k=0;k<M.faces;k++){
    const i=D.a[k],j=D.b[k],q=D.c[k];
    const s=across[i]>0,t=across[j]>0,u=across[q]>0;
    if((s===t&&s===u)||Math.max(along[i],along[j],along[q])<0||Math.min(along[i],along[j],along[q])>len)continue;
    const p=s!==t?knot(i,j):knot(i,q),r=t!==u?knot(j,q):knot(i,q);
    const shore=D.state[i]===3||D.state[j]===3||D.state[q]===3;
    if(p[0]>r[0])spans.push([r,p,shore]);
    else if(r[0]>p[0])spans.push([p,r,shore]);
  }
  spans.sort((p,q)=>p[0][0]-q[0][0]);
  const points=[];let offset=0;
  for(const [p,q,ocean] of spans){
    if(q[0]<=offset)continue;
    if(p[0]>offset+1e-5)throw Error('The section leaves the surveyed mesh.');
    if(offset>=len)break;
    const sample=x=>p.map((v,i)=>v+(q[i]-v)*(x-p[0])/(q[0]-p[0]));
    const point=sample(offset);point[0]=offset;point.push(ocean);
    points.push(point);offset=Math.min(len,q[0]);
    if(offset===len){const last=sample(len);last[0]=len;last.push(ocean);points.push(last);break}
  }
  if(offset!==len||points.length<2)throw Error('Choose two points inside the survey.');
  return {a,b,length:len,points};
}
function alongCut(x){
  const v=cut.points;
  let k=0,hi=v.length-1;
  while(hi>k+1){const j=(hi+k)>>1;if(v[j][0]>x)hi=j;else k=j}
  const l=v[k],r=v[hi],f=clamp((x-l[0])/(r[0]-l[0]),0,1);
  const out=l.slice(0,5).map((v,j)=>v+f*(r[j]-v));out.push(l[5]);
  return out;
}
function cutXYZ(t){
  const a=alongCut(t),f=t/cut.length;
  return [cut.a[0]+f*(cut.b[0]-cut.a[0]),cut.a[1]+f*(cut.b[1]-cut.a[1]),a[5]?Math.max(a[1],0):a[1]];
}
function sheetAt(x){
  const s=M.section.sheets;
  if(!s)return -1;
  let lo=0,hi=s.edges.length-1;
  if(x<=s.edges[lo]||x>s.edges[hi])return -1;
  while(hi>lo+1){
    const j=(lo+hi)>>1;
    if(s.edges[j]<x)lo=j;else hi=j;
  }
  return lo;
}
function cutRock(q){
  let name='Crystalline basement';
  const z=q[2]-q[3],j=sheetAt(q[2]-q[4]);
  if(z>=0)name=M.rock_names[z<70?3:z<165?4:z<330?5:6];
  else if(j>=0)name='Basement · sheet '+(M.section.sheets.first+j);
  return name;
}
function cutReadout(){
  if(!cut.points.length)return;
  const q=alongCut(cut.at),position=cutXYZ(cut.at);
  const stock=Math.max(0,q[1]-q[2]);
  const msg=cut.pending?(cut.pending.length?'Choose B on the map':'Choose A on the map'):null;
  $('caption').textContent=msg||cutRock(q);
  $('stats').innerHTML=metric(mText(q[1]),'Elevation')+metric(mText(q[2]),'Rock surface');
  $('hint').textContent=number(position[0]+19200,1)+' E · '+number(position[1]+19200,1)+' N   (m)';
  $('more').textContent='Section key';
  $('cutWhere').textContent=msg||lengthText(cut.at)+' · '+number(q[1],1)+' m · '+number(stock,1)+' m loose';
  $('crossing').value=Math.round(cut.at/cut.length*10000);
}
function cutCamera(){
  const center=cutXYZ(cut.length/2);
  cam.yaw=-Math.atan2(cut.b[1]-cut.a[1],cut.b[0]-cut.a[0])/rad;
  cam.elev=49;
  cam.span=clamp(cut.length*(w<540?1.62:1.34),140,Math.max(36500,homeSpan*1.2));
  cam.x=center[0];cam.y=center[1];cam.z=center[2];
  const screen=basis();
  const n=Math.min(88,h*.1)*cam.span/w/Math.sin(cam.elev*rad);
  const offset=w<540?12*cam.span/w:0;
  cam.x+=screen.right[0]*offset-screen.up[0]*n;cam.y+=screen.right[1]*offset-screen.up[1]*n;
}
function cutSet(coords,chosen,distance){
  let result;
  try{result=cutSection(...coords)}catch(e){note(e.message);return false}
  Object.assign(cut,result,{chosen,cache:null,pending:null});
  cut.at=distance??cut.length*.5;
  $('drawCut').setAttribute('aria-pressed','false');
  for(const btn of all('[data-example]'))btn.classList.toggle('active',+btn.dataset.example===chosen);
  selected=-1;sitePin=false;
  cutCamera();cutReadout();schedule();return true;
}
function cutPreset(k){
  const p=M.section.sections[k];
  return cutSet(p.ends,k,p.distance_m);
}
function enterCuts(){
  selected=-1;sitePin=false;cut.pending=null;
  $('drawCut').setAttribute('aria-pressed','false');
  if(!cut.points.length)cutPreset(0);else cutCamera();
}
function cutPick(hit){
  if(cut.pending){
    const pos=[hit.x,hit.y];
    if(!cut.pending.length)cut.pending.push([hit.x,hit.y,hit.z]);
    else cutSet([cut.pending[0],pos],-1);
  }else{
    const v=((hit.x-cut.a[0])*(cut.b[0]-cut.a[0])+(hit.y-cut.a[1])*(cut.b[1]-cut.a[1]))/cut.length;
    cut.at=clamp(v,0,cut.length);
  }
  cutReadout();schedule();
}
function cutNotes(){
  const q=alongCut(cut.at),p=cutXYZ(cut.at),s=M.section.sheets;
  const id=sheetAt(q[2]-q[4]);
  let records=[['Distance from A',lengthText(cut.at)],['East / north, m',number(p[0],1)+' / '+number(p[1],1)],
    ['Ground',mText(q[1])],['Loose thickness',number(Math.max(q[1]-q[2],0),2)+' m'],['Top of surviving rock',mText(q[2])],
    ['Material',cutRock(q)],['Basement contact before erosion',mText(q[3])]];
  if(id>=0&&q[2]<q[3])records.push(['Sheet erodibility factor',number(s.factors[id],3)+' ×']);
  legend('Inside the island','<p>Draw a section by selecting A and B on the map. Drag along the graph to inspect a point. Visit goes to the nearest survey vertex.</p>'+
    dl(records)+'<h3>Reading the section</h3><p>The pale line traces the ground. Gold is loose material, blue is marine water up to the datum. The section has its own vertical scale. The 3D view uses equal scales. Ice and inland water are omitted here.</p>'+
    '<div class="swatches">'+['Basement','Basal sandstone','Limestone','Mudstone','Upper sandstone'].map((n,i)=>'<span><i style="background:'+cutPalette[i]+'"></i>'+n+'</span>').join('')+'</div>'+
    (s?'<p>Basement bands follow the material frame. Lighter bands have a larger erodibility factor. Unit numbers follow the stack from low to high. Other strength fields also affect erosion.</p>':'<p>This version represents the basement as a continuous material field. Its variations are omitted from the section.</p>')+
    '<p>Contacts are interpolated between native survey vertices. Bedrock that has already eroded away does not reappear in the drawing. The layer model assumes one height per location and cannot show an overhang. The graph cannot resolve individual grains, joints or features between samples.</p>');
}
const cutPalette=['#647784','#c48856','#acc6a8','#5a5163','#d49774'];
function sectionImage(canvas){
  const W=canvas.width,H=canvas.height,up=canvas.width/canvas.clientWidth;
  const off=document.createElement('canvas');off.width=W;off.height=H;
  const g=off.getContext('2d');
  const left=Math.round(53*up),right=W-9*up,top=12*up,baseline=H-22*up;
  const data=cut.points;
  let zmin=Infinity,zmax=-Infinity;
  for(const p of data){zmin=Math.min(zmin,p[1]);zmax=Math.max(zmax,p[1],p[5]?0:p[1])}
  const extra=Math.max(30,(zmax-zmin)*.14,cut.length*.025);
  zmin-=2.4*extra;zmax+=extra*.45;
  const Y=z=>baseline-(z-zmin)/(zmax-zmin)*(baseline-top);
  const L=right-left;
  const X=t=>left+L*t/cut.length;
  const sheet=M.section.sheets;
  const colors=sheet?sheet.factors.map(v=>{
    const j=Math.round(clamp(105+72*Math.log(v),48,177));
    return 'rgb('+(j-20)+','+(j+1)+','+(j+10)+')';
  }):[];
  g.fillStyle='#132d34';g.fillRect(left,top,L,baseline-top);
  for(let x=left;x<right;x++){
    const q=alongCut((x-left+.5)/L*cut.length);
    const line=(lo,hi,color)=>{
      const a=Math.max(Math.round(Y(hi)),top),b=Math.min(Math.round(Y(lo)),baseline);
      if(b>a){g.fillStyle=color;g.fillRect(x,a,1,b-a)}
    };
    const bed=q[1],rock=Math.min(q[2],bed),c=q[3];
    line(zmin,rock,cutPalette[0]);
    if(sheet){
      let v=zmin,idx=sheetAt(v-q[4]);
      const ceil=Math.min(rock,c);
      while(v<ceil&&idx>=0&&idx<colors.length){
        const end=sheet.edges[idx+1]+q[4];
        line(v,Math.min(end,ceil),colors[idx]);v=end;idx++;
      }
    }
    for(let j=0;j<4;j++){
      const low=[0,70,165,330][j]+c,high=[70,165,330,Infinity][j]+c;
      line(low,Math.min(high,rock),cutPalette[j+1]);
    }
    line(rock,bed,'#efbf70');
    if(q[5]&&bed<0)line(bed,0,'#227691');
  }
  g.save();g.font=(10*up)+'px system-ui';g.textAlign='right';g.textBaseline='middle';
  const step0=(zmax-zmin)/3;
  const unit=10**Math.floor(Math.log10(step0));
  const step=[1,2,2.5,5,10].find(t=>t*unit>=step0*.85)*unit;
  for(let n=Math.ceil(zmin/step);n<=Math.floor(zmax/step);n++){
    const v=n*step,y=Y(v);
    g.strokeStyle=v===0?'#aee3e6bf':'#cee8ec35';g.lineWidth=.7*up;g.setLineDash([3*up,3*up]);
    g.beginPath();g.moveTo(left,y);g.lineTo(right,y);g.stroke();
    g.fillStyle='#cddfdb';g.fillText(number(v)+' m',left-5*up,y);
  }
  g.setLineDash([]);g.fillStyle='#cfe6e0';
  g.textAlign='left';g.fillText('A',left,H-10*up);
  g.textAlign='right';g.fillText('B',right,H-10*up);
  g.textAlign='center';g.fillText(lengthText(cut.length)+'   ·   vertical '+number((baseline-top)/L*cut.length/(zmax-zmin),1)+'×',left+L/2,H-10*up);
  g.strokeStyle='#fff4d8';g.lineWidth=1.25*up;g.lineJoin='round';g.beginPath();
  for(let j=0;j<data.length;j++){
    const p=data[j],x=X(p[0]),y=Y(p[1]);
    if(!j)g.moveTo(x,y);else g.lineTo(x,y);
  }
  g.stroke();g.restore();
  cut.cache={off,X,Y,left,right,top,baseline,up};
}
function cutPaint(view){
  if(!cut.points.length)return;
  const canvas=$('sectionGraph'),W=Math.round(canvas.clientWidth*ratio),H=Math.round(canvas.clientHeight*ratio);
  if(W<1||H<1)return;
  if(canvas.width!==W||canvas.height!==H||!cut.cache){
    canvas.width=W;canvas.height=H;sectionImage(canvas);
  }
  const g=canvas.getContext('2d'),{off,X,Y,up,top,baseline}=cut.cache;
  g.drawImage(off,0,0);
  const x=X(cut.at),y=Y(alongCut(cut.at)[1]);
  g.save();g.strokeStyle='#ffdc8d';g.lineWidth=1.3*up;
  g.beginPath();g.moveTo(x,top);g.lineTo(x,baseline);g.stroke();
  g.fillStyle='#ffdc8d';g.beginPath();g.arc(x,y,3.7*up,0,PI*2);g.fill();
  g.strokeStyle='#1d343c';g.stroke();g.restore();
  ctx.save();
  ctx.beginPath();
  for(let i=0;i<cut.points.length;i++){
    const p=cut.points[i],f=p[0]/cut.length;
    const a=project(cut.a[0]+f*(cut.b[0]-cut.a[0]),cut.a[1]+f*(cut.b[1]-cut.a[1]),p[5]?Math.max(p[1],0):p[1],view);
    if(i===0)ctx.moveTo(a[0],a[1]);else ctx.lineTo(a[0],a[1]);
  }
  ctx.lineJoin='round';ctx.strokeStyle='#0b212cc0';ctx.lineWidth=4.5;ctx.stroke();
  ctx.strokeStyle='#f8cf7a';ctx.lineWidth=2;ctx.stroke();
  function badge(position,title){
    const p=project(...position,view);
    ctx.fillStyle='#ffdf96';ctx.strokeStyle='#0c2430';ctx.lineWidth=2;
    ctx.beginPath();ctx.arc(p[0],p[1],title?10:5,0,2*PI);ctx.fill();ctx.stroke();
    ctx.fillStyle='#0b282d';ctx.font='bold 12px system-ui';ctx.textAlign='center';ctx.textBaseline='middle';
    if(title)ctx.fillText(title,p[0],p[1]);
  }
  badge(cutXYZ(0),'A');badge(cutXYZ(cut.length),'B');badge(cutXYZ(cut.at),'');
  if(cut.pending?.length)badge(cut.pending[0],'A');
  ctx.restore();
}
function cutEvents(){
  document.body.dataset.survey='yes';
  if(D.basementTop.length!==M.n||D.rockHead.length!==M.n||M.section.id!==M.id||
    (M.section.sheets&&D.sheetZero.length!==M.n))throw Error('Mismatched material archive');
  M.section.sections.forEach((q,i)=>{
    const button=document.createElement('button');
    button.textContent=q.label;button.dataset.example=i;button.onclick=()=>cutPreset(i);
    $('examples').append(button);
  });
  $('cutAbout').onclick=cutNotes;
  $('drawCut').onclick=()=>{
    cut.pending=cut.pending?null:[];
    $('drawCut').setAttribute('aria-pressed',String(!!cut.pending));
    cutReadout();schedule();
  };
  $('cutFollow').onclick=()=>{
    const [x,y]=cutXYZ(cut.at);setMode('land');focus(locate(x,y),1000);
  };
  $('crossing').oninput=()=>{
    cut.at=(Number($('crossing').value)/10000)*cut.length;cutReadout();schedule();
  };
  const graph=$('sectionGraph');
  function move(e){
    if(!cut.cache)return;
    const x=(e.clientX-graph.getBoundingClientRect().left)*cut.cache.up;
    cut.at=clamp((x-cut.cache.left)/(cut.cache.right-cut.cache.left),0,1)*cut.length;
    cutReadout();schedule();
  }
  graph.onpointerdown=e=>{graph.setPointerCapture(e.pointerId);move(e)};
  graph.onpointermove=e=>{if(e.buttons)move(e)};
}
