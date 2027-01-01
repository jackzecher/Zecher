"""Check a private copy of the complete performance v3 build against the review.

Without --release this checks installation and small manufactured counterexamples.
With --release it also replays 500 and 250 + 250 years from each stage 5 archive.
"""
import argparse
from functools import lru_cache
import gc
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace

from pond_stage import HERE, ROOT, _path, refreshed_source, stage

if not __debug__:
    raise RuntimeError("Run tests without Python optimization")
for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
            'NUMEXPR_NUM_THREADS', 'NUMBA_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['LANDSO'] = 'land.so'
sys.dont_write_bytecode = True
LAB = ROOT / 'runs/g14-num'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def raises(error_type, fn, *args):
    try:
        fn(*args)
    except error_type:
        return
    raise AssertionError(('expected rejection', fn.__name__))


def guards(source, scratch):
    """Always operate on copies under the test scratch directory."""
    target = scratch / 'staged'
    short = Path("engine/form.py")
    p = target / short
    p.parent.mkdir(parents=True)
    for name in ('form.py', 'land.so', 'world.py'):
        shutil.copyfile(source / 'engine' / name, p.with_name(name))
    assert stage(target, check_only=True)['base'] == 'v3'
    initial = p.read_bytes()
    assert initial == (source / short).read_bytes()
    raises(ValueError, _path, ROOT)
    fake = scratch / 'fake'
    (fake / 'engine').mkdir(parents=True)
    fake_file = fake / short
    fake_file.symlink_to(p)
    raises(ValueError, stage, fake)
    fake_file.unlink()
    os.link(p, fake_file)
    raises(ValueError, stage, fake)
    fake_file.unlink()
    assert initial == p.read_bytes()
    for payload in (initial.replace(b'src=None;', b'src=True;'),
                    initial.replace(b'class Island:', b''),
                    initial + b'\nclass Island:\n    pass\n'):
        assert payload != initial
        fake_file.write_bytes(payload)
        raises(ValueError, stage, fake)
        assert fake_file.read_bytes() == payload
    receipt = stage(target)
    assert receipt['output_sha256'] == sha(p)
    raises(ValueError, stage, target)
    assert receipt['output_sha256'] == sha(p)
    for name in ('land.so', 'world.py'):
        assert sha(source / 'engine' / name) == sha(p.with_name(name))
    g13 = refreshed_source((ROOT / short).read_text())
    digest = hashlib.sha256(g13.encode('utf8')).hexdigest()
    assert digest == '65859d233cd3b2320bfaa3a378cfbeb7a97a63ca42ebd7af7ff86bda9f838e48'
    # Independently remove only the v3 CSR adaptation and compare the same
    # three edited sections with the reviewed G13 transform.
    v3 = p.read_text().replace('ground, p, nb, width', 'ground, src, nb, width')
    v3 = v3.replace('np.repeat(ground, np.diff(p))', 'ground[src]')
    v3 = v3.replace('grounded,M.p,M.nb,width', 'grounded,src,M.nb,width')
    for start, end in (('def shore_width(', 'class Island:'),
                       ('        grounded=', '        # swash:'),
                       ('            width=M.fw', '            if not hasattr(s,\'diffusion\')')):
        i, j = g13.index(start), v3.index(start)
        assert g13[i:g13.index(end, i)] == v3[j:v3.index(end, j)]
    return target, dict(g13_sha256=digest, staged=receipt, rejected_inputs=7)


def strip(n):
    rows = [[u for u in (i-1, i+1) if 0 <= u < n] for i in range(n)]
    return SimpleNamespace(
        N=n,
        p=np.array([0] + np.cumsum([len(r) for r in rows]).tolist(), np.int32),
        nb=np.array(sum(rows, []), np.int32),
        L=np.ones(2*(n-1)),
        rim=np.array([1] + [0]*(n-2) + [1], np.uint8)
    )


