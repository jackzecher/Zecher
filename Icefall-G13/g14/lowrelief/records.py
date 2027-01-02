"""Repack and inspect small numerical records. No executables, meshes or source raster tiles."""
from argparse import ArgumentParser
import csv
import gzip
from hashlib import sha1,sha256
import json
from pathlib import Path

import compare as c
import islands
import observe
import survey as s

LAB=c.HERE/'evidence'
ORIGINAL='222b024393dc233e88b45664547c830dbb4ed7e8'
CONTROLS='f57cb0cb1edb97ea8281fe5e6a3af617e5f69612'
ISLANDS='f9d622c75caff7465670530735a0de7315d811a8'
REVIEW='Icefall-G13/g14/review/evidence/'
TRIAL=('standard','water','rounding')


def sources():
    return {
        'local':{key+'.json':('local','observe.py') for key in observe.names()},
        'trial':{f'L1/{arm}-{seed}.json':(CONTROLS,REVIEW+f'L1/{arm}-{seed}.json')
                 for seed in s.SEEDS for arm in TRIAL},
        'island':{
            'real-islands.json':(ORIGINAL,REVIEW+'lakes/real-islands.json'),
            **{'L1c/'+k.replace(' ','')+'.json':(ISLANDS,REVIEW+'L1c/'+k.replace(' ','')+'.json')
               for k in islands.AREAS}}}


def fingerprint(key,value,origin):
    # Blob ID for locating the exact text on GitHub, plus the digest of the record itself.
    raw=value.encode()
    ident=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    return dict(record=key,sha256=sha256(raw).hexdigest(),blob=ident,commit=origin[0],source=origin[1])


def pack(raw,archives,inputs,manifest):
    """Store the original JSON text verbatim, including line endings, in gzip JSON dictionaries."""
    archives.mkdir(exist_ok=True,parents=True)
    inventory=[]
    for tag,members in inputs.items():
        group={k:(raw/k).read_bytes().decode('utf-8') for k in members}
        for key,value in group.items():
            json.loads(value)
            inventory.append(fingerprint(key,value,members[key]))
        with (archives/(tag+'.json.gz')).open('xb') as f:
            with gzip.GzipFile(fileobj=f,mode='wb',filename='',mtime=0) as gz:
                gz.write(json.dumps(group,separators=(',',':')).encode())
    c.write(archives/manifest,inventory)


def unpack(archives,out,inputs,manifest):
    """Validate the embedded bytes for only the known input names before creating any records."""
    with (archives/manifest).open(newline='') as f:
        rows=list(csv.DictReader(f))
    raw={}
    inventory=[]
    for tag,members in inputs.items():
        with gzip.open(archives/(tag+'.json.gz')) as f:
            blob=f.read(2**20+1)
        s.verify(len(blob)<=2**20,'record bundle too large')
        group=json.loads(blob)
        s.verify(set(group)==set(members),'record list changed')
        for name,origin in members.items():
            inventory.append(fingerprint(name,group[name],origin))
            raw[name]=group[name]
    s.verify(inventory==rows,f'{manifest} changed')
    for name,value in raw.items():
        p=out/name
        p.parent.mkdir(exist_ok=True,parents=True)
        with p.open('xb') as f:
            f.write(value.encode())


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('pack','unpack'))
    cli.add_argument('source',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    (pack if args.mode=='pack' else unpack)(args.source,args.out,sources(),'records.csv')
