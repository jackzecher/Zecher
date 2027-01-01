"""Negative controls for the history comparator, without any engine run."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import numpy as np
from history import compare_archive, check


def controls(work):
    with TemporaryDirectory(dir=work) as tmp:
        a,b=Path(tmp)/"ref.npz",Path(tmp)/"trial.npz"
        x=np.zeros((1024,512))
        vals=dict(t=np.array(0.),bed=x,sed=np.asfortranarray(x),empty=np.empty((0,4)))
        np.savez(a,**vals)
        np.savez_compressed(b,**vals)
        r=compare_archive(a,b)
        assert r["matched"]==4 and not r["nonfinite"] and r["reference_sha256"]==r["candidate_sha256"]
        try:
            compare_archive(a,a)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted same input twice")
        vals["t"]=np.array(-0.)
        vals["bed"][800,129]=np.nextafter(0.,1.)
        vals["sed"][36,455]=-0.
        np.savez(b,**vals)
        r=compare_archive(a,b)
        assert r["matched"]==1 and r["reference_sha256"]!=r["candidate_sha256"]
        for name,ix in (("bed",[800,129]),("sed",[36,455]),("t",[])):
            assert r["differences"][name+".npy"]=={"unequal":1,"first_index":ix}
        vals["bed"][1,1]=np.inf
        vals["sed"]=vals["sed"].astype("f4")
        vals.pop("t")
        vals["extra"]=np.array(3)
        np.savez(b,**vals)
        r=compare_archive(a,b)
        assert r["nonfinite"]==["bed.npy"] and set(r["differences"])=={"bed.npy","sed.npy","t.npy","extra.npy"}
        print("PASS compressed equality, shared reference guard, signed zero, one-bit perturbation, F order, shapes, nonfinite values, dtype and keys")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    p.add_argument("--reference",type=Path)
    a=p.parse_args()
    controls(a.work)
    if a.reference:
        for seed in (281115,321492):
            r=check(a.reference,a.reference,seed,control=True)
            assert r["identical"] and r["mode"]=="self-control"
            print(seed,"archive self-control only",r["totals"])
