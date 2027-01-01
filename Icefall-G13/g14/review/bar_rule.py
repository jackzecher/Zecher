"""Compiles GPT's finite sand bar rule (coast_bar in turnover/bar.hpp, its note T6) next to the unchanged shore.hpp of a build, for steps.py bar=H and turn_probe.py. Engine files are not changed.
Run:  python bar_rule.py BUILD FOLDER_WITH_bar.hpp OUT.so      then set BAR_LIB=OUT.so
"""
import ctypes as ct, os, subprocess, sys, tempfile
from pathlib import Path

HEAD = '#include <vector>\n#include <queue>\n#include <cmath>\n#include <cstdint>\n#include <limits>\n#include <algorithm>\nusing std::vector; using std::max; using std::min;\ntypedef double D; typedef int I;\n#define X extern "C"\n#include "shore.hpp"\n#include "bar.hpp"\n'


def load():
    f = ct.CDLL(os.environ['BAR_LIB']).coast_bar; f.restype = ct.c_double; return f


if __name__ == '__main__':
    build, rule, out = sys.argv[1:]
    with tempfile.TemporaryDirectory() as t:
        c = Path(t) / 'bar.cpp'; c.write_text(HEAD); subprocess.run(['g++', '-std=c++17', '-O3', '-march=native', '-fno-math-errno', '-fopenmp', '-shared', '-fPIC', '-I', str(Path(build) / 'engine'), '-I', rule, str(c), '-o', out], check=True)
