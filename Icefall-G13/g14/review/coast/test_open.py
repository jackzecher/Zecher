import numpy as np,openwater
# a 1-D chain of 8 points 10 m apart: 0..2 open water, 3..5 dry, 6 lagoon (not good), 7 dry
n=8;p=np.r_[0,1,3,5,7,9,11,13,14].astype('i4');nb=np.array([1,0,2,1,3,2,4,3,5,4,6,5,7,6],'i4');L=np.full(14,10.);good=np.array([1,1,1,0,0,0,0,0],bool)
to,d=openwater.nearest(p,nb,L,np.array([3,5,7]),good,45.);print(to,d);assert to.tolist()==[2,2,-1] and d[:2].tolist()==[10.,30.];print('nearest open water: right')
