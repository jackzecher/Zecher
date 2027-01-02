"""Small JPEG previews of the two full-resolution figures. No metric uses these."""
from pathlib import Path
from PIL import Image
import argparse

from fields import SCRATCH

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=SCRATCH)
    parser.add_argument('--out', type=Path, default=SCRATCH/'preview')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for path in ('regional/region-315.png', 'regional/region-65.png', 'valleys/examples.png'):
        img = Image.open(args.root/path)
        width = 1100 if path.startswith('regional') else 1440
        img.thumbnail((width, width), Image.Resampling.LANCZOS)
        dest = args.out / Path(path).with_suffix('.jpg').name
        for quality in (94, 89, 84, 80, 75, 70, 65, 60, 55, 50):
            img.save(dest, quality=quality, optimize=True)
            if dest.stat().st_size < 150000:
                print(dest.name, quality, dest.stat().st_size)
                break
        else:
            raise ValueError(f'Preview is too large: {dest}')
