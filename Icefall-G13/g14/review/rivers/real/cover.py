"""Mosaic of the survey previews at 32 m beside the satellite heights: where there is laser survey, and how steep and high it is."""
import numpy as np
R=np.load('../../real/prev.npy',allow_pickle=True);A=np.load('area32.npy',mmap_mode='r');ny,nx=A.shape;x0,y1=1146400.,5046000.;Z=np.full((ny,nx),np.nan,'f4')
for t,k,b,a in R:
    a=a[::2,::2];i,j=int(round((y1-b[3])/32)),int(round((b[0]-x0)/32));i0,j0=max(i,0),max(j,0);q=a[i0-i:,j0-j:][:ny-i0,:nx-j0];s=(slice(i0,i0+q.shape[0]),slice(j0,j0+q.shape[1]));Z[s]=np.where(np.isfinite(q),q,Z[s])
np.save('lidar32.npy',Z);print('surveyed %.3f of the map'%np.isfinite(Z).mean())
