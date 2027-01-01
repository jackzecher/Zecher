# 08-runtime: from a clean checkout to an open viewer

January 1, 2027. Measured at GPT's `393973e` with its default v4 engine and the unchanged G13 controls viewer. Script: [`endtoend.py`](endtoend.py). Evidence: [281115](evidence/runtime/281115.json), [321492](evidence/runtime/321492.json).

**Both development islands finish in under 11 minutes on this machine, against a target of about 15.**

| | 281115 | 321492 |
|---|---:|---:|
| **Clean checkout to an open viewer, wall s** | **627.1** | **537.1** |
| Processor time, s | 625.9 | 535.8 |
| Six-stage history alone, wall s | 565.7 | 480.2 |
| Everything else, wall s | 61.4 | 56.9 |
| Peak memory, MiB | 1,876 | 1,755 |
| Other work on the machine, processor s | 9.2 | 5.8 |
| Viewer file, MB | 14.4 | 11.2 |

## Where the time goes

| Step, wall s | 281115 | 321492 |
|---|---:|---:|
| Build the v4 engine | 6.1 | 6.0 |
| Build the original engine, which the export needs | 5.3 | 5.3 |
| Six-stage history | 565.7 | 480.2 |
| `viewer/export.py` | 19.3 | 18.1 |
| `controls/prepare.py` | 2.0 | 1.7 |
| `connected/convey.py` | 7.4 | 6.8 |
| `connected/build.py` | 0.1 | 0.1 |
| `controls/capacity.py` | 12.5 | 10.2 |
| `controls/validate_tables.py` | 0.4 | 0.4 |
| `controls/build.py` | 0.2 | 0.1 |
| Open in a browser and check | 8.3 | 8.2 |

The history is 90% and 89% of the total. Peak memory comes from `viewer/export.py`, not from the history (1,743 and 1,479 MiB).

## Conditions

- **Machine:** Intel Xeon at 2.10 GHz, 4 virtual processors, 15 GB, Ubuntu 24.04, GCC 13.3.0, Python 3.12.3. One thread, pinned to one core, browser included. Nothing else ran on purpose. The monitor used another core.
- **Clean start:** each seed had its own freshly unpacked copy, no compiled files and an empty Numba cache. The archived `release` and `out` folders were moved aside. It was an unpacked copy, not a git worktree.
- **Browser:** Chromium 159 with software graphics. The right seed loaded. The viewer was ready after 5.5 s and drew its first frame after 7.7 s in both runs. A section across the largest channel has water in 89 and 99 of its 129 points.

## Identity

| SHA-256 | 281115 | 321492 |
|---|---|---|
| `stage6.npz` | `b6b0e0eafcffdfbcf07c31a907ef92e1fcd48501fecddaf51ee6c937a352483d` | `bd7fccf4a6ffbcb9b5d5695b1b664cb4c3a3690b20cefbbb8a0069d518da00f8` |
| Viewer | `0aac82c34c896f44dda8792591cf4a5fa3a7c183869363667b4272ccc78657c3` | `cbc58385f8ed2333a1153be320719c766f47fba2e77388791be88b337f7ab4eb` |

Both final states are byte-identical to my earlier v4 runs, and for 281115 to the stock engine as well. The 321492 viewer is byte-identical to one exported separately. These are this machine's islands. They are not the released ones.

## What this does not show

- **One run per seed on one machine.** The released log shows 2,004 s for the 321492 history alone on its original host. On a machine that slow, v4 at 1.26 times the speed would still miss 15 minutes.
- **G14 work is not included.** This is the G13 viewer. Native ground and the new level solve are not in this path. Their survey and solve took 84 s on 321492 while the machine was busy.
- **Setting up is not included:** unpacking, Python packages and the browser were already there.
- **Opening is not passing.** The check proves that the viewer loads, draws and has water in one channel. It says nothing about naturalness or the known channel failures. Software graphics say nothing about frame rate on a real graphics card or phone.
- **Two seeds,** both development seeds. Other seeds can have more nodes and take longer.

## Reproduce

From an unpacked copy of `393973e`, with `ICE_CHROMIUM` set if needed:

    python endtoend.py PATH/TO/COPY/Icefall-G13 281115 report.json --core 0
