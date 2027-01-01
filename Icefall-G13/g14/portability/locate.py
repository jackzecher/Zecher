"""R2. Replay the same R1 bed path, tap every bed operator at fixed epochs."""
from pathlib import Path
import os,sys,json,argparse,hashlib
from probe import sha

# Source offsets in F1 isolated build. Each name denotes the state immediately
# AFTER that operator. Hook by the next executable line of Island.advance.
OBS={122:'before',123:'uplift',130:'route',132:'runoff',167:'supply',168:'river',
    171:'banks',172:'chutes',173:'slips',188:'precreep',190:'creep',196:'slides',
    199:'repose',208:'coast',209:'mouths',226:'shore',227:'spread',237:'end'}
SAMPLE=(9,50,73,81)

def record(build,root,work,n):
    folder=root/f'full{n}'
    spec=json.loads((folder/'audit.json').read_text())
    if spec['dispatch']:
        os.environ.update(OPENBLAS_CORETYPE='NEHALEM',NPY_DISABLE_CPU_FEATURES=
           'AVX512F,AVX512CD,AVX512_KNL,AVX512_KNM,AVX512_SKX,AVX512_CLX,AVX512_CNL,AVX512_ICL,AVX2,FMA3,F16C,AVX')
    eng=build.resolve()/'engine'
    binary=eng/'land.so' if n%2==0 else (folder/'portable.so').resolve()
    os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',
        NUMEXPR_NUM_THREADS='1',MESH='0',ICE_DRIFT_MODE='standard',LANDSO=str(binary))
    assert sha(binary.read_bytes())==spec['binary'] and sha((eng/'form.py').read_bytes())==spec['source']['form.py']
    sys.path.insert(0,str(eng))
    import numpy as np,form
    ref=np.load(folder/'bed.npy',mmap_mode='r')
    out=work/str(n)
    out.mkdir(exist_ok=False,parents=True)
    m=form.Island(spec['seed'],out,log=False);m.pitch=120.;m.start(120.,-1.1e7)
    def capture(frame,event,arg):
        if frame.f_code is not form.Island.advance.__code__:return None
        if event=='line' and frame.f_lineno in OBS:
            tag=OBS[frame.f_lineno]
            l=frame.f_locals
            data[tag]=m.f['bed'].copy()
            data['sed_'+tag]=m.f['sed'].copy()
            if tag=='supply':
                for key in ('rec','Q','K','mode','H','ua','w','quick','run','ln'):
                    data[key]=l[key].copy()
                data['rain']=m.rainN.copy()
        return capture
    for step in range(1,max(SAMPLE)+1):
        selected=step in SAMPLE
        if selected:
            data=dict(xy=m.mesh.xy)
            sys.settrace(capture)
        try:m.advance(25000.)
        finally:sys.settrace(None)
        if not np.array_equal(ref[step],m.f['bed']):raise ArithmeticError(('R1 mismatch',step))
        if selected:
            assert set(OBS.values()).issubset(data.keys()),set(OBS.values())-data.keys()
            for k,field in [('before',step-1),('end',step)]:np.testing.assert_array_equal(data[k],ref[field])
            if n==0:
                np.savez(out/f'{step}.npz',**data)
            else:
                with np.load(work/'0'/f'{step}.npz') as original:
                    note=measure(np,original,data)
                (out/f'{step}.json').write_text(json.dumps(note,indent=1,allow_nan=False)+'\n')
            print('checked',n,step,flush=True)


def measure(np,a,b):
    np.testing.assert_array_equal(a['xy'],b['xy'])
    results={};pr=None
    for key in OBS.values():
        delta=b[key]-a[key];both=b['sed_'+key]-a['sed_'+key]
        inc=delta if pr is None else delta-pr
        ix=int(np.argmax(abs(inc)))
        results[key]=dict(bed=float(abs(delta).max()),sed=float(abs(both).max()),rock=float(abs(delta-both).max()),
                increment=float(abs(inc).max()),node=ix,xy=a['xy'][ix].tolist(),
                native=float(a[key][ix]),other=float(b[key][ix]))
        pr=delta
    markers={}
    for key in ('rec','mode','Q','K','H','ua','w','quick','run','ln','rain'):
        old=a[key];new=b[key]
        ix=int(np.argmax(abs(old.astype(float)-new)))
        markers[key]=dict(max_change=abs(float(old[ix])-float(new[ix])),
                        changed=int((old!=new).sum()),node=ix)
    return dict(fields=markers,by_operator=results)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['build','root','work']:p.add_argument(k,type=Path)
    p.add_argument('n',type=int,choices=range(4))
    record(**vars(p.parse_args()))
