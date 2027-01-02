"""Render measured cover, exact masks, independent site sheets and terrain controls."""
import argparse
import io
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Patch, Rectangle
import numpy as np

from domain import HERE, digest
from observer import Survey, block, snapshot, COVERS

INK = '#193442'
SEA = '#dce9ee'
COLORS = ('#154839', '#79924e', '#efbe56', '#41a6ad', '#a9a49b')
PAPER = '#faf9f6'
PALETTE = np.array([matplotlib.colors.to_rgb(x) for x in COLORS], np.float32)
WATER = np.array(matplotlib.colors.to_rgb(SEA), np.float32)
MASK = ListedColormap([SEA, '#bfc5bc', '#516e60', '#ffc658'])
plt.rcParams.update({'font.family': 'DejaVu Sans', 'text.color': INK, 'axes.labelcolor': INK,
                     'axes.titleweight': 'bold', 'axes.edgecolor': INK, 'xtick.color': INK,
                     'ytick.color': INK, 'font.size': 9.})


def save(fig, path, limit=180000, dpi=125):
    # Quantize the rendered data panel only, never the underlying classification.
    for quality in (91, 85, 79, 72, 66, 58, 49):
        stream = io.BytesIO()
        fig.savefig(stream, format='jpg', dpi=dpi, facecolor=PAPER,
                    pil_kwargs=dict(quality=quality, optimize=True))
        if stream.tell() <= limit:
            path.write_bytes(stream.getvalue())
            plt.close(fig)
            return
    raise ArithmeticError('figure exceeds its compact evidence budget')


def shade(field, pitch):
    u, v = np.gradient(np.maximum(0., field.astype(float)), pitch)
    return np.clip((.82+.36*(u+v))/np.sqrt(1.+u*u+v*v)+.18, .38, 1.18)


def surface(z, dx):
    light = shade(z, dx)
    a = light[:, :, None]*np.array([.82, .81, .76])
    a[z <= 0.] = WATER
    return np.clip(a, 0., 1.)


def projected(s, archive):
    cover = np.zeros(s.z.shape+(3,), np.float32)
    for i, name in enumerate(COVERS):
        cover += s.field(archive[name])[:, :, None]*PALETTE[i]
    cover *= shade(s.z, 20.)[:, :, None]
    excluded = s.sea | (s.standing >= .05)
    cover[excluded] = WATER
    return np.clip(cover, 0., 1.)


