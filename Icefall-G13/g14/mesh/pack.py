"""Diagnostic viewers for direct native triangle evaluation with frozen hydraulics."""
from pathlib import Path
import argparse, json, gzip, base64, struct, sys
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'flow'))
import survey
import pairing


def write_binary(original,path,state,seed,route):
    hd,body,a=survey.load(original,seed,path.parent/'base')
    with np.load(state,allow_pickle=False) as z:
        if int(z['seed'])!=seed or float(z['t'])!=0.:raise ValueError('unexpected state')
        print("paired links",pairing.check(hd,a,z),flush=True)
        xyz=np.column_stack([z['xy']-hd['origin'],z['f_bed']]).astype('<f4')
        tri=z['tri']
    # Keep whole original triangles which touch the export square.
    inside=np.ones(len(tri),bool)
    for dim in [0,1]:
        w=xyz[:,dim][tri]
        inside&=(w.max(axis=1)>=0.)&(w.min(axis=1)<=25600.)
    tri=tri[inside]
    ids,rev=np.unique(tri.ravel(),return_inverse=True)
    if len(ids)>=2**24 or not np.isfinite(xyz[ids]).all():raise ValueError('native vertex limit')
    tri=rev.reshape(-1,3)
    xyz=xyz[ids]
    area=(xyz[tri[:,1],0]-xyz[tri[:,0],0])*(xyz[tri[:,2],1]-xyz[tri[:,0],1])
    area-=(xyz[tri[:,1],1]-xyz[tri[:,0],1])*(xyz[tri[:,2],0]-xyz[tri[:,0],0])
    if area.min()<=0.:raise ArithmeticError('nonpositive triangle orientation after quantization')
    if route=='chord':
        # Reset intermediate coordinates only. All original samples, heights,
        # slopes, widths, discharges and rises remain available for comparison.
        body=bytearray(body)
        off=0
        for f in hd['fields']:
            n=int(np.prod(f['shape']))*dict(d16=2,d8=1,f4=4)[f['enc']]
            if f['name'] in ['rx','ry']:
                q=np.frombuffer(body,'<f4',count=n//4,offset=off)
                for i,j,_ in hd['rivers']:
                    if (j-i)%2==0:raise ValueError('invalid reach parity')
                    q[i+1:j:2]=.5*(q[i:j-2:2]+q[i+2:j:2])
            off+=n
        del q
    payload=[]
    for name,field in [('nativeXYZ',xyz),('nativeTri',tri)]:
        hd['fields'].append(dict(name=name,shape=list(field.shape),enc='f4'))
        payload.append(field.astype('<f4',copy=False).tobytes())
    hd['surface_trial']=route
    h=json.dumps(hd).encode()
    h+=b' '*((-len(h))%4)
    raw=struct.pack('<I',len(h))+h+body+b''.join(payload)
    path.write_bytes(gzip.compress(raw,3,mtime=0))
    print('seed, points, faces, bytes',seed,len(xyz),len(tri),path.stat().st_size,flush=True)


def replace(text,anchor,repl):
    if text.count(anchor)!=1:raise ValueError('ambiguous viewer revision '+anchor)
    return text.replace(anchor,repl)


def viewer(binaries,destination):
    def read(k):return (ROOT/'controls'/k).read_text()
    common=replace(read('common.glsl'),'vec3 bed0(vec2 p){','vec3 bedRaster(vec2 p){')
    anchor='uniform sampler2D uSpans,uEndpoints,uSections,uControl;'
    common=replace(common,anchor,anchor+'\n'+(HERE/'native.glsl').read_text())
    js=replace(read('app.js'),'function channelIndex(A){',(HERE/'native.js').read_text()+'\nfunction channelIndex(A){')
    js=replace(js,'T.spans=tex(0,gl.RG32F,n,n,gl.RG,gl.FLOAT,idx,false);','nativeIndex(A,idx,n);')
    js=replace(js,"b('uPond',T.pond,15);","b('uPond',T.pond,15);b('uFaces',T.faces,7);")
    h=read('index.html')
    data=''.join('<script type="text/plain" id="d'+b.stem+'">'+base64.b64encode(b.read_bytes()).decode()+'</script>\n' for b in binaries)
    for anchor,s in [('/*COMMON*/',common.strip()),('/*VERT*/',read('terrain.vert')),('/*FRAG*/',read('terrain.frag')),('<!--DATA-->',data),('/*APP*/',js)]:
        h=replace(h,anchor,s)
    destination.write_text(h)
    print(destination,len(h),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('states',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('seeds',nargs='+',type=int)
    p.add_argument('--html',type=Path,default=survey.DEMO)
    p.add_argument('--route',choices=['curve','chord'],required=True)
    opts=p.parse_args()
    folder=opts.out/opts.route
    folder.mkdir(exist_ok=True,parents=True)
    paths=[]
    for s in opts.seeds:
        b=folder/(str(s)+'.bin')
        write_binary(opts.html,b,opts.states/str(s)/'stage6.npz',s,opts.route)
        paths.append(b)
    viewer(paths,folder/'native.html')
