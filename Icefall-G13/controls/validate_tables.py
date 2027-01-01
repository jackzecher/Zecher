"""Check each rendered stream link, independent of framebuffer sampling."""
import sys, numpy as np, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'connected'))
from convey import unpack
def check(s):
    h,_,a=unpack(Path('out/controls')/(s+'.bin'))
    p=a['ctlOffset'].astype(int)
    assert np.array_equal(p,a['ctlOffset'])
    area=a['ctlArea'];rise=a['ctlRise']
    assert np.all(area>0) and np.all(rise>=-1.e-6) and p[0]==0 and (np.diff(p)>0).all()
    assert len(area)==p[-1]+1 and len(area)<2**24
    mask=np.ones(len(p),bool)
    for start,end,dest in h['rivers']:
        assert np.all(np.isfinite(area[p[start]:p[end-1]+1]))
        mask[end-1]=False
        if dest>=0:
            assert a['rz'][end-1]==a['rz'][dest] and area[p[end-1]]==area[p[dest]] and rise[p[end-1]]==rise[p[dest]]
    gap=np.hypot(np.diff(a['rx']),np.diff(a['ry']))/np.diff(p)
    assert np.all(gap[mask[:-1]]<=1+1.e-6)
    ip=np.arange(len(area))
    z=np.interp(ip,p,a['rz'])+rise
    i=np.repeat(np.arange(len(p)),np.diff(np.r_[p,len(area)]))
    water_rise=np.diff(z)[mask[i[:-1]]]
    assert water_rise.max()<2.e-5
    # This is a local mean velocity, not an independently gauged discharge.
    v=a['rq'][i]/area
    face=a['pondFace'].reshape(-1,3,4)
    assert np.all(face[:,:,3].sum(1)>0)
    dv=np.diff(face[:,:,:2],axis=1)
    assert np.all(np.abs(dv[:,0,0]*dv[:,1,1]-dv[:,0,1]*dv[:,1,0])>1.e-9)
    out=dict(seed=s,supports=len(area),camera_links=int(mask.sum()),max_streamwise_spacing_m=float(gap[mask[:-1]].max()),max_uphill_m=float(water_rise.max()),adjacent_above_1mm=int(np.sum(water_rise>.001)),section_speeds_p50_p95_max=np.percentile(v,[50,95,100]).tolist(),native_pond_triangles=len(face))
    print(out)
    Path(f'evidence/controls/{s}-table.json').write_text(json.dumps(out,indent=2))
for s in sys.argv[1:]:check(s)
