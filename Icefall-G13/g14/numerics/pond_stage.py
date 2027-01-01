"""Add only the reviewed lake-head and covered-face change to a disposable build.

Use after g14/performance/stage.py and before changing form.py elsewhere.
The pure source transform also supports frozen G13 for the control comparison.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SUPPORTED = {
    "3fc0d4710b11de8dd71d4f55f1a5dc2ecd0db893d1ebde974b8400d45881675e": "G13",
    "2e39b530d094a82909410fc2eb29f238a1b3b32c8758bbed1186d6ae17f2d049": "v3",
}

# Independent frozen copy. test_pond_stage.py checks every byte of the G13
# result against the separately extracted, dynamically replayed review patch.
_HELPERS = '''
def shore_width(ground, src, nb, width):
    """Block both directions, even where the uncovered cell is uphill."""
    return np.where(ground[src] | ground[nb], 0., width)

def pond_head(lib,v,d,M,bed,H,sea):
    """Re-evaluate present standing water after erosion, deposition and marine attack."""
    ocean=np.empty(M.N,np.uint8)
    water=np.empty(M.N)
    result=lib.route(M.N,v(M.p),v(M.nb),v(M.L),v(bed),v(H),v(M.rim),d(sea),
                     v(ocean),v(water),v(np.empty(M.N,np.int32)),v(np.empty(M.N)),
                     v(np.empty(M.N,np.int32)))
    if result!=M.N:
        raise ArithmeticError(('shore routing',result,M.N))
    lake=(ocean==0)&(H==0)&(water-bed>.05)
    return lake,water

'''

_OLD = """        lake=(mode==2)|(ocean==0)&(w-f['bed']>.08); mob=np.where(ocean==1,q['Kw']*s.expo*np.exp(-depth/q['zw'])+.6*np.exp(-depth/30.),np.where(lake,6.*np.clip((w-f['bed'])/3.,0,1),0.))"""
_NEW = """        grounded=(ocean==0)&(H>0)
        lake,head=pond_head(lib,v,d,M,f['bed'],H,sea); mob=np.where(ocean==1,q['Kw']*s.expo*np.exp(-depth/q['zw'])+.6*np.exp(-depth/30.),np.where(lake,6.*np.clip((head-f['bed'])/3.,0,1),0.))"""

_CALL = '            iters=lib.spread_pc(N,v(M.p),v(M.nb),v(M.L),v(M.fw),v(A),v(mob),'
_PROTECT = """            width=M.fw
            if grounded.any():
                mob[grounded]=0.
                width=shore_width(grounded,src,M.nb,width)
"""


def _sha(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()


def _one(src, before, after):
    if src.count(before) != 1:
        raise ValueError("Unexpected anchor count for " + before[:60])
    return src.replace(before, after, 1)


def refreshed_source(form_text):
    """Pure function. Refuse unknown revisions and repeated transformations."""
    mode = SUPPORTED.get(_sha(form_text))
    if mode is None:
        raise ValueError("Expected unchanged G13 or full performance v3 form.py")
    helper, protect = _HELPERS, _PROTECT
    if mode == "v3":
        # v3 removes the integer CSR row expansion. ground[None] has shape
        # (1,N) and is not a donor mask. Expand the booleans only.
        helper = _one(helper, "def shore_width(ground, src,", "def shore_width(ground, p,")
        helper = _one(helper, "ground[src]", "np.repeat(ground, np.diff(p))")
        protect = _one(protect, "grounded,src,", "grounded,M.p,")
    result = _one(form_text, "class Island:\n", helper + "class Island:\n")
    result = _one(result, _OLD, _NEW)
    result = _one(result, _CALL, protect + _CALL.replace("v(M.fw)", "v(width)"))
    compile(result, "engine/form.py", "exec")
    return result


def _path(dest):
    path = Path(dest).absolute() / "engine" / "form.py"
    scratch = ROOT / "runs"
    if (not path.is_relative_to(scratch) or path.resolve() != path or
            not path.is_file() or path.stat().st_nlink != 1):
        raise ValueError("Use a disposable build directory under runs/ without links")
    return path


def stage(dest, *, check_only=False):
    """Replace just engine/form.py in a prebuilt isolated tree, returning a receipt."""
    path = _path(dest)
    before = path.read_bytes().decode("utf8")
    after = refreshed_source(before)
    if not check_only:
        fd, name = tempfile.mkstemp(prefix=".pond-", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as output:
                output.write(after.encode("utf8"))
            os.chmod(name, path.stat().st_mode & 0o777)
            if _path(dest).read_bytes() != before.encode("utf8"):
                raise RuntimeError("Staged source changed before write")
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)
        if path.read_bytes() != after.encode("utf8"):
            raise RuntimeError("Staged source mismatch on readback")
    return dict(base=SUPPORTED[_sha(before)], wrote=not check_only,
                input_sha256=_sha(before), output_sha256=_sha(after))


if __name__ == "__main__":
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("dest", type=Path)
    arguments.add_argument("--check-only", action="store_true")
    args = arguments.parse_args()
    print(json.dumps(stage(args.dest, check_only=args.check_only), indent=2))
