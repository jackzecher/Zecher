#!/usr/bin/env python3
"""Cross-check the annual model comparisons and profile transcription without running the engine.

The numeric predicates below check claims in this supplement against published
records. They do not set acceptance tests or modify the historical verdicts.
"""
import csv
from pathlib import Path
import argparse
from hashlib import sha256
import json
import struct
from check import load, expect, HERE, unique
from profiles import RUNS, CONTROLS, B1, F1, dist

TERRAIN = HERE.parent/'terraincheck/evidence'


def table(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def record(path):
    return json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique)


def compare_junctions():
    # Validate every displayed tributary difference and digest, without the large runs.
    sites = table(HERE/'junctions.csv')
    src = table(HERE/'profile_sources.csv')
    rows = table(HERE/'profiles.csv')
    expect(tuple(r['source'] for r in src)==RUNS,'source order')
    expect({r['source'] for r in sites}==set(RUNS),'junction sources')
    ref=record(B1/'controls.json')['reference']['controls']
    expected=set()
    medians={}
    for key in (*RUNS,*CONTROLS):
        if key in RUNS:
            pairs=[r for r in sites if r['source']==key]
            data=record(F1/(key+'.json'))
            tag, = [r for r in src if r['source']==key]
            expect(tag['elevation_sha256']==data['final']['elevation_sha256']
                   and tag['stage6_sha256']==data['stages'][-1]['sha256'],key)
            raw=sha256()
            for r in pairs:
                raw.update(struct.pack('<8d',*(float(x) for x in list(r.values())[1:9])))
                d=float(r['rise_smaller_m'])-float(r['rise_larger_m'])
                expect(d==float(r['small_minus_large_m']),key)
            expect(raw.hexdigest()==tag['junctions_sha256'],f'junction data changed {key}')
        for cut in (60,400):
            for group in ('sections','all_junctions','junctions_1to5'):
                columns = ('left','right','mean_of_sides','mean_maxima_within720') if group=='sections' else (
                          'small_minus_large','absolute_gap')
                for column in columns:
                    index=(key,str(cut),group,column)
                    expected.add(index)
                    match, = [r for r in rows if (r['source'],r['above_m'],r['selection'],r['quantity'])==index]
                    if key in CONTROLS:
                        reference=ref[key]['profiles'][f'above_{cut}m']
                        n=reference['sections_n'] if group=='sections' else reference[group]['n']
                        q=reference[column] if group=='sections' else reference[group][column]
                    elif group!='sections':
                        delta=[float(r['small_minus_large_m']) for r in pairs if float(r['z_m'])>cut
                               and (group=='all_junctions' or 1<=float(r['area_km2'])<=5)]
                        n=len(delta)
                        q=dist(delta if column=='small_minus_large' else map(abs,delta))
                    else:
                        v, = [r for r in data['final']['valleys'] if r['elevation_above_m']==cut and r['group']=='all']
                        n=v['n']
                        q={'median_m':v['rise_720_m']} if column=='mean_of_sides' and n>=10 else {}
                    expect(n==int(match['n']),f'count {index}')
                    for i,v in q.items():
                        expect(match[i]==('' if v is None else str(round(v,6))),f'{i} differs {index}')
                    medians[index]=match
    expect(len(rows)==len(expected),'extra profile row')
    return medians


def verify_runtime(archive):
    rows=table(HERE/'runtime.csv')
    note={g['id']:g['finding'] for g in load('gates.json')}
    seeds=('281115','321492')
    expect(tuple(r['seed'] for r in rows)==seeds,'runtime order')
    tag='0627d61dd8ce57a48f49b52c60db9be1c8cea167'
    for r in rows:
        seed=r['seed']
        elapsed=record(F1/(seed+'-elapsed.json'))
        end=elapsed['stages'][-1]
        expect(str(elapsed['seed'])==seed and end['stage']==6,'F1 elapsed record')
        expect(f"{end['wall_s']:,.2f}" in note['TIME'],'F1 elapsed transcription')
        for column, digits in (('history_wall_s',2),('through_browser_wall_s',1)):
            expect(f"{float(r[column]):.{digits}f}" in note['TIME'],column)
        expect(f"{int(r['peak_mib']):,}" in note['M11'],'memory transcription')
        root=f'https://github.com/jackzecher/Zecher/blob/{tag}/Icefall-G13/g14/review/evidence/runtime/'
        expect(r['url']==root+seed+'.json','runtime link')
        if archive is None:
            continue
        raw=(archive/(seed+'.json')).read_bytes()
        expect(sha256(raw).hexdigest()==r['raw_record_sha256'],seed+' archive digest')
        data=json.loads(raw,object_pairs_hook=unique)
        stage, = [step for step in data['steps'] if step['step']=='six-stage history']
        expect(data['completed'] and not data['rehearsal'] and data['seed']==seed
               and data['start_utc']==r['start_utc'] and all(step['exit']==0 for step in data['steps'])
               and data['browser_check']['loaded']==seed and data['sha256']['stage6']==r['stage6_sha256']
               and data['peak_memory_mib']==int(r['peak_mib'])
               and stage['wall_s']==float(r['history_wall_s'])
               and data['total_wall_s']==float(r['through_browser_wall_s']),seed+' runtime fields')
    if archive is not None:
        print('Independent runtime fields agree with both pinned records.')
    else:
        print('Runtime CSV checked locally. Independent source JSON omitted.')


