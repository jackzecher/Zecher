'use strict';
// Reconstruct the published split faces once. The two surfaces use the same
// connectivity. Only the material displacements and the re-routed water differ.
const trees={event:0,after:true,tint:true,save:null,mesh:null,pool:false};
function groundData(){
  const g=soilInfo(),n=g.total,G=soilData();
  function extend(a,extra){
    const z=new a.constructor(n);z.set(a);
    if(extra)z.set(extra,M.n);
    return z;
  }
  const x=extend(D.x,G.gX),y=extend(D.y,G.gY),z=extend(D.z,G.gZ),ice=extend(D.ice);
  const skipped=new Uint8Array(M.faces);
  for(const i of G.gOmit){
    if(i<0||i>=M.faces||skipped[i])throw Error('Invalid parent face');
    skipped[i]=1;
  }
  const face=[];
  for(let k=0;k<3;k++){
    const old=D['abc'[k]],list=new Int32Array(g.new_faces);
    let f=0;
    for(let i=0;i<M.faces;i++)if(!skipped[i])list[f++]=old[i];
    for(let j=k;j<G.gExtra.length;j+=3)list[f++]=G.gExtra[j];
    if(f!==g.new_faces)throw Error('Missing face');
    face.push(list);
  }
  return {x,y,z,ice,sea:0,a:face[0],b:face[1],c:face[2],state:extend(D.state),delta:G.gDelta,parent:G.gParent};
}
function treeScene(after){
  const t=trees,G=soilData();
  if(t.mesh&&after===t.after)return;
  if(t.mesh)release(scene);
  else t.mesh=groundData();
  const a=t.mesh;
  t.after=after;
  const key=after?'gAfter':'gBefore';
  a.flow=G[key+'Flow'];a.rec=G[key+'Rec'];a.pond=G[key+'Pond'];
  for(let k=0;k<G.gNodes.length;k++){
    const i=G.gNodes[k];
    a.z[i]=after?G.gClosed[k]:i<M.n?D.z[i]:G.gZ[i-M.n];
  }
  for(let i=0;i<a.z.length;i++){
    if(a.state[i]!==3&&a.state[i]!==1)a.state[i]=a.pond[i]>0?2:0;
  }
  scene=makeScene(a,false);
  $('initial').setAttribute('aria-pressed',String(!after));
  $('final').setAttribute('aria-pressed',String(after));
  $('change').setAttribute('aria-pressed',String(t.tint&&after));
  $('change').disabled=!after;
  layerKey();readout();schedule();
}
function enterStorm(){
  trees.save={cam:{...cam},selected,sitePin,network};
  network=false;$('flow').setAttribute('aria-pressed','false');
  selected=-1;sitePin=false;
  treeScene(trees.after);
  visitTree(trees.event);
}
function leaveStorm(){
  release(scene);scene=modern;
  const q=trees.save;
  Object.assign(cam,q.cam);
  selected=q.selected;sitePin=q.sitePin;network=q.network;
  $('flow').setAttribute('aria-pressed',String(network));
  trees.mesh=null;trees.save=null;
}
function visitTree(index,special=null){
  const m=soilInfo(),G=soilData();
  trees.special=special;
  trees.event=(index+m.count)%m.count;
  $('tree').value=trees.event;
  trees.pool=Boolean(special&&special===m.link);
  if(trees.pool){
    network=true;$('flow').setAttribute('aria-pressed','true');
  }
  const i=special?special.vertex:G.gAnchor[trees.event];
  cam.elev=63;cam.yaw=-18;
  if(trees.slope){
    const v=scene.norms;
    cam.yaw=Math.atan2(-v[3*i],-v[3*i+1])/rad+36;cam.elev=48;
  }
  focus(i,trees.slope?(special?365:clamp(165+Math.sqrt(eventStat('area'))*4,260,720)):trees.pool?24:w<650?10:14);
  layerKey();
}
function treeKey(){
  const key=$('key');
  key.hidden=false;
  key.innerHTML=(trees.after?(trees.tint?'<b class="cuts">Excavation</b> · <b class="fill">Deposit</b>':'After · bare relief'):'Before · same mesh')+
     (network?'<br>Lines ≥ 30 L/s · pools at spill':trees.slope?'<br>Day 1,095 pressure · 10 m contours':'<br>One year of sampled uprooting');
}
function eventStat(label){
  const m=soilInfo();
  return soilData().gStats[trees.event*m.columns.length+m.columns.indexOf(label)];
}
function signedGround(y){return (y>0?'+':'')+number(y,3)+' m'}
function treeReadout(){
  if(trees.slope)return slopeReadout();
  const m=M.storm,t=trees,k=t.event,i=selected,a=scene.data;
  const lift=eventStat('lifted'),depth=i<0?0:a.pond[i];
  $('treeLabel').textContent='Tree '+(k+1)+' / '+m.count;
  $('eventStats').textContent=number(lift,2)+' m³ lifted';
  $('groundAtTree').textContent=i<0?'Select terrain':depth>0?
    number(depth,2)+' m to spill':signedGround(D.gDelta[i])+' change';
  $('caption').textContent=i<0?'Whole island · wind':(t.after?'After':'Before')+' · vertex '+i;
  $('stats').innerHTML=i<0?metric(number(m.moved),'Soil transfers')+metric(number(m.removed)+' m³','Lifted'):
    metric(number(a.z[i],2)+' m','Bed')+metric(signedGround(D.gDelta[i]),'Final change');
  $('hint').textContent=i<0?'Paired survey on one mesh. Positions follow the sampled tree centres.':
    number(a.x[i]+19200,1)+' E · '+number(a.y[i]+19200,1)+' N · '+flowText(a.flow[i])+' annual';
  $('more').textContent='Inspect';
}
function treeNotes(){
  if(trees.slope)return slopeNotes();
  const m=M.storm,t=trees,j=10*t.event,i=selected;
  const rows=[['Sample',number(t.event+1)+' of '+number(m.count)],['Original draw',D.gEvents[j]],
    ['Tree centre',number(D.gEvents[j+4],1)+' E · '+number(D.gEvents[j+5],1)+' N'],
    ['Wind travel',number(D.gEvents[j+6])+'° from east, anticlockwise'],
    ['Root radius',number(eventStat('radius'),2)+' m'],['Excavated',number(eventStat('lifted'),3)+' m³'],
    ['Retained',number(eventStat('deposited'),3)+' m³'],['To wet boundary',number(eventStat('exported'),3)+' m³'],
    ['Farthest transfer',number(eventStat('radius_end'),2)+' m']];
  const local=i<0?'':'<h3>Selected vertex '+i+'</h3>'+dl([
    ['Final change',signedGround(D.gDelta[i])],
    ['Depth to spill, before',number(D.gBeforePond[i],3)+' m'],
    ['Depth to spill, after',number(D.gAfterPond[i],3)+' m'],
    ['Annual supply, before',flowText(D.gBeforeFlow[i])],
    ['Annual supply, after',flowText(D.gAfterFlow[i])],
    ['Next vertex',D.gBeforeRec[i]+' → '+D.gAfterRec[i]]]);
  legend('Wind and soil',local+'<h3>Selected tree</h3>'+dl(rows)+
    '<p>The slider moves between sites in time order. Before and After compare the start and end of the entire sampled year. The tree and the clicked ground vertex can differ. The pin starts on a nearby excavation when available, otherwise at the nearest survey point.</p>'+
    '<p>First visits the first transfer. Most soil and Farthest are extremes. Pool shows the highest-flow rejoining contact with extra ponding, paired with its nearest tree. These shortcuts do not measure frequency.</p>'+
    '<h3>Island total</h3>'+dl([['Trees that moved soil',m.moved],['Lifted',number(m.removed,2)+' m³'],
      ['To wet boundary',number(m.exported,3)+' m³'],['New vertices',number(m.total-M.n)],['Total triangles',number(m.new_faces)]])+
    '<p>Each draw rotates a limited volume of loose material. Gravity redistributes fresh deposits. The longest runs are sensitive to mesh resolution. Ground heights follow the calculated volumes. Shading uses the parent horizon angles.</p>'+
    '<p>R shows annual water on each ground survey with the same local supply. Teal marks possible storage if filled. The separate daily Water view uses the original ground. The sample represents one possible year of damage. Long-term pit survival and individual storm tracks are unknown.</p>');
}
function stormEvents(){
  const m=M.storm;
  if(!m)return;
  if(m.id!==M.id||m.n!==M.n||m.total!==D.gX.length+M.n||D.gDelta.length!==m.total||
     D.gStats.length!==m.count*m.columns.length||D.gEvents.length!==m.count*10||
     D.gAnchor.length!==m.count)throw Error('Wind survey mismatch');
  for(const key of ['gBeforeRec','gAfterRec']){
    const r=D[key];
    if(r.length!==m.total)throw Error('Incomplete drainage');
    for(let i=0;i<r.length;i++){
      r[i]+=i;
      if(r[i]<0||r[i]>=r.length)throw Error('Incomplete route');
    }
  }
  trees.event=m.first;
  document.body.dataset.storm='yes';
  $('stormMode').hidden=false;$('tree').max=m.count-1;
  $('tree').oninput=()=>visitTree(Number($('tree').value));
  $('treePrev').onclick=()=>visitTree(trees.event-1);
  $('treeNext').onclick=()=>visitTree(trees.event+1);
  $('treeFirst').onclick=()=>visitTree(soilInfo().first);
  $('treeMax').onclick=()=>visitTree(soilInfo().largest);
  $('treeLong').onclick=()=>trees.slope?visitTree(M.slope.high.event,M.slope.high):visitTree(m.farthest);
  $('treeFlow').hidden=!m.link;
  $('treeFlow').onclick=()=>visitTree(soilInfo().link.event,soilInfo().link);
  if(M.slope)slopeEvents();
  $('treeNotes').onclick=treeNotes;
  $('initial').onclick=()=>treeScene(false);
  $('final').onclick=()=>treeScene(true);
  $('change').onclick=()=>{
    trees.tint=!trees.tint;
    $('change').setAttribute('aria-pressed',String(trees.tint));layerKey();schedule();
  };
}
