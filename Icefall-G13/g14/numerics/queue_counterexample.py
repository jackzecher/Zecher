"""A three-cell counterexample for the unmodified G13 ice-margin queue.

No landscape generation, renderer, calibrated parameters, or edited kernels.
Run controls.py first, then point this file to the private G13 control build.
"""
import argparse
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path

for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np

from build import LAB, ROOT

if not __debug__:
    raise RuntimeError("Run checks without Python optimization")


def v(a):
    assert a.flags.c_contiguous
    return a.ctypes.data_as(ct.c_void_p)


def examples(lib, calls, length):
    d = ct.c_double
    # Ocean, emerging margin, grounded glacier. No erosion, no rock events.
    bed = np.array([-1., 0., 10.])
    start = bed.copy()
    area = np.array([1., 2., 3.])
    sed = np.zeros(3)
    ice = np.array([0., 0., 10.])
    ocean = np.array([1, 0, 0], np.uint8)
    ptr = np.array([0, 1, 3, 4], np.int32)
    nb = np.array([1, 0, 2, 1], np.int32)
    lengths = np.full(4, length, float)
    source = 100.
    pulse = np.array([0., 0., source])
    pending = np.zeros(3)
    report = np.zeros(8)
    lib.dump(3, *map(v, (ptr, nb, lengths, area, ocean, ice, pulse, bed, sed, pending, report)))
    assert np.array_equal(bed, [-1., 20., 10.])
    assert np.array_equal(pending, [0., 30., 0.])
    assert report[0] == 40. and report[1] == 60. and np.all(pulse == 0.)
    dt = 500./calls
    exported = 0.
    # The pulse arrived during the first dump. The G13 order would next
    # inject it at t = dt. Hold all other processes fixed to isolate that lag.
    # Use the native 2-node fluvial adapter with the same bare margin and sea.
    q = np.full(2, .001)
    Kr, Ks, Kt = np.ones(2), np.ones(2), 1.
    qc = np.ones(2)
    rec, order = np.array([0, 0], np.int32), np.array([0, 1], np.int32)
    output = np.zeros(2)
    mode = np.zeros(2, np.uint8)
    ledger = np.zeros(8)
    reach = np.ones(2)
    for _ in range(1, calls):
        load = pending[:2]*area[:2]/dt
        pending[:] = 0.
        head = bed[:2].copy()
        head[0] = 0.
        status = lib.fluvial(
            2, *map(v, (rec, reach, order, area, ocean, mode, head, q, Kr, Ks)),
            d(Kt), v(qc), d(.5), d(dt), v(np.zeros(2)), v(load), d(1200.),
            v(bed), v(sed), v(output), v(ledger))
        assert status == 0
        exported += output[0]
    # At the G13 low-discharge floor the model has P = 0. Its law then gives
    # dh = V / (A + Kt*q/Ks) at an exposed margin receiving volume V.
    expected = 20. + (0. if calls == 1 else 60./(area[1]+Kt*q[1]/Ks[1]))
    deposited = float((bed-start) @ area)
    held = float(pending @ area)
    error = deposited + exported + held - source
    assert abs(bed[1] - expected) < 1.e-11
    assert abs(error) < 1.e-11 and np.all(sed >= 0.) and np.all(pending >= 0.)
    assert np.max(abs(bed-start-sed)) < 1.e-11
    return dict(calls=calls, simulated_years=500, first_release_at_year=dt if calls > 1 else None,
                ice_link_m=length, margin_bed_m=bed[1], expected_bed_m=expected,
                deposited_m3=deposited, queued_m3=held, export_m3=exported,
                solid_residual_m3=error)


if __name__ == '__main__':
    pa = argparse.ArgumentParser(description=__doc__)
    pa.add_argument('control', type=Path, nargs='?', default=LAB/'control')
    build = pa.parse_args().control.resolve()
    for name in ('land.cpp', 'spread_pc.hpp', 'form.py'):
        assert (ROOT/'engine'/name).read_bytes() == (build/'engine'/name).read_bytes()
    library = build/'engine/land.so'
    lib = ct.CDLL(str(library))
    lib.dump.restype = None
    cases = [examples(lib, calls, length) for length in (10., 100., 1000.) for calls in (1, 2, 4, 8)]
    summary = dict(kernel_sha256=hashlib.sha256(library.read_bytes()).hexdigest(), cases=cases,
                   one_to_two_m=cases[1]['margin_bed_m']-cases[0]['margin_bed_m'],
                   maximum_error_m3=max(abs(c['solid_residual_m3']) for c in cases))
    assert summary['one_to_two_m'] > 29.
    text = json.dumps(summary, allow_nan=False, indent=1)+'\n'
    (LAB/'queue-counterexample.json').write_text(text)
    print(len(cases), 'cases', summary['one_to_two_m'], summary['maximum_error_m3'])
