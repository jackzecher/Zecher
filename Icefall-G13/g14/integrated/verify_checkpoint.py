"""Check evidence identity across the published development reports, without running a solver."""
import argparse,json,hashlib,math
from pathlib import Path

D=Path(__file__).resolve().parent
def read(f):return json.loads(f.read_text())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()

def verify(version,s):
    folder=D/version
    old=D/('i5' if version=='i6' else 'i6')
    def path(tag=''):return folder/f'{s}{tag}.json'
    def item(tag=''):return read(path(tag))
    a=item()
    assert a['seed']==s and a['model'].lower()==version
    assert len(a['surveys'])==len(a['stages'])==len(a['water'])==6
    for i,(t,m,w) in enumerate(zip(a['stages'],a['surveys'],a['water'],strict=True),1):
        assert t['stage']==m['stage']==w['stage']==i
        assert t['bed_sha256']==m['bed_sha256']==w['bed_sha256']
        assert m['local_annual']==w['closing']['balance']
        assert m['step']==t['step'] and m['seed']==s
    assert t['step']==865 and t['time']==0
    h=t['files']['stage6.npz']
    sites=item('-sites')
    assert a['map']['bed']==sites['bed_sha256']==m['bed_sha256']
    assert len(sites['area'])==len(sites['stratified'])==12
    assert a['map']['n']==t['nodes']
    assert h==a['cover']['input_sha256']==item('-fine')['source']
    for k in ['-valleys','-summits','-bearings','-shore','-banks']:
        q=item(k)
        assert q['terrain']==h and q['seed']==s
    v=item('-valleys')
    bank=item('-banks')
    assert bank['flow']==v['mobile'] and bank['outlet']==a['map']['outlet']
    assert math.isclose(v['basins']['land_m2']*1.e-6,m['nonmarine_km2'],rel_tol=1.e-10)
    assert item('-pair')['support']==item('-shore')['support']
    assert item('-pair')['survey']['original']==a['mixed']
    earlier=read(old/f'{s}.json')['stages'][-1]['files']['stage6.npz']
    assert item('-fine-locations')['terrains']==[earlier,h]
    fixed=item('-fixed')
    assert fixed['earlier']==digest(old/f'{s}-bearings.json')
    assert fixed['later']==digest(path('-bearings'))
    assert len(a['screens'])==5
    for k,g in a['screens'].items():
        assert g['verdict']==('PASS' if g['lo']<=g['value']<=g['hi'] else 'FAIL'),k
    assert a['macro_passes']==sum(b['verdict']=='PASS' for b in a['screens'].values())
    fine=item('-fine')
    out=[]
    for group in ('rank','random'):
        for length in [2,10]:
            u=fine['result'][group][f'p75_{length}m']
            if u['verdict']!='UNVERIFIED':
                assert u['matched']>=2 and len(u['bands'])==u['matched']
                import statistics
                ratio=statistics.median(u['bands'].values())
                assert math.isclose(ratio,u['ratio'],rel_tol=1.e-11)
                assert u['verdict']==('PASS' if .5<=ratio<=2. else 'FAIL')
            out.append(u['verdict'])
    trials={r['number']:r for r in a['trial_history'].values()}
    assert a['mobile']['hydraulic']['iterations']==trials[2]['iterations'] and not trials[2].get('failed')
    if version=='i7':
        work,water=item('-work'),item('-dry')
        process=item('-processes')[0]
        assert work['final']==h
        assert work['steps']==water['steps']==process['steps_sha256']
        assert work['seed']==water['seed']==s==process['seed']
        assert water['calls']==process['count']==865
        assert work['build']==water['build']==digest(folder/'local.json')
        assert water['observer']==digest(D/'dry_census.py')
        assert work['driver']==digest(D/'local_history.py')
        assert work['observer']==digest(D/'local_evidence.py')
        assert len(work['stages'])==6
        for k in ('totals','volumes'):
            for name,value in work['total'][k].items():
                assert math.isclose(sum(b[k][name] for b in work['stages']),value,rel_tol=1.e-11,abs_tol=1.e-12)
        assert sum(work['total']['histogram'].values())==865
        section=item('-course')
        oracle=item('-course-test')
        assert section['terrain']==h==oracle['terrain']
        assert v['mobile']==section['mobile'] and section['outlet']==bank['outlet']
        assert oracle['survey']==digest(path('-course'))
        assert oracle['verification']==digest(D/'verify_course.py')
        assert section['observer']==digest(D/'course.py')
        assert oracle['hits']+oracle['no_crossing']==8*len(section['stations'])
        assert oracle['worst_distance_m']<1.e-6
        exact=item('-area')
        assert exact['mesh']==h and exact['original']==digest(path('-fine'))
        assert exact['center']==fine['result']
        for k,v in exact['methods'].items():assert digest(D/k)==v
    print(version,s,h,a['macro_passes'],out,[(k,x.get('failed','complete')) for k,x in trials.items()])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('version',choices=['i6','i7'])
    p.add_argument('seeds',nargs='+',type=int,choices=[281115,321492])
    a=p.parse_args()
    for s in a.seeds:verify(a.version,s)
