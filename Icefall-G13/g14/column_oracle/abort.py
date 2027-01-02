"""Force a one-pass budget and verify rejected calls byte for byte."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
from cases import frozen,digest
import native


def sentinel_repeat(func,x,transformed):
    arrays,index = native.buffers(x,transformed)
    for j,key in enumerate(('out','book','hist','age','freq','floodlog')):
        b = arrays[key]
        for i in range(len(b)):
            # Distinct positive binary fractions make silent zeroing observable.
            b[i] = (1+i+32*j)/256.
    keys = [k for k in native.KEYS if k not in native.SCALARS]
    before = {k:bytes(arrays[k]) for k in keys}
    code = int(func(len(index),*(arrays[k] for k in native.KEYS)))
    changed = [k for k in keys if bytes(arrays[k])!=before[k]]
    return dict(code=code,changed=changed)


def run(library):
    root = Path(__file__).resolve().parent/'evidence'
    f = native.load(library)
    result = []
    for name,trees in (('reference',frozen()),('challenge',frozen('supplement'))):
        expected = json.loads((root/(name+'.json')).read_text())
        assert expected['panel_sha256']==digest(trees)
        calls = []
        for tree,truth in zip(trees,expected['solutions']):
            assert tree['name']==truth['name']
            for transform in (False,True):
                record = native.invoke(f,tree,transform)
                checks = native.score(tree,truth,record)
                entry = dict(tree=tree['name'],transformed=transform,**checks)
                if record['code']<0:
                    entry['sentinel'] = sentinel_repeat(f,tree,transform)
                calls.append(entry)
        rejected = [v for v in calls if 'sentinel' in v]
        problems = [v for v in rejected if v['code']!=-1 or v['changed'] or
                    v['sentinel']['code']!=-1 or v['sentinel']['changed']]
        result.append(dict(panel=name,panel_sha256=expected['panel_sha256'],
            counts=dict(Counter(v['status'] for v in calls)),
            sentinel_calls=len(rejected),atomicity_or_code_failures=len(problems),
            calls=calls))
    return dict(library=library.name,sha256=hashlib.sha256(library.read_bytes()).hexdigest(),
                panels=result)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('library',type=Path)
    print(json.dumps(run(**vars(p.parse_args())),allow_nan=False,indent=1))

