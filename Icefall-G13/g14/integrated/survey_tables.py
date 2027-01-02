"""Render P1 counts and the measurements behind each estimate. No simulator imports."""
from pathlib import Path
import argparse,json
from recount import ids,questions,recount

def number(x,p=1):
    return '—' if x is None else f'{x:,.{p}f}'

def interval(x):
    return '—' if x is None else '–'.join(number(v*100,3) for v in x)

def tables(folder,summary,out):
    recount(folder,summary)
    read=lambda f:json.loads(f.read_text())
    s=read(summary)
    results={i:read(folder/f'{i}.json') if (folder/f'{i}.json').exists() else {} for i in ids}
    lines=['# Independent I5 survey · observation tables','',
        'Read the [frozen protocol](../PILOT.md) and the [machine-readable summary](summary.json). Each number under Seed opens the corresponding packet. An em dash denotes unavailable evidence. The six attempts are the statistical units.','']
    def table(heading,note,labels,fn):
        lines.extend(['## '+heading,'',note,'','| Seed | '+' | '.join(labels)+' |',
                     '|---|'+'---:|'*len(labels)])
        for i,r in results.items():
            vals=fn(r) if r else None
            if vals is None:vals=['—']*len(labels)
            assert len(vals)==len(labels)
            name=f'[{i}]({i}.json)' if r else str(i)
            lines.append('| '+name+' | '+' | '.join(str(v) if v is not None else '—' for v in vals)+' |')
        lines.append('')
    def state(v):
        if v==[2]:return 'Yes'
        if v==[1]:return 'No'
        if v==[0]:return 'Outside'
        if 2 not in v:return 'No'
        return '?'
    table('Which draws contributed',
        'Yes and No give the whole-island outcome. Outside means the required setting was absent. This is a known whole-island absence and is excluded from the conditional count. A question mark denotes an unresolved outcome. The headers are inventory IDs. Several measurements are proxies.',
        questions,lambda r:[state(r['classification'][q]) for q in questions])
    for mode,title in [('whole','Whole islands'),('setting','Occurrence of the required setting'),
                       ('given_setting','Presence given the required setting')]:
        lines.extend(['## '+title,'',
            'Counts use resolved observations. The last four columns are percentages. Bounds give the possible proportions across all completions. The two exact intervals include missing-data uncertainty. Joint limits use a Bonferroni correction over all 30 estimates. An asterisk marks a possibly empty denominator.','',
            '| ID | Measurement | Seen | Unknown | Excluded | Rate | Bounds | 95% limits | Joint 95% |',
            '|---|---|---:|---:|---:|---:|---:|---:|---:|'])
        for q in questions:
            a=s['results'][q][mode]
            rate=number(100*a['known_rate']) if a['known_rate'] is not None else '—'
            counts=f"{a['positive']}/{a['observed']}" if a['observed'] else '—'
            if a['empty_possible']:counts+='\\*'
            line=[q,s['labels'][q],counts,a['unknown'],a['excluded'],rate,interval(a['bounds']),
                    interval(a['marginal95']),interval(a['simultaneous95'])]
            lines.append('| '+' | '.join(map(str,line))+' |')
        lines.append('')
    def ridge(r):
        if 'summits' not in r:return
        m=r['summits'];p=m['results']['central']
        q=r.get('pair',{}).get('eight',{})
        peak=q.get('summits',{}).get('central',{})
        return [number(m['area_km2'],2),number(m['max_m']),p['n'],number(p['range_m']),
                number(q.get('area_km2'),2),number(q.get('maximum_m')),peak.get('n'),number(peak.get('range_m'))]
    table('Peaks and largest connected land component',
        'Each group gives area in km², maximum height in metres, the count at 150 m prominence and the vertical spread of those peaks in metres. Native values determine ID 4. The 60 m grid uses eight-neighbour connectivity.',
        ['Native area','Height','Peaks','Spread','60 m area','Height','Peaks','Spread'],ridge)
    def raster(r):
        if 'grid' not in r or 'pair' not in r:return
        a=r['grid'];m=a['mixed'];p=r['pair']['survey']
        return ['Yes' if p['clipped'] or a['land_nodes_outside_b1'] else 'No',
            number(a['table60']['largest_patch_km2'],3),number(m['gentle']['largest_km2'],3),
            number(100*p['gentle_share_dry'],2),m['gentle']['components'],m['steep']['largest_cells'],
            m['steep']['components'],number(m['steep']['area_km2'],3)]
    table('Gentle and steep terrain',
        'The positive-elevation and dry-mask conventions are separate. Only the dry-mask column supplies the gentle-area cutoff. Patch areas are km². The largest steep group is in 60 m cells. Clipped values describe the window alone.',
        ['Clipped','Positive largest','Dry largest','Gentle % of dry','Gentle groups','Steep largest','Steep groups','All steep'],raster)
    def vegetation(r):
        if 'cover' not in r:return
        h=r['cover'];m=h['experiments']['mobile_wind']
        a=[number(h['lowland_km2'],2)]
        for k in ('grass60','grass20'):
            x=m[k];a.extend([number(x['km2']*100,2),number(x['largest_km2']*100,2),x['patches']])
        return a
    table('Potential grass cover',
        'Habitat lowland in km² uses its own mask. Grass measurements are total hectares at majority cover, hectares in the largest connected patch and patch count. The 60 m result is primary. A single 60 m cell occupies 0.36 ha.',
        ['Lowland','60 m total','Largest','Groups','20 m total','Largest','Groups'],vegetation)
    def streams(r):
        b=r.get('state') or r.get('valleys')
        if not b:return
        v=r.get('valleys',{})
        q=b['basins']['marine_exits']['1.0']
        def joins(y):
            if y is None:return '—'
            n=y['basins']['nested']['8']
            return str(n['1.0']['n'])+'/'+str(n['0.0']['n'])
        return [q['n'],number(q['sum_km2'],2),number(q['maximum_km2'],2),joins(r.get('state')),joins(r.get('valleys')),
          *[number((v.get('climate',{}).get(k,{}).get('all') or {}).get('channels',{}).get('8',{}).get('km_per_km2'),3)
          for k in ('wetter','drier')]]
    table('Catchments and channel networks',
        'Terminal catchments of at least 1 km² have distinct last land vertices. Their summed and maximum areas are in km². Nested junction counts show ≥1 km² over all exposed junctions at 8 L/s for the closing and annual mobile supplies. Upstream areas overlap. Wet and dry columns give annual mobile stream length per km² in the two precipitation quarters.',
        ['Terminal','Sum','Maximum','Closing joins','Mobile joins','Wet','Dry'],streams)
    def traces(r):
        b=r.get('state') or r.get('valleys')
        if not b:return
        m=r.get('valleys',{}).get('saddles',{})
        q=m.get('counts',{}).get('8_50',{})
        h=b['scars']
        return [m.get('cols'),m.get('ordinary'),m.get('eligible'),q.get('distinct'),q.get('separate_sea_exits'),
            number(h['zero']['exposed_m2']/1.e4,2),number(h['older']['2000']['exposed_m2']/1.e4,2)]
    table('Passes and failure areas',
        'At major cols retain the number of unique cols, ordinary saddles, settings with an exposed ring, paired paths meeting the 8 L/s and 50 m descent test, then the subset reaching separate sea exits. The last two columns are exposed hectares of deep failures in the last advance and earlier in the past 2,000 years.',
        ['Cols','Ordinary','Eligible','Paired','Separate','Last','Earlier'],traces)
    def screens(r):
        if 'grid' not in r:return
        a=r['grid']
        return [a['macro_passes']]+[number(a['screens'][k]['value'],3)+' '+a['screens'][k]['verdict']
            for k in ('median_slope_deg','p90_slope_deg','median_range_33_m','p90_abs_G120_m','median_D8_grade')]
    table('Five unchanged regional tests',
        'Slope angles in degrees. The moving-window elevation range and high-pass relief are in metres. Grade is dimensionless. See the [original definitions and inputs](../../../SPEC.md#original-tests).',
        ['Passed','Median slope','P90 slope','Range','P90 relief','D8 grade'],screens)
    def fine(r):
        if 'fine' not in r:return
        a=r['fine']['result']
        return [number(a[k][m]['ratio'],3)+' '+a[k][m]['verdict'] for k in ('rank','random')
                for m in ('p75_2m','p75_10m')]
    table('Fine relief at the original sites',
        'Ratios use the original external comparison. The 20 m survey mesh is the source of the terrain in these probes.',
        ['Ranked 2 m','Ranked 10 m','Random 2 m','Random 10 m'],fine)
    def issues(r):
        a=r.get('state',{})
        trials={x['number']:str(x['iterations'])+(' failed' if x.get('failed') else '') for x in r['iterations']}
        return [a.get('over_solid_limit'),a.get('steps_clipped'),number(a.get('clipping_m3'),0),
                *[trials.get(i) for i in (1,2,3,4)],', '.join(r['unavailable']) or 'None']
    table('Numerical qualifications',
        'The first columns count steps over the existing solid-budget limit, steps with sediment clipping and the cumulative magnitude of those corrections in m³. The four iteration counts cover the two annual calculations, one tenth and tenfold transmissivity. Keep the sensitivity failures separate from the annual result.',
        ['Over limit','Clipped','Correction','E2','Mobile','Low','High','Missing'],issues)
    with out.open('x') as f:f.write('\n'.join(lines))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('folder','summary','out'):p.add_argument(k,type=Path)
    tables(**vars(p.parse_args()))
