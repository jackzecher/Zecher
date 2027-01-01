"""Read-only support for the two G13 development islands and four B1 rasters."""
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRATCH = ROOT / 'runs/g14-relief'
DX = 60
SEEDS = ('281115', '321492')
MOUNTAINS = ('Milford', 'Doubtful', 'Clinton')
CONTROL = MOUNTAINS + ('Haast',)
CENTERS = {
    'Milford': (1195308, 5044261), 'Doubtful': (1137292, 4957998),
    'Clinton': (1190394, 5016277), 'Haast': (1281459, 5133809),
    '281115': (19200, 19200), '321492': (19200, 19200),
}
INPUTS = {
    'controls': ('validation/reference/benchmark/controls.npz',
                 '2dffed26df4d07c43f81b528ef81203134f5ed0ebd52c9c561d1f9437d2056cf'),
    '281115': ('evidence/validation/281115-grid.npz',
               '4433f34a9df091a92f51c837d7130e9115701ecde11c07acba9964cf317e87a0'),
    '321492': ('evidence/validation/321492-grid.npz',
               '195a857a9e03a0974a995e934f28f59cf52c468f08c13572e17d9eaeeec5e8d0'),
}
NOTICE = ('Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus '
          'Defence and Space GmbH 2014-2018 provided under COPERNICUS by the '
          'European Union and ESA. All rights reserved. The organisations in charge '
          'of the Copernicus programme by law or by delegation do not incur any '
          'liability for any use of the Copernicus WorldDEM-30.')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def checksum(z):
    return hashlib.sha256(np.asarray(z, '<f8').tobytes()).hexdigest()


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n')


def load_fields():
    fields = {}
    for key, (name, expected) in INPUTS.items():
        if digest(ROOT / name) != expected:
            raise ValueError(f'Unexpected archive checksum: {name}')
        with np.load(ROOT / name, allow_pickle=False) as data:
            if key == 'controls':
                for control in CONTROL:
                    fields[control] = data[control].astype(float)
            else:
                if data['dx'].item() != DX:
                    raise ValueError(f'Wrong spacing: {name}')
                fields[key] = data['z'].astype(float)
    for key, z in fields.items():
        if z.shape != (384, 384) or not np.isfinite(z).all():
            raise ValueError(f'Invalid field: {key}')
        fields[key] = np.maximum(0., z)
    return fields


def cell_center(key, row, col):
    east, north = CENTERS[key]
    return [east + DX * (col - 191.5), north + DX * (191.5 - row)]


def azimuthal_shade(z, az, alt=40.):
    """Lambertian view with the same fixed grayscale mapping as the G13 plates."""
    from PIL import Image
    dy, dx = np.gradient(z, DX)
    a, b = np.deg2rad([alt, az])
    dot = ((np.sin(a) + np.cos(a) * (np.cos(b) * dy - np.sin(b) * dx))
           / np.sqrt(1 + dx**2 + dy**2))
    img = np.repeat(np.clip(45 + 202 * dot, 14, 247).astype('u1')[..., None], 3, 2)
    img[z <= 0] = [21, 51, 69]
    return Image.fromarray(img)


def font(px):
    from PIL import ImageFont
    return ImageFont.truetype('DejaVuSans.ttf', px)


def caption(draw, x, y, width, text, px=13, fill='#4c5c6a'):
    """Wrap an attribution without clipping final lines."""
    f = font(px)
    line = ''
    for word in text.split():
        candidate = (line + ' ' + word).strip()
        if draw.textlength(candidate, font=f) > width and line:
            draw.text((x, y), line, fill, font=f)
            y += px + 4
            line = word
        else:
            line = candidate
    draw.text((x, y), line, fill, font=f)
    return y + px + 4
