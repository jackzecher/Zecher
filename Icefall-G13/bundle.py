"""Package a complete source release or a full state archive. Validate compressed bytes."""
import hashlib,json,zipfile,sys,time,os
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here)
def member(path):
    root=Path(path)
    for item in sorted(root.rglob('*')):
        if not item.is_file() or '__pycache__' in item.parts or item.suffix in ('.pyc','.so','.o','.DS_Store') or any(c.startswith('.') for c in item.parts):continue
        yield item
def package(kind):
    stem=here.parent/('Icefall-G13-'+kind+'.zip')
    if stem.exists():raise FileExistsError(stem)
    temp=stem.with_suffix('.tmp')
    files=[]
    if kind=='Source':
        files=[Path(i) for i in 'README.md RESULTS.md SPEC.md setup.py run.py cached_run.py requirements.txt postprocess.py bundle.py'.split()]
        files+=list(member('validation'))+list(member('evidence'))+list(member('connected'))+list(member('controls'))
        reference=Path('out/navigation/Icefall-G13.html')
        files+=[reference if reference.is_file() else Path('out/Reference.html')]
        files+=[p for p in member('viewer') if p.name in 'itinerary.py paleohydro.py build.py common.glsl terrain.vert terrain.frag app.js index.html atlas.html atlas.py convey.py sections.py export.py falls.py'.split()]
        files+=[p for p in member('engine') if p.name.startswith('test_') or p.suffix=='.hpp' or p.name in 'form.py plate.py world.py load_state.py conservative.py land.cpp project.cpp icetest.py dunetest.py shoretest.py tests.py fixture.npz inventory.py kinds.py habitat.py morphometry.py SHORE-G13.md'.split()]
        files+=[p for p in member('release') if p.suffix in ['.log','.csv','.json']]
    elif kind in ('281115','321492'):
        files=[p for p in member('release/'+kind) if '-hist.npz' not in p.name or p.name=='stage6-hist.npz']
        assert (Path(f'release/{kind}/stage6.npz') in files)
    elif kind=='Offline':
        files=[Path('out/Icefall-G13-Atlas.html'),Path('out/controls/Icefall-G13.html')]
    else: raise ValueError(kind)
    if kind=='Source':
        # Source files and completed diagnostics only. No runtime caches.
        files=[p for p in files if not p.name.startswith(('test-app.js','debug-','balanced-app.js')) and not p.suffix in ('.nbc','.nbi')]
    assert len(files)==len(set(files))
    digest=[]
    with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2,allowZip64=True) as z:
        for p in sorted(files):
            name=p.name if kind=='Offline' else ('Icefall-G13/'+str(p))
            if kind=='Source' and str(p)=='out/navigation/Icefall-G13.html':
                name='Icefall-G13/out/Reference.html'
            z.write(p,name)
            with p.open('rb') as f:
                digest.append(hashlib.file_digest(f,'sha256').hexdigest()+'  '+name)
        z.writestr('SHA256-'+kind+'.txt','\n'.join(digest)+'\n')
    with zipfile.ZipFile(temp) as z:
        assert z.testzip() is None
        print(kind,len(z.namelist()),temp.stat().st_size,'bytes',flush=True)
    temp.replace(stem)
if __name__=='__main__':
    for part in sys.argv[1:]:package(part)
