"""Distribute only the enumerated evidence readers and rendered films."""
import hashlib,zipfile,sys
from pathlib import Path
from html.parser import HTMLParser

ROOT=Path(__file__).resolve().parent
NAMES=['Icefall-'+x+'.html' for x in ['Formation-Replay','Outlets','Review','River-Mouths']]
for seed in (281115,321492):
    NAMES.extend('Icefall-'+k+'-'+str(seed)+'.html' for k in ['Relief','Divides','Watershed','River-Years'])
    NAMES += ['Icefall-Deep-Time-'+str(seed)+'.mp4']


class Scan(HTMLParser):
    def __init__(self):super().__init__();self.urls=[]
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ['href','src'] and not v.startswith('https:'):self.urls.append(v.split('#')[0])


ART={'directions.png':ROOT.parent/'twins/sensitivity/directions.png',
     **{f:ROOT.parent/'coincidence/evidence'/f for f in ('terrain.svg','duration.svg')}}

def generate(path,dest):
    links=Scan()
    links.feed((ROOT/'index.html').read_text())
    assert set(links.urls)==set(NAMES)|set(ART)|{'SHA256SUMS.txt','NOTES.txt'}
    keep={f:path/f for f in NAMES}
    keep.update(ART)
    keep.update({'index.html':ROOT/'index.html','NOTES.txt':ROOT/'NOTES.txt'})
    sums={}
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        for name,source in keep.items():
            payload=source.read_bytes()
            sums[name]=hashlib.sha256(payload).hexdigest()
            member=zipfile.ZipInfo(name,(2027,1,1,0,0,0))
            z.writestr(member,payload,compress_type=zipfile.ZIP_STORED if name.endswith('.mp4') else zipfile.ZIP_DEFLATED,compresslevel=1)
        z.writestr(zipfile.ZipInfo('SHA256SUMS.txt',(2027,1,1,0,0,0)),
                   ''.join(sums[name]+'  '+name+'\n' for name in sorted(keep)))
    with zipfile.ZipFile(dest) as z:
        assert len(z.namelist())==20 and set(z.namelist())==set(keep)|{'SHA256SUMS.txt'}
        for line in z.read('SHA256SUMS.txt').decode().splitlines():
            digest,name=line.split('  ')
            assert hashlib.sha256(z.read(name)).hexdigest()==digest==sums[name]
    print(len(keep),dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest(),flush=True)


if __name__=='__main__':generate(*map(Path,sys.argv[1:]))
