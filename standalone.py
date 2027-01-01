"""Reconstruct the archived, single-file viewers from a clean checkout. Standard library only."""
from pathlib import Path
from hashlib import sha256
import re

ROOT = Path(__file__).resolve().parent
FILES = {
    "demo/Icefall-G13.html": "ce5dc05f331cb191971d7ff89624b453d827e5f0299006f1cf6fe678bb3ad03c",
    "Icefall-G13/out/Reference.html": "87d282efc341197bc474f85e5eb9971d07c36c8cf6462e4cd792e5dbfb60bf7d",
}
BLOCK = re.compile(rb'<script type="text/plain" id="d([0-9]+)"></script>(?:<script src="data/[0-9]+-[12].js"></script>){2}')

def assemble(name, expected):
    page = ROOT / name
    def embed(match):
        seed = match.group(1)
        payload = bytearray()
        for i in (1, 2):
            path = page.parent / 'data' / f'{seed.decode()}-{i}.js'
            segment = path.read_bytes()
            prefix = b'document.getElementById("d' + seed + b'").textContent += "'
            suffix = b'";\n'
            if not segment.startswith(prefix) or not segment.endswith(suffix):
                raise ValueError(f'Unexpected data file {path}')
            payload.extend(segment[len(prefix):-len(suffix)])
        return b'<script type="text/plain" id="d' + seed + b'">' + bytes(payload) + b'</script>'
    body, n = BLOCK.subn(embed, page.read_bytes())
    if n != 2 or sha256(body).hexdigest() != expected:
        raise ValueError(f'The reconstruction differs from the G13 snapshot for {name}')
    dest = ROOT / 'standalone' / page.name
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        if dest.read_bytes() != body:
            raise FileExistsError(f'Preserving different local file {dest}')
    else:
        with dest.open('xb') as f:
            f.write(body)
    print('Verified', dest.name, expected)

if __name__ == '__main__':
    for name, expected in FILES.items():
        assemble(name, expected)
