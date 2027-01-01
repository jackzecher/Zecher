"""Node EXPORT_TEST_MESH=1; CPU-only silhouettes to inspect trunk and crown alignment."""
import numpy as np,json
from PIL import Image
size=310
trunk=np.array([94,69,49]); leaf=np.array([67,118,49])
img=np.full((size*3,size*4,3),[234,235,231],np.uint8)
for x,seed in enumerate([11,23,37,5]):
    mesh=json.load(open('debug-%d.json'%seed))
    p=np.array(mesh['v']).reshape(-1,7); q=np.array(mesh['ix']).reshape(-1,3)
    for y,theta in enumerate([0,1.7,3.7]):
        tile=img[y*size:(y+1)*size,x*size:(x+1)*size]
        z=np.full((size,size),-2.)
        c,s=np.cos(theta),np.sin(theta)
        mat=np.array([[c,s,0],[0,0,-1],[-s,c,0]])
        uv=p[:,:3]@mat.T
        uv[:,:2]=(uv[:,:2]+np.array([.55,1.06]))*size/1.1
        l=(p[:,3:6]@mat.T@[-.4,-.72,.55])*.45+.75
        for ids in q:
            a,b,d=uv[ids]
            i0,j0=np.maximum(np.floor(uv[ids,:2].min(axis=0)).astype(int),0)
            i1,j1=np.minimum(np.ceil(uv[ids,:2].max(axis=0)).astype(int),size)
            if i1<=i0 or j1<=j0: continue
            j,i=np.mgrid[j0:j1,i0:i1]
            a0,b0=b-a,d-a
            den=a0[0]*b0[1]-a0[1]*b0[0]
            if abs(den)<1e-8:continue
            u=((i-a[0])*b0[1]-(j-a[1])*b0[0])/den
            v=((j-a[1])*a0[0]-(i-a[0])*a0[1])/den
            w=1-u-v
            depth=a[2]+a0[2]*u+b0[2]*v
            m=(w>=0)&(u>=0)&(v>=0)&(depth>z[j,i])
            z[j[m],i[m]]=depth[m]
            color=leaf if p[ids[0],6]>0 else trunk
            tile[j[m],i[m]]=color[None,:]*(u*l[ids[1]]+v*l[ids[2]]+w*l[ids[0]])[m,None]
Image.fromarray(img).save('silhouette.png')
