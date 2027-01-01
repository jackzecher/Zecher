"""One-sided variations at first mutual contact and the saturation clamp."""
from argparse import ArgumentParser
from pathlib import Path
import json
from cases import D,ONE,ZERO,OUT,HERE,sha,table,actual
from moments import State,direct,hold,stores

DELTAS=(D('1e-6'),D('1e-9'),D('1e-12'))


def row(label,amounts,s,amount,delta,saturated):
    limit=ONE if saturated else ONE-s.f[3]
    def sample(t):
        f=(min(ONE,t),*s.f[1:])
        new=hold(s.z,f,s.area,amount) if amounts else State(s.h,s.z,f,s.area)
        result=direct(new,'primary')
        result['width']=min(ONE,f[0]+f[3])
        return result
    a=sample(limit-delta)
    p=sample(limit)
    b=sample(limit+delta)
    record=dict(case=label,test='saturation' if saturated else 'first_contact',
                constant='water' if amounts else 'depth',delta=delta,threshold=limit)
    for k in ['volume','potential','width']:
        first=(p[k]-a[k])/delta
        last=(b[k]-p[k])/delta
        record.update({k+'_left':first,k+'_right':last,k+'_jump':last-first})
    return record


def run(folder):
    if (folder/'contact.json').exists():
        raise FileExistsError('choose a fresh folder')
    history,_,_=actual()
    records=[]
    s=State((D('.35'),D('.05'),ZERO),(ZERO,D('.2'),D('1.6')),
            (D('.5'),D('.25'),D('.75'),D('.5'),ZERO,ZERO))
    for d in DELTAS:
        for fixed in [False,True]:
            records.append(row('synthetic',fixed,s,stores(s),d,False))
        for key in ['25','50']:
            p,water,_=history[key,0]
            records.extend(row(key,True,p,water,d,flag) for flag in (False,True))
    path=folder/'contact.csv.gz'
    table(path,records)
    info=dict(study=sha(folder/'study.json'),source={n:sha(HERE/n) for n in ['contact_test.py','CONTACT.md']},
              outputs={path.name:sha(path)},count=len(records))
    (folder/'contact.json').write_text(json.dumps(info,indent=1)+'\n')
    for item in records[-6:]:
        print(item['case'],item['test'],item['constant'],
              *(f"{item[k]:.11g}" for k in ['volume_jump','potential_left','potential_right','width_jump']))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,default=OUT)
    run(p.parse_args().evidence)
