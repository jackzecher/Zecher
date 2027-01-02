import numpy as np,openwater
# a 1-D chain of 8 points 10 m apart: 0..2 open water, 3..5 dry, 6 lagoon (not good), 7 dry
n=8;p=np.r_[0,1,3,5,7,9,11,13,14].astype('i4');nb=np.array([1,0,2,1,3,2,4,3,5,4,6,5,7,6],'i4');L=np.full(14,10.);good=np.array([1,1,1,0,0,0,0,0],bool)
to,d=openwater.nearest(p,nb,L,np.array([3,5,7]),good,45.);print(to,d);assert to.tolist()==[2,2,-1] and d[:2].tolist()==[10.,30.];print('nearest open water: right')

# the same chain: 0..2 open, 3 a dry bar, 4 and 5 a closed lagoon with room for 100 and 200, 6 and 7 dry
open_=np.array([1,1,1,0,0,0,0,0],bool);room=np.array([0,0,0,0,100.,200.,0,0])
got,rest,d=openwater.onward(p,nb,L,np.array([5]),np.array([1000.]),open_,room,500.);print(got,rest,d);assert got.tolist()==[0,0,700,0,100,200,0,0] and rest[0]==0 and d[0]==30
got,rest,d=openwater.onward(p,nb,L,np.array([5,6]),np.array([80.,300.]),open_,room,500.);print(got,rest,d);assert got.tolist()==[0,0,80,0,100,200,0,0] and rest.sum()==0 and d.tolist()==[0.,40.]
got,rest,d=openwater.onward(p,nb,L,np.array([7]),np.array([500.]),open_,room,35.);print(got,rest,d);assert got.tolist()==[0,0,0,0,100,200,0,0] and rest.tolist()==[200.];print('closed lagoon fills first, the rest goes on: right')
