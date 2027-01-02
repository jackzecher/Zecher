"""Inspect all registered transverse failures, all novel ones, and the full network.

Reconstruct the original four screens from the same observer at the fixed
positions. On rerouted viewers also measure the same segment fractions in
their current location. Never write to the original evidence folder.
"""
import sys,json,argparse,hashlib,time
from pathlib import Path
import numpy as np
from scipy.ndimage import label,generate_binary_structure
import survey
sys.path.insert(0,str(survey.ROOT/'validation'))
import continuity

JS="""([issues,relocate])=>{
const A=ISL.D.A, result=[];
for (let {i,t,x,y,w,nx,ny} of issues){
 if(relocate){
    let u=A.rx[i+1]-A.rx[i], v=A.ry[i+1]-A.ry[i], d=Math.hypot(u,v);
    x=A.rx[i]+t*u; y=A.ry[i]+t*v;
    w=(1-t)*A.rw[i]+t*A.rw[i+1]; nx=-v*w/d; ny=u*w/d;
 }
 const m=2*Math.ceil(w*3/.05), pts=new Float64Array(97*(2*m+1)*2); let p=0;
 for(let j=-48;j<=48;j++)for(let k=-m;k<=m;k++){
    pts[p++]=x+.025*(ny*j+nx*k)/w;
    pts[p++]=y+.025*(-nx*j+ny*k)/w;
 }
 const D=ISL.survey(pts,.05,[12800,12800]);
 let bits='';
 for(let j=2;j<D.length;j+=4){
    if(!Number.isFinite(D[j]))throw Error('Nonfinite depth');
    bits+=D[j]>.004?'1':'0';
 }
 result.push([x,y,w,bits]);
}
return result;
}"""

def measure(wet,w,step,adj):
    center=wet.shape[1]//2
    inner=np.abs(np.arange(wet.shape[1])-center)*step<=w+1.e-8
    tag,n=label(wet,generate_binary_structure(2,adj))
    def bridge(a,b):
        return bool((set(a)&set(b))-{0})
    return dict(any_path=bridge(tag[0],tag[-1]),
        bank_to_bank_along_flow=bridge(tag[0,inner],tag[-1,inner]),
        both_ends_have_water=bool(wet[0].any() and wet[-1].any()),
        both_inner_ends_have_water=bool(wet[0,inner].any() and wet[-1,inner].any()),
        min_wet_samples=int(wet.sum(axis=1).min()),components=int(n))

def check(page,issues,relocate=False):
    cases=[]
    for j in range(0,len(issues),12):
        ls=issues[j:j+12]
        locs=page.evaluate(JS,[ls,relocate])
        for issue,(x,y,w,bits) in zip(ls,locs,strict=True):
            wet=np.frombuffer(bits.encode(),'u1').reshape(97,-1)==49
            if (wet.shape[1]-1)%4:raise ArithmeticError('misaligned stencil')
            tests={f'{step}m_{adj*4}way':measure(wet[::s,::s],w,step,adj)
                   for step,s in [(.05,2),(.025,1)] for adj in (1,2)}
            cases.append(dict(i=issue['i'],t=issue['t'],x=x,y=y,w=w,test=tests))
    return cases

def summary(cases):
    keys=['0.05m_4way','0.05m_8way','0.025m_4way','0.025m_8way']
    ans={k:{p:sum(c['test'][k][p] for c in cases) for p in
         ['any_path','bank_to_bank_along_flow','both_ends_have_water','both_inner_ends_have_water']} for k in keys}
    ans['all_4_screens_any']=sum(all(c['test'][k]['any_path'] for k in keys) for c in cases)
    ans['all_4_screens_inner']=sum(all(c['test'][k]['bank_to_bank_along_flow'] for k in keys) for c in cases)
    ans['none_of_4_screens']=sum(not any(c['test'][k]['any_path'] for k in keys) for c in cases)
    return ans

def compare(before,after):
    groups={k:[] for k in ('lost_any','gained_any','lost_inner','gained_inner')}
    for b,a in zip(before,after,strict=True):
        if (b['i'],b['t'])!=(a['i'],a['t']):raise ValueError('wrong location')
        for suffix,field in [('any','any_path'),('inner','bank_to_bank_along_flow')]:
            x,y=[all(v[field] for v in obj['test'].values()) for obj in (b,a)]
            if x!=y:
                groups[('lost_' if x else 'gained_')+suffix].append([a['i'],a['t']])
    return groups

def run(args):
    start=time.monotonic()
    seed=str(args.seed)
    ref=survey.ROOT/'evidence/controls'
    original=json.loads((ref/f'{seed}-between.json').read_text())
    previous=json.loads((ref/f'{seed}-bypass.json').read_text())
    args.out.mkdir(exist_ok=True,parents=True)
    if ref.resolve() in (args.out.resolve(),*args.out.resolve().parents):raise ValueError('protected')
    reader=survey.Reader(args.html,args.seed)
    try:
        screen=continuity.run(reader.p,seed)
        if screen['profiles']!=original['profiles'] or screen['zeroLength']!=0:
            raise ArithmeticError('coverage changed')
        key=lambda i:(i['i'],i['t'])
        old=set(map(key,original['issues']))
        new=[x for x in screen['issues'] if key(x) not in old]
        print('dry',screen['profiles129Dry'],'of',screen['profiles'],'new',len(new),flush=True)
        report=dict(seed=seed,sha256=hashlib.sha256(args.html.read_bytes()).hexdigest(),
                    browser=reader.b.version,screen=screen,novel=len(new),bypass={})
        if args.replay and original!=screen:raise AssertionError('G13 transverse mismatch')
        (args.out/f'{seed}-between.json').write_text(json.dumps(screen,indent=2))
        for name,ls in [('fixed',original['issues']),('novel',new),('relocated',original['issues'])]:
            if name=='relocated' and not args.relocated:continue
            cases=check(reader.p,ls,name=='relocated')
            metrics=summary(cases)
            item=dict(n=len(cases),summary=metrics,cases=cases)
            if name!='novel':
                item['changes']=compare(previous['cases'],cases)
                if args.replay:
                    if previous['summary']!=metrics:raise AssertionError('G13 mismatch')
                    for a,b in zip(previous['cases'],cases,strict=True):
                        if a['test']!=b['test']:raise AssertionError('G13 window mismatch')
            print(name,len(cases),[metrics[k] for k in ['none_of_4_screens','all_4_screens_any','all_4_screens_inner']],flush=True)
            report['bypass'][name]=item
        report['wall_s']=round(time.monotonic()-start,2)
        (args.out/f'{seed}-paths.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    finally:
        reader.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('html',type=Path)
    p.add_argument('seed',type=int)
    p.add_argument('out',type=Path)
    p.add_argument('--replay',action='store_true')
    p.add_argument('--relocated',action='store_true')
    run(p.parse_args())
