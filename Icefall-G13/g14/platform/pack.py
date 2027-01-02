"""Compile machine-readable W3 path records into one indexed archive per geometry and rule."""
import csv,gzip,sys,shutil
from pathlib import Path


def pack(root,out):
    out.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(root/'summary.json',out/'summary.json')
    for f in sorted(root.glob('*-rays.csv.gz')):
        key=f.name[:-12]
        shutil.copyfile(f,out/f.name)
        for entry in ('saturated','surplus'):
            with gzip.open(out/f'{key}-{entry}.csv.gz','wt',newline='') as z:
                w=csv.writer(z)
                for step in [2.5,5,15,30,60,120,240]:
                    with gzip.open(root/f'{key}-{entry}-{step:g}.csv.gz','rt') as b:
                        r=csv.reader(b)
                        first=next(r)
                        if step==2.5:w.writerow(['spacing_m',*first])
                        for row in r:w.writerow([step,*row])


if __name__=='__main__':
    pack(*map(Path,sys.argv[1:]))
