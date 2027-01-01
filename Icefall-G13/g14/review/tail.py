"""Does adding zeros to the end of a sum of products change the result? With these compiler flags it can. Read only.

With -O3 -march=native and no -ffast-math, GCC may multiply several pairs at once and then add them one by one (two roundings each),
but handle the few pairs left at the end with merged multiply-add (one rounding). Which pairs are "left at the end" depends on the
length of the list, so dropping rows that contribute exactly zero can still change the last digits.
Run:  python tail.py WORK_FOLDER OUTPUT.json
"""
import ctypes as ct, json, re, subprocess, sys
from pathlib import Path
import numpy as np

CODE = 'extern "C" double dot(const double*a,const double*b,int n){double s=0;for(int i=0;i<n;i++)s+=a[i]*b[i];return s;}\n'
FLAGS = ['g++', '-std=c++17', '-O3', '-march=native', '-fno-math-errno', '-shared', '-fPIC']


def main(work, target):
    work = Path(work); work.mkdir(parents=True, exist_ok=True); (work / 'dot.cpp').write_text(CODE); rep = {}
    g = np.random.default_rng(20270109); a, b = g.normal(size=(2, 400, 2400)); b = b.copy()
    for name, extra in (('as_g13', []), ('no_merging', ['-ffp-contract=off'])):
        lib = work / f'{name}.so'; subprocess.run([*FLAGS, *extra, 'dot.cpp', '-o', lib.name], cwd=work, check=True)
        f = ct.CDLL(str(lib)).dot; f.restype = ct.c_double
        dot = lambda x, y: f(x.ctypes.data_as(ct.c_void_p), y.ctypes.data_as(ct.c_void_p), ct.c_int(len(x)))
        changed = {}
        for left in range(4):                                       # length left over after groups of four
            n = 2392 + left
            changed[left] = {m: sum(dot(a[k][:n], b[k][:n]) != dot(np.r_[a[k][:n], np.zeros(m)], np.r_[b[k][:n], np.zeros(m)]) for k in range(len(a))) for m in range(5)}
        asm = subprocess.run(['objdump', '-d', '--no-show-raw-insn', str(lib)], capture_output=True, text=True).stdout
        asm = asm[asm.index('<dot>:'):]; asm = asm[:asm.index('\n\n')] if '\n\n' in asm else asm
        rep[name] = dict(sums_changed_of_400__by_length_mod_4__and_zeros_appended=changed, instructions={k: len(re.findall(k, asm)) for k in ('vmulpd', 'vmulsd', 'vaddsd', 'vfmadd')})
    print(json.dumps(rep)); Path(target).write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
