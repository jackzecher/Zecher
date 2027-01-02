"""Independent exhaustive path enumeration in place of priority search."""
import sys,unittest
from pathlib import Path
from scipy.sparse import csr_matrix
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rim import least, escape, first_water, RHO, K

def enumerate_paths(graph,active,allowed,b,h,w,ratio,alpha):
    # Form paths in the forward direction. Work back from each end using
    # water pressure and the two distinct hydraulic and thermal constraints.
    minimum=np.full(len(b),np.inf)
    def accept(path):
        j=path[-1]
        pressure=max(0.,w[j]-b[j])
        for i in reversed(path[:-1]):
            rise=b[j]-b[i]
            pressure=max(0.,pressure+rise,pressure+(rise+1.65*max(0.,rise)*ratio)/alpha)
            if pressure>RHO*h[i]+1.e-9:return
            j=i
        minimum[j]=min(minimum[j],b[j]+pressure)
    def visit(path):
        for j in np.flatnonzero(graph[path[-1]]):
            if j in path:continue
            if active[j]:visit(path+[j])
            elif allowed[j]:accept(path+[j])
    for i in np.flatnonzero(active):visit([i])
    return minimum

class Paths(unittest.TestCase):
    def test_random_graphs(self):
        r=np.random.default_rng(20270102)
        for i in range(360):
            n=r.integers(3,10)
            raw=r.random((n,n))<.19
            graph=(raw|raw.T)&~np.eye(n,dtype=bool)
            net=csr_matrix(graph)
            active=r.random(n)<.65
            allowed=(r.random(n)<.8)&~active
            b=r.normal(0.,6.,n)
            h=r.uniform(5.,24.,n)
            stage=b+r.uniform(-.2,4.,n)
            c=[0.,.02,.3,1.][i%4]
            alpha=[1.,K['pure']/RHO,K['air']/RHO][i%3]
            ref=enumerate_paths(graph,active,allowed,b,h,stage,c,alpha)
            z,routing,seq=least(net.indptr,net.indices,active,allowed,b,h,stage,c,alpha)
            np.testing.assert_allclose(z,ref,rtol=0.,atol=1.e-11)
            self.assertEqual(len(seq),np.isfinite(z).sum())
            resolved=allowed.copy()
            for v in seq:
                self.assertTrue(resolved[routing[v]])
                resolved[v]=True
    def test_different_rims(self):
        # At 0 the original path drains through a disconnected outlet.
        graph=csr_matrix(np.array([[0,1,1,0],[1,0,0,1],[1,0,0,0],[0,1,0,0]]))
        rec=np.array([1,3,0,3],'i4')
        order=np.array([3,1,0,2],'i4')
        live=np.array([True,False,False,False])
        clear=escape(order,rec,live)
        np.testing.assert_array_equal(clear,[0,1,0,1])
        b=np.array([0.,11.,2.,0.])
        ice=np.array([10.,0.,0.,0.])
        def pressure(allow):
            return least(graph.indptr,graph.indices,live,allow,b,ice,b)[0][0]
        self.assertEqual(pressure(~live),2.)
        self.assertTrue(np.isinf(pressure(clear)))
        intake=first_water(order,rec,live,np.array([3.,1.,7.,0.]))
        np.testing.assert_array_equal(intake,[10.,0.,0.,1.])
    def test_tied_flats(self):
        n=5
        z=np.full(n,11.)
        net=csr_matrix(np.ones((n,n),bool)^np.eye(n,dtype=bool))
        ice=np.arange(n)>0
        level,via,seq=least(net.indptr,net.indices,ice,~ice,z,z,z)
        np.testing.assert_array_equal(level[seq],11.)
        np.testing.assert_array_equal(via[seq],0)

if __name__=='__main__':unittest.main()
