"""Supplemental tied-tributary and zero-export stress. See CHALLENGE.md."""
from pathlib import Path
from math import log1p,sqrt
import argparse
import hashlib
import json
from cases import fixture,digest,frozen
from compare import describe
from reference import solve
import native


def supplemental():
    q = 4.e6
    ks = [1./(2000.*v) for v in (50.,56.,.8)]
    kr = [1./(2000.*v) for v in (3500.,20.,56.)]
    qc = [-q/log1p(-p*.08*120./sqrt(q)) for p in (125.,25.,.1)]
    z = [8.12396,8.11396,8.]
    yield fixture('single','cycle',[1,2,3],z,[800000.,32000.,32000.],
                  [120.]*3,[q,0.,0.],[0.]*3,[.03]*3,ks,kr,qc,25000.)
    def duplicate(a):
        return [a[0]]*2+[a[1]]*2+[a[2]]
    deltas = (0.,2.**-40,-2.**-40,1.e-8,-1.e-8,1.e-4,-1.e-4)
    for i,delta in enumerate(deltas):
        h = duplicate(z)
        h[0] += delta
        half_qc = [v/2. for v in duplicate(qc)[:-1]]+[qc[2]]
        yield fixture(f'twin{i}','twins',[2,3,4,4,5],h,duplicate([4.e5,1.6e4,3.2e4]),
            [120./sqrt(2.)]*4+[120.],[q/2.,q/2.,0.,0.,0.],[0.]*5,
            [.03]*5,duplicate(ks),duplicate(kr),half_qc,25000.)
    for i,scale in enumerate((.0001,.001,.01,.1,1.)):
        def interleave(a,b):
            return [a[0],b,a[1],b,a[2]]
        yield fixture(f'side{i}','side',[2,3,4,4,5],[z[0],9.01,z[1],9.,z[2]],
            interleave([8.e5,3.2e4,3.2e4],18000.*scale),[120.]*5,
            [q,8000.*scale,0.,8000.*scale,0.],[0.,0.,0.,scale,0.],
            [.03,0.,.03,.32,.03],interleave(ks,9.6e-6),interleave(kr,2.e-7),
            interleave(qc,1.e6*scale),25000.)


def reference(cases):
    answers = [solve(x) for x in cases]
    if len(cases)==13:
        assert answers[0]['mask']=='LRL'
        assert answers[1]['mask']=='LLRRL'
        for i,j in enumerate((0,0,1,1,2)):
            assert abs(answers[1]['cut_m'][i]-answers[0]['cut_m'][j])<1.e-12
    return answers


def run(libraries,case=None):
    p = [x for x in frozen('supplement') if not case or case==x['name']]
    if not p:
        raise ValueError('unrecognized tree')
    answers = reference(p)
    builds = []
    for lib in libraries:
        f = native.load(lib)
        entries = []
        for x,y in zip(p,answers):
            for transformed in (False,True):
                obs = native.invoke(f,x,transformed)
                result = native.score(x,y,obs)
                item = dict(case=x['name'],variant='reindexed_shifted' if transformed else 'base',
                            limited='Z' in y['mask'],**result)
                if case:
                    item['inputs'] = x
                    item['observation'] = obs
                entries.append(item)
        builds.append(dict(library=lib.name,sha256=hashlib.sha256(lib.read_bytes()).hexdigest(),
                           summary=describe(entries),calls=entries))
    return dict(panel_sha256=digest(p),solutions=answers,policies=sum(
        a['examined'] for a in answers),builds=builds)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('libraries',nargs='*',type=Path)
    p.add_argument('--case')
    print(json.dumps(run(**vars(p.parse_args())),allow_nan=False,indent=1))

