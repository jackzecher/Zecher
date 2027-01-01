"""Compiled section operators with array bounds and physical accounting."""
import ctypes as ct
import numpy as np


def ptr(x):
    assert x.flags.c_contiguous
    return x.ctypes.data_as(ct.c_void_p)


class Operators:
    def __init__(self, so):
        self.lib = ct.CDLL(str(so.resolve()))
        i, p, d = ct.c_int, ct.c_void_p, ct.c_double
        self.lib.rays.argtypes = [i,i,p,p,i,p,p,d,i,p,p,p,p,p]
        self.lib.rays.restype = i
        self.lib.settle.argtypes = [i,d,d,p,p,p]
        self.lib.settle.restype = i

    def rays(self, xy, tri, starts, ends, limit=1000., stride=256):
        xy = np.ascontiguousarray(xy, np.float64)
        tri = np.ascontiguousarray(tri, np.int32)
        starts = np.ascontiguousarray(starts, np.int32)
        ends = np.ascontiguousarray(ends, np.int32)
        if (xy.shape != (len(xy),2) or tri.shape != (len(tri),3)
            or starts.shape != ends.shape or starts.ndim != 1
            or len(starts)*stride > 2**31-1 or stride < 2):
            raise ValueError("malformed ray inputs")
        count = np.zeros(len(starts),np.int32)
        shape = (len(starts),stride)
        a, b = np.empty(shape,np.int32), np.empty(shape,np.int32)
        x, f = np.empty(shape), np.empty(shape)
        rc = self.lib.rays(len(xy),len(tri),ptr(xy),ptr(tri),len(starts),
                            ptr(starts),ptr(ends),limit,stride,
                            ptr(count),ptr(a),ptr(b),ptr(x),ptr(f))
        if rc:
            raise ValueError(f"section extraction failed ({rc})")
        for i, k in enumerate(count):
            if k < 0:
                raise RuntimeError(f"section crosses rim or exceeds stride at node {starts[i]}")
            if a[i,1] != ends[i] or b[i,1] != ends[i]:
                raise RuntimeError(f"first edge mismatch at node {starts[i]}")
            yield x[i,:k], a[i,:k], b[i,:k], f[i,:k]

    def settle(self, floor, mobile, dx, mu):
        floor = np.ascontiguousarray(floor,np.float64)
        mobile = np.ascontiguousarray(mobile,np.float64)
        if floor.shape != mobile.shape or floor.ndim != 1:
            raise ValueError("malformed section")
        h = np.empty_like(floor)
        rc = self.lib.settle(len(floor),dx,mu,ptr(floor),ptr(mobile),ptr(h))
        if rc:
            raise ValueError(f"dry redistribution failed ({rc})")
        # All debris stays on this strip. Track exits conservatively as
        # censored if the last cell is reached or if back-slope motion matters.
        delta = mobile-h
        flux = np.cumsum(delta)*dx
        E = dx * np.sum(delta*(floor+.5*(mobile+h)))
        cost = mu * dx * flux[:-1].sum()
        slope = -np.diff(floor+h)/dx
        if (abs(flux[-1]) > 1.e-7 or flux.min() < -1.e-7 or h.min() < -1.e-9
            or np.any((h[:-1]>1.e-8) & (slope>mu+1.e-8)) or E < cost-1.e-5):
            raise ArithmeticError("mass, slope, sign or work violation")
        return h, dict(stored=float(dx*h.sum()), volume_error=float(flux[-1]),
                       potential=float(E), friction=float(cost),
                       boundary=bool(h[-1]>1.e-8),
                       reverse=bool(np.any((h[1:]>1.e-8) & (slope < -mu-1.e-8))))
