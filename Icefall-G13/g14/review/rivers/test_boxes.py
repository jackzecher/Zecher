"""Several squares of finer points in one run: one square gives exactly the points it gave before, two squares give both."""
import os,sys,importlib.util,numpy as np
S=os.environ['COAST_WORK'];P=240./13
def load(f,n):
    q=importlib.util.spec_from_file_location(n,f);m=importlib.util.module_from_spec(q);q.loader.exec_module(m);return m
a,b=load(S+'/code/fine_mesh.py','a'),load(S+'/riv/code/fine_mesh.py','b');g=np.random.default_rng(3);n=int(9600/P);p=(np.indices((n,n)).reshape(2,-1).T[:,::-1]+g.uniform(.1,.9,(n*n,2)))*P+9600
one=[12000.,12000.,13920.,13920.];two=[one,[15360.,14400.,17280.,16320.]];A=a.refine(p,20,1,dict(m=4,box=one));B=b.refine(p,20,1,dict(m=4,box=one));assert np.array_equal(A[0],B[0]) and np.array_equal(A[1],B[1]);F=dict(m=4,box=one);assert np.array_equal(a.order(A[0],20,A[1],F),b.order(B[0],20,B[1],F))
C=b.refine(p,20,1,dict(m=4,box=two))[0];ins=lambda q,x:((q[:,0]>=x[0])&(q[:,0]<x[2])&(q[:,1]>=x[1])&(q[:,1]<x[3])).sum();print('points in the two squares:',ins(C,two[0]),ins(C,two[1]),'| one square alone:',ins(B[0],one));assert abs(ins(C,two[0])-ins(B[0],one))<50 and ins(C,two[1])>.9*ins(C,two[0]);print('several squares pass')
