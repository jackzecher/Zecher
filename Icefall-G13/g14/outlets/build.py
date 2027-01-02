from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
def build(source,dest):
    h=(HERE/'index.html').read_text()
    for token,path in [('CSS',HERE/'style.css'),('JS',HERE/'show.js'),('DATA',source)]:
        marker='@@'+token+'@@'
        assert h.count(marker)==1
        h=h.replace(marker,path.read_text())
    dest.write_text(h)
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
