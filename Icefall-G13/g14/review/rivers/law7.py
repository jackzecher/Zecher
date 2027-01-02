"""Which compiled file solves the rivers. A build on I7 (port7.py) uses GPT's own solver, which follows the rock layers and checks every cut; older builds keep theirs. The river rules have a copy of it with one hook (rivers.so)."""
import ctypes as ct
from pathlib import Path
def use(work,trial,rivers=False):
    """Call it after trial.Recorder is set. Gives the library that solves the rivers."""
    w=Path(work).resolve();seven=(w/'law/probe.so').exists();d=w/('law' if seven else 'c7');f=d/'rivers.so'
    if not(rivers and f.exists()):f=d/('probe.so' if seven else 'column0.so')
    if seven:import local_history;trial.Recorder=type('River7',(trial.Recorder,),dict(fluvial13=local_history.River.fluvial13,operator=local_history.Checked(ct.CDLL(str(f)))))
    return f
