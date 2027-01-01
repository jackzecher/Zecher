"""Check each ordinary station's annual duration, and split by rows for review."""
from pathlib import Path
import csv,gzip,json,sys,io
import hashlib


def census(path,source=None):
    for seed in [281115,321492]:
        name=str(seed)+'-duration'
        if source:
            path.mkdir(parents=True,exist_ok=True)
            for suffix in ('receivers.csv','coupled.json'):
                filename=f'{seed}-{suffix}'
                (path/filename).write_bytes((source/filename).read_bytes())
            with gzip.open(source/(name+'.csv.gz'),'rb') as f:
                header=next(f)
                data=list(f)
            for j in range(0,len(data),6000):
                (path/f'{name}-{j//6000}.csv.gz').write_bytes(gzip.compress(header+b''.join(data[j:j+6000]),mtime=0))
        book=json.loads((path/f'{seed}-coupled.json').read_text())
        table=[]; digest=hashlib.sha256()
        for i,f in enumerate(sorted(path.glob(name+'-*.csv.gz'))):
            raw=gzip.decompress(f.read_bytes())
            digest.update(raw if i==0 else raw.split(b'\n',1)[1])
            table.extend(csv.DictReader(io.StringIO(raw.decode())))
        if source:
            assert digest.digest()==hashlib.sha256(header+b''.join(data)).digest()
        assert len({int(z['vertex']) for z in table})==len(table)==book['ordinary']
        out=dict(stations=len(table),days=335,raw_csv_sha256=digest.hexdigest(),variants={})
        for k in ('s1','s2','groups','storage','whole','saddle'):
            v=book[k.upper()] if k in ('s1','s2') else book['results'][k]['surface']
            cuts={}
            for q in ('8','30'):
                a=[int(z[k+'_'+q]) for z in table]
                b=[int(z['s2_'+q]) for z in table]
                d=v[str(int(q)/1000)]
                assert 0<=min(a)<=max(a)<=335
                assert sum(a)==d['days'] and a.count(335)==d['always'] and a.count(0)==d['never']
                delta=[u-w for u,w in zip(a,b)]
                cuts[q]=dict(unchanged=delta.count(0),increased=sum(x>0 for x in delta),
                             decreased=sum(x<0 for x in delta),largest_gain=max(delta),largest_loss=min(delta),
                             became_continuous=sum(u==335>w for u,w in zip(a,b)),
                             no_longer_continuous=sum(w==335>u for u,w in zip(a,b)))
            assert all(int(z[k+'_8'])>=int(z[k+'_30']) for z in table)
            out['variants'][k]=cuts
        dest=path/f'{seed}-census.json'
        if source:dest.write_text(json.dumps(out,indent=1)+'\n')
        assert json.loads(dest.read_text())==out
        print(seed,'verified',len(table),out['raw_csv_sha256'])


if __name__=='__main__':census(*map(Path,sys.argv[1:]))

