"""Post hoc audit of the frozen review sites. Read-only, independent of formation."""
import os
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
from pathlib import Path
import hashlib
import json
import numpy as np
from scipy import ndimage as ndi
import contourpy

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'evidence/validation'
DX = 60.

def read_sites():
    scores=json.loads((EVIDENCE/'blind/scores.json').read_text())
    with np.load(ROOT/'validation/reference/benchmark/controls.npz') as data:
        grids={key:field.astype(float) for key,field in data.items()}
    pairs={}
    for label,r in scores['records'].items():
        key=r['source']
        if key not in grids:
            with np.load(EVIDENCE/f'{key}-grid.npz') as data:
                grids[key]=data['z'].astype(float)
        y,x=r['top_left_rc']
        n=int(label[:-1])//60
        z=grids[key][y:y+n,x:x+n]
        z=np.rot90(z[:,::-1] if r['mirror'] else z,r['quarter_turns_ccw'])
        z=np.maximum(0.,z)
        sig=hashlib.sha256(z.astype('<f8').tobytes()).hexdigest()
        if sig!=r['z_sha256_f64le']:
            raise ValueError(f'Wrong crop {label}')
        pairs.setdefault(r['pair'],{})[r['model']]=(label,z)
    return pairs, grids

def bend(z,sigma=1.,level=0.,span=1200.):
    # Smooth each binary mask equally. Work at 60 m, before lighting or resize.
    mask=ndi.gaussian_filter((z>level).astype(float),sigma)
    lines=contourpy.contour_generator(z=mask).lines(.5)
    # Longest uninterrupted boundary in the square. No jumps across gaps.
    def arc(line):
        return np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
    if not lines: return np.nan
    line=max(lines,key=lambda l:arc(l)[-1])*DX
    s=arc(line)
    if s[-1]<span: return np.nan
    samples=np.linspace(0.,s[-1]-span,int(np.ceil((s[-1]-span)/30))+1)
    coord=lambda u: np.column_stack([np.interp(u,s,v) for v in line.T])
    a=coord(samples)
    chord=coord(samples+span)-a
    v=coord(samples+span/2)-a
    perp=np.abs(v[:,0]*chord[:,1]-v[:,1]*chord[:,0])
    return np.median(perp/np.maximum(np.linalg.norm(chord,axis=1),1e-8))

def rough(z):
    # Valid without extrapolation or sea influence for every kernel below.
    keep=ndi.minimum_filter(z,size=11,mode='constant',cval=0.)>0.
    slope=np.degrees(np.arctan(np.hypot(*np.gradient(ndi.gaussian_filter(z,1.,radius=3),DX))))
    band=np.floor(slope/5).astype(int)
    # Remove horizontal pond interiors. A positive height can still be water.
    keep &= (ndi.maximum_filter(z,3)-ndi.minimum_filter(z,3)>.01)&(slope>=2.)&(slope<50.)
    # Absolute one-cell center departure from four-neighbour average.
    residual=[abs(ndi.laplace(q))/4 for q in (z,ndi.gaussian_filter(z,.5,radius=2),
                                              ndi.gaussian_filter(z,1.,radius=4))]
    return {b:np.array([np.median(a[j]) for a in residual])
            for b in range(10) if (j:=keep&(band==b)).sum()>=20}

def compare(m,r):
    a,b=rough(m),rough(r)
    k=sorted(a.keys() & b.keys())
    # Equal-weight shared bins. Fourth column is asymmetric product sensitivity.
    ratios=[[*list(a[i]/b[i]),a[i][0]/b[i][1]] for i in k]
    return k,np.median(ratios,axis=0) if k else np.full(4,np.nan)

def main():
    pairs,grids=read_sites()
    print('Model, control, matched bin indices, median ratios raw, sigma=.5, 1, control-only .5')
    values=[]
    for i,p in sorted(pairs.items()):
        l,z=p[True]
        c,r=p[False]
        k,ratio=compare(z,r)
        values.append(ratio)
        print(l,c,k,ratio.round(3))
    print('Pair median',np.nanmedian(values,axis=0).round(3))
    print('Full windows (m), slope bins start at 0°, 5°, ..., 45°')
    for label,z in grids.items():
        b=rough(np.maximum(z,0))
        print(label,np.round([b[i][0] if i in b else np.nan for i in range(10)],3))
        print('  median over bands 2–5 and 5–10° (raw, .5, 1):',np.median([b[0],b[1]],axis=0).round(3))
        print('  median over bands 25–30 and 30–35°:',np.median([b[5],b[6]],axis=0).round(3))
    print('Coast median midpoint departure in metres, sigma=1,2 then +5,+20,+60 m at sigma=1')
    for i,p in sorted(pairs.items()):
        for model in (True,False):
            label,z=p[model]
            if np.min(z)>0: continue
            print(label,np.round([bend(z,s,h) for s,h in ((1,0),(2,0),(1,5),(1,20),(1,60))],2))
if __name__=='__main__':
    main()
