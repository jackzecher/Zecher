"""One development history at a time. No model execution or mutation of archive inputs."""
from argparse import ArgumentParser
import gc
from hashlib import sha256,file_digest
import json
from pathlib import Path
import resource
import time
import numpy as np

import tins
from tins import check

SEEDS=(281115,321492)
ARMS=('G13','F1')
BASE=tins.ROOT/'g14/fabric/evidence'
NAMES=('bed','sed','cum','marine','overbank','wear')
TRIM=np.s_[128:-128,128:-128]


def checksum(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def inputs(seed,arm,root):
    check(seed in SEEDS and arm in ARMS,'development only')
    files=[root/str(seed)/p for p in ('stage5.npz','stage6.npz','stage6-hist.npz')]
    score=json.loads((BASE/f'{arm}-{seed}.json').read_bytes())
    history=json.loads((BASE/f'{seed}-dates.json').read_bytes())
    check(score['seed']==history['seed']==seed,'score identity')
    digests=[checksum(f) for f in files]
    expect=[r['sha256'] for r in score['stages'][-2:]]+[history['reference' if arm=='G13' else 'variant']]
    check(digests==expect,'stage identity')
    return files,dict(archive=digests,seed=seed,arm=arm,step0=813,step1=865)


def geometry(archive,seed,step):
    t,dx=(-22000.,30.) if step==813 else (0.,20.)
    with np.load(archive,allow_pickle=False) as a:
        check((a['seed'],a['step'],a['t'],a['pitch'])==(seed,step,t,dx),'mesh identity')
        return tins.Mesh(a['xy'],a['tri'],a['area'])


def values(archive,mesh):
    with np.load(archive,allow_pickle=False) as a:
        fields={k:a['f_'+k] for k in NAMES}
        ocean=a['l_ocean'].astype(bool)
        mode=a['l_mode']
        fields.update(ocean=ocean.astype(float),pond=((mode==2)&~ocean).astype(float),
                      ice=((mode==1)&~ocean).astype(float))
        stats={k:float(mesh.area@v) for k,v in fields.items()}
        for key in ('onice','pend'):
            stats[key]=float(mesh.area@a['f_'+key])
        stats['n']=mesh.n
        stats['triangles']=len(mesh.tri)
        check(fields['sed'].min()>=0.,'negative sediment')
    return fields,stats


def raster(lib,mesh,fields,into,tag):
    grid,report=mesh.integrate(lib,fields)
    for k,v in grid.items():
        into[tag+'_'+k]=v[TRIM].copy()
    return report


def register(lib,mesh,field,history,when):
    """History is south-up as written, centre sample, 80 m. Check lattice before reversal."""
    y,x=np.mgrid[:320,:320]
    q=(np.column_stack((x.ravel(),y.ravel()))+.5)*80.+6400.
    projected=mesh.locate(lib,q,dict(bed=field))['bed'].reshape(320,320)
    with np.load(history,allow_pickle=False) as f:
        t=f['t']
        step,=np.where(t==when)
        i,=step
        archived=f['bed'][i].astype(float)
    err=float(np.max(abs(projected-archived)))
    check(err<=.001,'mismatched history')
    return err


def budget(a,b,post,path):
    with np.load(path,allow_pickle=False) as f:
        ledger=f['led']
        recent=ledger[813:]
        remesh=f['remesh_dv'][-1,1]
    check(np.all(np.diff(ledger[812:,0])==recent[:,2]) and
          (ledger[812,0],len(recent),recent[-1,0])==(-22000.,52,0.),'clock')
    lift,export,stored=recent[:,3:6].sum(axis=0)
    before=a['bed']+a['onice']+a['pend']
    after=b['bed']+b['onice']+b['pend']
    residual=after-before-remesh-lift+export
    lift_error=b['cum']-post['cum']-lift
    check(abs(residual-stored)<.05 and abs(lift_error)<.05,'interval budget not reproduced')
    return dict(uplift_m3=lift,export_m3=export,recorded_remap_m3=remesh,
                bed_pending_ice_residual_m3=residual,ledger_residual_m3=stored,
                uptake_error_m3=lift_error)


def extract(so,root,seed,arm,out):
    started=time.monotonic()
    files,rep=inputs(seed,arm,root)
    lib=tins.functions(so)
    stage5,stage6,history=files
    old=geometry(stage5,seed,813)
    base,rep['start']=values(stage5,old)
    rep['start_registration_m']=register(lib,old,base['bed'],history,-22000)
    signals={}
    rep['start_map']=raster(lib,old,base,signals,'a')
    print(arm,seed,'earlier map',flush=True)
    new=geometry(stage6,seed,865)
    rep['near_edge_envelope_m']={}
    mapped,rep['remap_residual_m3']=tins.transfer(lib,old,new,{k:base[k] for k in NAMES},
                                                  tolerance=rep['near_edge_envelope_m'])
    del old,base
    gc.collect()
    rep['remapped']={k:float(v@new.area) for k,v in mapped.items()}
    rep['remap_map']=raster(lib,new,mapped,signals,'b')
    del mapped
    gc.collect()
    print(arm,seed,'projected',flush=True)
    end,rep['end']=values(stage6,new)
    rep['end_map']=raster(lib,new,end,signals,'c')
    del new  # re-open after dropping the working arrays to control peak RSS
    del end
    gc.collect()
    mesh=geometry(stage6,seed,865)
    with np.load(stage6,allow_pickle=False) as f:
        rep['end_registration_m']=register(lib,mesh,f['f_bed'],history,0)
    rep['budget']=budget(rep['start'],rep['end'],rep['remapped'],stage6)
    out.mkdir(parents=True,exist_ok=True)
    with (out/f'{arm}-{seed}.npz').open('xb') as f:
        np.savez(f,**signals)
    with (out/f'{arm}-{seed}.json').open('x') as f:
        json.dump(rep,f,indent=1,allow_nan=False)
        f.write('\n')
    print(arm,seed,'verified, %.1f s'%(time.monotonic()-started),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'KiB')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('so',type=Path)
    cli.add_argument('root',type=Path)
    cli.add_argument('seed',type=int,choices=SEEDS)
    cli.add_argument('arm',choices=ARMS)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    extract(args.so,args.root,args.seed,args.arm,args.out)
