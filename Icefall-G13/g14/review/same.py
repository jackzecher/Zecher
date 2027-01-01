"""Are two saved histories the same, bit for bit? Run:  python same.py FOLDER FOLDER      each folder holds stage1.npz to stage6.npz of one seed
Prints, per stage, the hash of the ground (first 16 hex digits of SHA-256 over the raw array) and the names of all stored arrays that differ.
"""
import hashlib, sys
from pathlib import Path
import numpy as np


def main(a, b):
    for s in range(1, 7):
        p, q = Path(a) / f'stage{s}.npz', Path(b) / f'stage{s}.npz'
        if not (p.exists() and q.exists()): continue
        with np.load(p) as x, np.load(q) as y:
            d = [k for k in sorted({*x.files, *y.files}) if k not in x.files or k not in y.files or x[k].dtype != y[k].dtype or x[k].tobytes() != y[k].tobytes()]
            print('stage', s, len(x.files), 'arrays', *(hashlib.sha256(z['f_bed'].tobytes()).hexdigest()[:16] for z in (x, y)), 'same' if not d else f'{len(d)} differ: ' + ' '.join(d[:12]))


if __name__ == '__main__':
    main(*sys.argv[1:])
