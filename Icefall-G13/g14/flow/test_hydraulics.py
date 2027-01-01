"""Falsification cases for the refinement experiment. Run from Icefall-G13."""
import unittest
from pathlib import Path
import tempfile
import numpy as np
import grid
import survey
import convey
import hydraulics as h


def data(n=160, m=25):
    rng=np.random.default_rng(812083)
    mean=rng.uniform(.004,1.5,n)
    half=rng.uniform(.1,5,n)
    bank=mean*rng.uniform(1.05,3,n)
    bend=rng.uniform(-.49,.49,n)
    datum=rng.uniform(0,1900,n)
    params=np.stack([datum,half,mean,bank,bend],axis=1)
    mesh=np.zeros((n,m,2))
    mesh[:,:,0]=datum[:,None]+bank[:,None]
    return mesh,params


class HydraulicCases(unittest.TestCase):
    def test_clear_section(self):
        mesh,p=data()
        stage,r,_=h.free_sections(mesh,p)
        np.testing.assert_allclose(stage,p[:,0],rtol=0,atol=1.e-11)
        self.assertLess(r,1.e-8)

    def test_uniform_cover(self):
        for m in (13,25,33):
            mesh,p=data(m=m)
            mesh[:,:,1]=.55
            stage,r,_=h.free_sections(mesh,p)
            np.testing.assert_allclose(stage,p[:,0]+.55,rtol=0,atol=5.e-10)
            self.assertLess(r,1.e-8)

    def test_obstruction_monotonicity(self):
        mesh,p=data()
        base,*_=h.free_sections(mesh,p)
        for lo,hi in [(10,14),(1,13),(0,25)]:
            mesh[:,lo:hi,1]+=.21
            result,*_=h.free_sections(mesh,p)
            self.assertTrue(np.all(result>=base-2.e-10))
            base=result

    def test_cutbank_and_deep_trough(self):
        mesh,p=data()
        mesh[:,:,0]=p[:,0,None]-2.
        stage,_,active=h.free_sections(mesh,p)
        self.assertEqual(active,len(p))
        a,fast,over,open_edges,deficit=h.final_sections(mesh,p,stage,np.ones(len(p))*.01)
        np.testing.assert_allclose(a,p[:,1]*4.,rtol=0,atol=1.e-10)
        self.assertEqual((fast,over,open_edges,deficit),(0,0,len(p),0.))

    def test_match_independent_bisection(self):
        rng=np.random.default_rng(881)
        for m in (13,25,33):
            mesh,p=data(m=m)
            mesh[:,:,0]-=rng.uniform(0,2,size=(len(p),m))
            mesh[:,:,1]=rng.uniform(0,1.5,size=(len(p),m))
            datum,half,mean,bank,bend=p.T
            u=np.linspace(-1,1,m)
            x=u+bend[:,None]*(1-u**2)
            delta=np.diff(x,axis=1)*.25
            w=np.pad(delta,((0,0),(0,1)))+np.pad(delta,((0,0),(1,0)))
            depth=mean[:,None]-bank[:,None]*u**2
            target=(w*np.maximum(0.,depth)**(5./3.)).sum(1)
            z=np.minimum(datum[:,None]-depth,mesh[:,:,0])+mesh[:,:,1]
            level,_=convey.invert(z,target,w)
            bounded=np.maximum(level,datum)
            stage,_,_=h.free_sections(mesh,p)
            np.testing.assert_allclose(stage,bounded,rtol=0,atol=1.e-9)
            area,_,_,_,_=h.final_sections(mesh,p,stage,np.ones(len(p)))
            actual=2*half*(w*np.maximum(0.,bounded[:,None]-z)).sum(axis=1)
            np.testing.assert_allclose(area,actual,rtol=0,atol=2.e-8)

    def test_zero_supply_rejected(self):
        mesh,p=data()
        with self.assertRaises(ValueError):
            h.final_sections(mesh,p,p[:,0],np.zeros(len(p)))
        mesh[0,2,1]=-.01
        with self.assertRaises(ValueError):
            h.free_sections(mesh,p)

    def test_pond_at_confluence(self):
        links=[(0,3,6),(3,6,6),(6,9,-1)]
        original=np.array([7.,4.,8.,6.,5.,3.,2.,4.,1.])
        stage=h.backwater(original,links)
        native=original.copy()
        convey.pond(native,links)
        np.testing.assert_equal(stage,native)
        np.testing.assert_equal(stage,[7.,4.,4.,6.,5.,4.,4.,4.,1.])
        high=h.backwater(original,links,'maximum')
        np.testing.assert_equal(high,[8.,8.,8.,8.,8.,8.,8.,4.,1.])
        for datum in [4.,6.,10.]:
            source=original.copy()
            source[-1]=datum
            elevated=h.backwater(source,links)
            self.assertTrue((elevated>=stage).all())
            self.assertEqual(elevated[2],elevated[5])
            self.assertEqual(elevated[2],elevated[6])
            stage=elevated

    def test_invalid_graph(self):
        for links in [[(0,2,2),(2,4,0)],[(0,2,3),(2,4,-1)],[(0,2,-1)],[(0,2,-1),(1,4,0)]]:
            with self.assertRaises(ValueError):
                h.backwater(np.arange(4.),links)

    def test_integral(self):
        A={'rx':np.array([0.,3.,6.,100.,100.]),'ry':np.array([0.,4.,8.,9.,10.])}
        links=[(0,3,-1),(3,5,-1)]
        for n in [1,5,10,20]:
            off=survey.layout(A,links,n)
            d=grid.quadrature(A,off,links)
            self.assertAlmostEqual(d.sum(),11.)
            self.assertAlmostEqual(d[:off[3]]@np.linspace(1,4,off[3]),25.)
        mesh,p=data()
        mesh[:,:,1]=10.
        self.assertFalse(h.area_at_reference(mesh,p,np.zeros(len(p))).any())

    def test_nested_sampling(self):
        A={'rx':np.array([0.,3.5,8.,3.5,3.5]),'ry':np.array([0.,0.,3.,-3.,0.])}
        for k in ['rw','rz','rmean','rbank','rbend','rq']:
            A[k]=np.arange(1.,6.)
        links=[(0,3,-1),(3,5,0)]
        dense=survey.layout(A,links,20)
        points=survey.profiles(A,dense,0,dense[-1])
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            meta=dict(factor=20,block=19,panels=24,sections=int(dense[-1]))
            (d/'provenance.json').write_text(grid.json.dumps(meta))
            v=np.arange(dense[-1]*25*2,dtype='<f4').reshape(-1,25,2)
            for i in range(0,len(v),19):
                v[i:i+19].tofile(d/f'{i:09d}.bin')
            for f in [1,5,10,20]:
                cuts=survey.layout(A,links,f)
                ix=np.concatenate([np.arange(a,b,20//f) for a,b in zip(dense,dense[1:])])
                np.testing.assert_allclose(points[ix],survey.profiles(A,cuts,0,cuts[-1]))
                # Crossing an endpoint and a batch boundary must keep every intended sample once.
                blocks=list(grid.blocks({'rivers':links},A,d,20//f,2))
                np.testing.assert_equal(np.concatenate([b[1] for b in blocks]),v[ix,::2])
                np.testing.assert_equal(np.concatenate([b[2] for b in blocks])[:,1],points[ix,4])
                self.assertEqual(blocks[-1][0].stop,cuts[-1])


if __name__=='__main__':
    unittest.main(verbosity=2)
