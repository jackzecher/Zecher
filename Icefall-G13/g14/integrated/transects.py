"""Archive the material reference surfaces and a few reproducible section extents."""
import argparse,sys
from pathlib import Path
import numpy as np
from atlas import Archive
from audit import SEEDS,digest
from gauge import read,load

def build(w,s,label,out):
    series=w/'primary'/str(s)
    stage=series/'stage6.npz'
    header=read(series/'start.json')
    meta=read(w/'maps'/str(s)/'map.json')
    records=Path(__file__).resolve().parent/label
    summits=read(records/f'{s}-summits.json')
    shore=read(records/f'{s}-shore.json')
    names=read(records/f'{s}-valleys.json')
    terrain=digest(stage)
    if not terrain==meta['id']==summits['terrain']==shore['terrain']==names['terrain']:
        raise ValueError('survey and model disagree')
    if header['model'].lower()!=label or header['sources']['build/engine/world.py']!=digest(w/'build/engine/world.py'):
        raise ValueError('model')
    if label=='i7':
        # An I7 island uses the same geology but a separate river library.
        # Require the final mesh and the independently checked history.
        work=read(records/f'{s}-work.json')
        if work['model']!='I7' or work['seed']!=s or work['final']!=terrain or (
                work['build']!=digest(w/'local.json') or work['steps']!=digest(series/'steps.jsonl')):
            raise ValueError('unverified I7 surface identity')
    sys.path.insert(0,str(w/'build/engine'))
    import world
    if Path(world.__file__).resolve()!=w.resolve()/'build/engine/world.py':raise ValueError('material module')
    geo=world.Geology(s)
    b=load(stage,keys='xy f_bed f_cum f_sed l_rec l_ocean l_len'.split())
    g=geo.at(b.xy)
    rock=b.f_bed-b.f_sed
    K,cohesion,cover=geo.rock(g,rock,b.f_cum)
    interface=b.f_cum+g['zu']+g['warp']
    uncertain=np.abs(rock-interface)<.001
    if np.any(((rock>=interface)!=cover)&~uncertain):raise ValueError('contact')
    packet=Archive()
    surfaces={}
    def add(key,a):
        packet.add(key,a,'f4')
        surfaces[key]=np.abs(a-a.astype('<f4')).max()
    add('basementTop',interface)
    add('rockHead',rock)
    settings=None
    if label in ('i6','i7'):
        import sheetrock
        edges,factors=geo.strata
        zero=b.f_cum+g['warp']+geo.TAN*sheetrock.across(b.xy,geo.strike)
        _,ids,_,_=g['_sheet']
        if not np.all(ids[~cover]==sheetrock.assign((rock-zero)[~cover],edges)):
            raise ValueError('sheet index')
        keep=(edges>=-35000.)&(edges<=35000.)
        first=max(0,int(np.flatnonzero(keep)[0])-1)
        last=min(len(edges)-1,int(np.flatnonzero(keep)[-1])+1)
        if (b.f_bed-zero).max()>=edges[last] or (rock-zero).min()-5000.<edges[first]:
            raise ValueError('short stack')
        settings=dict(first=first,edges=edges[first:last+1].tolist(),factors=factors[first:last].tolist())
        add('sheetZero',zero)
    sections=[]
    def span(label,mid,direction,start,end):
        direction=np.asarray(direction)
        direction=direction/np.linalg.norm(direction)
        origin=np.array(mid)-19200.
        endpoints=np.stack([origin-start*direction,origin+end*direction])
        if np.max(np.abs(endpoints))>18800:raise ValueError('window')
        sections.append(dict(label=label,ends=endpoints.tolist(),distance_m=float(start)))
    coast=shore['coast']
    site=coast['steep30'].get('location',coast['probes']['100']['land']['location'])
    span('Coast',site['xy_m'],site['direction'],760.,440.)
    span('Range',b.xy[meta['crest']],[-np.sin(geo.strike),np.cos(geo.strike)],3600.,3600.)
    # Follow the highest-supply river and cut across it 1 km above its mouth.
    flow=load(w/'supply'/f'{s}-new.npz',keys=['Q']).Q
    donors=np.full(len(flow),-1,dtype=np.int32)
    nodes=np.flatnonzero(b.l_ocean==0)
    order=nodes[np.lexsort((nodes,-flow[nodes],b.l_rec[nodes]))]
    top=order[np.r_[True,np.diff(b.l_rec[order])!=0]]
    donors[b.l_rec[top]]=top
    i=meta['outlet']
    length=0.
    while donors[i]>=0 and length<1000.:
        i=donors[i]
        length+=b.l_len[i]
    u=b.xy[b.l_rec[i]]-b.xy[i]
    span('River',b.xy[i],[-u[1],u[0]],900.,900.)
    passes=names['saddles']['records']
    if passes:
        col=max(passes,key=lambda a:a['height_m'])
        if 'arms' in col and all('start' in t for t in col['arms']):
            j,k=[a['start'] for a in col['arms']]
            span('Pass',b.xy[col['col']],b.xy[j]-b.xy[k],1200.,1200.)
    info=dict(seed=s,id=terrain,n=meta['n'],model=header['model'],measure=surfaces,sections=sections,
              sheets=settings,source=digest(Path(__file__)),coast=site,river_id=int(i),
              river_inland_m=length,summits=[a for a in summits['at_least_140m'] if a['drop_m']>=150.])
    out.mkdir(exist_ok=False,parents=True)
    packet.emit(out,info)
    print(label,s,len(sections),surfaces,length,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('w',type=Path)
    p.add_argument('s',type=int,choices=SEEDS)
    p.add_argument('label',choices=['i4','i5','i6','i7'])
    p.add_argument('out',type=Path)
    build(**vars(p.parse_args()))
