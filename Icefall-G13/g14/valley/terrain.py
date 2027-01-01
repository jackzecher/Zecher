"""Load the matching, immutable native state and expose the triangular operators."""
from pathlib import Path
from types import SimpleNamespace as NS
import ctypes as ct
import hashlib
import json
import os
import subprocess
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT = ROOT / 'runs/g14-valley'
YEAR = 31560000.
SEEDS = (281115, 321492)


def digest(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def compile_library(name, work):
    work.mkdir(exist_ok=True, parents=True)
    src = HERE / f'{name}.cpp'
    so = work / (name + '-' + digest(src)[:16] + '.so')
    if not so.exists():
        tmp = so.with_suffix('.' + str(os.getpid()) + '.tmp')
        subprocess.run(['g++', '-Wall', '-Wextra', '-std=c++17', '-O3', '-fno-fast-math',
                        '-ffp-contract=off', '-shared', '-fPIC', '-o', tmp, src], check=True)
        tmp.replace(so)
    return ct.CDLL(str(so.resolve()))


def ptr(a):
    if not a.flags.c_contiguous or not a.flags.aligned:
        raise ValueError('native array layout')
    return ct.c_void_p(a.ctypes.data)


def check_array(a, typ, shape):
    a = np.ascontiguousarray(a, dtype=typ)
    if a.shape != shape or not np.isfinite(a).all():
        raise ValueError('array shape or contents')
    return a


class Terrain:
    def __init__(self, xy, z, tri, rec, dry, work=DEFAULT):
        n, m = len(xy), len(tri)
        self.xy = check_array(xy, 'f8', (n, 2))
        self.z = check_array(z, 'f8', (n,))
        self.tri = check_array(tri, 'i4', (m, 3))
        self.rec = check_array(rec, 'i4', (n,))
        self.dry = check_array(dry, 'u1', (n,))
        self.lib = compile_library('rays', work)
        self.lib.ray_error.restype = ct.c_char_p
        self.lib.release_map.restype = None
        self.p = ct.c_void_p()
        self.call('make_map', n, m, ptr(self.xy), ptr(self.z), ptr(self.tri),
                  ptr(self.rec), ptr(self.dry), ct.byref(self.p))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.lib.release_map(self.p)
        self.p = None

    def call(self, name, *args):
        status = getattr(self.lib, name)(*args)
        if status < 0:
            raise ArithmeticError(name + ' ' + self.lib.ray_error().decode())
        return status

    def walk(self):
        n = len(self.z)
        child = np.empty((n, 5), dtype='i4')
        table = np.empty((n, 3))
        self.call('graph', self.p, ptr(child), ptr(table))
        to, left, right, mode, count = (v.copy() for v in child.T)
        wa, length, across = (v.copy() for v in table.T)
        return NS(to=to, left=left, right=right, wa=wa, mode=mode, count=count,
                  length=length, across=across)

    def path(self, i, planes):
        """Each row contains start xyz, end xyz, native face id and an interior flag."""
        nl = 32
        while True:
            out = np.empty((nl, 8))
            k = self.call('path', self.p, int(i), int(planes), nl, ptr(out))
            if k <= nl:
                return out[:k]
            nl = k

    def profiles(self, source, fractions, radii, planes):
        n = len(source)
        i = check_array(source, 'i4', (n,))
        f = check_array(fractions, 'f8', (n,))
        k = radii.shape[1]
        radius = check_array(radii, 'f8', (n, k))
        pos = np.empty((n, 4))
        ray = np.empty((n, k, 2, 4))
        self.call('sections', self.p, n, int(planes), ptr(i), ptr(f),
                  ptr(radius), k, ptr(pos), ptr(ray))
        return NS(pos=pos, end=ray[..., 0], high=ray[..., 1], grade=ray[..., 2],
                  breaks=ray[..., 3])

    def route(self, order, ocean, local, a, b=None, wa=None):
        n = len(order)
        a = check_array(a, 'i4', (n,))
        b = a if b is None else check_array(b, 'i4', (n,))
        w = np.ones(n) if wa is None else check_array(wa, 'f8', (n,))
        order = check_array(order, 'i4', (n,))
        sea = check_array(ocean, 'u1', (n,))
        src = check_array(local, 'f8', (n, 2))
        flow = np.empty_like(src)
        owner = np.empty(n, dtype='i4')
        self.call('accumulate', n, ptr(order), ptr(a), ptr(b), ptr(w), ptr(sea),
                  ptr(src), ptr(flow), ptr(owner))
        return NS(flow=flow, owner=owner, a=a, b=b, w=w)

    def ownership(self, order, r, old):
        n = len(order)
        count = np.empty(n, dtype='i4')
        home = np.empty(n)
        self.call('fidelity', n, ptr(order), ptr(r.a), ptr(r.b), ptr(r.w),
                  ptr(old), ptr(r.owner), ptr(home), ptr(count))
        return home, count


def state(root, seed):
    if seed not in SEEDS:
        raise ValueError('only the two development islands')
    file = root / str(seed) / 'stage6.npz'
    with np.load(file, allow_pickle=False) as f:
        if int(f['seed']) != seed or f['t'] != 0:
            raise ValueError('wrong snapshot')
        o = NS(**{k: f[k] for k in ('xy', 'tri', 'area')},
               **{k[2:]: f[k] for k in ('f_bed', 'f_sed', 'l_rec', 'l_ord', 'l_ocean', 'l_mode',
                                         'l_Q', 'l_run', 'l_w')})
    o.seed = seed
    o.sha256 = digest(file)
    o.ocean = o.ocean.astype(bool)
    o.dry = (~o.ocean) & (o.mode == 0) & (o.bed == o.w)
    o.N = len(o.xy)
    if (o.sed < 0).any() or (o.area <= 0).any() or (o.run < 0).any():
        raise ValueError('negative supplied store or invalid area')
    if not np.all(np.diff(o.w[o.ord]) >= 0):
        raise ValueError('nonmonotone receiver order')
    q = o.run * o.area * (~o.ocean)
    o.local = np.c_[q, 1.e-4*q*o.sed/(.25+o.sed)]
    return o


def packed(path, o):
    """Recover mapped ordinary edges. Check every other exported link too."""
    sys.path.insert(0, str(ROOT / 'connected'))
    from convey import unpack
    from scipy.spatial import cKDTree
    hd, body, A = unpack(path)
    del body
    idx = np.concatenate([np.arange(a, b-1, 2) for a, b, _ in hd['rivers']])
    if len(idx)*2 != sum(b-a-1 for a, b, _ in hd['rivers']):
        raise ValueError('knot order')
    both = np.r_[idx, idx+2]
    points = np.c_[A['rx'][both], A['ry'][both]] + hd['origin']
    dist, nodes = cKDTree(o.xy).query(points, workers=1)
    i, j = np.split(nodes, 2)
    expected = (~o.ocean) & (o.mode != 1) & (o.Q >= .008*YEAR)
    if dist.max() > .005 or not np.array_equal(np.sort(i), np.flatnonzero(expected)):
        raise ValueError('untied viewer')
    np.testing.assert_array_equal(j, o.rec[i])
    for k in (idx, idx+1):
        np.testing.assert_array_equal(A['rq'][k], (o.Q[i]/YEAR).astype('f4'))
    use = (~o.ocean[i]) & (~o.ocean[j]) & (o.mode[i] == 0) & (o.mode[j] == 0)
    o.origin = np.asarray(hd['origin'], float)
    o.pair = dict(links=len(i), ordinary=int(use.sum()), max_distance_m=float(dist.max()),
                  binary_sha256=digest(path), origin_m=hd['origin'])
    return i[use], idx[use], A


def emit(path, data):
    def native(v):
        if isinstance(v, np.generic):
            return v.item()
        if isinstance(v, np.ndarray):
            return v.tolist()
        raise TypeError(type(v))
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=1, allow_nan=False, default=native)+'\n')
    tmp.replace(path)
