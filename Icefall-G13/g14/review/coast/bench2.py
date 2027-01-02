"""Engine against the faster copy on the two slowest steps, processor seconds on one core.  bench2.py FOLDER spread|creep"""
import sys,time,ctypes as ct,numpy as np,where
E=ct.CDLL(str(where.WORK/'X/build/engine/land.so'));Q=ct.CDLL(str(where.WORK/'fast2.so'));v=lambda a:a.ctypes.data_as(ct.c_void_p);d=ct.c_double;what=sys.argv[2];f=np.load(f'{sys.argv[1]}/{what}.npz');n=13 if what=='spread' else 16;a=[f[f'a{i}'] for i in range(n)];N=int(a[0]);print(what,'at year',float(f['t']),'| points',N,flush=True);O=[]
if what=='spread':
    for L,name,extra in((Q,'spread_m2',(2,1,d(1.2))),(E,'spread_pc',())):
        bed,sed=a[10].copy(),a[11].copy();m=np.zeros(8);t=time.process_time();k=getattr(L,name)(N,v(a[1]),v(a[2]),v(a[3]),v(a[4]),v(a[5]),v(a[6]),v(a[7]),d(float(a[8])),9000,v(bed),v(sed),d(1.),v(m),*extra);t=time.process_time()-t;O.append(bed);print('  %-10s %7.2f s  passes %5d  points %d  error left %.4f of %.4f m'%(name,t,k,m[0],m[3],m[4]),flush=True)
    D=O[0]-O[1];A=a[5];M=O[1]-a[10];print('  moved %.0f m3, up to %.1f m | answers differ by at most %.4f m, %.0f m3 in all'%((abs(M)*A).sum()/2,abs(M).max(),abs(D).max(),(abs(D)*A).sum()/2))
else:
    print('  small steps',int(a[12]))
    for L,name,th in((E,'creep_mix',()),(Q,'creep_mix_now',(1,))):
        bed,sed=a[14].copy(),a[15].copy();t=time.process_time();getattr(L,name)(N,v(a[1]),v(a[2]),v(a[3]),v(a[4]),v(a[5]),v(a[6]),v(a[7]),v(a[8]),d(float(a[9])),d(float(a[10])),int(a[11]),int(a[12]),v(a[13]),v(bed),v(sed),*th);t=time.process_time()-t;O.append((bed,sed));print('  %-14s %7.2f s'%(name,t),flush=True)
    print('  same to the last digit:',np.array_equal(O[0][0],O[1][0]) and np.array_equal(O[0][1],O[1][1]))
