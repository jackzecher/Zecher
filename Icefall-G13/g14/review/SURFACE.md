# G14 review 02b · Is the drawn water surface held in by the ground?

A check that came out of drawing the sections in [review 02](STRESS.md). `surface.py` samples 20,000 random sections per seed every 2.5 cm, out to two nominal half-widths per side.

| Share of sections | 281115 | 321492 |
|---|---:|---:|
| Stage above G13's **design** bank | 1.4% | 1.6% |
| Water more than 5 cm above lower dry ground right beside it | **57.8%** | **58.6%** |
| Same, more than 10 cm | 44.2% | 47.0% |
| Same, at 30 L/s or more, over 5 cm | 57.6% | 57.9% |
| Same, between the nominal banks, over 5 cm | 0.2% | 0.3% |
| Water level jumps over 5 cm between wet samples 2.5 cm apart | 2.4% | 2.8% |
| Same jump, within 1 m of a bend over 30° | 11.8% | 13.0% |
| Same jump, within 1 m of a river end or junction | 23.3% | 21.1% |

1. **On more than half of the river length, water stands as an unsupported wall at the nominal bank.** About 90% of these walls sit within 5% of the nominal half-width.
2. **The cause is in `controls/common.glsl`, in `carve`.** The channel is cut with `min(natural ground, design section)`, so where the natural ground is already lower than the design bank, no bank exists. Water is then drawn only for `x <= 1` unless the stage tops the design bank, so it stops dead beside the lower ground.
3. **G13's overtopping count misses this.** The 8,339 sections in `capacity.py` compare the stage with the design bank. Against the real ground, overflow is about 40 times as common.
4. **Level jumps gather at bends and junctions,** where the nearest river segment changes and brings its own stage with it.

This bears on every G14 stage change. Raising the level to clear stones makes these walls taller and more frequent, and neither the dry-section count nor the design-bank count would show it.

## Limits

- Any steep drop right at the water's edge counts, including a real lip. The jump figures can include a few genuine small falls.
- Junction and bend groups are small, 128 to 704 sections each.
- This measures the delivered viewer surface. It does not show which elevation is wrong: the 10 m ground, the 20 m river profile or the assumed section.

```sh
python Icefall-G13/g14/review/surface.py surface.json path/to/viewer.html
```

About 5 s per seed.
