"""Keep the 30 m heights of the real islands on disk, so that new questions need no new download.  keep.py PART PARTS"""
import sys,os,json,numpy as np
import whole as w
I=w.W+'/../isl/';L=json.load(open(I+os.environ.get('FRAME','frame1.json')));L=[q for q in L if 80<=q['area']<=318];L=[L[i] for i in np.random.default_rng(20270102).permutation(len(L))];part,parts=int(sys.argv[1]),int(sys.argv[2]);it=iter(L[part::parts]);G=w.W+'/riv/whole/'+os.environ.get('GRIDS','g')+'/'
class Q:pass
st=Q();st.q=None
def keep(z,land,lake,sea):
    # the caller asks again up to three times after an error in the download, never after a success, so the island is the next one in the list whose file is missing
    cells=land.sum()*9e-4;c=[q for q in L[part::parts] if not os.path.exists(G+str(q['id'])+'.npz') and q['id'] not in st.done];q=c[0]
    assert abs(cells/q['area']-1)<.5,(q['id'],cells,q['area'])
    np.savez_compressed(G+str(q['id'])+'.npz',z=np.round(z*10).astype('i2' if z.max()<3200 else 'i4'),land=land,lake=lake,sea=sea,coast=q['coast'],lat=q['lat'],lon=q['lon'],id=q['id']);return dict(land_km2=cells,top_m=float(z.max()),peaks_150=0,bowls=0,lakes_1ha=0,fjords=0)
st.done=set();w.measure=keep
if __name__=='__main__':
    class Log:
        def write(s,t):
            r=json.loads(t)
            if 'error' in r:st.done.add(r['id']);print('error',t[:300],flush=True)
        def flush(s):pass
    w.real(part,parts,Log())
