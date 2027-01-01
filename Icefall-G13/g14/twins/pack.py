"""Build an offline, paired map of archived stage-one beds on their original triangles."""
from pathlib import Path
import hashlib,base64,gzip,json,sys,io
import numpy as np

BASE=Path(__file__).resolve().parent
STEPS=sorted(set([1,*range(10,331,10),73,96,237,238,250,259,332]))
SEEDS=(281115,321492)


def encode(b):
    z=gzip.compress(b,compresslevel=2,mtime=0)
    assert gzip.decompress(z)==b
    return base64.b64encode(z).decode()


def read(path):
    return json.loads(path.read_bytes())


def hash16(z):
    return hashlib.sha256(z.tobytes()).hexdigest()[:16]


def render(root,delta,reference,out,extended):
    out.mkdir(exist_ok=True,parents=True)
    table={}; metadata={}
    for seed in SEEDS:
        s=str(seed)
        g=read(delta/f'compare/{s}-stage.json')
        old=[reference/f'full{i}' if seed==281115 else delta/f'repeat321/control{i}' for i in range(2)]
        finite=[delta/f'h{i}' if seed==281115 else delta/f'repeat321/original{i}' for i in range(2)]
        layers=[delta/'c7'/f'{"history" if seed==281115 else "paired"}{i}' for i in range(2)]
        folders=old+finite
        tags=['legacy0','legacy1','C20','C21']
        audit={t:g['meta'][t]['last'] for t in tags}
        if extended:
            data=read(delta/('layer_compare' if seed==281115 else 'second_layer')/'response.json')
            assert data['complete']
            folders+=layers;tags+=['C70','C71']
            audit.update({t:data['meta'][t]['terminal'] for t in tags[-2:]})
        with np.load(root/s/'stage1.npz') as geom:
            xy=geom['xy'];tri=geom['tri'];expect=geom['f_bed']
        n=len(xy)
        assert n<65535 and tri.min()==0 and tri.max()<n and xy.min()==0 and xy.max()==38400
        mesh=xy.astype('<f4').tobytes()+tri.astype('<u2').tobytes()
        values=[];checks={}
        step_data=[json.loads(l) for l in (finite[0]/'records.jsonl').read_text().splitlines()]
        level=[r['ledger'][1] for r in step_data]
        for p,t in zip(folders,tags):
            z=np.load(p/'bed.npy',mmap_mode='r')
            assert z.shape==(333,n) and np.isfinite(z).all()
            assert hash16(z[-1])==audit[t]
            if not values:np.testing.assert_array_equal(z[-1],expect)
            else:np.testing.assert_array_equal(z[0],values[0][0])
            if (p/'records.jsonl').exists():
                records=[json.loads(l) for l in (p/'records.jsonl').read_text().splitlines()]
                assert len(records)==332
                for i,r in enumerate(records):
                    assert level[i]==r['ledger'][1]
                    assert r['bed']==hash16(z[i+1])
            values.append(z)
            checks[t]=hashlib.sha256(z.tobytes()).hexdigest()
        stats={}
        for a,b in [(i,i+1) for i in range(0,len(values),2)]+[(0,2)]+([(2,4)] if extended else []):
            # Each statistic uses float64 over the entire mesh, including
            # sea floor, before display encoding.
            series=[]
            for u,v in zip(values[a][1:],values[b][1:]):
                ad=np.abs(v-u)
                series.append([float(ad.mean()),float(ad.max()),int(np.argmax(ad)),int((ad>1).sum())])
            stats[f'{a}.{b}']=series
        frames=[];max_error=0.
        for step in STEPS:
            full=np.stack([v[step] for v in values])
            origin=int(round((full.min()+full.max())*.5))
            t=np.rint((full-origin)*10.)
            assert np.abs(t).max()<=32767
            quant=t.astype('<i2')
            max_error=max(max_error,float(np.max(np.abs(origin+quant.astype(float)/10-full))))
            frames.append(dict(origin=origin,data=encode(quant.tobytes()),step=step,sea=level[step-1]))
        assert max_error<.0500001
        table[s]=dict(n=n,mesh=encode(mesh),count=len(tags),stats=stats,frames=frames)
        metadata[s]=dict(n=n,triangles=len(tri),mesh_sha256=hashlib.sha256(mesh).hexdigest(),fields=checks,
                         steps=STEPS,max_height_error=max_error,
                         max_coordinate_error=float(abs(xy.astype('f4')-xy).max()))
        print(s,n,len(frames),max_error,flush=True)
    main=(BASE/'index.html').read_text()
    for token,name in (('@STYLE@','view.css'),('@APP@','view.js')):
        main=main.replace(token,(BASE/name).read_text())
    app=out/'Icefall-Formation-Replay.html'
    main=main.replace('@DATA@',json.dumps(table,allow_nan=False,separators=(',',':')))
    app.write_text(main)
    metadata['app']=hashlib.sha256(app.read_bytes()).hexdigest()
    (out/'archive.json').write_text(json.dumps(metadata,indent=1)+'\n')
    print(app.stat().st_size,flush=True)


if __name__=='__main__':
    assert len(sys.argv) in (5,6)
    render(*map(Path,sys.argv[1:5]),extended=len(sys.argv)==6 and sys.argv[5]=='--layers')
