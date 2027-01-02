// On-demand trace on the delivered annual forest. Never edits physical state.
let inputsCache=null;
function aggregateInputs(){
  if(inputsCache)return inputsCache;
  const n=M.n,pending=new Int32Array(n),queue=new Int32Array(n);
  const quick=new Float64Array(D.fast),base=new Float64Array(D.returnQ),area=new Float64Array(D.area);
  let count=0,land=0;
  for(let i=0;i<n;i++)if(D.state[i]!==3){pending[D.rec[i]]++;land++}
  for(let i=0;i<n;i++)if(D.state[i]!==3&&!pending[i])queue[count++]=i;
  let worst=0;
  for(let k=0;k<count;k++){
    const i=queue[k],j=D.rec[i];
    const gap=Math.abs(quick[i]+base[i]-D.flow[i]);
    worst=Math.max(worst,gap/Math.max(1.e-20,D.flow[i]));
    if(D.state[j]!==3){
      quick[j]+=quick[i];base[j]+=base[i];area[j]+=area[i];
      if(!--pending[j])queue[count++]=j;
    }
  }
  if(count!==land||worst>1.3e-7)throw Error('The annual source trace does not close.');
  return inputsCache={quick,base,area,worst,land};
}
function branches(i){
  const list=[];
  for(let j=orderHead[i];j>=0;j=prev[j])list.push(j);
  return list.sort((a,b)=>D.flow[b]-D.flow[a]||a-b);
}
function strongestFork(){
  let top=-1,best=0;
  for(const i of path){
    if(D.state[i]===3)continue;
    const b=branches(i);
    if(b.length>1&&D.flow[b[1]]>best){top=i;best=D.flow[b[1]]}
  }
  return top;
}
function sourcePanel(i){
  if(i<0||D.state[i]===3)return;
  const {quick,base,area}=aggregateInputs(),total=quick[i]+base[i];
  function share(x){
    if(!total)return 'No flow';
    const pct=100*x/total;
    if(pct>0&&pct<.05)return '&lt;0.05%';
    if(pct>=99.95&&pct<100)return '&gt;99.95%';
    return number(pct,1)+'%';
  }
  const rate=x=>x>0&&x<.0000005?'&lt;0.0005 L/s':flowText(x);
  const fraction=total?100*quick[i]/total:0;
  const local=D.fast[i]+D.returnQ[i],joins=branches(i),j=D.rec[i];
  const fork=mode==='path'?strongestFork():-1;
  const label=k=>['Exposed','Ice','Potential pond','Sea'][D.state[k]];
  const jump=(k,title)=>'<button class="listing" data-branch="'+k+'"><span>'+title+
    '<small>'+label(k)+' · '+mText(D.z[k])+' · '+k+'</small></span><b>'+rate(D.flow[k])+'</b></button>';
  const title=number(area[i]/1.e6,3)+' km² draining here';
  let body='<div class="eyebrow">'+label(i)+' · '+i+'</div><div id="sourceTotal"><b>'+rate(D.flow[i])+
    '</b> annual mean</div><div id="flowShares" aria-hidden="true"><i style="width:'+fraction+'%"></i></div>'+
    '<div id="waterKeys"><span>Quick runoff · '+share(quick[i])+'</span><span>Groundwater · '+share(base[i])+'</span></div>'+
    '<h3>'+title+'</h3>'+dl([['Quick runoff',rate(quick[i])],['Groundwater return',rate(base[i])],
    ['Added at this point',rate(local)]])+
    '<p>Both totals include this point and all upstream land. Groundwater can cross the surface divide.</p>';
  if(fork!==-1&&fork!==i)body+='<button class="go" id="bigJoin">Largest side branch on this route</button>';
  body+='<h3>'+(joins.length?'Follow an incoming branch':'First donor')+'</h3>';
  body+=joins.length?joins.map((k,r)=>jump(k,(r===0?'Main':'Side '+r)+' · '+share(D.flow[k]))).join(''):
    '<p>There are no upstream links. All supply at this point enters locally.</p>';
  body+=D.state[j]===3?'<p>The next point is in the sea.</p>':'<h3>Continue downstream</h3>'+jump(j,'Next point');
  body+='<p>Each branch is one incoming edge, including small contributions below the 30 L/s blue line. The largest side branch has the highest second inflow along this route. Annual routing cannot show seasonal storage or uninterrupted surface flow.</p>';
  legend('Water sources',body);
  const go=k=>{$('info').close();setMode('path',k);visit(station,Math.max(400,Math.min(1600,cam.span)))};
  for(const b of all('[data-branch]'))b.onclick=()=>go(+b.dataset.branch);
  if($('bigJoin'))$('bigJoin').onclick=()=>{go(fork);sourcePanel(fork)};
}
function showSources(){
  if(mode!=='path'||station<0)return;
  const i=path[station];
  sourcePanel(D.state[i]===3?path[station-1]:i);
}
