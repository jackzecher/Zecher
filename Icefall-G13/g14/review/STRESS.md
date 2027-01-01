# G14 review 02 · Can the assigned flow physically get through?

A test that does not use G13's roughness or its stage solver. It reads the delivered viewer and changes nothing.

## Method

At a section with total head *H* over bed *z*, steady flow with hydrostatic pressure cannot exceed the critical discharge, `sqrt(g) * (2/3 * (H - z))^1.5` per metre of width. `stress.py` adds this up across every 2.5 cm row of a 2.4 m window that follows the channel, and takes the smallest row as the window's limit.

Every assumption favours the model:

- *H* is the drawn level at the upstream end plus the velocity head there. Water may rise to it anywhere in the window.
- No friction or other losses.
- Water may use three nominal half-widths on each side. The limit between the nominal banks is reported separately.

**Impossible** means the limit is under the assigned mean flow even with 5 cm more head. **Inconclusive** means it fails only without that 5 cm, or the window has no drawn water at its upstream end. **Not ruled out** is a necessary condition only and never proof that the flow passes.

## Result

| Windows | Tested | Impossible | Inconclusive | Not ruled out | Of those, only by leaving the banks |
|---|---:|---:|---:|---:|---:|
| 281115, G13 dry breaks | 583 | 6 | 20 | 557 | 208 |
| 321492, G13 dry breaks | 423 | 1 | 10 | 412 | 145 |
| 281115, random, mid-interval | 1,500 | 0 | 7 | 1,493 | 63 |
| 321492, random, mid-interval | 1,500 | 0 | 10 | 1,490 | 51 |
| 281115, centred on a solved control | 750 | 0 | 4 | 746 | 20 |
| 321492, centred on a solved control | 750 | 0 | 2 | 748 | 25 |

1. **Energy is not what stops most dry breaks.** At 969 of 1,006 the upstream energy could pass the flow through or around the stones, which points to the drawn level as the error. Nothing here calls for removing stones.
2. **About a third need water outside the banks.** 353 of those 969 pass only by leaving the nominal channel. A reconstruction that raises the level there has to route that overflow and bring it back.
3. **Seven are impossible at any drawn level within 5 cm.** They need a longer backwater than 1.2 m, a different path, or flow through the gravel.
4. **This bound does not separate random sites from solved controls.** Both fail at about 0.5%. The staggered positions showed no excess, so this test alone is not evidence of a wider problem away from the breaks.

![Two measured cross sections](evidence/sections.png)

Left: segment 26147 on 281115, the largest-flow impossible case. Right: segment 14303, the largest-flow break with no wet path. A boulder fills most of the channel, and the drawn level is below the gap beside it. Both sections are dry as drawn. They use the real viewer surface, cut off at the top.

## Checks

- **Units:** a 1 m wide weir with 0.3 m of head gives 0.280 m³/s, the textbook value. No other depth at that energy passes more.
- **Negative control:** with the assigned flow multiplied by 1,000, 99.6% to 99.8% of random windows fail. The rest are deep or ponded.
- **Grid:** using every second transverse sample changes failures at the stated head from 21 to 21 and 5 to 7 at the breaks, and not at all at random sites.
- **Head:** the result is sensitive to it. Using each row's own drawn level instead of the upstream level, 321 of 1,006 breaks and 181 of 3,000 random windows fall below the limit. Using 5 cm more, 7 and 0 do.
- **Flow:** doubling it puts 591 of 3,000 random windows below the limit, so many reaches are within a factor of two of critical flow. Higher flows than the mean would also bring a higher level, which this does not model.

## Limits

- The 5 cm margin is one footprint width. It was set by the observation scale and not by either seed's results, but it was added after seeing that the first failures were marginal.
- The velocity head uses mean speed. An uneven flow carries somewhat more energy.
- Curved streamlines at a sharp drop break the hydrostatic assumption and can raise the true limit somewhat.
- Ground outside the banks may lead water away from the river. Counting it as available favours the model.
- Mean flow only, two development seeds, software WebGL.

## Reproduce

```sh
export ICE_CHROMIUM=/path/to/chromium
python Icefall-G13/g14/review/stress.py stress.json demo/Icefall-G13.html
python Icefall-G13/g14/review/section.py sections.png demo/Icefall-G13.html
```

The stress test takes about 30 s per seed on 4 cores. Its last arguments can name seeds to run separately. Any viewer with the same `ISL` interface works. The break windows stay at the fixed G13 positions in `evidence/probe-*.json`, so a candidate is scored at the same places.
