# Watershed atlas · G14 research build

The two standalone maps expose a connected experiment on each existing island. Pick a river, small hillside cell, pond, ice-covered node or first ocean receiver. The model calculates which part of each recharge source feeds it. A surface route is highlighted in amber along the profile, the source basin in translucent green, and external recharge in amber patches. These are hydraulic labels and routing links, not rendered stream widths or a claim of continuous wet contact.

[Design](PLAN.md) · [Groundwater accounting](../supply/README.md) · [Storm and succession controls](../ecology/README.md)

![Example of island 321492](evidence/321492.jpg)

## What changed in the model

A new groundwater solution supplies a matched water-table depth and mean surface discharge. The latter enters the original inundation-area estimate. The central wind scenario is evaluated with that habitat. No other succession input was changed and the archived terrain was held fixed. The old discharge is accumulated separately with the same first-ocean stopping rule. Water entering the sea directly is read from the actual boundary return rather than inferred from a small difference between large rounded flows.

| Gentle lowland with ≥50% grass, 60 m cells | 281115 km² | 321492 km² |
|---|---:|---:|
| Original | 0 | 0 |
| Wind only | 0.0036 | 0 |
| Mobile aquifer without wind | 1.1448 | 0.4572 |
| Mobile aquifer with wind | 1.3320 | 0.6012 |
| Largest connected patch, combined | 0.2340 | 0.0756 |

The combined solution still has 149 and 72 separate patches. Restoring the old submerged fraction with the other new inputs leaves the 60 m majority counts unchanged. The recalculated channel footprint changed the integrated absolute grass fraction by only about 112 and 166 square metres on gentle lowland. It is mostly the water table changing habitat here. This is sensitivity to a physical model with uncertain parameters. It does not establish that the area, configuration or ecology now meet the requirements. The feedbacks from changed cover to evapotranspiration, erosion and recharge are still open.

## Reading a sample

* The map opens at the largest positive coastal receiver by mean flow among those draining ≥1 km² above 30 L/s. The menu ranks each first marine cell independently. The separate shoreline analysis uses the last land nodes, which need not correspond one to one to these cells.
* A tap prefers the nearest visible river within a physical or screen-space radius, with a fallback to the closest node. To choose dry ground immediately by a channel, disable that preference under **Find an observation** or enter a node ID. Use the chevron on a phone to expand the profile. Select a point on it to move along the route. Use the four-corners button to return to the full island.
* The longitudinal profile is the bed, under ponds as well as on dry land. Its upstream branch maximizes discharge locally. Farthest donor follows maximum cumulative distance on the surface graph. Either can include links below the 8 L/s map threshold or underneath ice. The vertical scale adapts to the route. No interpolation of a profile creates evidence of a waterfall.
* The pale green map is a sample occupancy diagram at overview resolution. Imported sources show a continuous share of release arriving by the underground route. The image omits shares below 0.001% for visibility. All flows are included in the numerical totals. Replay a selection by copying its observation code and entering it in the same file.
* The 10 m/pixel background projects the native triangular mesh at pixel centres. Interior physical support is about 20 m. Elevation tints, NW/NE illumination at 38°, land-cover mixtures, shoreline color and sediment ramps are cartographic encodings. The bed defines the relief on land. Light over ice does not reconstruct a glacial surface.

## Reproduce independently

Start at Icefall-G13 with single-thread settings and the paired G13 release. Run the [source experiment](../supply/README.md) first. This requires NumPy, Numba, SciPy, Pillow with WebP, Node 18 or later with DecompressionStream, and Playwright Chromium. ICE_CHROMIUM may point to the executable.

```sh
set -eu
d=runs/g14-atlas
for s in 321492 281115; do
  python g14/basin/landcover.py release runs/g14-supply "$s" "$d/$s"
  python g14/basin/pack.py release runs/g14-supply "$s" "$d/$s"
  node g14/basin/graph_test.js "$d/$s"
  python g14/basin/relief.py release "$s" "$d/$s"
  python g14/basin/build.py "$d/$s" "$d/Icefall-Watershed-$s.html"
  python g14/basin/browser.py "$d" "$s" "$d/tests"
done
```

The packer checks each terrestrial link, every receiver, each first marine identity, annual flux after compact encoding, horizontal and vertical registration, and the state hash behind the vegetation. A branched synthetic control checks two outlets, conservation, imported seepage, both profile choices and invalid graphs. Then 8 ranked and 20 area-weighted random observations on each island are checked independently against double precision in Node and offline Chromium. Browser tests include navigation, two view sizes for the rendered documents, touch taps, invalid bookmarks and keyboard actions. The emulated viewport is not a phone hardware test.

Detailed evidence is in this directory. The single-file HTMLs are large because they retain the cell network, flow fractions and all four registered maps. They work without a server in a recent browser with DecompressionStream and WebP support. Peak memory on a physical phone has not been measured.
