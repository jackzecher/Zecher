"""One island from a clean checkout to an open viewer, timed step by step. Changes nothing outside the disposable checkout.

CHECKOUT is a freshly unpacked Icefall-G13 folder, never built or run. The archived histories and viewer data in its release and out
folders are moved aside so that none can be reused. Every step is a new process limited to one thread and pinned to one core, browser included, with an empty
Numba cache and no profile reuse. Nothing is skipped or shortened: these are the steps of the original G13 controls viewer.
  CPU      user and system time of the step and everything it started (browser helpers from samples, so slightly low)
  memory   largest sum of resident memory over the step's processes, sampled four times a second (shared pages count twice)
  other    processor time used by everything else on the machine during the step
Run:  python endtoend.py CHECKOUT SEED REPORT.json [--core N] [--rehearse STATE_FOLDER]
--rehearse links an existing history in place of growing one. Such a report is marked and is not a timing.
"""
import argparse, hashlib, json, os, platform, shutil, subprocess, sys, threading, time
from pathlib import Path

HZ, PAGE = os.sysconf('SC_CLK_TCK'), os.sysconf('SC_PAGE_SIZE')
LIMITS = ('OMP_NUM_THREADS', 'OMP_THREAD_LIMIT', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS', 'NUMEXPR_NUM_THREADS')
UNSET = ('LANDSO', 'PYTHONOPTIMIZE', 'MESH', 'ICE_DRIFT_MODE', 'SUB_PITCH', 'OBS_SOURCE', 'REUSE_PROFILE')
CHECK = r'''
import json, os, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
seed, html, shot = sys.argv[1:]; t0 = time.time(); out = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('ICE_CHROMIUM') or None, args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-dev-shm-usage'])
    p = b.new_page(viewport={'width': 640, 'height': 400}, offline=True); p.set_default_timeout(600000); errors = []
    p.on('pageerror', lambda e: errors.append(str(e)[:300]))
    p.add_init_script("const o=window.requestAnimationFrame.bind(window);window.__n=0;window.requestAnimationFrame=f=>f.name==='frame'?o(t=>{f(t);window.__n++}):o(f)")
    p.goto(Path(html).resolve().as_uri()); p.wait_for_function('()=>window.ISL&&ISL.D&&ISL.ready'); out['viewer_ready_s'] = round(time.time() - t0, 2)
    p.wait_for_function('()=>window.__n>0'); p.screenshot(path=shot); out['first_frame_s'] = round(time.time() - t0, 2)
    out['loaded'] = p.evaluate('()=>String(ISL.D.id)'); assert out['loaded'] == seed
    out['channel'] = p.evaluate("""()=>{const A=ISL.D.A;let k=-1;for(const [a,b] of ISL.D.h.rivers)for(let i=a;i<b-1;i++)if(k<0||A.rq[i]>A.rq[k])k=i;
      const dx=A.rx[k+1]-A.rx[k],dy=A.ry[k+1]-A.ry[k],L=Math.hypot(dx,dy),x=(A.rx[k]+A.rx[k+1])/2,y=(A.ry[k]+A.ry[k+1])/2,w=(A.rw[k]+A.rw[k+1])/2,P=[];
      for(let j=-64;j<=64;j++){const u=j/64*w*1.25;P.push(x-dy/L*u,y+dx/L*u)}
      const r=ISL.survey(new Float32Array(P),.05,[12800,12800],false),d=[];for(let j=0;j<129;j++)d.push(r[4*j+2]);
      const wet=d.filter(v=>v>.004);return {segment:k,mean_flow_m3s:A.rq[k],half_width_m:w,wet_samples:wet.length,deepest_m:Math.max(...d),mean_wet_depth_m:wet.reduce((a,b)=>a+b,0)/Math.max(1,wet.length)}}""")
    assert out['channel']['wet_samples'] > 0 and not errors, (out, errors)
    out['browser'] = b.version; b.close()
print('CHECK ' + json.dumps(out))
'''


def busy():
    v = [int(x) for x in open('/proc/stat').readline().split()[1:]]
    return (v[0] + v[1] + v[2] + v[5] + v[6]) / HZ


def tree(root, cpu):
    """Resident memory of a process and its descendants. Also notes the processor time of each in cpu."""
    kids, rss = {}, {}
    for d in os.listdir('/proc'):
        if d.isdigit():
            try:
                v = open(f'/proc/{d}/stat').read().rsplit(')', 1)[1].split(); kids.setdefault(int(v[1]), []).append(int(d))
                rss[int(d)] = int(open(f'/proc/{d}/statm').read().split()[1]) * PAGE, (int(v[11]) + int(v[12])) / HZ
            except (OSError, IndexError): pass
    total, todo = 0, [root]
    while todo:
        p = todo.pop(); m, c = rss.get(p, (0, 0)); total += m; cpu[p] = max(cpu.get(p, 0), c); todo += kids.get(p, [])
    return total


def digest(path):
    with open(path, 'rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('checkout', type=Path); ap.add_argument('seed'); ap.add_argument('report', type=Path)
    ap.add_argument('--core', type=int, default=0); ap.add_argument('--rehearse', type=Path); a = ap.parse_args()
    root, seed, report = a.checkout.resolve(), a.seed, a.report.resolve()
    assert not report.exists() and not (root / 'runs').exists(), 'use a fresh report name and a checkout that was never run'
    assert not [*root.rglob('*.so'), *root.rglob('*.nbi'), *root.rglob('__pycache__')], 'checkout holds built files'
    cache = report.with_suffix('.cache'); cache.mkdir()
    env = {k: v for k, v in os.environ.items() if k not in UNSET} | {k: '1' for k in LIMITS} | dict(PYTHONDONTWRITEBYTECODE='1', NUMBA_CACHE_DIR=str(cache / 'numba'), HOME=str(cache))
    log = open(report.with_suffix('.log'), 'w'); steps = []; py = sys.executable
    for d in ('release', 'out'):
        if (root / d).exists(): (root / d).rename(root / f'{d}-archived')
    for d in ('out/nominal', 'out/shore/nominal', 'out/controls', 'evidence/shore', 'evidence/controls', 'evidence/flow', 'release'): (root / d).mkdir(parents=True, exist_ok=True)

    def step(name, *cmd):
        log.write(f'== {name}\n'); log.flush(); b0, t0 = busy(), time.time(); c0 = time.process_time(); peak, seen, done = [0], {}, threading.Event()
        pr = subprocess.Popen([py, '-B', *map(str, cmd)], cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT, preexec_fn=lambda: os.sched_setaffinity(0, {a.core}))
        def watch():
            while not done.wait(.25): peak[0] = max(peak[0], tree(pr.pid, seen))
        w = threading.Thread(target=watch); w.start(); _, status, r = os.wait4(pr.pid, 0); wall = time.time() - t0; done.set(); w.join(); pr.returncode = os.waitstatus_to_exitcode(status)
        cpu = max(r.ru_utime + r.ru_stime, sum(seen.values())); own = time.process_time() - c0
        steps.append(dict(step=name, exit=pr.returncode, wall_s=round(wall, 2), cpu_s=round(cpu, 2), peak_memory_mib=round(max(peak[0], r.ru_maxrss * 1024) / 2**20), other_cpu_s=round(busy() - b0 - cpu - own, 1)))
        print(json.dumps(steps[-1]), flush=True); return pr.returncode == 0

    t0 = time.time(); ok = step('build v4 engine', 'g14/performance/stage.py', 'runs/v4') and step('build original engine for the export', 'setup.py')
    if a.rehearse: (root / 'release' / seed).symlink_to(a.rehearse.resolve())
    else: ok = ok and step('six-stage history', 'runs/v4/run.py', seed, '--profile', 'standard', '--folder', root / 'release')
    N, H, C = f'out/nominal/{seed}.bin', f'out/shore/{seed}.bin', f'out/controls/{seed}.bin'; viewer = root / 'out/controls/Icefall-G13.html'
    for name, *cmd in (('viewer/export.py', 'viewer/export.py', f'release/{seed}/stage6.npz', N, f'release/{seed}/stage6-hist.npz'), ('controls/prepare.py', 'controls/prepare.py', seed),
                       ('connected/convey.py', 'connected/convey.py', f'out/shore/nominal/{seed}.bin', H, f'evidence/shore/{seed}-stage.json'), ('connected/build.py', 'connected/build.py', 'out/shore/Icefall-G13.html', H),
                       ('controls/capacity.py', 'controls/capacity.py', seed), ('controls/validate_tables.py', 'controls/validate_tables.py', seed), ('controls/build.py', 'controls/build.py', viewer, C)):
        ok = ok and step(name, *cmd)
    made = time.time(); probe = cache / 'check.py'; probe.write_text(CHECK)
    ok = ok and step('open in a browser', probe, seed, viewer, report.with_suffix('.png')); end = time.time(); log.close()
    line = [l for l in report.with_suffix('.log').read_text().splitlines() if l.startswith('CHECK ')]; state = root / 'release' / seed / 'stage6.npz'
    model = next((l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')), '')
    rep = dict(seed=seed, rehearsal=bool(a.rehearse), completed=ok, start_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0)), total_wall_s=round(end - t0, 1), to_finished_file_wall_s=round(made - t0, 1), total_cpu_s=round(sum(s['cpu_s'] for s in steps), 1),
               peak_memory_mib=max(s['peak_memory_mib'] for s in steps), other_cpu_s=round(sum(s['other_cpu_s'] for s in steps), 1), steps=steps, browser_check=json.loads(line[0][6:]) if line else None,
               sha256=dict(stage6=digest(state), viewer=digest(viewer)) if ok else None, viewer_mb=round(viewer.stat().st_size / 1e6, 2) if ok else None,
               machine=dict(cpu=model, processors=os.cpu_count(), python=platform.python_version(), compiler=subprocess.run(['g++', '--version'], capture_output=True, text=True).stdout.split('\n')[0], core=a.core, numba_cache='empty', graphics='software (SwiftShader)'))
    report.write_text(json.dumps(rep, indent=1)); print(json.dumps({k: v for k, v in rep.items() if k not in ('steps', 'machine')}, indent=1)); sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
