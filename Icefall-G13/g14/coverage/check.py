#!/usr/bin/env python3
"""Read-only audit. Python 3.10+ standard library. Never imports the engine or writes data."""
from pathlib import Path
from hashlib import sha256
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = 'Icefall-G13/'
SPEC = BASE+'SPEC.md'
CHECK = 'docs/Icefall-G13-Checklist.md'
RESULTS = BASE+'RESULTS.md'
GUIDE = BASE+'README.md'
SOURCES = {
    SPEC: 'cd23c0b1c5baac66be34fef2f0f63f859b3ffa63f51448aad6692cde59f2d1c1',
    CHECK: 'd8c18c98717f38b798f2781132476ca7dafa76e6196a7b323d285cdaf539b64f',
    GUIDE: '064367ab9db53afc968f9b9e7d93e17dd2fad307086251cc31ded220af6ed378',
    RESULTS: '024a464eec6b1d5afdaf669933ae1b6fe6a56d50d85e2e37313247b95a10c5a2',
}
IDS = [str(i) for i in range(1,169)] + [f'A{i:02d}' for i in range(1,17)]
SCALES = {str(i) for i in range(158,166)}
KINDS = ('measurement','proxy','experiment','inspection','none')
COMMENT = {'kind','finding','limit','refs'}
SUPPLEMENT = ('profiles.py','profiles.csv','junctions.csv','profile_sources.csv','runtime.csv')
EVIDENCE_ROOT = ROOT/'Icefall-G13/g14'
METHODS = {BASE+f for f in ('validation/measure.py','validation/maturity.py',
                           'validation/reference/benchmark/evaluate.py','engine/form.py')}


def expect(test, message):
    if not test:
        raise ValueError(message)


def unique(pairs):
    out = {}
    for k,v in pairs:
        expect(k not in out, f'duplicate JSON key {k}')
        out[k] = v
    return out


def load(name):
    return json.loads((HERE/name).read_text(encoding='utf-8'),object_pairs_hook=unique)


def source(name):
    # Normalize checkout CRLF only. All stored source digests are for LF files.
    raw = (ROOT/name).read_bytes().replace(b'\r\n',b'\n')
    expect(sha256(raw).hexdigest()==SOURCES[name],f'frozen G13 source changed {name}')
    return [''] + raw.decode('utf-8').splitlines()


def inventory():
    found = {}
    for i,s in enumerate(source(SPEC)):
        if s.startswith('### '):
            section = s[4:]
        if not re.match(r'^\| (?:\d+|A\d\d) \|',s):
            continue
        k,name,*extra,rule = s[2:-2].split(' | ')
        expect(len(extra)==int(k.startswith('A')) and k not in found, f'inventory structure at {i}')
        found[k] = dict(id=k,group=section,name=name,measure=extra[0] if extra else '',
                        rule=rule,spec_line=i)
    seen = []
    for i,s in enumerate(source(CHECK)):
        if s.startswith('## '):
            section = s[3:]
        if not s.startswith('| **'):
            continue
        m = re.fullmatch(r'\| \*\*(\w+)\*\* · ([^|]+) \| ([^|]+) \| \*\*([^*]+)\*\* · (.+) <br> `(.+)` \|',s)
        expect(m, f'unparsed G13 source line {i}')
        k,name,exp,kind,note,path = m.groups()
        expect(found[k]['name']==name and found[k]['group']==section, f'conflicting row {k}')
        expect((kind=='Review needed')==(k in SCALES), f'scale ID {k}')
        found[k].update(expectation=exp,g13_class=kind,g13_note=note,g13_path=path,check_line=i)
        seen.append(k)
    expect(list(found)==seen==IDS, 'inventory IDs, order or duplicates')
    return list(found.values())


def gates():
    lines = source(SPEC)
    guide = source(GUIDE)
    original = {}
    for i,row in enumerate(source(RESULTS)):
        if re.match(r'^\| [MG]\d\d ',row):
            label,status,text = row[2:-2].split(' | ')
            k = label[:3]
            expect(k not in original, f'duplicate prior gate {k}')
            original[k] = (status,text,i)

    data = []
    def add(k,group,name,a,b=None,*,file=SPEC,rule=None):
        b = b or a
        src = lines if file==SPEC else guide
        if rule is None:
            rule = '\n'.join(src[a:b+1])
        status,note,pos = original.pop(k, ('','',0))
        data.append(dict(id=k,group=group,name=name,source=file,rule=rule,
                         spec_line=a,spec_end=b,result_line=pos,g13_status=status,g13_note=note))

    add('ORIGIN','Scope','Starting point',15)
    add('BRIEF','Scope','Initial reporting and authorization',17,19)
    add('BUILD','Scope','Integrated deliverable',21)
    add('PHYSICS','Scope','Mechanisms and references',37,41)
    add('QUALITY','Scope','Physical and visual standards',45,51)
    add('TIME','Scope','Formation time',5,file=GUIDE)
    add('COVER','Scope','Sample coverage',71)
    add('LOCK','Scope','Approval and thresholds',63,65)
    add('RELEASE','Scope','Release decision',57,61)
    for i in (*range(77,88),*range(95,102)):
        k,metric,fail = lines[i][2:-2].split(' | ')
        name = metric.split('**')[1].rstrip('.')
        expect(k in original,f'no G13 gate {k}')
        end = {'M04':89,'G07':103}.get(k,i)
        desc = metric + '\n\nFAIL trigger\n\n' + fail
        if end!=i:
            desc += '\n\n' + lines[end]
        add(k,'Integrity' if k.startswith('M') else 'Generator',name,i,end,rule=desc)
    expect(not original, 'unmatched G13 gate')
    for i in range(109,115):
        name,metric = lines[i][2:-2].split(' | ')
        add('L%02d'%(i-108),'Definitions',name,i,rule=metric)
    for i in range(124,130):
        add('P%02d'%(i-123),'Population',lines[i].split('**')[1].rstrip('.'),i)
    add('P07','Population','Equivalence and uncertainty',133,141)
    add('P08','Population','Occurrence and abundance',220,222)
    add('SCALE','Inspection','Registered magnifications',224)
    checks = [
        ('Fixed development and evaluation series',164),('Rise on both shoulders',165),
        ('Three ranked areas',166),('Free flight and repeat contact',167),
        ('Controls for new processes',168),('Mountain reference protocol',174),
        ('Median slope',176),('Upper slope',177),('Local relief',178),
        ('High-frequency relief',179),('Raw D8 grade',180),
        ('Comparison bands',182),('Fine relief at 2 m and 10 m',186),
        ('Valley and confluence sections',190),('Limits of observations',194),
        ('Mixed lowland and steep ground',202),('Mainland cross-check',204),
        ('Grass, benches and marine sediment',206),('Shore and outlet migration',210),
        ('Separate decisions per wet island',214),('Elevated sectors',216)]
    for j,(name,i) in enumerate(checks,1):
        add(f'R{j:02d}','Original tests',name,i)
    add('RECORD','Evidence','Reproduction and verdicts',501,512)
    expect(len({d['id'] for d in data})==len(data) and not ({d['id'] for d in data}&set(IDS)),
           'gate identity')
    return data


