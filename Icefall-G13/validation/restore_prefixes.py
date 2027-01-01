"""Losslessly restore deduplicated raster histories in the two published raw packages.
Compare each NPZ byte for byte with the stored digest of the original stage artifact.
Do not overwrite any existing stage. A fresh run already has all of these files.
"""
import sys,io,hashlib,json
from pathlib import Path
import numpy as np

def digest(data):
    return hashlib.sha256(data).hexdigest()

def run(folder,verify_only=False):
    records=json.loads(Path(__file__).with_name('prefixes.json').read_text())
    for s,stages in records.items():
        loc=Path(folder)/s
        if not loc.is_dir():continue
        last=loc/'stage6-hist.npz'
        if digest(last.read_bytes())!=stages['stage6-hist.npz']['sha256']:
            raise ValueError(f'Expected the original archived history in {last}')
        with np.load(last,allow_pickle=False) as z:
            raw={k:z[k] for k in z.files}
        for name,meta in stages.items():
            if name==last.name:continue
            dest=loc/name
            buf=io.BytesIO()
            np.savez(buf,**{k:x[:meta['frames']] for k,x in raw.items()})
            value=buf.getbuffer()
            if digest(value)!=meta['sha256']:
                raise ValueError(f'{dest} reconstruction failed, check NumPy version')
            if dest.exists():
                if dest.read_bytes()!=value:raise ValueError(f'{dest} present and different')
                print(dest,'existing matches')
            elif not verify_only:
                with dest.open('xb') as f:f.write(value)
                print(dest,'restored and verified')
            else:print(dest,'reconstruction verified')
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'release','--verify-only' in sys.argv)
