"""Where things are. COAST_WORK: a folder outside the repository for builds, runs and downloads. COAST_G13: an Icefall-G13 folder that holds the I5 build."""
import os
from pathlib import Path
HERE=Path(__file__).resolve().parent
G13=Path(os.environ.get('COAST_G13',HERE.parents[2])).resolve()
WORK=Path(os.environ.get('COAST_WORK','coast-work')).resolve()