def route_controls(form):
    def solve(M, bed, H):
        before = [a.tobytes() for a in (M.p, M.nb, M.L, M.rim, bed, H)]
        wet, head = form.pond_head(form.lib, form.v, form.d, M, bed, H, 0.)
        assert before == [a.tobytes() for a in (M.p, M.nb, M.L, M.rim, bed, H)]
        return wet, head

    M = strip(6)
    ice = np.zeros(M.N)
    bed = np.array([-1., .5, 1.2, 1.4, 3., -1.])
    wet, old_head = solve(M, bed, ice)
    assert not wet.any()
    bed[2] = .8
    dry, new_head = solve(M, bed, ice)
    assert not dry.any() and old_head[2] - bed[2] > .08 and new_head[2] == bed[2]
    bed[2] = .1
    wet, head = solve(M, bed, ice)
    assert wet.sum() == 1 and wet[2] and head[2] == .5
    bed[1] = .14
    assert not solve(M, bed, ice)[0][2]  # < 5 cm of open water
    bed[1] = .16
    assert solve(M, bed, ice)[0][2]
    bed[1] = .5
    ice[2] = 7.
    assert not solve(M, bed, ice)[0][2]
    bed[1:3] = -1.
    ice[2] = 0.
    assert not solve(M, bed, ice)[0].any()  # open sea
    M.rim[:] = 0
    raises(ArithmeticError, solve, M, bed, ice)

    # Independent minimax solution. On a chain with both ends open, the
    # lower of the two outward maximum surface elevations is the spill.
    # Only permit ice above sea to remove flotation ambiguity in the oracle.
    rng = np.random.default_rng(2187)
    for trial in range(512):
        M = strip(3 + trial % 29)
        bed = rng.integers(-4, 9, size=M.N).astype(float)
        bed[[0, -1]] = -1.
        ice = np.where(bed > 0, rng.choice([0., 0., 1., 9.], size=M.N), 0.)
        wet, head = solve(M, bed, ice)
        z = bed + ice
        left = np.maximum.accumulate(z)
        right = np.maximum.accumulate(z[::-1])[::-1]
        spill = np.minimum(left, right)
        assert np.array_equal(head, np.maximum(0., spill))
        pond = (ice == 0.) & (spill >= 0.) & (spill - bed > .05)
        assert np.array_equal(wet, pond)
    return dict(profile_cases=7, random_two_outlet_profiles=512, rejected_disconnected=1)


def two_cell_control(form):
    """Exact exchange through one exposed face with a shore potential."""
    M = strip(2)
    areas = np.array([3., 7.])
    bed = np.array([4., 1.])
    sed = np.array([20., 20.])
    start = bed.copy()
    pot = np.array([.4, -.3])
    mob = np.array([6., 2.])
    width = np.array([.5, .5])
    edge = form.shore_width(np.zeros(2, bool), M.p, M.nb, width)
    metrics = np.zeros(8)
    code = form.lib.spread_pc(
        2, *map(form.v, (M.p, M.nb, M.L, edge, areas, mob, pot)),
        form.d(1.), 900, form.v(bed), form.v(sed), form.d(1.), form.v(metrics))
    conductance = width[0]*mob[0]
    dz = (start[0]+pot[0]) - (start[1]+pot[1])
    exact = conductance*dz / (1. + conductance*(1./areas).sum())
    transferred = (bed-start)*areas
    assert code >= 0 and metrics[3] < metrics[4]
    assert np.max(abs(transferred - np.array([-exact, exact]))) < 1.e-12
    return dict(exact_m3=float(exact), measured_m3=float(transferred[1]))


