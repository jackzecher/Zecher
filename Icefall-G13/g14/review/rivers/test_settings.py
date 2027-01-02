"""Known places for falls through the counter: into a lake, two beside each other, with a shelf, in a long cliff, set back in it; and a stream net with a known number of branches."""
import numpy as np,riverfeat as R
n=1920;y,x=np.mgrid[0:n,0:n].astype('f8');show=lambda o,ks:{k:(round(o[k],2) if isinstance(o[k],float) else o[k]) for k in ks}
K=['falls_n','falls_at_lake','falls_beside','falls_with_shelf','falls_in_cliff','falls_set_back','falls3_river'];one=lambda o,k:round(o[k]*o['stream_km']['small' if k!='falls3_river' else 'river'])
def land(cliffs,streams,slot=0.,slope=.02,cut=3.):
    """Ground that rises away from row 0 with cliffs (row, height) right across, and streams (column) 3 m deep in it. slot: how far a stream has cut back into the cliff."""
    b=50+slope*y
    for at,h in cliffs:
        edge=np.full((n,n),float(at))
        if slot:
            for c in streams:edge=np.where(np.abs(x-c)<=8,at+slot,edge)
        b=b+h*(y>=edge)
    d=np.min([np.abs(x-c) for c in streams],0);return b-np.maximum(0,cut-d*.3)+np.minimum(d,200)*.02
a=R.measure(land([(800,14.)],[960]),[(n-1.,960.,5.)]);print('one fall in a long cliff',show(a,K));assert one(a,'falls_n')==a['falls_n']*a['stream_km']['small'] or a['falls_n']==1
assert a['falls_n']==1 and one(a,'falls_in_cliff')==1 and one(a,'falls_set_back')==0 and one(a,'falls_beside')==0 and one(a,'falls_at_lake')==0 and one(a,'falls3_river')==1 and a['in_valley']>.95
b=R.measure(land([(800,14.)],[930,990]),[(n-1.,930.,2.),(n-1.,990.,1.)]);print('two beside each other  ',show(b,K));assert b['falls_n']==2 and one(b,'falls_beside')==2 and one(b,'falls3_river')==0
c=R.measure(land([(800,9.),(816,9.)],[960]),[(n-1.,960.,1.)]);print('a shelf 16 m wide      ',show(c,K));assert one(c,'falls_with_shelf')==1
d=R.measure(land([(800,14.)],[960],slot=30.),[(n-1.,960.,1.)]);print('set back 30 m          ',show(d,K));assert one(d,'falls_set_back')==1 and one(d,'falls_in_cliff')==1
z=land([(800,14.)],[960]);lake=(y<800)&(y>640)&(np.abs(x-960)<90);z[lake]=z[lake].min();e=R.measure(z,[(n-1.,960.,1.)]);print('into a lake            ',show(e,K+['lakes_on_streams']));assert one(e,'falls_at_lake')==1 and round(e['lakes_on_streams']*e['km2'])==1
hill=np.where(np.abs(x-960)<8,0,0)+50+.02*y+8*np.exp(-((x-960)/20)**2)*0+np.minimum(np.abs(x-960)*-.02,0)-np.maximum(0,0);f=R.measure(50+.02*y-.01*np.abs(x-960)+0*hill,[(n-1.,960.,5.)]);print('a river on a ridge      in_valley %.2f'%f['in_valley']);assert f['in_valley']<.2
g=np.random.default_rng(2);from scipy import ndimage as ndi
q=sum(ndi.gaussian_filter(g.standard_normal((n,n)),s)*s**1.9 for s in(4,8,16,32,64));h=R.measure(100+.05*y+q*.35,[]);print('random hills: orders',h['orders'],'branching %.1f (random nets have 4)'%h['branching']);assert 3<h['branching']<5.5
print('all places counted as built')
