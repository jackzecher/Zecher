# Coasts that depend on rivers

Development experiment · 1 January 2027 · [intervention](PLAN.md) · [outlet protocol](MOUTHS.md)

![Same-datum comparison of sediment delivery on 281115](evidence/atlas.jpg)

A substantial part of the newly exposed ground goes away when marine deliveries are diverted offshore. Some forms a small seaward projection. Some simply fills the inside of a bay. **Neither all exposed ground nor every colored patch qualifies as a delta.**

## Two histories from the same state

Both simulations started the comparison at sea level zero 6,800 years ago. The untouched treatment reproduced all 42 checked fields on each island. In the other treatment all subsequent river deliveries across the sea boundary go to the offshore ledger. The rock, land and ocean models continue evolving for 17 steps. The maximum absolute normalized whole-rock residual across both histories was 1.81 × 10⁻¹⁰. This check alone cannot close individual basin budgets.

| Native support in km² | 281115 | 321492 |
|---|---:|---:|
| Former seabed now dry in reference | 0.509789 | 0.637391 |
| Former seabed now dry with diversion | 0.070781 | 0.046110 |
| Now dry only with normal delivery | 0.454679 | 0.598230 |
| Now dry only with diversion | 0.015671 | 0.006949 |
| On the normal-only ground, a tagged fluvial increment was locally necessary for crossing zero during at least one update | 0.332011 | 0.374128 |

The net area difference equals the normal-only area minus the reverse case. Land changes in both directions because marine and terrestrial processes respond to changed geometry. A historical crossing may have been followed by erosion. Even normal-only cells can gain material from sea cliffs or uplift. See the full 17-step ledgers and gross versus net transfer in [281115](evidence/281115-history.json) and [321492](evidence/321492-history.json).

## How the geometry changes the conclusion

In the original 80 m observation, 95.6% and 76.3% of emergent ground falls within 500 m of qualifying modern mouths. The corresponding proportions of the earlier shoreline are 37.0% and 39.4%. Neither percentage assigns a shared patch to a particular river. The paired experiment focuses on land that disappears under diversion.

| Projected observations | 281115 | 321492 |
|---|---:|---:|
| Eligible outlets / distinct first ocean cells | 24 / 24 | 23 / 23 |
| 20 m ground now dry only with normal delivery, km² | 0.4460 | 0.5720 |
| Within 500 m, counting each cell once, km² | 0.4224 | 0.4256 |
| Of that, within reach of >1 mouth, km² | 0.0292 | 0.1328 |
| Mouths touching a component attached to older bank at 20 m, edge adjacency | 8 | 13 |
| Edge-connected area touching both, 40 / 20 / 10 m, km² | 0.2960 / 0.2888 / 0.2894 | 0.3840 / 0.3812 / 0.4269 |
| Allowing diagonal connections at 20 m, km² | 0.3228 | 0.4600 |

Each pixel has an exclusive nearest eligible outlet for distance accounting. Touching counts use whole patches, unioned in island totals. For example on 321492, outlets 486262 and 499406 touch the same 50,400 m² patch. A connected patch can extend beyond 500 m. These area totals come from resampling the same mesh. Finer pixels cannot recover processes absent at the source resolution.

All 47 mouths were included and inspected as contact sheets. On 281115 at 86892 a compact patch advances beyond the neighboring shore. At 654170 there is no attached patch. On 321492 the largest flow (186932) has no attached patch, while the lower-flow 304513 has a long bank-hugging accumulation. The observer cannot establish branching, individual grain retention or the natural prevalence of active deltas. [281115 observations](evidence/281115-mouths.json) · [321492 observations](evidence/321492-mouths.json)

## Reproduction

From Icefall-G13, complete the two replays in PLAN.md with the same archive inputs. Install Pillow, SciPy, NumPy, Playwright and Chromium in addition to the G13 dependencies. Set ICE_CHROMIUM to the executable if using another Chromium install.

```sh
d=runs/g14-coast
python g14/coast/test_mouths.py
for seed in 281115 321492; do
    python g14/coast/mouths.py release "$d" "$seed" "$d/maps"
done
python g14/coast/plates.py "$d/maps" release "$d/atlas"
python g14/coast/browser.py "$d/atlas" "$d/maps"
```

The browser program checks all 47 station readouts on both desktop and an emulated touch viewport, map modes, slider extremes and zoom, overflow, requests and errors in the offline file. [Observed checks](evidence/browser.json). A pass covers those controls in Chromium. Physical mobile devices and live 3D river contact remain unverified.
