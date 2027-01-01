"""Export and measure independently after formation. Run from an unpacked source bundle."""
from pathlib import Path
import os,time,sys,json,subprocess,argparse,shutil
os.chdir(Path(__file__).resolve().parent)
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS'):os.environ[key]='1'
p=argparse.ArgumentParser()
p.add_argument('tasks',nargs='*',default=['map','broad','three','physical','gpu','inventory','blind','scales'])
p.add_argument('--seeds',nargs='+',default=['281115','321492'])
a=p.parse_args()
for name in ['evidence','evidence/validation','evidence/flow','out/nominal','out','evidence/screens']:Path(name).mkdir(exist_ok=True,parents=True)
seeds=a.seeds
st=lambda s:f'release/{s}/stage6.npz'
states=list(map(st,seeds))
for s in seeds:
    if not Path(st(s)).is_file() or len(json.loads(Path(f'release/{s}/timing.json').read_text())['stages'])!=6:raise SystemExit('unfinished history '+s)
def run(*cmd):
    print('>',*cmd,flush=True)
    start=time.monotonic()
    r=subprocess.run([sys.executable,'-u',*cmd])
    with open('evidence/postprocess.jsonl','a') as w:w.write(json.dumps(dict(argv=cmd,exit=r.returncode,elapsed=time.monotonic()-start))+'\n')
    r.check_returncode()
html='out/Icefall-G13.html';atlas='out/Icefall-G13-Atlas.html'
for t in a.tasks:
  if t=='map':
    run('viewer/atlas.py',atlas,*states)
    run('validation/atlas_smoke.py',atlas,'evidence/screens')
  elif t=='broad':
    run('validation/measure.py','--seeds',*seeds,'--runs','release')
    for f in states:run('validation/atlas.py',f)
    run('validation/compare.py','--seeds',*seeds)
  elif t in ('three','pack','assemble'):
    if t=='assemble' and not all(Path(f'out/{s}.bin').is_file() for s in seeds):raise SystemExit('pack both islands first')
    for s in ([] if t=='assemble' else seeds):
       binary=f'out/nominal/{s}.bin'
       run('viewer/export.py',st(s),binary,f'release/{s}/stage6-hist.npz')
       run('viewer/convey.py',binary,f'out/{s}.bin',f'evidence/flow/{s}-stage.json')
    if t!='pack':run('viewer/build.py',html,*[f'out/{s}.bin' for s in seeds])
  elif t=='physical':
    for f in states:run('validation/physics.py',f,'--half')
    run('validation/junctions.py',*states)
  elif t=='gpu':
    for s in seeds:
       run('validation/fine.py',html,st(s),'--samples','evidence/validation')
       run('validation/channel_audit.py',html,s,f'evidence/flow/{s}-channels.json')
       fall=f'evidence/flow/{s}-drops.json'
       run('viewer/falls.py',html,s,st(s),fall,f'out/{s}.bin')
       run('validation/hydrograph.py',st(s),'--falls',fall,'--out',f'evidence/hydrograph/{s}-stage6')
    run('validation/compare.py','--seeds',*seeds)
  elif t=='inventory':
    run('engine/inventory.py','--states',*states,'--falls',*[f'evidence/flow/{s}-drops.json' for s in seeds],'--out','evidence/inventory.csv','--summary','evidence/inventory.md')
  elif t=='history':
    run('validation/history_audit.py',*seeds)
    run('validation/maturity.py',*states)
  elif t=='blind':
    run('validation/blind.py','--seeds',*seeds)
  elif t=='scales':
    for seed in seeds:run('validation/scale_survey.py',html,seed,'evidence/scales')
  elif t=='smoke':
    run('validation/viewer_smoke.py',html,'evidence/screens/3d')
  else: raise SystemExit('Unrecognized task '+t)