def historical(rows):
    """Verify source locations in prose citations without reinterpreting the prose."""
    filenames = set()
    for item in rows:
        paths = re.findall(r'(?<!\S)[-a-zA-Z0-9/*._]+\.(?:py|cpp|hpp|glsl|frag|csv|json|md|js)(?=[ ,]|$)', item['g13_path'])
        expect(paths,f"no file in G13 citation for {item['id']}")
        filenames.update(paths)
    for path in sorted(filenames):
        parts = ('281115','321492') if '*' in path else ('',)
        for seed in parts:
            f = ROOT / BASE / path.replace('*',seed)
            expect(f.is_relative_to(ROOT/BASE) and '..' not in f.parts
                   and f.is_file() and f.resolve()==f, f"missing G13 citation {f}")


def reference(ref):
    m = re.fullmatch(r'(Icefall-G13/[a-zA-Z0-9_./-]+)(?:#L([1-9]\d*)(?:-L([1-9]\d*))?)?', ref)
    expect(m,f'invalid citation {ref}')
    name,lo,hi = m.groups()
    path = ROOT/name
    expect(path.suffix in ('.md','.json','.py','.csv') and '..' not in path.parts
           and name==path.relative_to(ROOT).as_posix()
           and (path.is_relative_to(EVIDENCE_ROOT) or name in METHODS)
           and (not path.is_relative_to(HERE) or path.relative_to(HERE).as_posix() in SUPPLEMENT)
           and path.is_file() and path.resolve()==path,
           f'missing or unsafe evidence {ref}')
    raw = path.read_bytes().replace(b'\r\n',b'\n')
    if lo:
        a,b = int(lo),int(hi or lo)
        rows = raw.split(b'\n')
        if rows[-1]==b'':
            rows.pop()
        expect(1<=a<=b<=len(rows), f'invalid citation range {ref}')
        raw = b'\n'.join(rows[a-1:b])
    expect(raw.strip(), f'empty evidence {ref}')
    return sha256(raw).hexdigest()


def check_note(k,row):
    expect(set(row)==COMMENT,f'fields changed {k}')
    kind,refs = row['kind'],row['refs']
    expect(kind in KINDS and isinstance(refs,list) and len(set(refs))==len(refs),f'tag or links {k}')
    for field in ('finding','limit'):
        expect(isinstance(row[field],str) and row[field].strip()==row[field],f'invalid {field} for {k}')
    expect(row['limit'] and ((kind=='none' and not refs and not row['finding']) or
           (kind!='none' and refs and row['finding'])),f'evidence and scope inconsistent {k}')
    expect(not refs or any(ref.startswith(BASE+'g14/') for ref in refs),
           f'G13 method alone cannot document a new finding {k}')
    return refs


def audit():
    roster = inventory()
    expect(load('inventory.json')==roster,'G13 classification, source text, row or line drift')
    historical(roster)
    new = load('evidence.json')
    expect(list(new)==IDS, 'unmapped inventory ID or duplicate')
    spec,observed = gates(),load('gates.json')
    expect(len(spec)==len(observed),'incomplete gate roster')
    refs = set()
    for k,d in new.items():
        refs.update(check_note(k,d))
    for a,b in zip(spec,observed):
        k = a['id']
        expect(a=={x:y for x,y in b.items() if x not in COMMENT},f'gate or baseline drift {k}')
        refs.update(check_note(k,{x:b[x] for x in COMMENT}))
    return dict(frozen=SOURCES,links={r:reference(r) for r in sorted(refs)},
                files={n:sha256((HERE/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
                       for n in ('inventory.json','evidence.json','gates.json',*SUPPLEMENT)})


if __name__=='__main__':
    expected = load('manifest.json')
    checked = audit()
    expect(expected==checked, 'archived data or linked evidence changed. Inspect before updating any digest')
    print('Verified source text, IDs, classifications, gate records, reference paths and excerpt digests.')
    print('This check does not certify the findings, simulation or any acceptance test.')
