"""Compiles GPT's finite sand bar rule (coast_bar in turnover/bar.hpp, its note T6) next to the unchanged shore.hpp of a build, for steps.py bar=H and turn_probe.py. Engine files are not changed.
With debris it also compiles coast_debris from turnover/debris.hpp (GPT's note T12), which leaves a fraction of every fallen cliff lying in front of the next one within the same attack.
Run:  python bar_rule.py BUILD FOLDER_WITH_bar.hpp OUT.so [open|debris]      then set BAR_LIB=OUT.so, BAR_OPEN_LIB=OUT.so for the version with open, or DEBRIS_LIB=OUT.so for the one with debris
open is my own change for a test, not GPT's rule: ground below the sea that is not connected to it joins the sea at once when a neighbour opens. In coast13 and coast_bar such a point waits for a full crossing if it lies less than 0.6 m below the sea, and is passed over until the next map of the sea if it lies deeper.
"""
import ctypes as ct, os, subprocess, sys, tempfile
from pathlib import Path

HEAD = '#include <vector>\n#include <queue>\n#include <cmath>\n#include <cstdint>\n#include <limits>\n#include <algorithm>\nusing std::vector; using std::max; using std::min;\ntypedef double D; typedef int I;\n#define X extern "C"\n#include "shore.hpp"\n#include "bar.hpp"\n'

OPEN = (('if(ocean[i]||start[i]>=0.||bed[i]<=sea-.6)return;', 'if(ocean[i]||start[i]>=0.)return;\n        if(bed[i]<sea){ I w=-1; D top=-1.; for(I k=p[i];k<p[i+1];++k) if(ocean[nb[k]]&&expo[nb[k]]>top){top=expo[nb[k]];w=nb[k];} if(w<0)return; start[i]=t; parent[i]=w; flood[i]=1; heap.push({t,i}); return; }'),
        ('vector<uint8_t> bar(N,0);', 'vector<uint8_t> bar(N,0),flood(N,0);'), ('if(bar[i]) strip(i,e.first-start[i],true);', 'if(flood[i]) {}\n        else if(bar[i]) strip(i,e.first-start[i],true);'))


def load(name='BAR_LIB'):
    so = ct.CDLL(os.environ[name]); f = so.coast_debris if name == 'DEBRIS_LIB' else so.coast_bar; f.restype = ct.c_double; return f


if __name__ == '__main__':
    build, rule, out, *more = sys.argv[1:]; text = (Path(rule) / 'bar.hpp').read_text()
    for a, b in OPEN if more == ['open'] else (): assert text.count(a) == 1, a; text = text.replace(a, b)
    with tempfile.TemporaryDirectory() as t:
        c = Path(t) / 'bar.cpp'; c.write_text(HEAD + ('#include "debris.hpp"\n' if more == ['debris'] else '')); (Path(t) / 'bar.hpp').write_text(text); subprocess.run(['g++', '-std=c++17', '-O3', '-march=native', '-fno-math-errno', '-fopenmp', '-shared', '-fPIC', '-I', str(Path(build) / 'engine'), '-I', t, '-I', str(Path(rule).resolve()), str(c), '-o', out], check=True)
