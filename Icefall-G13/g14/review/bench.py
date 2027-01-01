"""Time one command on a shared machine and say how trustworthy the timing is. Standard library and NumPy only.

Records wall and CPU seconds and peak memory of the command and its children, processor time taken by anything else,
time stolen by the host, and a fixed single-thread workload before and after. It changes nothing in the command.
Usage:  python bench.py REPORT.json -- COMMAND ...
"""
import json, os, platform, resource, subprocess, sys, threading, time
for k in ('OMP_NUM_THREADS', 'OMP_THREAD_LIMIT', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[k] = '1'
import numpy as np

HZ = os.sysconf('SC_CLK_TCK')


def machine():
    """(busy, stolen) seconds summed over processors since boot."""
    v = [int(x) for x in open('/proc/stat').readline().split()[1:]]
    return (v[0] + v[1] + v[2] + v[5] + v[6]) / HZ, v[7] / HZ


def calibrate(n=6):
    """Random reads over 64 MB and floating-point work, in seconds per repeat."""
    g = np.random.default_rng(1); a = g.random(8_000_000); k = g.integers(0, len(a), 4_000_000); out = []
    for _ in range(n):
        t = time.perf_counter(); s = a[k].sum() + np.sqrt(a).sum() + np.sort(a[:1_000_000])[0]; out.append(round(time.perf_counter() - t, 4))
    assert np.isfinite(s)
    return out


def main():
    target, cmd = sys.argv[1], sys.argv[3:]
    assert sys.argv[2] == '--' and not os.path.exists(target), 'use a fresh report name'
    before, samples, done = calibrate(), [], threading.Event()
    (b0, s0), r0, t0 = machine(), resource.getrusage(resource.RUSAGE_SELF), time.time()

    def watch():
        last = machine() + (time.time(),)
        while not done.wait(15):
            now = machine() + (time.time(),)
            dt = now[2] - last[2]
            samples.append([round(now[2] - t0, 1), round((now[0] - last[0]) / dt, 3), round((now[1] - last[1]) / dt, 3)]); last = now

    w = threading.Thread(target=watch, daemon=True); w.start()
    code = subprocess.run(cmd).returncode
    wall = time.time() - t0; done.set(); w.join()
    (b1, s1), c, r1 = machine(), resource.getrusage(resource.RUSAGE_CHILDREN), resource.getrusage(resource.RUSAGE_SELF)
    cpu = c.ru_utime + c.ru_stime; own = r1.ru_utime + r1.ru_stime - r0.ru_utime - r0.ru_stime
    rep = dict(command=[os.path.basename(x) if os.path.isabs(x) else x for x in cmd], exit=code, start_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0)), wall_s=round(wall, 2), cpu_s=round(cpu, 2), peak_memory_mib=round(c.ru_maxrss / 1024, 1),
               other_cpu_s=round(b1 - b0 - cpu - own, 1), stolen_s=round(s1 - s0, 1), calibration_before_s=before, calibration_after_s=calibrate(), processors=os.cpu_count(), python=platform.python_version(),
               cpu=next((l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')), ''), samples_time_busy_stolen=samples)
    json.dump(rep, open(target, 'w'), indent=1)
    sys.exit(code)


if __name__ == '__main__':
    main()
