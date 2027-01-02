"""Replay the exact C6 calls and distinguish input, solver, and update sensitivity."""
from pathlib import Path
import sys,ctypes as ct,subprocess,os,csv,json
from column import read,load,call,check,close,summary,sha,difference,KEYS,WRITES,CONSTANT,OLD,NEW
import numpy as np

WATCH=10120
CONST=['rec','area','length','p','nb','ocean','mode','L','ord','Kt','m','dt','trap']
FIELDS='pass_index rock_before cut cover downstream intercept sensitivity'.split()

def traced_source(eng,where,mode):
    where.mkdir(exist_ok=True,parents=True)
    text=(eng/'land.cpp').read_text()
    if mode in ('C7','C8'):
        assert text.count(OLD)==1
        text=text.replace(OLD,NEW)
    if mode=='C8':
        assert text.count('if(pass<6)')==1
        text=text.replace('if(pass<6)','if(true)')
        text=text.replace('pass<12;pass++','pass<64;pass++')
    init='X int fluvial13('
    trigger='if(mode[i]==0){D cut=bed[i]-h1[i];'
    assert text.count(init)==text.count(trigger)==1
    text=text.replace(init,'''static int selected=-1, countsets=0, traceN=0;
    static double* record;
    X void watch(I target,D* data){selected=target;record=data;traceN=countsets=0;}
    static void keep(D v){record[traceN++]=v;}
    X int n_saved(){return traceN;}
    X int inconsistent(){return countsets;}
    '''+init)
    text=text.replace(trigger,trigger+'''
       if(i==selected){keep(pass);keep(rock[i]);keep(cut);keep(sed[i]);keep(hb);keep(c0[i]);keep(c1[i]);}
       if(rock[i] && cut<sed[i]-1e-10 && pass>=6)countsets++;
    ''')
    src=where/f'{mode}.cpp'
    src.write_text(text)
    target=where/f'{mode}.so'
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-march=x86-64','-ffp-contract=off',
                    '-fno-math-errno','-fopenmp','-shared','-fPIC','-I',eng,src,'-o',target],check=True)

def inspect(path,x,i):
    lib=ct.CDLL(str(path.resolve()))
    func=load(path)
    trace=np.empty(64*len(FIELDS))
    lib.watch(ct.c_int(i),trace.ctypes.data_as(ct.c_void_p))
    y=call(func,x)
    n=lib.n_saved()
    assert n<=len(trace) and n%len(FIELDS)==0
    return y,[dict(zip(FIELDS,row)) for row in trace[:n].reshape(-1,len(FIELDS))],lib.inconsistent()

