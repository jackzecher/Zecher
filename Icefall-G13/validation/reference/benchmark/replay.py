"""Run locked B1 diagnostic comparison and plate preparation after the worlds exist.

Use --development for just the two permitted development seeds. Never imports the
simulator. Creates a fresh dated result directory and avoids clobbering any run.
"""
import argparse,datetime,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def invoke(*args):
    cmd=[str(x) for x in args]
    print('Running',' '.join(cmd),flush=True)
    return subprocess.run([sys.executable,str(ROOT/cmd[0]),*cmd[1:]]).returncode
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--runs',type=Path,default=ROOT.parent/'runs')
    p.add_argument('--reach',type=Path,default=ROOT.parent/'reach'/'out')
    p.add_argument('--out',type=Path,default=ROOT/datetime.datetime.now(datetime.timezone.utc).strftime('audit_%Y%m%dT%H%M%SZ'))
    p.add_argument('--development',action='store_true')
    p.add_argument('--no-plates',action='store_true')
    args=p.parse_args()
    args.out.mkdir(exist_ok=False,parents=True)
    opt=['--runs',args.runs,'--reach',args.reach]
    bad=[]
    groups={'development':[281115,321492]}
    if not args.development:groups.update({'first':range(720101,720113),'mature':range(812401,812413),'repeat':['281115fine']})
    for name,seeds in groups.items():
        if invoke('evaluate.py',*opt,'--out',args.out/(name+'.json'),'--seeds',*seeds): bad.append(name)
    if not args.development and not args.no_plates:
        if invoke('plates.py',*opt,'--seeds',281115,321492,720101,812401,'--out',args.out/'blind'):bad.append('plates')
    if bad:raise SystemExit('One or more inputs missing or failed. See '+' '.join(bad))
    print('Output directory',args.out)
if __name__=='__main__':main()
