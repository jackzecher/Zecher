# Where does this point drain?

Select land in either panel. The two traces start at the same native mesh vertex. Each follows its own receiver links to the first marine vertex. Drag the divider to compare surfaces. Use **Fit both paths** to see both endpoints, **Inspect source** to look for the divide, and **Loose cover** to compare sediment. **Changed outlets** highlights shared land with endpoint displacement greater than 250 m. The initial examples deliberately show extremes. Select other points to assess how typical they are.

![Two drainage paths starting on one divide](view.jpg)

| Measurement | 281115 | 321492 |
|---|---:|---:|
| Land in both histories, km² | 158.42 | 107.47 |
| On that land, endpoints over 250 m apart, km² | 4.90 | 7.77 |
| Largest endpoint separation, km | 12.34 | 8.37 |
| Mean absolute bed difference on shared land, m | 1.22 | 1.43 |
| Peak bed difference, m | 54.48 | 49.54 |

These are [R1](../regolith/README.md) counterfactuals for the final 22,000 years, starting from the same earlier history per seed. Only the handling of the head during loose-material spreading is changed. Subsequent feedback is allowed. A path can switch outlets at a divide or follow a different shore. Endpoint motion is not a measurement of channel migration or validation of the revised geography. The receivers include pond routing. A trace through a pond shows connectivity, not a current or an exposed channel. Flow is the model's mean estimate. No stream size filter is applied to the picked path. The background network uses 30 L/s for legibility.

## Reproduce

Start in Icefall-G13 with the [R1 replay](../regolith/METHOD.md) and its paired routing available. Set RELEASE to the directory containing each seed's stage6.npz. Set ICE_CHROMIUM to a Chromium executable or install the browser used by Playwright.

```sh
out=runs/g14-divides
mkdir -p "$out"
for seed in 281115 321492
do
  python -B g14/divides/extract.py "$RELEASE" runs/g14-succession runs/g14-regolith "$out" "$seed"
  python -B g14/divides/pack.py "$RELEASE" "$out" "$seed"
  python -B g14/divides/build.py "$out" "$seed"
  python -B g14/divides/verify.py "$out" "$seed"
done
```

Each generated HTML file is self-contained. Raster relief and loose cover use a 10 m display grid. Probes use vertex IDs, connectivity, coordinates and heights in millimetres, and float32 discharge. Packing checks both full graphs reach marine endpoints and verifies the trial's final bed and sediment digests. The browser compares 68 paired probes per island, including repeated extremes, at widths 1380, 390 and 320. IDs and link counts matched. Maximum errors on those probes were under 0.5 mm in height or cover, 1 mm in endpoint separation and 1 cm in traced length. See each seed's controls, index and browser JSON. The browser tests exercise selection and interaction. They do not validate every possible tap or the physical correctness of the simulated route.
