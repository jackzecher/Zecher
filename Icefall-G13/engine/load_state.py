"""Read-only formation state for independent observers, without the legacy grading modules."""
import form
import numpy as np
def state(f):
    obj=form.Island.load(f,'/tmp/icefall-inspect')
    with np.load(f,allow_pickle=False) as z:
        obj.last={k[2:]:z[k] for k in z.files if k.startswith('l_')}
        obj.expo=z['expo']
    obj.rainN=obj.mesh.node(obj.R)
    return obj
