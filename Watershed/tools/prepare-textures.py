# Derives the walk's ground textures from ambientCG CC0 downloads (1K-JPG).
# Usage: python3 -I prepare-textures.py <folder with one unzipped folder per material>
# Each material becomes <name>_color.jpg (sRGB colour) and <name>_normal.jpg,
# which packs the OpenGL normal's X and Y in red and green and the
# displacement in blue; shaders rebuild Z.
import sys, os
from PIL import Image

MATERIALS = {
    'grass': 'Grass004',
    'rock': 'Rock030',
    'shore': 'Ground049C',
    'mud': 'Ground054',
    'sand': 'Ground080',
}
SIZE = 1024
src = sys.argv[1]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'textures')
os.makedirs(out, exist_ok=True)
for name, asset in MATERIALS.items():
    base = os.path.join(src, asset, f'{asset}_1K-JPG_')
    color = Image.open(base + 'Color.jpg').convert('RGB').resize((SIZE, SIZE), Image.LANCZOS)
    color.save(os.path.join(out, f'{name}_color.jpg'), quality=88, optimize=True)
    normal = Image.open(base + 'NormalGL.jpg').convert('RGB').resize((SIZE, SIZE), Image.LANCZOS)
    height = Image.open(base + 'Displacement.jpg').convert('L').resize((SIZE, SIZE), Image.LANCZOS)
    r, g, _ = normal.split()
    Image.merge('RGB', (r, g, height)).save(os.path.join(out, f'{name}_normal.jpg'), quality=90, optimize=True)
    print(name, asset)
