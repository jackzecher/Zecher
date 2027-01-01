"""One-call comparisons for the constrained C9 experiment."""
from pathlib import Path
import json,sys
import numpy as np
from column import read,load,call,sha,difference,WRITES
from check_layer import test
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'column_audit'))
import counterexample as ex
import bounds,cycle


def volume(x,y):
    v=y['bed']-x['bed']
    land=x['ocean']==0
    err=float(x['area']@v+y['out'][~land].sum()-x['extra'].sum()*x['dt'])
    assert abs(err)<1.e-5 and y['sed'].min()>=-1.e-12
    return err


def manufactured(active,abort,old,original):
    files=[active]
    a=ex.check(files)['controls'][0]
    b=bounds.limit(active)
    c=cycle.check(files)['controls'][0]
    d=bounds.deposition(active)
    assert a['max_difference_oracle_m']<1.e-11
    assert b['max_difference_oracle_m']<1.e-10
    assert c['max_oracle_error_m']<1.e-10
    for stage in (a,b,c):assert stage.get('pass_return',stage.get('pass_index'))>=0
    for fixture in [cycle.case(),ex.case(),bounds.cascade()]:
        y=call(load(abort),fixture)
        assert y['passes']==-1
        for key in WRITES:assert y[key].tobytes()==fixture[key].tobytes()
    test(load(original),load(active))
    # Manufactured two-reach pulse shared with bounds.adverse. Once the dry upper
    # reach has zero outflux, only local supply enters the receiver equation.
    x=bounds.line(2)
    x['bed'][:]=x['w'][:]=[1.01,1.,0.]
    x['qc'][:]=1.e6
    x['extra'][1]=1.
    x['sed'][:2]=.32
    y=call(load(active),x)
    p=x['q'][1]**x['m']*(-np.expm1(-x['q'][1]/x['qc'][1]))/x['length'][1]
    B=x['q'][1]*x['Kt']
    cut=(p-x['extra'][1]/B)/(1./(x['Ks'][1]*x['dt'])+p+x['area'][1]/(x['dt']*B))
    assert abs(1.-y['bed'][1]-cut)<1.e-12
    assert y['bed'][0]==1.01 and y['bed'][1]>1.01 and y['book'][4]<1.e-10
    prev=call(load(old),x)
    return dict(binary=sha(active),chain=a,budget=b,cycle=c,deposition=d,
                forced_abort_unchanged=3,adverse=dict(analytic_lower_cut_m=float(cut),
                    volume_m3=volume(x,y),legacy_limiter_m3=float(prev['book'][4]),
                    limiter_m3=float(y['book'][4]),legacy_end=prev['bed'].tolist(),end=y['bed'].tolist()))


def replay(active,old,folder):
    results=[]
    for j in range(2):
        x=read(folder/f'capture{j}.npz')
        a=call(load(old),x)
        b=call(load(active),x)
        muted={**x,'fast':np.zeros_like(x['fast'])}
        c=call(load(active),muted)
        d=call(load(old),muted)
        def report(y):
            return dict(passes=y['passes'],ledger=y['book'].tolist(),flood=y['floodlog'].tolist(),
                        volume_error_m3=volume(x,y),bed=float(y['bed'][10120]))
        assert all(0<=v['passes']<128 and v['book'][5]==0 for v in [a,b,c,d])
        assert max(abs(c['book'][4]),abs(c['floodlog'][0]))<1.e-5
        results.append(dict(capture=j,C7=report(a),C9=report(b),C9_no_spill=report(c),C7_no_spill=report(d),
                            changed_bed=difference(a['bed'],b['bed']),spill_effect=difference(c['bed'],b['bed'])))
    return results

if __name__=='__main__':
    build,base,folder=map(Path,sys.argv[1:])
    out=folder/'c9'
    result={}
    for k,original in enumerate((build/'engine/land.so',base/'full1/portable.so')):
        lib=out/f'active{k}.so'
        old=folder/f'c7/column{k}.so'
        row=manufactured(lib,out/'abort.so',old,original)
        print('cycle',row['cycle']['pass_return'],row['cycle']['max_oracle_error_m'],row['adverse'],flush=True)
        row['terrain']=replay(lib,old,folder/'c6')
        result[k]=row
    (out/'probes.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')

