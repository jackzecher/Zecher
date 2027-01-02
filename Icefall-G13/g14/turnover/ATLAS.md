# Shoreline atlas

A self-contained, offline comparison from the [paired snapshots](WATER.md). Two development seeds, six starting dates each, 120 m nominal pitch. The five inherited layers span the interval from just before the river solve, after that interval's uplift, to the end of loose spreading. Four alternative endings use the same incoming state. The alternatives are separate single-interval experiments. Changing dates loads a new starting state. The individual dates cannot be joined into a trajectory.

## Rebuild and check

Complete the [matched capture](WATER.md#replay) in the same shell. Use the Python Playwright package and a local Chromium browser for the interaction checks. If a non-default browser path is needed, set `ICE_CHROMIUM` to it. No web server is required. The HTML file in this source directory is the template.

```bash
p=g14/turnover
python -B "$p/atlas.py" data "$d" "$d/meshes.json"
python -B "$p/atlas.py" page "$d/meshes.json" "$d/Island-Skeleton-Shoreline.html"
python -B "$p/check_atlas.py" "$d/Island-Skeleton-Shoreline.html"
```

The packer checks all 60 matched bed hashes, the counts and flows of all original warnings on those beds, and the ice counts against the numerical record. It stores each mesh once. Bed heights in the display use centimetres and have at most 0.005 m error. The original 8 cm test is evaluated in full precision before compression. The topographic renderer rasterizes the original triangles, interpolates within a triangle and shades from neighboring slopes. Blue is relative elevation, including isolated hollows. Bed height excludes ice. In the optional oblique view a depth buffer resolves occlusion. Elevations above the end sea level are multiplied by four and those below are multiplied by one half for display only. The ruler measures east to west.

The browser tests ran offline at 1360 × 920, 390 × 844 and 320 × 680. They checked the selected vertex, split view, overlay controls, zoom and map navigation, switches between seeds, all twelve states on desktop and both later dates at both narrow sizes. No additional request was observed. The tested single file used 11,367,951 bytes with SHA-256 `e10b201978c0ba33bfa6cd82bafb600768969471e7c5e0f60bf09672a16d527c`. Browser and compression versions can differ.
