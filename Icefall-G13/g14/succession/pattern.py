"""Post hoc audit of bare contrasts on native mesh edges. See PATTERN.md."""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def counts(contrast, thin, thick):
    tied = ((contrast > 0.) & thin) | ((contrast < 0.) & thick)
    mask = np.abs(contrast) >= .50
    return dict(edges=int(contrast.size), jump_50=int(mask.sum()),
                soil_50=int((mask & tied).sum()))


def isolated(field, ids, left, right):
    """All neighbours must count, with every contrast in the same direction."""
    x = field[left]-field[right]
    total = len(field)
    high = np.bincount(np.r_[left[x>=.50], right[x<=-.50]], minlength=total)
    low = np.bincount(np.r_[right[x>=.50], left[x<=-.50]], minlength=total)
    degree = np.bincount(np.r_[left, right], minlength=total)
    return dict(higher=int((ids & (high==degree)).sum()), lower=int((ids & (low==degree)).sum()))


def observe(xy, pointer, adj, height, sed, soil, bare):
    n = len(height)
    degree = np.diff(pointer)
    src = np.repeat(np.arange(n, dtype=np.int32), degree)
    # Keep one orientation and require both native endpoints in the same band.
    band = np.searchsorted([200.,600.,1000.], height, side='right')
    use = (src<adj) & soil[src] & soil[adj] & (band[src]==band[adj])
    i, j = src[use], adj[use]
    del src, use
    out = {}
    for k, name in enumerate(('under200', 'hills', 'mountains', 'high')):
        hit = band[i]==k
        l, r = i[hit], j[hit]
        separation = xy[r]-xy[l]
        distance = np.hypot(*separation.T)
        angle = np.arctan2(separation[:,1], separation[:,0])
        direction = np.floor(angle*4./np.pi+.5).astype(int) % 4
        a, b = sed[l], sed[r]
        thin = (a<=.03) & (b>=.15)
        thick = (b<=.03) & (a>=.15)
        x = bare[l]-bare[r]
        data = counts(x, thin, thick)
        data['median_edge_m'] = float(np.median(distance))
        for p in (25,75):
            mask = np.abs(x)>=.01*p
            data[f'jump_{p}'] = int(mask.sum())
            data[f'soil_{p}'] = int((mask & (((x>0.) & thin) | ((x<0.) & thick))).sum())
        data['azimuth'] = {}
        for index, compass in enumerate(('EW','NE_SW','NS','NW_SE')):
            axis = direction==index
            data['azimuth'][compass] = counts(x[axis], thin[axis], thick[axis])
        assert sum(row['edges'] for row in data['azimuth'].values()) == len(l)
        inner = ((degree>=4) & (band==k) & soil &
                 (np.bincount(np.r_[l,r],minlength=n)==degree))
        data['full_rings'] = int(inner.sum())
        data['v1_singletons'] = isolated(bare, inner, l, r)
        data['soil_only_singletons'] = isolated(np.exp(-np.maximum(0., sed)/.09), inner, l, r)
        out[name] = data
    return out


def test():
    # Four leaf nodes surrounding a bare centre. One tiny edge joins the leaves.
    xy = np.array([[0.,0.], [1.,0.], [0.,1.], [-1.,0.], [0.,-1.]])
    ptr = np.array([0,4,6,8,9,10])
    adj = np.array([1,2,3,4,0,2,0,1,0,0])
    h = np.zeros(5)
    bare = np.array([1.,0.,0.,0.,0.])
    for rev in (False, True):
        x = (1.-bare) if rev else bare
        names = ['higher', 'lower']
        for direction, y in enumerate((x,1.-x)):
            assert isolated(y, np.array([True, False, False, False, False]),
                            np.array([0,0,0,0,1]), np.array([1,2,3,4,2]))[names[int(rev)^direction]]==1
    # Populate all four height bands to exercise endpoint and azimuth handling.
    result = observe(np.tile(xy,(4,1)), np.r_[0,np.tile(np.diff(ptr),4).cumsum()],
                     np.concatenate([adj+5*k for k in range(4)]),
                     np.repeat([0.,200.,600.,1000.],5), np.tile(1.-bare,4),
                     np.ones(20,bool), np.tile(bare,4))
    for item in result.values():
        assert item['edges']==5 and item['jump_50']==item['soil_50']==4
        assert item['azimuth']['EW']['edges']==item['azimuth']['NS']['edges']==2
        assert item['full_rings']==1 and item['v1_singletons']==dict(higher=1,lower=0)


def run(release, root, seed):
    path = root / str(seed)
    stage = release / str(seed) / 'stage6.npz'
    saved = json.loads((path/'primary.json').read_text())
    sha = digest(stage)
    cover = digest(path/'cover.npz')
    if saved['input_sha256'] != sha or saved['cover_sha256'] != cover:
        raise ValueError('changed input')
    with np.load(path/'cover.npz', allow_pickle=False) as z:
        soil, bare = z['soil'].astype(bool), z['bare'].astype(float)
    with np.load(stage, allow_pickle=False) as raw:
        result = observe(raw['xy'], raw['p'], raw['nb'], raw['f_bed'], raw['f_sed'], soil, bare)
    data = dict(seed=seed, input_sha256=sha, cover_sha256=cover,
                code_sha256=digest(Path(__file__)), bands=result)
    (path/'pattern.json').write_text(json.dumps(data, indent=1, allow_nan=False)+'\n')
    print(seed, result['hills'])


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('release', type=Path)
    p.add_argument('root', type=Path)
    p.add_argument('seed', type=int)
    test()
    run(**vars(p.parse_args()))
