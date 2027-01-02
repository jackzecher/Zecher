"""Independent fixtures for the active forest and newly isolated deposits."""
from pathlib import Path
from types import SimpleNamespace
import sys, unittest
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0,str(Path(__file__).resolve().parent))
import coastal, drain
from head import minimum, RHO, K
from budget import paths

def line(n):
    p=np.zeros(n+1,'i4')
    nb=[]
    for i in range(n):
        nb.extend(k for k in (i-1,i+1) if 0<=k<n)
        p[i+1]=len(nb)
    return SimpleNamespace(N=n,p=p,nb=np.asarray(nb,'i4'),L=np.ones(len(nb)),
                           area=np.arange(1,n+1,dtype='f8'))

class Interaction(unittest.TestCase):
    def test_seal(self):
        m=line(6)
        bed=np.array([-1.,-1.,-1.,-1.,0.,-1.])
        ice=np.zeros(m.N)
        rim=np.array([1,0,0,0,0,1],'u1')
        def solve():
            return coastal.sea_component(m.p,m.nb,bed,ice,rim,rim,0.)
        np.testing.assert_array_equal(solve(),[1,1,1,1,0,1])
        ice[2]=1.12
        np.testing.assert_array_equal(solve(),[1,1,0,0,0,1])
        ice[2]=np.nextafter(1.12,0)
        np.testing.assert_array_equal(solve(),[1,1,1,1,0,1])

    def test_components(self):
        rng=np.random.default_rng(1001)
        for _ in range(50):
            m=45
            e=rng.random((m,m))<.06
            graph=e|e.T
            b=rng.normal(size=m)
            h=rng.random(m)*2.
            rim=rng.random(m)<.2
            ocean=rng.random(m)<.9
            wet=(b<.5)&(h<1.12*(.5-b))
            g=csr_matrix(graph)
            actual=coastal.sea_component(g.indptr,g.indices,b,h,rim,ocean,.5)
            _,labels=connected_components(csr_matrix(graph&wet[:,None]&wet[None,:]),directed=False)
            wanted=np.isin(labels,labels[rim&wet&ocean])
            np.testing.assert_array_equal(actual,wanted)

    def test_compact(self):
        rng=np.random.default_rng(371)
        for _ in range(25):
            n=71
            full=rng.permutation(n).astype('i4')
            rec=np.arange(n,dtype='i4')
            for j in range(1,n):rec[full[j]]=rng.choice(full[:j])
            mask=rng.random(n)<.8
            mask[full[0]]=False
            key,order,r,live=drain.forest(full,rec,mask)
            np.testing.assert_array_equal(key[r[live]],rec[full[mask[full]]])
            b=rng.normal(size=n)
            h=mask*rng.uniform(6,30,n)
            liquid=rng.uniform(1,50,n)
            source=mask*rng.random(n)
            stage=b+rng.random(n)
            for idx,receiver,active,seq in [(np.arange(n),rec,mask,full[mask[full]]),(key,r,live,order)]:
                flux=paths(seq,receiver,active,source[idx])
                result=minimum(seq,receiver,active,b[idx],h[idx],stage[idx],liquid[idx],
                               flux,source[idx],K['pure']/RHO)
                if len(idx)==n and np.array_equal(idx,np.arange(n)):
                    reference=result
                else:
                    np.testing.assert_array_equal(result,reference[idx])

    def test_backwater_and_confluence(self):
        # A shared bottleneck one metre up to bed and two metres of tailwater.
        # At the opening bed the donors individually pass, together they fail.
        r=np.array([3,0,0,3],'i4')
        live=np.array([1,1,1,0],bool)
        o=np.arange(3,dtype='i4')
        b=np.array([0.,3.,4.,1.])
        stage=np.array([0.,3.,4.,3.])
        h=np.array([6.,6.,6.,0.])
        q=np.array([1.,.5,.5,1.])
        def run(y,mode):
            return drain.evaluate(o,r,live,b,h,stage,q,np.ones(4),np.array(y,float),
                        np.zeros(4),0.,live,mode)
        for y in ([0,1,0,0],[0,0,1,0]):
            _,entry=run(y,'original')
            self.assertEqual(entry['hydraulic']['either_m3'],0.)
        _,entry=run([0,1,1,0],'original')
        self.assertEqual(entry['hydraulic']['pre_m3'],2.)
        y,entry=run([0,1,1,0],'hydraulic')
        np.testing.assert_array_equal(y,0)
        self.assertEqual(entry['extracted_m3'],0.)

    def test_nonphysical(self):
        with self.assertRaises(ValueError):
            drain.forest(np.arange(2),np.array([1,0]),np.ones(2,bool))

def native(work):
    # Use the actual compiled repose operator with an unequal-area stencil.
    coastal.grow.engine(work.resolve())
    import form
    m=line(11)
    def sample(pile):
        rock=np.linspace(4.,-3.,m.N)
        base=np.ones(m.N)*.2
        loose=base+pile/m.area
        b=rock+loose
        original=b.copy()
        info=coastal.relax(form.lib,m,0.,b,loose,pile)
        np.testing.assert_allclose(b-loose,rock,rtol=0,atol=1.e-11)
        np.testing.assert_allclose((loose-base)@m.area,pile.sum(),rtol=0,atol=1.e-9)
        assert (loose>=base-1.e-12).all()
        if pile.sum():
            assert abs(b-original).max()>1. and info['moved_m3']>0.
        else:np.testing.assert_array_equal(b,original)
        return info
    print('retained',sample(np.zeros(m.N)))
    print('slump',sample(np.where(np.arange(m.N)==4,530.,0.)))

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--native':native(Path(sys.argv[2]))
    else:unittest.main()