def shield_controls(form):
    M = strip(6)
    A = np.array([6., 2., 8., 3., 5., 9.])
    bed = np.array([4., 0., 1., 2., 7., 0.])
    origin = np.full(M.N, 20.)
    width = np.repeat([.5, 1., 1.7, 1., 1.3], 2)
    donor_ids = np.repeat(np.arange(M.N), np.diff(M.p))
    max_error = 0.
    for mask in range(1 << M.N):
        ground = (mask & (1 << np.arange(M.N))) != 0
        masked = form.shore_width(ground, M.p, M.nb, width)
        reference = width.copy()
        for k, (u, v) in enumerate(zip(donor_ids, M.nb)):
            if ground[u] or ground[v]:
                reference[k] = 0.
        assert np.array_equal(masked, reference)
        assert not np.shares_memory(masked, width)
        assert np.array_equal(masked[::2], masked[1::2])
        def solve(mob, fw):
            z, sed = bed.copy(), origin.copy()
            metrics = np.zeros(8)
            code = form.lib.spread_pc(
                M.N, *map(form.v, (M.p, M.nb, M.L, fw, A, mob, np.zeros(M.N))),
                form.d(1.), 900, form.v(z), form.v(sed), form.d(1.), form.v(metrics))
            assert code >= 0 and metrics[3] < metrics[4]
            assert np.all(sed >= 0.) and np.max(abs((z-bed) - (sed-origin))) < 1.e-12
            return z
        mob = 6. * (~ground)
        new_bed = solve(mob, masked)
        assert np.array_equal(new_bed[ground], bed[ground])
        max_error = max(max_error, abs(float((new_bed-bed) @ A)))
        # Disconnected exposed reaches must be separately conservative.
        start = 0
        for end in [*np.flatnonzero(ground), M.N]:
            error = abs(float((new_bed-bed)[start:end] @ A[start:end]))
            max_error = max(max_error, error)
            start = end + 1
        if mask == 0:
            assert np.array_equal(new_bed, solve(mob, width))
            assert np.any(new_bed != bed)
        if mask == 6:
            leak = abs(solve(mob, width)[ground] - bed[ground]).max()
            assert leak > .01 and np.any(new_bed[~ground] != bed[~ground])
    assert max_error < 1.e-11
    return dict(mask_combinations=64, unprotected_leak_m=float(leak),
                shielded_covered_change_m=0., maximum_volume_error_m3=max_error)


def compare(archive, recurrence):
    import world
    world.Geology = lru_cache(maxsize=1)(world.Geology)
    record = json.loads((HERE/'pond-review.json').read_text())['runs']
    baselines = json.loads((HERE/'results.json').read_text())['records']
    output = {}
    for seed in (321492, 281115):
        world.Geology.cache_clear()
        path = archive / str(seed) / 'stage5.npz'
        original = next(r['input_sha256'] for r in baselines
                        if r['variant'] == 'g13' and r['seed'] == seed)
        assert recurrence.hashfile(path) == original
        tests = []
        with tempfile.TemporaryDirectory(dir=LAB) as tmp:
            for n in (1, 2):
                wall, cpu = time.monotonic(), time.process_time()
                info, current = recurrence.branch(path, Path(tmp)/str(n), [500./n]*n)
                signature = hashlib.sha256(json.dumps(info['hashes'], sort_keys=True).encode()).hexdigest()
                baseline = next(r for r in record[str(seed)]['levels'] if r['calls'] == n)
                assert info['t'] == -21500 and signature == baseline['final_hash']
                assert np.all(current['sed'] >= 0.)
                tests.append(dict(calls=n, signature=signature, matches=True, fields=len(info['hashes']),
                                  wall_s=time.monotonic()-wall, cpu_s=time.process_time()-cpu,
                                  max_engine_residual=max(abs(s['solid_residual_engine_fraction'])
                                                          for s in info['steps'])))
                print(seed, n, signature, flush=True)
                del current
                gc.collect()
        assert recurrence.hashfile(path) == original
        output[seed] = dict(archive_sha256=original, comparisons=tests)
    return output


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('v3', type=Path)
    p.add_argument('--release', type=Path)
    args = p.parse_args()
    LAB.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LAB) as td:
        dest, receipt = guards(args.v3.resolve(), Path(td))
        os.environ['ICE_RECURRENCE_ENGINE'] = str(dest / 'engine')
        sys.path.insert(0, str(ROOT / 'validation'))
        import recurrence as R
        import numpy as np
        assert R.ENGINE == dest / 'engine' and Path(R.form.__file__) == dest / 'engine/form.py'
        report = dict(install=receipt, routing=route_controls(R.form), faces=shield_controls(R.form),
                      exposed=two_cell_control(R.form),
                      staged_inputs={k:sha(dest/'engine'/k) for k in ('land.so', 'world.py', 'form.py')})
        print(json.dumps(report, indent=2), flush=True)
        if args.release is not None:
            report['window'] = compare(args.release, R)
            (LAB/'pond-v3.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
