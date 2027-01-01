"""G13 material-frame orientation and independent eligibility screen."""
import gc
import numpy as np
from engine.world import Geology


class Bearings(Geology):
    # Fine fields have their own random stream [seed,8]. No variables from
    # that stream enter the strike, dip, contact or their interpolation.
    def fine(self, r):
        pass


def mapped(seed, xy):
    geo = Bearings(seed)
    geo.keys = ["azimuth", "dip", "zu", "warp"]
    geo.faults = []
    g = geo.at(xy)
    n = np.column_stack([np.sin(g["azimuth"]),-np.cos(g["azimuth"])])
    return n, g["dip"], g["zu"]+g["warp"]


def gradient(xy, p, nb, fields):
    """Least squares gradient over incident edges, equal directional weights."""
    out = np.zeros((len(xy),2,fields.shape[1]))
    for begin in range(0,len(xy),40000):
        end = min(len(xy),begin+40000)
        index = np.arange(begin,end)
        start = np.repeat(index,np.diff(p[begin:end+1]))
        finish = nb[p[begin]:p[end]]
        delta = xy[finish]-xy[start]
        length = np.hypot(delta[:,0],delta[:,1])
        ux, uy = (delta/length[:,None]).T
        target = (fields[finish]-fields[start])/length[:,None]
        keys = start-begin
        def total(a):
            return np.bincount(keys,a,minlength=end-begin)
        a,b,c = total(ux*ux),total(ux*uy),total(uy*uy)
        det = a*c-b*b
        if np.any(det<1.e-10):
            raise ValueError("singular star")
        for k, t in enumerate(target.T):
            e,f = total(ux*t),total(uy*t)
            out[begin:end,0,k] = (c*e-b*f)/det
            out[begin:end,1,k] = (a*f-b*e)/det
    return out


def context(source, seed, a):
    xy = a["xy"]
    normal, d, contact = mapped(seed,xy)
    gc.collect()
    with np.load(source / str(seed) / "stage6.npz",allow_pickle=False) as f:
        sed, cum = f["f_sed"], f["f_cum"]
        rock = a["z"]-sed
        crystalline = rock-cum < contact
        tilt = gradient(xy,f["p"],f["nb"],np.column_stack([cum,np.log(d)]))
        tri = f["tri"]
    # Locally freeze the strike normal n. Project world.Geology.layers'
    # material coordinates X+n*(z-cum)/d onto n. At x0, n·dn/dx=0.
    # Holding this scalar constant gives geographical -grad(z) below.
    # It describes a tangent, not a mapped joint surface.
    material = d[:,None]*normal
    tangent = material-tilt[:,:,0]-(rock-cum)[:,None]*tilt[:,:,1]
    return dict(xy=xy,tri=tri,rock=rock,sed=sed,crystalline=crystalline,
                material=material,tangent=tangent,
                dry=a["land"] & (a["water"]<=a["z"]+1.e-6))


def orientation(xy, next_node, dip):
    """Section normal along steep native drainage edge. Requires no Q."""
    delta = xy[next_node]-xy
    direction = delta/np.maximum(1.e-9,np.hypot(*delta.T))[:,None]
    cosine = np.sum(direction*dip,axis=1)/np.maximum(1.e-9,np.hypot(*dip.T))
    return direction,np.sum(direction*dip,axis=1),cosine
