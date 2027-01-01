"""Replace just the plant mesh generator body and its two shaders in a new app copy."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent

def replace(text, left, right, body):
    if text.count(left) != 1:
        raise ValueError(f"expected one {left!r}")
    a = text.index(left) + len(left)
    b = text.index(right, a)
    return text[:a] + body + text[b:]

def patch(text, balanced=False):
    text = replace(text, 'function treeMesh(seed,cl,sub){',
                   '  const va=gl.createVertexArray();',
                   '\n' + (HERE/('balanced.js' if balanced else 'mesh.js')).read_text())
    return replace(text, 'const PT=(()=>{const v=`', '`; const p=gl.createProgram();',
                   (HERE/'plant.vert').read_text() + '`,f=`' + (HERE/'plant.frag').read_text())

if __name__ == '__main__':
    args=sys.argv[1:]
    if len(args)!=2 and not (len(args)==3 and args[0]=='--balanced'):
        raise SystemExit("usage: python patch.py [--balanced] source.js new-output.js")
    balanced=args[0]=='--balanced' 
    source, target = [Path(p).resolve() for p in args[int(balanced):]]
    if source == target or HERE.parents[1]/'controls' in target.parents:
        raise SystemExit("Supply a new output path outside production controls.")
    candidate = patch(source.read_text(), balanced)
    with target.open('x') as out:
        out.write(candidate)
