"""Continue a completed R1 scratch directory with the preregistered comparisons."""
import argparse
import hashlib
import json
from pathlib import Path
from run import stage


def release_input_space(work):
    """Verify before recycling scratch. Retain both actual spread inputs."""
    jobs = []
    for seed in (321492,281115):
        path = work/str(seed)
        audit = json.loads((path/'replay.json').read_text())
        report = json.loads((path/'terminal.json').read_text())
        if not audit['equal'] or not report['entire_ledger']:
            raise ValueError('incomplete audit')
        for name in ('creep','repose'):
            assert report[name]['terminal_bytes_equal']
            assert report[name]['details']['observer_same']
            candidate = path/(name+'.npz')
            if candidate.is_file():
                with candidate.open('rb') as f:
                    digest = hashlib.file_digest(f,'sha256').hexdigest()
                assert audit['trace'][name]['input_sha256']==digest
                jobs.append(candidate)
    for file in jobs:
        file.unlink()


def run(release,succession,work):
    if (work/'paired').exists():
        raise FileExistsError('paired control already started')
    for seed in (321492,281115):
        stage(work,'water',release,succession,work,seed)
    release_input_space(work)
    stage(work,'follow',release,succession,work,281115,'--prepare')
    for seed in (281115,321492):
        args = (release,succession,work,seed)
        stage(work,'follow',*args,'--transfer')
        stage(work,'follow',*args)
        stage(work,'follow_check',*args)
        stage(work,'paired_maps',*args)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('release','succession','work'):
        p.add_argument(name,type=Path)
    run(**vars(p.parse_args()))

