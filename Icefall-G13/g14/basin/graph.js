/* Native directed graphs. SI units throughout. No approximation by image pixels. */
'use strict';
function buildModel(d,meta) {
  const n=d.node.length, active=d.src.length, C=meta.raster.origin, S=meta.raster.world;
  const terminal=new Int32Array(n), rank=new Int32Array(n);
  const path=new Float64Array(n), area=new Float64Array(d.cell), parent=new Int32Array(n).fill(-1);
  const inFlow=new Float64Array(n), dist=new Float64Array(n), main=new Int32Array(n).fill(-1);
  const byID=new Int32Array(d.node.reduce((x,y)=>Math.max(x,y),0)+1).fill(-1);
  const length=(i,j)=>Math.hypot(d.x[i]-d.x[j],d.y[i]-d.y[j]);
  const outlets=[],draw=[],sites=[], bins=new Map(),step=160;
  function key(a,b){return a*1024+b}
  for(let p=0;p<n;p++){
    const i=d.order[p], j=d.rec[i];
    if(d.node[i]<0 || byID[d.node[i]]!==-1)throw Error('Duplicate node');
    rank[i]=p; byID[d.node[i]]=i;
    if(i===j){
      if(d.type[i]!==3)throw Error('Inland terminal');
      terminal[i]=i;
      if(d.q[i]>0)outlets.push(i);
    }else{
      if(!(j>=0 && j<n && byID[d.node[j]]===j))throw Error('Broken order');
      terminal[i]=terminal[j];
      inFlow[j]+=d.q[i];
      dist[i]=dist[j]+length(i,j);
      if(d.type[i]!==1 && d.q[i]>=.008)draw.push(i);
    }
    const idx=key(Math.floor(d.x[i]/step),Math.floor(d.y[i]/step));
    if(!bins.has(idx))bins.set(idx,[]);
    bins.get(idx).push(i);
  }
  for(let p=n-1;p>=0;p--){
    const i=d.order[p], j=d.rec[i];
    if(i===j)continue;
    area[j]+=area[i];
    const old=parent[j];
    if(old<0 || d.q[i]>d.q[old] || (d.q[i]===d.q[old] && area[i]>area[old]))parent[j]=i;
    const far=main[j];
    if(far<0 || path[i]+length(i,j)>path[far]+length(far,j))main[j]=i;
    path[j]=path[main[j]]+length(main[j],j);
  }
  outlets.sort((i,j)=>d.q[j]-d.q[i] || d.node[i]-d.node[j]);
  // Gauge choices are deduplicated first marine receiver cells, not a count of rivers.
  for(const i of outlets)if(area[i]>=1e6 && d.q[i]>.03)sites.push(i);
  function query(i) {
    if(!(Number.isInteger(i)&&i>=0&&i<n))throw Error('Unknown observation');
    const hit=new Uint8Array(n), delivery=new Float64Array(active);
    let fast=0,slow=0,outside=0,cross=0,nodes=0;
    for(let p=rank[i];p<n;p++){
      const k=d.order[p];
      if(k===i || hit[d.rec[k]]) {
        hit[k]=1; nodes++; fast+=d.fast[k];
      }
    }
    for(let k=active-1;k>=0;k--){
      let w=d.returned[k]*hit[k];
      for(let j=d.ptr[k];j<d.ptr[k+1];j++)w+=d.weight[j]*delivery[d.nb[j]];
      delivery[k]=w;
      if(w===0)continue;
      const v=d.src[k]*w;
      slow+=v;
      if(!hit[k])outside+=v;
      if(terminal[k]!==terminal[i])cross+=v;
    }
    const direct=d.direct[i];
    const profile=[i];
    for(let k=parent[i];k>=0;k=parent[k])profile.push(k);
    profile.reverse();
    for(let k=i;d.rec[k]!==k;){k=d.rec[k];profile.push(k)}
    let far=i;
    while(main[far]>=0)far=main[far];
    return {i:d.node[i],outlet:d.node[terminal[i]],x:d.x[i],y:d.y[i],z:d.z[i],
            q:d.q[i],area:area[i],fast,slow,cross,outside,direct,nodes,hit,delivery,
            index:i,profile,far,farthest:path[i],down:dist[i],error:fast+slow-d.q[i]};
  }
  function closest(x,y,r,prefer){
    let best=-1, score=Infinity, plain=-1, shortest=Infinity;
    for(let a=Math.floor((x-r)/step);a<=Math.floor((x+r)/step);a++)
      for(let b=Math.floor((y-r)/step);b<=Math.floor((y+r)/step);b++){
        const set=bins.get(key(a,b));
        if(!set)continue;
        for(const k of set){
          const s=Math.hypot(x-d.x[k],y-d.y[k]);
          if(s>r)continue;
          if(s<shortest){plain=k;shortest=s}
          if(prefer && (d.type[k]===1 || d.q[k]<.008))continue;
          if(s<score){best=k;score=s}
        }
      }
    return best>=0?best:plain;
  }
  return {d,n,active,C,S,terminal,rank,byID,parent,main,dist,area,inFlow,draw,sites,outlets,query,closest};
}

async function decodeModel(blob,meta){
  const stream=blob.stream().pipeThrough(new DecompressionStream('gzip'));
  const buffer=await new Response(stream).arrayBuffer();
  if(buffer.byteLength!==meta.size)throw Error('Truncated model');
  const d={};
  for(const [name,[type,offset,count]] of Object.entries(meta.fields))
    d[name]=new (type==='i'?Int32Array:Float32Array)(buffer,offset,count);
  return buildModel(d,meta);
}
