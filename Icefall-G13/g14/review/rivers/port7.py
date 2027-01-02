"""Puts the finer points and the river rules on a private copy of I7.  port7.py I7 I5 XR DST
I7: the folder made by GPT's local_history.py prepare.  I5: the contact build the rules were made on.  XR: the build mkriver.py made from I5.  DST: a new folder.
With all letters out the port uses I7's own compiled files. For the rules, a second copy of the river solver is made by GPT's own recipe (sheetbuild, work_probe, local_law) with one hook in it: law/rivers.so. Nothing of I7 is changed."""
import sys,os,json,shutil,tempfile
from pathlib import Path
I7,I5,XR,DST=[Path(x).resolve() for x in sys.argv[1:5]];G=Path(os.environ['COAST_WORK'])/'gpt/Icefall-G13/g14/integrated';sys.path.insert(0,str(G))
import sheetbuild,work_probe,local_law
if DST.exists():raise SystemExit('exists')
E='build/engine';same=lambda a,b:a.read_bytes()==b.read_bytes()
for n in('form.py','land.cpp','watershed.hpp'):
    if not same(I7/E/n,I5/E/n):raise SystemExit(f'{n} differs between I7 and I5: the changes of mkriver.py need a new look')
    print(n,'the same in I7 and I5')
new={p.name for p in(I7/E).iterdir() if p.suffix in('.py','.cpp','.hpp') and not((I5/E/p.name).exists() and same(p,I5/E/p.name))};print('only in I7 or changed there:',sorted(new))
for n in new:
    if (XR/E/n).exists() and not same(XR/E/n,I5/E/n):raise SystemExit(f'{n} is changed by both')
shutil.copytree(XR,DST);shutil.copytree(I7/'law',DST/'law')
for n in new:shutil.copy(I7/E/n,DST/E/n)
work_probe.identify=local_law.identify=lambda w:json.loads((Path(w)/'sheets.json').read_text())
with tempfile.TemporaryDirectory(dir=DST) as t:
    t=Path(t);(t/'c7').mkdir();(t/'build').symlink_to(DST/'build');shutil.copy(I7/'c7/sheetwork.hpp',t/'c7')
    (t/'c7/sheets.cpp').write_text(sheetbuild.rebuild((DST/'c7/rivers.cpp').read_text()))
    (t/'sheets.json').write_text(json.dumps(dict(compiler=json.loads((I7/'sheets.json').read_text())['compiler'])))
    local_law.prepare(t,t/'law');s=(t/'law/probe.cpp').read_text();assert s.count('X void wide_solver(')==1
    for x in('cpp','so'):shutil.copy(t/f'law/probe.{x}',DST/f'law/rivers.{x}')
print('built',DST.name)
