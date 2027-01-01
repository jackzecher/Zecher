// Evaluate generated and stock geometry exactly, stopping before the GL calls.
const fs=require('node:fs'),assert=require('node:assert/strict');
const extract=text=>{
  const begin=text.indexOf('const mul32='),stop=text.indexOf('  const va=gl.createVertexArray();',text.indexOf('function treeMesh('));
  assert(begin>=0&&stop>begin);
  return Function(text.slice(begin,stop)+'return {v,ix}; } return treeMesh;')();
};
const [baseline,variant]=process.argv.slice(2).map(f=>fs.readFileSync(f,'utf8'));
const removeMesh=text=>text.replace(/(function treeMesh\(seed,cl,sub\)\{)[\s\S]*?  const va=gl.createVertexArray\(\);/,'$1').replace(/(const PT=\(\(\)=>\{const v=`)[\s\S]*?`; const p=gl.createProgram\(\);/,'$1');
assert.equal(removeMesh(baseline),removeMesh(variant));
const base=extract(baseline),make=extract(variant);
const sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((acc,x,i)=>acc+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const round=x=>+x.toFixed(6);
const report={};
for(const seed of [11,23,37,5]){
  const args=seed===5?[seed,4,0]:[seed,24,1],mesh=make(...args),orig=base(...args);
  assert.deepEqual(mesh,make(...args));
  report[seed]={};
  for(const [name,{v,ix}] of Object.entries({orig,mesh})){
    const nv=v.length/7;
    assert(v.every(Number.isFinite)&&ix.every(i=>Number.isInteger(i)&&i>=0&&i<nv));
    assert.equal(new Set(ix).size,nv);
    const val=(i,o)=>v[i*7+o];
    const pos=i=>v.slice(7*i,7*i+3),norm=i=>v.slice(7*i+3,7*i+6);
    let minArea=Infinity,flipped=0,height=0,radius=0;
    for(let i=0;i<ix.length;i+=3){
      const [a,b,c]=ix.slice(i,i+3);
      const axis=cross(sub(pos(b),pos(a)),sub(pos(c),pos(a)));
      minArea=Math.min(minArea,Math.hypot(...axis)/2);
      if([a,b,c].reduce((s,k)=>s+dot(axis,norm(k)),0)<=0)flipped++;
      assert([b,c].every(j=>(val(a,6)>0)===(val(j,6)>0)));
    }
    for(let i=0;i<nv;i++){
      height=Math.max(height,val(i,2));radius=Math.max(radius,Math.hypot(val(i,0),val(i,1)));
      if(name==='mesh')assert(Math.abs(Math.hypot(...norm(i))-1)<1e-9);
    }
    const areaMin=+minArea.toExponential(4);
    report[seed][name]={vertices:nv,triangles:ix.length/3,areaMin,flipped,height:round(height),radius:round(radius)};
    if(name==='mesh'){
      assert(minArea>1e-10);
      assert.equal(flipped,0);
      assert(v.length<=orig.v.length&&ix.length<=orig.ix.length);
      if(process.env.EXPORT_TEST_MESH)fs.writeFileSync('debug-'+seed+'.json',JSON.stringify(mesh));
    }
  }
}
console.log(JSON.stringify(report,null,2));
