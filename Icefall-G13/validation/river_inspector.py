"""Pack measured channel masks and paired trajectories in native metric coordinates."""
import numpy as np, json, base64
def inspect(ev):
    origins=json.loads((ev/'atlas-registration.json').read_text())
    rivers={}
    for s in ('281115','321492'):
        folder=ev/'controls'
        ox,oy=origins[s]['three_and_atlas_origin_m']
        def xy(r):
            x,y=r['x']+ox,r['y']+oy
            assert 7680<=x<30720 and 7680<=y<30720
            return dict(x=x,y=y)
        falls=[]
        for r in json.loads((folder/f'{s}-drops.json').read_text()):
            heights=[r[f'free_fall_m_at_{d}m'] for d in ('1.0','0.5','0.25')]
            falls.append(dict(**xy(r),h=heights,q=r['flow_m3s'],drop=r['drop_over_40m'],agree=r['agreement']))
        cases=[]
        obs=json.loads((folder/f'{s}-bypass.json').read_text())
        with np.load(folder/f'{s}-bypass.npz') as grids:
            for k,r in enumerate(obs['cases']):
                a=grids[str(k)]
                assert a.dtype==bool and a.shape[0]==97
                n,m=a.shape
                pack=base64.b64encode(np.packbits(a)).decode()
                vals=list(r['test'].values())
                assert len(vals)==4
                cases.append(dict(**xy(r),order=k+1,w=r['w'],q=r['q'],n=n,m=m,buf=pack,total=sum(o['any_path'] for o in vals),
                        inner=sum(o['bank_to_bank_along_flow'] for o in vals),both=all(o['both_ends_have_water'] for o in vals)))
        assert len(cases)==len(obs['cases'])
        rivers[s]=dict(cases=cases,falls=falls)
    return rivers
