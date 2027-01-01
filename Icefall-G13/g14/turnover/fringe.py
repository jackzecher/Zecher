"""Refuse an attack whenever the marine front reaches the ice or its one-ring."""
import ctypes as ct
import numpy as np


class Separated:
    def __init__(self,M,ice,func):
        self.hit = func
        self.ice = ice
        self.ring = np.unique(np.concatenate([ice]+[M.nb[M.p[i]:M.p[i+1]] for i in ice]))
        self.calls = 0

    def __call__(self,*args):
        n = args[0]
        def view(j,typ=ct.c_double):
            return np.ctypeslib.as_array(ct.cast(args[j],ct.POINTER(typ)),shape=(n,))
        ocean = view(5,ct.c_uint8)
        if ocean[self.ring].any():
            raise ValueError('opening marine contact with ice ring')
        stock = [view(j) for j in (10,11,12,13,14)]
        saved = [a[self.ice] for a in stock]
        if saved[3].any():
            raise ValueError('river source under ice at boundary')
        volume = self.hit(*args)
        if ocean[self.ring].any():
            raise ValueError('advancing front in ice ring')
        if not all(np.array_equal(a[self.ice],v) for a,v in zip(stock,saved)):
            raise ValueError('wave changes under ice')
        self.calls += 1
        return volume
