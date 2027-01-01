"""Geometry replay when the parent viewer already contains a candidate mesh."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,subprocess,sys
from patch import HERE, patch, replace
text=Path(sys.argv[1]).read_text()
stock=replace(text,'function treeMesh(seed,cl,sub){','  const va=gl.createVertexArray();',(HERE/'legacy.js').read_text())
with TemporaryDirectory(dir=HERE) as tmp:
    src=Path(tmp)/'baseline.js'
    src.write_text(stock)
    for balanced,name in enumerate(['check','balanced']):
        out=Path(tmp)/(name+'.js')
        out.write_text(patch(stock,balanced))
        subprocess.run(['node','--check',out],check=True)
        actual=json.loads(subprocess.check_output(['node',HERE/'check.js',src,out]))
        if actual!=json.loads((HERE/(name+'.json')).read_text()):
            raise ValueError('Geometry changed for '+name)
        print(name,'matches recorded mesh measurements')
