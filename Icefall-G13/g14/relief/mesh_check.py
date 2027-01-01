"""Optional audit against both original G13 stage-6 native meshes, never the generator."""
from argparse import ArgumentParser
import os
from pathlib import Path
import resource
import sys
import time

import numpy as np

from fields import INPUTS, ROOT, SCRATCH, SEEDS, checksum, digest, save_json

os.environ.setdefault('NUMBA_CACHE_DIR', str(SCRATCH / 'numba'))
sys.path.insert(0, str(ROOT/'validation'))
from measure import Field, avg


def compare(path, source):
    """Replay the archived projection on the selected surface fields only."""
    t = time.perf_counter()
    archive, expected = INPUTS[source]
    if digest(ROOT/archive) != expected:
        raise ValueError(f'Archive checksum mismatch for {source}')
    with np.load(path, allow_pickle=False) as a:
        if int(a['seed']) != int(source) or a['t'].item() != 0:
            raise ValueError(f'Wrong release for {source}')
        b = a['f_bed']
        ocean = a['l_ocean'] == 1
        depth = a['l_w']
        kind = a['l_mode']
        wet = (~ocean) & (kind == 2)
        field = Field(a['xy'], a['tri'])
        bed = field(b)
        head = field(np.where(wet, depth, b))
        projected = {
            'z': avg(np.where(field(wet) > .5, head, bed)),
            'bed': avg(bed),
            'water': avg(field(np.where((~ocean) & (kind != 1),
                                        np.maximum(0., depth-b), 0.))),
            'sea': avg(field(ocean)) > .5,
        }
    attrs = {}
    with np.load(ROOT/archive, allow_pickle=False) as stored:
        for name, actual in projected.items():
            original = stored[name]
            if actual.shape != original.shape or not np.isfinite(actual).all():
                raise ValueError(f'Invalid {name} projection at {source}')
            attrs[name] = dict(n_different=int((actual != original).sum()),
                               max_abs_error=float(abs(actual*1. - original).max()),
                               recomputed_f64_sha256=checksum(actual),
                               stored_f64_sha256=checksum(original))
    return dict(mesh_sha256=digest(path), archive_sha256=expected, fields=attrs,
                seconds=round(time.perf_counter()-t, 2),
                process_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('--release', type=Path, default=ROOT.parent.parent/'G13/release')
    p.add_argument('--out', type=Path, default=SCRATCH/'mesh.json')
    a = p.parse_args()
    report = {s: compare(a.release/s/'stage6.npz', s) for s in SEEDS}
    a.out.parent.mkdir(exist_ok=True, parents=True)
    save_json(a.out, report)
    for s, data in report.items():
        diff = {k: v['n_different'] for k, v in data['fields'].items()}
        print(s, diff, data['seconds'], data['process_peak_kib'])
        if any(diff.values()):
            raise ValueError('Projection mismatch, inspect the report')
