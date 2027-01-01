"""Tabulate band origins, footprint eligibility, height rank sensitivity and sampling phase."""
import high as h
import envelope
import compare as c


def summarize(field,selector,record):
    table=record['original']
    geom=record['local']
    bands=geom['bands']
    n=bands['all']['all'][0]
    area=geom['area_km2']
    orig_area,peak,height,_=table['size']
    check=h.s.verify
    check(round(area,1)==orig_area and abs(area-n*.0036)<1e-7,'band area')
    check(sum(bands[k]['all'][0] for k in ('low','middle','upper'))==n,'overlapping bands')
    check(abs(geom['q99_m']/area**.5-geom['q99_per_km'])<1e-7 and geom['q99_m']<peak+.501,'q99')
    for b in h.BANDS:
        check([record['sizes']['60'][b][0],table['60'][b]]==bands[b]['all'],'60 m sample changed')
    summary=dict(field=field,mask=selector,area_km2=area,peak_m=peak,peak_index=height,
                 p99_m=geom['q99_m'],p99_index=geom['q99_per_km'],
                 peak_over70=height>70,p99_over70=geom['q99_per_km']>70)
    for k,group in bands.items():
        p=group['all'][0]
        check(0<=group['same'][0]<=group['land'][0]<=p<=n,'invalid footprints')
        summary.update({k+'_km2':p*.0036,k+'_share':p/n})
    for k in envelope.PITCH:
        summary['all_'+str(k)]=table[str(k)]['all']
        summary['n_'+str(k)]=sum(record['sizes'][str(k)]['all'])
    for control in ('all','land','same'):
        out=dict(**summary,neighbours=control)
        for k,v in bands.items():
            count,median=v[control]
            check((count<20)==(median is None),'insufficient sample hidden')
            out.update({k+'_cells':count,k+'_deg':median})
        lo=out['low_deg']
        mid=out['middle_deg']
        if lo and mid is not None:
            out.update(envelope.ratios(lo,mid))
        yield out


def main(out,published,refs,lab):
    scans=[]
    phase=[]
    extras={}
    for name,(doc,_) in refs.items():
        scans.extend(summarize(name,'centre',doc))
    for name,record in lab.items():
        for key in ('positive','centre','largest'):
            if 'error' in record[key]:
                scans.append(dict(field=name,mask=key,error=record[key]['error']))
            else:
                scans.extend(summarize(name,key,record[key]))
        for band,row in record['phases'].items():
            phase.append(dict(field=name,band=band,same_main_component=record.get('same_main_component'),**row))
        extras[name]=record['positive']['original']
    c.write(out/'footprints.csv',scans)
    c.write(out/'phases.csv',phase)
    subset=tuple(name for name,(doc,_) in refs.items() if doc['local']['q99_per_km']>70)
    data=envelope.compare(published,extras,{'p99_above70':subset} if subset else None)
    for key,rows in data.items():
        c.write(out/(key+'.csv'),rows)