def verify_pairs():
    notes = load('evidence.json')
    notes.update((g['id'],g) for g in load('gates.json'))
    pairs = [record(F1/(key+'.json')) for key in RUNS]
    medians=compare_junctions()
    def pair(k,vs,decimals=0):
        unit={'R07':'°','R08':'°','R19':'%'}.get(k,'')
        def phrase(i):
            return ' → '.join(f'{v:,.{decimals}f}{unit}' for v in vs[i:i+2])
        expected = phrase(0)+' and '+phrase(2)
        expect(len(vs)==4 and expected in notes[k]['finding'],f'{k} expected {expected}')
    def series(k,path,decimals=0,scale=1):
        values=[]
        for data in pairs:
            for p in path.split('/'):
                data=data[int(p) if isinstance(data,list) else p]
            values.append(data*scale)
        pair(k,values,decimals)
    def terrain(k,file,column,places,**filters):
        samples=table(TERRAIN/file)
        values=[]
        for key in RUNS:
            entry, = [r for r in samples if r['field']==key and all(r[f]==str(v) for f,v in filters.items())]
            values.append(float(entry[column]))
        pair(k,values,places)
    def junction(k,metric,group='all_junctions',cut=60):
        values=[float(medians[(name,str(cut),group,'small_minus_large')][metric]) for name in RUNS]
        pair(k,values,2 if metric=='median_m' else 0)

    # Uplands, ridges and lowlands. All summaries retain the prescribed seed order.
    terrain('4','metrics.csv','summits_lower',0,threshold_m=60,pitch_m=60,blur_m=0)
    terrain('18','metrics.csv','axial_per_km',3,threshold_m=60,pitch_m=60,blur_m=0)
    terrain('15','facets.csv','ridge_per1000',2,radius_m=360,blur_m=0,error_pct=10)
    terrain('R17','interiors.csv','lowland_km2',2,blur_m=0,pitch_m=60)
    series('4','stages/-1/crest_m')
    series('5','maturity/gentle_60/largest_km2',2)
    for k in ('10','140'):
        series(k,'final/flow/qualifying_outlets')
    series('11','stages/-1/supplied_links_by_drop_m/all/length_m',1,.001)
    for k in ('19','167'):
        series(k,'final/mixed/steep/largest_cells')
    series('20','final/mixed/steep/area_km2',2)
    series('28','stages/-1/ice_over_5m_km2',3)
    series('30','final/valleys/0/rise_240_m',1)
    junction('32','median_m')
    junction('33','n')
    junction('33','n','junctions_1to5')
    series('41','final/flow/mapped_heads')
    series('41','final/flow/visible_proxy_below_pond_or_ice')
    for item in pairs:
        expect(item['maturity']['flood_network'][1]['days']==1, 'duty interval')
        expect(item['maturity']['shoreline_history']['previous_year']==-6800, 'coast comparison date')
    for field in ('km2','largest_km2'):
        series('55','maturity/flood_network/1/'+field,3)
    series('57','final/flow/mapped_head_area_min_km2',4)
    for k in ('62','107'):
        series(k,'stages/-1/ordinary_bare_zero_sed_km2',2)
    for k,t in [('64','10'),('65','30')]:
        series(k,'stages/-1/supplied_links_by_drop_m/'+t+'/n')
    series('95','final/grid20/lake_over_1ha')
    series('95','final/grid20/lake_max_km2',4)
    series('166','maturity/grass_20/km2',4)
    for k in ('167','R16'):
        series(k,'final/mixed/gentle/largest_km2',2)
    series('168','maturity/shoreline_history/also_under_final_datum/km2',4)
    series('A03','maturity/grass_20/largest_km2',4)
    series('A09','final/native_bench_proxy_km2',2)
    series('A10','maturity/flood_network/1/with_river_neighbor_km2',3)
    series('M02','final/mixed/final_sea_disagreement_cells')
    series('M03','final/flow/raw_uphill_over_1e_7m')
    series('R02','final/valleys/0/rise_720_m',2)
    series('R02','final/valleys/1/rise_720_m',2)
    limits=record(B1/'controls.json')['reference']['limits']
    items=('median_slope_deg','p90_slope_deg','median_range_33_m','p90_abs_G120_m','median_D8_grade')
    for i,field in enumerate(items,7):
        series(f'R{i:02d}','final/screens/'+field+'/value',3 if i==11 else 2)
        for data in pairs:
            v=data['final']['screens'][field]
            for a,b in [('benchmark','median'),('lo','lo'),('hi','hi')]:
                expect(v[a]==limits[field][b],f'changed screen setting {field} {a}')
            expected='PASS' if v['lo']<=v['value']<=v['hi'] else 'FAIL'
            expect(v['verdict']==expected,f'inconsistent archived verdict {field}')
    series('R12','final/macro_passes')
    junction('R14','median_m')
    junction('R14','median_m','junctions_1to5')
    for field in ('earlier_coast','emergent'):
        series('R19','maturity/shoreline_history/'+field+'_fraction_near_mouth',2,100)
    series('R21','final/valleys/3/n')
    junction('R21','n',cut=400)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path,nargs='?',help='directory with the pinned independent timing JSON files')
    verify_runtime(parser.parse_args().archive)
    verify_pairs()
    print('Selected paired values and archived junctions agree with the supplement.')
    print('These checks cover transcription only. See profiles.py to compare against the full survey arrays.')
