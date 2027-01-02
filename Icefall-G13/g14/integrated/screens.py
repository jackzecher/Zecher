"""Run the released measurements directly, with no alteration to comparators."""
from pathlib import Path
import argparse, sys, json
import numpy as np
from audit import HOME, SEEDS, digest, write
sys.path.insert(0,str(HOME/'validation'))
import measure

def run(folder,out):
    seed=int(folder.name)
    assert seed in SEEDS
    files=measure.check_reference()
    ref,_=measure.B.load_reference()
    path=folder/'stage6.npz'
    data,grids,sections,junctions=measure.native(path,seed,ref)
    model=json.loads((folder/'start.json').read_text())['model']
    data['source']=model+' raw triangle state before display. Original G13 evaluator.'
    data['reference_files']=files
    with np.load(path,allow_pickle=False) as f:
        led=f['led']
        data['clipping']=dict(repeated_corrections_m3=led[:,8].sum(),steps=(led[:,8]>0).sum(),
                              maximum_passes=led[:,9].max(),last=led[-1,8])
        data['remesh_dv_m3']=f['remesh_dv']
        data['ice_import_dates']=int((led[:,28]!=0).sum())
        data['dates_above_proposed_solid_limit']=int((abs(led[:,5])>.001*np.maximum.reduce([
            abs(led[:,3]),abs(led[:,4]),abs(led[:,3]-led[:,4]+led[:,5])])).sum())
    out.mkdir(exist_ok=True,parents=True)
    with (out/'supports.npz').open('xb') as f:
        np.savez_compressed(f,**grids,sections=sections,junctions=junctions)
    data['support_sha256']=digest(out/'supports.npz')
    write(out/'screens.json',data)
    print(seed,data['screens'],data['mixed'],data['ledgers'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    run(**vars(p.parse_args()))
