"""Make a complete development index directly from the saved per-island accounts."""
import json,argparse,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
OLD=D.parent/'coverage'
SEEDS=[281115,321492]
SCALES=set(map(str,range(158,166)))

def read(f):
    return json.loads(f.read_text())

def amount(count,base):
    if count<0 or count>base:raise ArithmeticError('bad denominator')
    if base==0:return 'unavailable'
    return f'{count:,} / {base:,}'

def view(s):
    path=D/'i4'
    a,y,t,g,c=[read(path/f'{s}{suffix}.json') for suffix in ['','-year','-tributaries','-spatial','-clearance']]
    main=a['stages'][-1]['files']['stage6.npz']
    year=y['annual']
    if not main==year['start']['input']==t['bed']==g['terrain']==c['terrain']==a['cover']['input_sha256']:
        raise ValueError('mixed terrain')
    if not t['ledger']==g['ledger']==year['ledger'] or year['archive_days']!=[730,1094] or year['sample']['days']!=365:
        raise ValueError('mixed water years')
    if c['survey']!=hashlib.sha256((path/f'{s}-tributaries.json').read_bytes()).hexdigest():
        raise ValueError('mixed opportunities')
    links=t['flow']['8']
    h=t['pools']['hectare']
    water=t['pools']['all']
    basins=water['counts']
    p=h['counts']
    v=a['cover']['experiments']['mobile_wind']
    chance=c['full']
    if not (links['reaches']==g['winding']['reaches'] and
            abs(links['length_km']-g['winding']['length_km'])<1.e-7 and
            basins['ever_empty']['n']==year['pools']['ever_empty'] and
            basins['continuous_spill']['n']==year['pools']['always_overflowing'] and
            t['year']['exposed']==year['exposed_gauges']['n'] and
            chance['stations']==year['exposed_gauges']['all_days'][2] and
            t['relief']['all_days_and_drop']==chance['drop60'] and
            year['exposed_gauges']['all_days'][0]+t['year']['zero']==t['year']['exposed']):
        raise ValueError('observers disagree')
    w=g['winding']['150']
    rows={}
    def put(k,value,measure,limit,src=''):
        if str(k) in rows:raise ValueError(k)
        rows[str(k)]=[value,measure,limit,f'i4/{s}{src}.json']
    def stream(k,value,measure,limit):put(k,value,measure,limit,'-tributaries')
    def space(k,value,measure,limit):put(k,value,measure,limit,'-spatial')
    peaks=read(path/f'{s}-summits.json')
    if main!=peaks['terrain']:raise ValueError('mixed summit survey')
    result=peaks['results']['central']
    vly=read(path/f'{s}-valleys.json')
    carry=read(path/f'{s}-carry.json')
    pair=read(path/f'{s}-pair.json')
    if (not main==vly['terrain']==carry['terrain'] or carry['source_ledger']!=t['ledger']
       or vly['peaks']!=hashlib.sha256((path/f'{s}-summits.json').read_bytes()).hexdigest()
       or pair['survey']['original']!=a['mixed']):
        raise ValueError('valley or water inputs')
    cols=vly['saddles']
    catch=vly['basins']['marine_exits']
    rain=vly['climate']
    drier,wetter=(rain[key]['all'] for key in ('drier','wetter'))
    if (catch['0.0']['n']!=t['mouths'] or cols['peaks']!=result['n'] or
        vly['basins']['nested']['8']['0.0']['n']!=links['junctions'] or
        rain['all']['all']['channels']['8']['edges']!=links['edges'] or
        carry['years']['3']['full']['mixed']!=basins['fills_and_empties']['n']):
        raise ValueError('cross-check')
    def valley(k,value,measure,limit):put(k,value,measure,limit,'-valleys')
    valley(3,amount(cols['ordinary'],cols['cols']),'Key cols with two lower and two upper arcs','[Summit group joins](VALLEYS.md). No range classification')
    valley(6,f"{drier['loose_m']:.2f} · {wetter['loose_m']:.2f} m",'Mean loose depth, drier and wetter quarters','Unequal elevations and slopes')
    valley(10,f"{catch['1.0']['n']} · {vly['basins']['nested']['8']['1.0']['n']}",'Outlet and nested catchments ≥1 km²','Nested at exposed 8 L/s junctions. Areas overlap')
    valley(11,f"{drier['channels']['8']['km_per_km2']:.2f} · {wetter['channels']['8']['km_per_km2']:.2f}",'Channel density in drier and wetter quarters, km/km²','Annual, area-weighted rainfall quarters, including ties')
    valley(16,amount(cols['counts']['8_50']['distinct'],cols['eligible']),'Exposed major cols descending 50 m to two separate streams','[Paired descent](VALLEYS.md) before any interruption')
    valley(25,f"{vly['scars']['zero']['m2']/1.e4:.2f} · {vly['scars']['older']['2000']['m2']/1.e4:.2f} ha",'Deep failures in last step and earlier within 2,000 years','Last failure clock. No scarp visibility test')
    put(4,f"{result['n']} peaks · {result['range_m']:.1f} m span",'Summits with ≥150 m prominence','[Scottish catalogue](PROMINENCE.md) and [larger survey](REFERENCE.md). No full setting match','-summits')
    shore=read(path/f'{s}-shore.json')
    if (shore['terrain']!=main or shore['support']!=pair['support'] or
        shore['coast']['all_profiles_complete']!=shore['coast']['n']):
        raise ValueError('shoreline inputs')
    cst=shore['coast']
    outline=shore['form'][0]
    curve=cst['turns']['250']
    def coast(k,value,measure,limit):put(k,value,measure,limit,'-shore')
    coast(1,f"{100*outline['half_loss']:.1f}% · {100*outline['reflected_loss']:.1f}%",'Land lost on half-turn and best reflection','[60 m outline](SHORELINES.md). Discrete axes')
    coast(5,f"{cst['low20']['km']:.2f} / {cst['land_km']:.2f} km",'Frontage remaining below or at 20 m through 100 m inland','[Broad lowland survey](README.md#how-much-gentle-ground-is-connected) is separate. No slope requirement here')
    coast(9,f"{curve['recess']['km']:.2f} km",'Concave coast with four or more restricted directions','Geometric shelter only. No inlet depth test')
    coast(125,f"{cst['steep30']['km']:.2f} km",'Coast rising over 45° continuously for 30 m vertically','Native normal. No sheer face demonstrated')
    coast(127,amount(curve['convex']['thin_segments'],curve['convex']['segments']),'Sharp convex runs with at least half thin cover','250 m arc in both directions. No size classification')
    coast(128,amount(curve['recess']['thin_segments'],curve['recess']['segments']),'Restricted recesses with at least half thin cover','No proof of bedrock control or storm protection')
    offshore=cst['probes']['100']['marine']
    coast(144,amount(offshore['steep']['samples'],offshore['complete']),'Marine profiles descending 100 m by 100 m offshore','Uninterrupted sampled normals only')
    coast('A07',amount(cst['straight_open']['samples'],cst['n']),'Open, moderate shoreline sites','[Geometric filter](SHORELINES.md) cannot exclude every landmark')
    space(8,f"{g['coast']['exposed']-1}",'Exposed nonmarine components beyond largest','Includes tiny fragments. No reef or peninsula identification')
    space(12,f"{g['remote']['first'][0]['km2']:.2f} km²" if g['remote']['first'] else '0','Largest exposed patch over 1.5 km from a 500 L/s annual link','Lumped areas. Distance can cross water')
    put(19,f"{a['mixed']['steep']['largest_km2']:.3f} km²",'Largest 60 m steep patch','No exposed face or break in grade inferred')
    stream(41,f"{links['sources']:,}",'Starts in exposed annual stream network','A break at a pool restarts the count')
    stream(42,f"{links['junctions']:,} · {max(map(int,links['by_order']),default=0)}",'Junctions and maximum Strahler order','Single-receiver paths force branching')
    stream(43,amount(links['simultaneous_junctions'],links['junctions']),'Junctions simultaneously supplied at least once','Two inputs and one output at the cutoff')
    stream(48,amount(p['simultaneous8']['n'],h['n']),'Large basins with co-occurring mapped inflow and spill','No in-lake parcel tracking')
    stream(49,amount(links['annual_with_zero_day'],links['edges']),'Annual links with a zero day','A routed zero does not prove a dry bed')
    put(65,amount(chance['enough_head'],chance['measured']),'Supplied sites with enough ideal low-flow head',f"{chance['stations']-chance['measured']} unresolved approaches. No verified flight",'-clearance')
    def median(k):
        return f"{w[k]['ratio']['median']:.3f}" if w[k]['n'] else 'unavailable'
    space(68,median('thin')+' · '+median('other'),'Median path / chord, thin cover and other reaches ≥150 m','Thin cover is under 5 cm on over half the length')
    stream(74,amount(links['year_round_junctions'],links['junctions']),'Junctions simultaneously supplied on every date','Repeated observations of the same network')
    space(75,f"{g['winding']['marsh_km']:.2f} km",'Low-gradient stream length in potential wet cover','Potential habitat only')
    stream(96,amount(h['active_pairs'],h['paired_destinations']),'Direct large-basin pairs with a positive transfer','Sill routing. Each source has one downstream route')
    space(99,amount(g['pools']['rings']['basins'],water['n']),'Basins enclosing a peak above annual high water','Wet ring at annual low water. Native vertices only')
    space(100,amount(g['pools']['varying'],g['pools']['any_rock']),'Thin-cover vertices crossing the waterline','Inside spill footprints. No resolved rock shape')
    stream(101,amount(p['multi8']['n'],h['n']),'Large basins with multiple simultaneous incoming links','Adjacent inputs may enter the same physical mouth')
    stream(102,amount(basins['any_spill']['n'],water['n']),'Basins with actual release at modeled sill','One sill per basin by model design')
    put(105,amount(carry['across_three_years']['full']['mixed_each_year'],water['n']),'Basins with both dry and wet dates in each of years 3–5','[Repeated changes](CARRY.md) on the same map. Seasonality unverified','-carry')
    stream(140,amount(t['outlet30'],t['mouths']),'Terrestrial exits carrying ≥30 L/s annual mean','Edges are not independent river systems')
    put(166,f"{100*v['grass20']['largest_km2']:.2f} ha",'Largest patch of lowland grass at 20 m','Potential grass ≥50%, eight neighbors')
    close=pair['survey']['any_pair']
    put(167,f"{close['plan_m']:.0f} m · {close['dry_route']['length_m']:.0f} m",'Nearest qualifying gentle and steep ground, plan and terrain path','[60 m survey](PAIRING.md). No cliff contact or access proof','-pair')
    put('A03',f"{100*v['grass20']['largest_four_neighbor_km2']:.2f} ha",'Largest lowland grass patch with four neighbors','Stricter contact only. No access survey')
    put('A04',f"{100*v['fractions']['forest']:.1f}% · {100*v['fractions']['shrub']:.1f}%",'Potential forest and shrub shares in gentle lowlands','No shadow validation')
    put('A11',f"{a['mobile']['hydraulic']['exports_m3yr']['land_seepage']/1.e6:.2f} million m³",'Annual modeled land seepage','Does not locate distinct springs or losing reaches')
    banks=read(D/'i6'/f'{s}-banks.json')
    mesh=read(D/'i6'/f'{s}.json')
    if banks['seed']!=s or banks['terrain']!=mesh['stages'][-1]['files']['stage6.npz']:
        raise ValueError('wrong layered history')
    if banks['observer']!=hashlib.sha256((D/'banks.py').read_bytes()).hexdigest():
        raise ValueError('wrong opposite-bank rule')
    q=banks['adjacent']
    if '21' in rows:raise ValueError('duplicate bank measurement')
    rows['21']=[amount(q['at_least_one'],q['both']),
        'I6 bank stations sharing a crystalline unit with adjacent support on each side',
        '[Station rules](BANKS.md). Shared material does not establish visible bands. Both I6 histories failed river work',
        f'i6/{s}-banks.json']
    src=D/'i5'/f'{s}-course.json'
    course=read(src)
    check=read(src.with_name(f'{s}-course-test.json'))
    sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    root=read(D/'i5'/f'{s}.json')
    result=course['summary']
    if (not s==course['seed']==check['seed'] or course['model']!='I5'
        or not course['terrain']==check['terrain']==root['stages'][-1]['files']['stage6.npz']
        or sha(src)!=check['survey'] or course['observer']!=sha(D/'course.py')
        or check['verification']!=sha(D/'verify_course.py')
        or not check['stations']==result['n']==len(course['stations'])
        or check['hits']+check['no_crossing']!=8*check['stations']
        or check['water']!=result['water'] or check['worst_distance_m']>1.e-6):
        raise ValueError('course or independent check mismatch')
    def river(k,value,what,note):
        if str(k) in rows:raise ValueError('duplicate river measurement')
        rows[str(k)]=[value,what,'[Cross sections](COURSE.md). '+note,f'i5/{s}-course.json']
    for k,group,level in [(29,'over5','>5'),(30,'at_most5','≤5')]:
        shape=result['shape'][group]
        value=f"{shape['median_ratio']:.3f} ({shape['n']} stations)" if shape['n'] else 'No eligible station'
        river(k,value,f'Median width at +20 m / width at +80 m, peak ice {level} m',
              'Shape proxy only. Ice exposure cannot identify the agent')
    z=result['all_widths']
    if len(z['pairs'])!=z['wider']+z['narrower']+z['same']:raise ValueError('unpaired widths')
    river(34,f"{z['wider']} · {z['narrower']} · {z['same']}",'Consecutive sections wider · narrower · within 1 m upstream',
          'Width 40 m above the route. Does not measure a flat floor directly')
    river(40,amount(result['water'],result['n']),'Route stations with ≥5 cm standing water',
          'Current inland storage only. No history of drowning inferred')
    return rows

