// Run with Node.js. The browser uses identical exported graph functions.
const assert=require('node:assert/strict');
const vm=require('node:vm'), fs=require('node:fs'), path=require('node:path');
const context={Response,DecompressionStream};
vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(__dirname,'graph.js'),'utf8'),context);
const fixture={
 node:[11,16,18,21,32,50], order:[4,5,2,3,1,0], rec:[2,2,4,5,4,5],
 type:[0,0,0,0,3,3], x:[100,60,100,600,100,600], y:[140,130,100,150,60,60],
 cell:[80,70,65,100,0,0],z:[11,12,7,7,-1,-1],fast:[1,2,0,1,0,0],direct:[0,0,0,0,0,0],
 q:[1,2.5,3.75,1.25,3.75,1.25],ptr:[0,1,3,3,3],nb:[1,2,3],weight:[1,.25,.25],
 returned:[0,.5,1,1],src:[1,0,0,0]};
const mini=context.buildModel(fixture,{raster:{origin:0,world:1000}});
const o=mini.query(4);
assert.deepEqual([...o.profile],[1,2,4]); assert.equal(o.far,1);
assert.equal(o.nodes,4);assert.equal(o.area,215); assert.equal(o.error,0);
assert.equal(o.slow,.75);assert.equal(o.fast,3);assert.equal(o.cross,0);
assert.equal(mini.query(5).cross,.25); assert.equal(mini.query(3).outside,.25);
assert.equal(mini.query(0).slow,0); assert.equal(mini.query(0).outlet,32);
assert.equal(mini.closest(100,140,5,true),0);
assert.equal(mini.closest(1200,140,5,true),-1);
assert.throws(()=>mini.query(-1));assert.throws(()=>mini.query(6));
assert.throws(()=>context.buildModel({...fixture,rec:[0,2,4,5,4,5]},{raster:{origin:0,world:1000}}));
console.log('branched mass, interbasin return, profiles, click and broken graph controls passed');
(async()=>{
  for(const dir of process.argv.slice(2)){
    const get=name=>JSON.parse(fs.readFileSync(path.join(dir,name+'.json')));
    let meta=get('metadata');
    meta.raster={origin:6400,world:25600};
    const model=await context.decodeModel(new Blob([fs.readFileSync(path.join(dir,'model.gz'))]),meta);
    const peak={};
    for(const ref of get('queries')){
      const i=model.byID[ref.i], t=model.query(i);
      for(const k of ['i','outlet','nodes'])assert.equal(t[k],ref[k]);
      for(const k of ['q','fast','slow','outside','direct','cross','area','x','y','z']){
        const e=Math.abs(ref[k]-t[k]);
        peak[k]=Math.max(peak[k]||0,e);
        const eps=k==='area'?1.e-6*ref[k]:['x','y'].includes(k)?.003:k==='z'?.0005:
           1.e-6*ref.q+meta.stats.limit_m3s;
        assert(e<=eps,[t.i,k,e,eps]);
      }
    }
    console.log(meta.seed,peak);
  }
})().catch(e=>{console.error(e);process.exitCode=1});
