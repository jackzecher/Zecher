"""C11. Separate bed sampling time from the C10 solid fixed point."""
from lateral import *
import heapq


def compile_variant(src,build):
    out=src/'c11'
    out.mkdir(exist_ok=True)
    code=(src/'c10/coupled.cpp').read_text()
    for a,b in [('X void pass_fraction(','''static thread_local double when=-1.;
X void epoch(double theta){when=theta;}
X void pass_fraction('''),
        ('  // exact flux from committed heights.', '''  vector<D> ground;
  if(when>=0.){
    ground.resize(N);
    for(I i=0;i<N;++i)ground[i]=bed[i]-when*h1[i];
    event.bed=ground.data();
  }
  // exact flux from committed heights.'''),
        ('  event.finish(N);','  event.bed=bed; event.finish(N);')]:
        assert code.count(a)==1,a
        code=code.replace(a,b)
    path=out/'clock.cpp'
    path.write_text(code)
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-march=x86-64','-ffp-contract=off',
                 '-fPIC','-fno-math-errno','-shared','-fopenmp','-DC9_LIMIT=128','-I',build/'engine',path,
                 '-o',out/'clock.so'],check=True)


def reorder(x):
    # Traverse outlet first, tributaries in distance-to-outlet generations
    # and descending vertex ID. No edge in the original tree may be changed.
    d=np.zeros(len(x['ord']),np.int32)
    for v in x['ord']:
        if not x['ocean'][v]:d[v]=1+d[x['rec'][v]]
    order=np.lexsort((-np.arange(len(d)),d)).astype('i4')
    rank=np.argsort(order)
    f=x['ocean']==0
    assert (rank[x['rec'][f]]<rank[f]).all()
    return order


def solve(module,x,clock,name,cache):
    module.epoch(ct.c_double(clock))
    mask=(x['mode']==0)&(x['ocean']==0)
    control=np.ones(len(mask))
    alpha=.5 if name=='half' else 1.
    w=control.copy()
    if name=='perturbed':w[cache]=.7
    for n in range(64):
        y,p,r=trial(module,x,mask,w)
        if n==0 and name=='full':cache[:]=p<1.
        if ok(r):break
        w=w+alpha*(p-w)
    return dict(n=n+1,ok=ok(r),**r),y,p


def runpanel(src):
    out=src/'c11'
    module=ct.CDLL(str((out/'clock.so').resolve()))
    module.fluvial13=load(out/'clock.so')
    module.pass_fraction.restype=None
    module.epoch.restype=None
    ref=json.loads((src/'c10/results.json').read_text())
    controls=[read(src/f'c6/capture{j}.npz') for j in range(2)]
    rows=[];pairs=[];spills=[]
    def compare(tag,b,a):
        if a is None or b is None:return
        ra,ya,pa=a
        rb,yb,pb=b
        if not ra['ok'] or not rb['ok']:return
        err=difference(ya['bed'],yb['bed'])
        pairs.append(dict(capture=j,duration=t,bed_time=theta,order=order,comparison=tag,
                          peak_m=err['maximum'],node=err['argmax'],above_um=err['over_um'],
                          above_mm=err['over_mm'],export_delta_m3=rb['export_m3']-ra['export_m3'],
                          flood_delta_m3=rb['flood_m3']-ra['flood_m3']))
        if tag=='perturbed' and err['maximum']>1.e-6:
            for i in np.flatnonzero((pa<1.)!=(pb<1.)):
                spills.append(dict(capture=j,duration=t,bed_time=theta,order=order,node=int(i),
                                   reference=float(pa[i]),other=float(pb[i])))
    def save(name,table):
        if not table:return
        with (out/name).open('w') as stream:
            w=csv.DictWriter(stream,fieldnames=list(table[0]),lineterminator='\n')
            w.writeheader();w.writerows(table)
    for j,x in enumerate(controls):
        assert not x['gl'].any()
        np.testing.assert_array_equal(x['rec'],controls[1-j]['rec'])
        alternative=reorder(x)
        for t in (25000,2500,250,25,1):
            refclock={}
            for theta in (-1,0,.5,1):
                full=None
                for order,seq in [('native',x['ord']),('other',controls[1-j]['ord']),('by_depth',alternative)]:
                    z={**x,'ord':seq,'dt':float(t)}
                    cache=np.zeros(len(seq),bool)
                    for arm in (['full','half','perturbed'] if order=='native' else ['full']):
                        result=solve(module,z,theta,arm,cache)
                        r=result[0]
                        rows.append(dict(capture=j,duration=t,bed_time=theta,order=order,arm=arm,**r))
                        if t==25000 and theta==-1 and order=='native':
                            original=ref['cases'][str(j)]['solutions'][arm]
                            assert r['ok']==original['converged'] and r['n']==original['steps']
                            assert all(r[k]==v for k,v in original['last'].items())
                        if order=='native' and arm=='full':
                            full=result
                            if theta!=-1:compare('vs_mixed',full,refclock[-1])
                            if theta>0:compare('vs_start',full,refclock[0])
                            refclock[theta]=full
                        else:compare(arm if order=='native' else 'order',result,full)
                for name,table in [('trials.csv',rows),('pairs.csv',pairs),('sources.csv',spills)]:save(name,table)
                print(len(rows),j,t,theta,sum(not r['ok'] for r in rows),flush=True)

if __name__=='__main__':
    src=Path(sys.argv[1])
    if len(sys.argv)>2:compile_variant(src,Path(sys.argv[2]))
    runpanel(src)

