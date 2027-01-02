"""Every sea island of 75 to 500 km2 in the coasts named below, from GSHHG 2.3.7 high resolution, level 1"""
import zipfile,struct,json,sys,numpy as np
z=zipfile.ZipFile(sys.argv[1]); b='GSHHS_shp/h/GSHHS_h_L1'; d=z.read(b+'.dbf'); s=z.read(b+'.shp'); n,hl,rl=struct.unpack('<IHH',d[4:12]); F=[]; o=32
while d[o]!=13: F.append((d[o:o+11].split(b'\0')[0].decode(),d[o+16])); o+=32
def rec(i):
    r=d[hl+i*rl+1:hl+(i+1)*rl]; q=0; out={}
    for k,w in F: out[k]=r[q:q+w].decode('latin1').strip(); q+=w
    return out
BOX=dict(alaska_bc=(48,61,-155,-122),chile=(-56,-41.5,-76.5,-65),norway=(58,71.5,4,32),scotland=(55,61,-9,-.5),fiordland=(-48,-45,166,169))
L=[]; o=100
for i in range(n):
    L_=struct.unpack('>I',s[o+4:o+8])[0]*2; c=s[o+8:o+8+L_]; o+=8+L_; r=rec(i)
    if i==0: print(r)
    a=float(r['area'])
    if not 75<=a<=500: continue
    x0,y0,x1,y1=struct.unpack('<4d',c[4:36]); np_,nq=struct.unpack('<2I',c[36:44]); p=np.frombuffer(c[44+4*np_:],'<f8').reshape(-1,2)[:struct.unpack('<2I',c[44:52])[1] if np_>1 else nq]
    x,y=(x0+x1)/2,(y0+y1)/2; x-=360*(x>180)
    for g,(a0,a1,o0,o1) in BOX.items():
        if a0<=y<=a1 and o0<=x<=o1: L.append(dict(id=r['id'],coast=g,lat=round(y,4),lon=round(x,4),area=a,box=[x0,y0,x1,y1],poly=p.round(5).tolist()))
json.dump(L,open(sys.argv[2],'w')); import collections; print(len(L),collections.Counter(q['coast'] for q in L))
for g in BOX: print(g,[(q['lat'],q['lon'],round(q['area'])) for q in L if q['coast']==g][:60])