def run(build,ref,capture,changed,dest):
    dest.mkdir(exist_ok=True,parents=True)
    xx=[read(capture/f'capture{j}.npz') for j in range(2)]
    libs={'C6':[build/'engine/land.so',ref/'full1/portable.so'],
          'C7':[changed/f'column{j}.so' for j in range(2)]}
    i=WATCH
    report=dict(target=i,vertex_count=len(xx[0]['rec']),changes={},same=[],outputs={},traces={},comparisons={})
    changed_inputs=[]
    # Topology is the receiver relation. Its traversal order is a separate,
    # discrete input. Check both permutations and reverse each in isolation.
    topology=xx[0]['rec']
    np.testing.assert_array_equal(topology,xx[1]['rec'])
    for branch in xx:
        seq=branch['ord']
        np.testing.assert_array_equal(np.sort(seq),np.arange(len(seq)))
        inverse=np.argsort(seq)
        active=branch['ocean']==0
        assert np.all(inverse[topology[active]]<inverse[active])
    moved=np.flatnonzero(xx[0]['ord']!=xx[1]['ord'])
    report['order']=dict(indices=moved.tolist(),ids=[x['ord'][moved].tolist() for x in xx],checks={})
    for k in KEYS:
        a,b=xx[0][k],xx[1][k]
        if k=='ord':continue
        if np.array_equal(a,b):report['same'].append(k)
        else:
            if k in CONST:raise ArithmeticError('Topology or geometry differs: '+k)
            assert a.dtype==b.dtype==np.float64 and a.shape==xx[0]['rec'].shape
            report['changes'][k]=dict(**difference(a,b),x=float(a[i]),y=float(b[i]))
            changed_inputs.append(k)
    assert len(changed_inputs)>0
    def compare(key,a,b):
        dd=difference(a['bed'],b['bed'])
        report['comparisons'][key]=dict(**dd,target_delta_m=float(b['bed'][i]-a['bed'][i]))
    saved={}
    for tag,paths in libs.items():
        for j,path in enumerate(paths):
            func=load(path)
            for k,x in enumerate(xx):
                code=tag+str(j)+str(k)
                y=call(func,x)
                if tag=='C6' and k==j:check(x,y)
                saved[code]=y
                report['outputs'][code]=dict(**summary(x,y,i),lib=sha(path))
                alt=call(func,{**x,'ord':xx[1-k]['ord']})
                report['order']['checks'][code]=dict(fields_changed=sorted(
                    u for u in WRITES if alt[u].tobytes()!=y[u].tobytes()),
                    bed=difference(alt['bed'],y['bed']),passes=alt['passes'])
                if j==1:
                    traced,records,inconsistent=inspect(changed/f'{tag}.so',x,i)
                    for name in WRITES:assert traced[name].tobytes()==y[name].tobytes(),name
                    assert traced['passes']==y['passes']
                    report['traces'][code]=dict(passes=records,late_inconsistent_visits=inconsistent)
            compare(tag+'_input_'+str(j),saved[tag+str(j)+'0'],saved[tag+str(j)+'1'])
        for k in range(2):compare(tag+'_compiler_'+str(k),saved[tag+'0'+str(k)],saved[tag+'1'+str(k)])
    for k in (0,1):compare('C6_C7_state_'+str(k),saved['C61'+str(k)],saved['C71'+str(k)])
    rows=[]
    def record(variant,fraction,x,tag):
        y,track,n=inspect(changed/f'{tag}.so',x,i)
        close(x,y)
        r=dict(code=tag,variant=variant,fraction=fraction,passes=y['passes'],inconsistent=n,
               bed=y['bed'][i],sed=y['sed'][i],cut0=track[0]['cut'],gap0=track[0]['cut']-x['sed'][i],
               gap_end=track[-1]['cut']-x['sed'][i],rock=int(track[-1]['rock_before']),
               states=''.join(str(int(row['rock_before'])) for row in track))
        rows.append(r)
        return r['rock']
    for tag in ['C6','C7']:
        for j in range(2):
            for key in changed_inputs:
                x={**xx[j],key:xx[1-j][key]}
                record(f'from{j}_swap_'+key,j,x,tag)
                for where in ([i] if key not in ('sed','bed') else [i,int(x['rec'][i])]):
                    arr=xx[j][key].copy()
                    arr[where]=xx[1-j][key][where]
                    record(f'from{j}_swap_{key}_{where}',j,{**xx[j],key:arr},tag)
    def between(a,b,f):
        if f==0:return a
        if f==1:return {**b,'ord':a['ord']}
        return {**a,**{k:a[k]+f*(b[k]-a[k]) for k in changed_inputs}}
    for tag in ['C6','C7']:
        last=None
        for f in np.linspace(0,1,33):
            state=record('all',f,between(*xx,f),tag)
            if last is not None and last!=state:
                l,r=f-1/32,f
                for j in range(27):
                    mid=(l+r)*.5
                    if record('bracket',mid,between(*xx,mid),tag)==last:l=mid
                    else:r=mid
                for t in (l,r):record('boundary',t,between(*xx,t),tag)
            last=state
    (dest/'replay.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    with (dest/'swaps.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(report['comparisons']['C6_input_1'],report['comparisons']['C7_input_1'],flush=True)

if __name__=='__main__':
    if sys.argv[1]=='build':
        for key in ('C6','C7','C8'):
            traced_source(Path(sys.argv[2])/'engine',Path(sys.argv[3]),key)
    else:run(*map(Path,sys.argv[1:]))
