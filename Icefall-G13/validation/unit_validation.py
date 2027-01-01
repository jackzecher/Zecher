"""Local unit and negative controls. No actual islands are altered."""
from measure import Field,_accumulate as _acc, process_ledgers
import numpy as np
from fine import measure

def run():
    x=np.array([[0.,0.],[9.,0.],[10.,3.],[10.,10.],[0.,10.],[2.2,3.2],[10.,0.]])
    from scipy.spatial import Delaunay
    g=Field(x,Delaunay(x).simplices,0.,40,.25)
    xx,yy=np.meshgrid(np.arange(.125,10.,.25),np.arange(9.875,0,-.25))
    np.testing.assert_allclose(g(20+3*x[:,0]-4*x[:,1]),20+3*xx-4*yy,rtol=0,atol=1e-10)
    oc=np.array([True,False,False,False])
    rec=np.array([0,0,1,1])
    order=np.arange(4)
    area=np.array([1.,2.,3.,4.])
    runoff=np.array([0.,3.,1.,.5])
    ar,q,ids=_acc(order,rec,area,runoff,oc)
    np.testing.assert_array_equal(ar,np.array([0.,9.,3.,4.]))
    np.testing.assert_array_equal(q,np.array([0.,11.,3.,2.]))
    np.testing.assert_array_equal(ids,np.array([-1,1,1,1]))
    for invalid in [np.array([0,1,1,1]),np.array([0,2,1,1])]:
        try:_acc(order,invalid,area,runoff,oc)
        except ValueError:pass
        else:raise ValueError('Broken graph accepted')
    ledger=np.zeros((1,46))
    ledger[0,[3,4,5]]=[500.,400.,.75]
    ledger[0,[23,24,25,26,27,28]]=[32.,15.,11.,8.,1.,3.]
    totals=process_ledgers(ledger)
    assert totals['water_relative_max']==0. and totals['atmospheric_only_relative_max']>0.001
    assert totals['solid_relative_max']==.0015
    missing=measure([{'n':f'rank{i}'} for i in range(1,4)],{})
    assert all(v['verdict']=='UNVERIFIED' for v in missing['result']['rank'].values())
    print("Affine transfer, analytic drainage, routing rejects and missing coverage verified")
if __name__=='__main__':
    run()