def render():
    records=read(OLD/'inventory.json')
    history=read(OLD/'evidence.json')
    keys=[v['id'] for v in records]
    expected=list(map(str,range(1,169)))+[f'A{i:02}' for i in range(1,17)]
    if keys!=expected or set(history)!=set(keys):raise ValueError('inventory')
    a,b=map(view,SEEDS)
    if set(a)!=set(b) or not set(a)<=set(keys)-SCALES:raise ValueError('row alignment')
    new=[i for i in a if history[i]['kind']=='none']
    blank=[i for i in keys if i not in SCALES and history[i]['kind']=='none']
    result=['# Island Skeleton · Development observations',
       '',
       f'The [original 39 paired observations](FEATURES.md), [opposite-bank survey](BANKS.md) and [river cross sections](COURSE.md) together cover **{len(a)} of 176 geographic rows**, including {len(new)} of the {len(blank)} for which the [earlier G14 inventory](../coverage/README.md) recorded no new evidence. Each value below links to its raw report. ID 21 uses I6 and IDs 29, 30, 34 and 40 use I5. The other 39 entries use I4. Each new observation is counted once, regardless of repeat histories or the number of sites. No acceptance grade follows.',
       '',
       '**No verified generator probabilities for the 176 rows.** [Real-island reference](REFERENCE.md) at 60 m found peaks at different heights on 189/220, the mixed terrain proxy on 129/220, and both on 124/220. Another 29 outlines remain unresolved. The separate [Scottish catalogue](PROMINENCE.md) overlaps this sample. Both development islands were reused across experiments. The [six-draw pilot](PILOT.md) excludes them and separately estimates ten outcomes across nine inventory IDs, including a joint proxy. Its [maps and measurement rules](p1/MAPS.md) distinguish occurrence from validation. No fully matched population, complete detection audit or simultaneous equivalence test has been completed. A fraction below describes specific settings on one map. A missing test has no numerical value. Neither a positive proxy nor a measured zero establishes how often the requested feature occurs in nature.',
       '',
       'Read the first number of a fraction as cases meeting the stated observation and the second as eligible cases. The exposed stream map uses 8 L/s annual mean unless marked otherwise. A junction needs at least two incoming and one outgoing mapped links. Daily supply uses the same threshold for each arm. Large basins have at least one hectare of horizontal area at spill. Daily observations use the full-start third year, with 365 dates, except the explicit three-year repeat for seasonal ponds. See the [initial-state test](WATER_YEAR.md) before extrapolating.',
       '',
       '## Both islands by original ID',
       '',
       '| ID | Required feature | Observation | 281115 | 321492 | Scope and limits |',
       '|---|---|---|---:|---:|---|']
    def title(row):
        return f"[{row['id']}](../../SPEC.md#L{row['spec_line']}) | {row['name']}"
    for row in records:
        k=row['id']
        if k not in a:continue
        x,y=a[k],b[k]
        if x[1]!=y[1]:raise ValueError('measurement mismatch')
        note=x[2] if x[2]==y[2] else f'{x[2]} · {y[2]}'
        result.append(f'| {title(row)} | {x[1]} | [{x[0]}]({x[3]}) | [{y[0]}]({y[3]}) | {note} |')
    result.extend(['','The earlier G14 inventory had no new evidence for IDs '+', '.join(new)+'.',
       '',
       '**Initial water matters.** In year three the largest 281115 lake spills on all 365 dates when initialized full and on none when initialized empty. [Years four and five](CARRY.md) test how long this difference lasts. The number of exposed stations meeting 30 L/s on every date changes from 2,413 to 2,344. See the [paired full and empty series](i4/281115-year.json) and [opportunity checks](i4/281115-clearance.json) before interpreting any full-start value.',
       '','## Remaining geographic rows','',
       'This survey makes no new numerical observation for the rows below. The last column preserves the earlier evidence type for lookup. Earlier trials use different models or supports and are kept out of the paired counts.',
       '','| ID | Required feature | Earlier evidence |','|---|---|---|'])
    for row in records:
        k=row['id']
        if k not in a and k not in SCALES:
            result.append(f"| {title(row)} | {history[k]['kind']} |")
    result.extend(['','## Eight separate inspection tests','',
         'Neither navigability nor magnification certifies a scale. See the [field tests](FIELD.md), [fine failures](i4/README.md) and [local disturbance geometry](THROW.md). Original criteria apply at every site.',
         '','| ID | Required inspection |','|---|---|'])
    for row in records:
        if row['id'] in SCALES:result.append(f"| {title(row)} |")
    if sum(line.startswith('| [') for line in result)!=184:raise ValueError('missing row')
    return '\n'.join(result)+'\n'

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    target=parser.parse_args().out
    text=render()
    if target.exists():
        if text.encode()!=target.read_bytes():raise ValueError('index changed')
    else:
        with target.open('x') as f:f.write(text)
