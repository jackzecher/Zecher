"""Change the length exponent convention in an isolated five-mode build."""
from pathlib import Path
import sys,argparse,hashlib,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'performance'))
import stage

def edit(text):
    text=stage.one(text,'a,l0,l1=1.88,250.,12000.; N=4200;',
                   'a,l0,l1=2.88,250.,12000.; N=4200;')
    return stage.one(text,'power law, exponent about 1.9,','power law, cumulative exponent about 1.9,')

def generate(dest):
    stage.generate(dest,stage.DEFAULT)
    f=dest/'engine/world.py'
    raw=f.read_text()
    expected=stage.BASE/'engine/world.py'
    if raw!=expected.read_text():raise ValueError('unmatched parent')
    f.write_text(edit(raw))
    files=sorted([*(dest/'engine').glob('*.py'),*(dest/'engine').glob('*.cpp'),
                  *(dest/'engine').glob('*.hpp'),dest/'run.py'])
    record=dict(parent=hashlib.sha256(expected.read_bytes()).hexdigest(),
                layers=list(stage.DEFAULT),inputs={str(p.relative_to(dest)):hashlib.sha256(p.read_bytes()).hexdigest()
                                                    for p in files})
    (dest/'fabric.json').write_text(json.dumps(record,indent=1)+'\n')

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('dest',type=Path)
    generate(a.parse_args().dest)
