function inspect(i){
 const {xy,version,fields,bed0,states,st,other,fine,offsets}=data;
 put("where","Point "+i+" · "+fmt(xy[2*i]/1000,3)+" E · "+fmt(xy[2*i+1]/1000,3)+" N km");
 $("side").innerHTML=rows([["Boundary − early",signed(fine[i])+" m"],["Short − long step",signed(offsets[i])+" m"]]);
 const elapsed=(st.k-332)*25;
 put("selection","Largest bed shift on halving the step for this timing. "+
     (elapsed<0?"Both timings still share one history.":elapsed===0?"Survey just after the sea falls.":fmt(elapsed,0)+" kyr since the sea fell."));
 put("swap",version&1?"See early":"Boundary");
 const v=fields.map(a=>fmt((bed0[i]+a[i])*.01));
 const names=["3,125 yr","1,562.5 yr"];
 $("causes").innerHTML='<div class="ledger head"><span>Bed · m</span><span>Early</span><span>Boundary</span></div>'+
   names.map((label,k)=>'<div class="ledger"><span>'+label+'</span><b>'+v[k*2]+'</b><b>'+v[k*2+1]+'</b></div>').join("")+
   '<p>Elevations use a fixed datum. Values above the current sea vary with the waterline.</p>';
 put("sister",elapsed<0?"Before the drop · timings coincide":(version&1?"Early":"Boundary")+" main river · "+fmt(other.length)+" km · "+fmt(other.basin)+" km²");
 if(states[version].size!==st.size||other.size!==st.size)throw Error("Time step mismatch")
}

function locateDifference(){
 const {st,drain,n,bits,offsets}=data,region=+$("worst").value;
 let best=-1,i=-1;
 function score(j){if(Math.abs(offsets[j])>best){best=Math.abs(offsets[j]);i=j}}
 if(region===2)st.path.forEach(score);
 else for(let j=0;j<n;j++){
  if(region===1?drain[j]===st.outlet:!(bits[j]&1))score(j)
 }
 if(i<0)throw Error("No eligible location");
 choose(i);zoomHere()
}

function drawOther(x,y,visible,stroke){
 if(!$("other").checked||data.st.k<332)return;
 const p=data.other.path;
 ctx.beginPath();
 for(let k=1;k<p.length;k++){
  const a=p[k-1],b=p[k];
  if(!visible(a)&&!visible(b))continue;
  ctx.moveTo(x[a],y[a]);ctx.lineTo(x[b],y[b])
 }
 stroke("#592b1ccc",4.6);
 ctx.setLineDash([4*dp,2*dp]);stroke("#ff9870",2.8);ctx.setLineDash([])
}
