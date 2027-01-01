"""Pack twelve matched snapshots into one offline terrain comparison."""
from pathlib import Path
from hashlib import sha256
import json,base64,gzip,sys
import numpy as np
from record import SEEDS,read
from trace import DATES

STAGES = ('z_start','z_repose','z_coast13','z_mouths13','T1','T2','T4','T5','T6')
HERE = Path(__file__).parent


def packed(fields):
    blocks = []
    for arr,dtype in fields:
        raw = np.ascontiguousarray(arr,dtype)
        blocks.append(raw.tobytes())
    return base64.b64encode(gzip.compress(b''.join(blocks),compresslevel=6,mtime=0)).decode()


def state(x,reference):
    n = len(x['Q'])
    idx = np.arange(n)
    j = x['rec']
    sea = float(x['sea'])
    dry = (x['ocean']==0)&(x['mode']==0)
    eligible = dry&dry[j]&(idx!=j)
    q = x['Q']
    flow = float(q[eligible].sum())
    focus = int(abs(x['T2']-x['T1']).argmax())
    ice = x.get('H',np.zeros(n))
    layers,masks,details = [],[],[]
    flags = np.zeros(n,dtype='<u2')
    assert 0<=j.min() and j.max()<n<65536 and ice.max()<655.
    first = np.rint(x['T1']*100).astype('<i4')
    for i,key in enumerate(STAGES):
        z = x[key]
        mask = eligible&(z<z[j]-.08)
        flags[mask] |= 1<<i
        weight = float(q[mask].sum())
        if key.startswith('T'):
            rec = reference[key]
            assert sha256(z.tobytes()).hexdigest()==rec['sha256']
            assert rec['final']['bad']==[int(mask.sum()),weight] and flow==rec['final']['flow']
            masks.append(x['o_'+key])
        details.append(dict(peak=float(z.max()),bad=int(mask.sum()),
                            pct=100*weight/max(1.e-9,flow),eligible=int(eligible.sum())))
        delta = np.rint(z*100).astype('<i4')-first
        assert abs((delta+first)/100.-z).max()<=.005000001
        layers.append(delta)
    assert reference.get('ice_vertices',0)==int(np.count_nonzero(ice))
    # Blocks ordered by alignment. No network requests or external textures.
    data = packed([(first,'<i4'),(layers,'<i4'),(q,'<f4'),(x['river'],'<f4'),
                   (x['wave'],'<f4'),(j,'<u2'),(np.rint(ice*100),'<u2'),
                   (flags,'<u2'),(eligible,'u1'),(masks,'u1')])
    return dict(focus=focus,sea=sea,details=details,data=data,ice=int((ice>0).sum()))


def build(work,dest):
    refs = read(HERE/'clock','T7')['replays']
    payload = {}
    for seed in SEEDS:
        folder = work/f'display{seed}'
        with np.load(folder/'mesh.npz') as f:
            xy,tri,area = f['xy'],f['tri'],f['area']
        assert xy.shape[1]==2 and tri.shape[1]==3 and tri.min()==0 and tri.max()<65536
        obj = dict(n=len(xy),nt=len(tri),mesh=packed([(xy,'<f4'),(area,'<f4'),(tri,'<u2')]),dates={})
        for step in DATES:
            with np.load(folder/f'state{step}.npz') as f:
                x = dict(f)
            if 'H' not in x:
                with np.load(work/f't{seed}_0/stages{step}.npz') as f:
                    x['H'] = f['H']
                assert not x['H'].any()
            ref, = [a for a in refs if a['step']==step and a['seed']==seed]
            obj['dates'][step] = state(x,ref)
        payload[seed] = obj
    dest.write_text(json.dumps(payload,separators=(',',':'),allow_nan=False))


def page(package,dest):
    text = (HERE/'atlas.html').read_text()
    for key,value in [('STYLE',(HERE/'atlas.css').read_text()),
                      ('SCRIPT',(HERE/'atlas.js').read_text()),('ARCHIVE',package.read_text())]:
        assert text.count('@@'+key+'@@')==1
        text = text.replace('@@'+key+'@@',value)
    with dest.open('x') as f:
        f.write(text)
    print(dest.name,dest.stat().st_size,sha256(dest.read_bytes()).hexdigest())


if __name__=='__main__':
    cmd,source,dest = sys.argv[1:]
    {'data':build,'page':page}[cmd](Path(source),Path(dest))