def crop(a, point, size):
    row, col = point
    r = min(max(0, row-size//2), a.shape[0]-size)
    c = min(max(0, col-size//2), a.shape[1]-size)
    return a[r:r+size, c:c+size], (r, c)


def location(x, y):
    return int((11520.-y)//20.), int((11520.+x)//20.)


def label(ax, name):
    ax.set_title(name, loc='left', fontsize=10, pad=6)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)


def title(fig, text, note):
    fig.text(.033, .954, text, fontsize=16, weight='bold')
    fig.text(.033, .918, note, fontsize=9)


def legend(fig):
    fig.legend([Patch(facecolor=c) for c in COLORS+(SEA,)],
               ('Forest', 'Shrub', 'Dry grass', 'Wetland', 'Bare / channel', 'Open water'),
               loc='lower center', bbox_to_anchor=(.5, .014), ncol=6, frameon=False, handlelength=1.)


def atlas(s, source, data, color, seed, out):
    cover = source['grass']
    gr = s.field(cover)
    labels = np.where(s.sea | (s.standing >= .05), 0,
                      np.where(s.low20, 2+(gr >= .5), 1))
    sample = data['support']['samples'][0]
    first = location(sample['east_m'], sample['north_m'])
    largest = data['primary']['grass60']
    is60 = largest['patches'] > 0
    if not is60:
        largest = data['primary']['grass20']
    if largest['patches'] > 0:
        best = location(largest['interior_point_E_m'], largest['interior_point_N_m'])
        ranked = 'Largest opening at '+('60 m' if is60 else '20 m')
    else:
        best = np.unravel_index(np.argmax(np.where(s.low20, gr, -1.)), gr.shape)
        ranked = 'Highest fraction at 20 m'
    fig, axes = plt.subplots(2, 3, figsize=(11.4, 8.5), facecolor=PAPER)
    fig.subplots_adjust(left=.03, right=.97, bottom=.102, top=.86, wspace=.055, hspace=.18)
    title(fig, f'{seed}    Where does open ground persist?',
          'V1   /   North up. The island spans a 23.04 km window. Each lettered detail spans 2.40 km at 20 m per cell.')
    axes[0,0].imshow(color, interpolation='antialiased')
    label(axes[0,0], 'Projected stand fractions')
    g60 = block(gr)
    m60 = np.where((block(s.sea)>.5) | (block(s.standing)>=.05), 0,
                   np.where(s.low60, 2+(g60 >= .5), 1))
    axes[1,0].imshow(m60, vmin=0, vmax=3, cmap=MASK, interpolation='nearest')
    label(axes[1,0], 'Gentle lowland at 60 m')
    for k, (tag, pos, desc) in enumerate([('A', best, ranked), ('B', first, 'First area draw')], 1):
        detail, (r, c) = crop(color, pos, 120)
        axes[0,k].imshow(detail, interpolation='nearest')
        label(axes[0,k], f'{tag}    {desc}')
        axes[1,k].imshow(crop(labels, pos, 120)[0], vmin=0, vmax=3, cmap=MASK, interpolation='nearest')
        label(axes[1,k], f'{tag}    Gentle lowland at 20 m')
        for j, scale in enumerate((1, 3)):
            ax = axes[j,0]
            ax.add_patch(Rectangle((c/scale-.5, r/scale-.5), 120/scale, 120/scale, ec='white',
                                   fc='none', lw=1.3))
            ax.text((c+60)/scale, (r+60)/scale, tag, ha='center', va='center', fontsize=8,
                    color='white', weight='bold', bbox=dict(fc=INK, ec='none', pad=1.8))
    fig.text(.038, .071, 'Lower row    Gold is at least 50% grass on eligible ground. Green is other eligible ground. Grey lies outside the survey mask.',
             fontsize=8.8)
    legend(fig)
    save(fig, out/f'{seed}-stands.jpg')


def sheet(s, data, color, seed, out):
    fig, axes = plt.subplots(4, 6, figsize=(13.5, 10), facecolor=PAPER)
    fig.subplots_adjust(left=.028, right=.97, bottom=.064, top=.865, wspace=.09, hspace=.21)
    title(fig, f'{seed}    Ordinary places',
          'North up   /   1.2 km square at 20 m. First two rows are area draws. Last two rows sample four elevation bands.')
    for ax, sample in zip(axes.flat, data['support']['samples']):
        point = location(sample['east_m'], sample['north_m'])
        panel, (r, c) = crop(color, point, 60)
        ax.imshow(panel, interpolation='nearest')
        ax.scatter(point[1]-c, point[0]-r, marker='+', c='white', s=40, lw=1.)
        label(ax, f"{sample['id']}    {sample['z_m']:.0f} m")
    legend(fig)
    save(fig, out/f'{seed}-sites.jpg', dpi=95)


def water(s, archive, seed, out):
    fig, axes = plt.subplots(2, 3, figsize=(11, 8.5), facecolor=PAPER)
    fig.subplots_adjust(left=.035, right=.97, bottom=.045, top=.855, wspace=.06, hspace=.23)
    title(fig, f'{seed}    Growing conditions',
          'North up   /   23.04 km. Daily S1 years 3–5. The 60 m cells average native soil contributions only.')
    valid = block(s.field(archive['soil']))
    props = [('rain', 'Precipitation (m/yr)', 8.), ('snow_days', 'Days with snow (per year)', 240.),
             ('grow_days', 'Growing days (per year)', 365.), ('dry', 'Relative shortfall', .1),
             ('root_wet', 'Roots below the water table', 1.), ('saturated', 'Days within 10 cm (fraction)', 1.)]
    cmap = LinearSegmentedColormap.from_list('value',
            ['#fbf3d7', '#eab16c', '#c56754', '#6b477b', '#222457'])
    cmap.set_bad(SEA)
    for ax, (field, desc, high) in zip(axes.flat, props):
        x = block(s.field(archive[field]))
        val = np.divide(x, valid, out=np.full_like(x, np.nan), where=valid>=.5)
        im = ax.imshow(val, cmap=cmap, vmin=0., vmax=high, interpolation='nearest')
        label(ax, desc)
        fig.colorbar(im, ax=ax, orientation='horizontal', fraction=.049, pad=.025, extend='max')
    save(fig, out/f'{seed}-water.jpg')


def comparisons(s, seed, out):
    fig, axes = plt.subplots(1, 3, figsize=(12, 5.2), facecolor=PAPER)
    fig.subplots_adjust(left=.028, right=.97, bottom=.115, top=.82, wspace=.07)
    fig.text(.03, .935, 'Room between the hills', weight='bold', fontsize=16)
    fig.text(.03, .875, 'North up   /   23.04 km windows at 60 m. Gold indicates gentle 2–200 m ground with ≤100 m rise in a 300 m square radius.')
    with np.load(HERE.parents[1]/'validation/reference/benchmark/controls.npz') as z:
        for ax, (field, name) in zip(axes, ((z['Milford'], 'Milford Sound'), (block(s.z), f'Island {seed}'),
                                           (z['Haast'], 'Haast'))):
            from survey import relief
            h = np.maximum(0., field.astype(float))
            low = ((h >= 2.) & (h <= 200.) & (np.hypot(*np.gradient(h,60.)) < np.tan(np.deg2rad(8))) &
                   (relief(h) <= 100.))
            image = surface(h, 60.)
            image[low] = .25*image[low]+.75*np.array([1., .67, .15])
            ax.imshow(image, interpolation='nearest')
            label(ax, name)
    fig.text(.03, .059, 'Mainland surface models include vegetation. No water exclusion or grass survey. See the B1 data credits.', fontsize=9)
    save(fig, out/f'{seed}-terrain.jpg')


def run(release, root, seed, out):
    path = root / str(seed)
    data = json.loads((path/'primary.json').read_text())
    if data['cover_sha256'] != digest(path/'cover.npz') or (
            data['input_sha256'] != digest(release/str(seed)/'stage6.npz')):
        raise ValueError('inputs differ from primary survey')
    out.mkdir(exist_ok=True, parents=True)
    s = Survey(snapshot(release, seed))
    with np.load(path/'cover.npz', allow_pickle=False) as archive:
        color = projected(s, archive)
        atlas(s, archive, data, color, seed, out)
        sheet(s, data, color, seed, out)
        water(s, archive, seed, out)
    comparisons(s, seed, out)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('release', type=Path)
    p.add_argument('root', type=Path)
    p.add_argument('seed', type=int)
    p.add_argument('out', type=Path)
    run(**vars(p.parse_args()))
