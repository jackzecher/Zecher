"""Compose an offline station browser from a verified course and an unmodified section scene."""
import argparse,json
from pathlib import Path
from audit import digest,SEEDS
from gauge import read
D=Path(__file__).resolve().parent

def extend(src,out,version,s):
    root=D/version
    course=root/f'{s}-course.json'
    r=read(course)
    v=read(root/f'{s}-course-test.json')
    if not (s==r['seed']==v['seed'] and r['model'].lower()==version
            and r['observer']==digest(D/'course.py') and v['survey']==digest(course)
            and v['verification']==digest(D/'verify_course.py')
            and len(r['stations'])==v['stations'] and v['worst_distance_m']<1.e-6
            and v['hits']+v['no_crossing']==8*v['stations']):
        raise ValueError('survey and comparison disagree')
    text=src.read_text()
    key='<script id="index" type="application/json">'
    if text.count(key)!=1:raise ValueError('index')
    meta=json.loads(text.partition(key)[2].partition('</script>')[0])
    if not (meta['seed']==s and meta['id']==meta['section']['id']==r['terrain']==v['terrain']
            and meta['outlet']==r['outlet']):
        raise ValueError('section scene belongs to another history')
    labels=[i['label'] for i in meta['section']['sections']]
    if labels.count('River')!=1:raise ValueError('river preset')
    r.update(preset=labels.index('River'),source=digest(src),survey=digest(course))
    data=json.dumps(r,ensure_ascii=True,allow_nan=False,separators=(',',':'))
    if '<' in data or '>' in data:raise ValueError('unexpected markup in station record')
    def replace(a,b):
        nonlocal text
        if text.count(a)!=1:raise ValueError(a[:60])
        text=text.replace(a,b,1)
    def before(a,b):replace(a,b+'\n'+a)
    before('</style>',(D/'course.css').read_text())
    before('<canvas id="sectionGraph"',(D/'course.html').read_text())
    before('const cut=',(D/'course.js').read_text().replace('__COURSE_RECORD__',data))
    replace('function cutSet(coords,chosen,distance){','function cutSet(coords,chosen,distance,station=-1){')
    before('cutCamera();cutReadout();schedule();return true;','reachShow(chosen,station);')
    before('const x=X(cut.at),y=Y(alongCut','reachLines(g,X,Y,up);')
    before("dl(records)+'<h3>Reading the section", "reachDetails()+")
    replace('function cutEvents(){','function cutEvents(){\n  reachEvents();')
    with out.open('x') as f:f.write(text)
    print(s,version,len(r['stations']),digest(out),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('src',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('version',choices=['i5','i7'])
    p.add_argument('s',type=int,choices=SEEDS)
    extend(**vars(p.parse_args()))
