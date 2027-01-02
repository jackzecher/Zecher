# Is there another path?

The reviewed B2 calculation and I4 use one drainage graph. Its directions are inherited from a flood over the full ice surface. The B2 pressure inequalities are local to that choice. A pressure below flotation may permit a lower exit on another path. The 340.5 million m³ failure in the I1 disk describes the assigned paths only. **Use I4 as a restrictive sensitivity experiment.** Do not adopt it as a reconstructed drainage network or interpret its cuts as an upper bound for the real glacier.

Independently test the reviewer's alternative on the same 51 I1 advances on 281115. Keep all cuts and dates unchanged. Freeze ice thickness and external water stage. Count fresh melt-carried volumes, gross excavation and rock removed in the same observation disk. Keep three terminal treatments. The original path and the unrestricted nearest non-ice boundary need not lead out of the ice permanently. In the third comparison admit an exit only if the assigned path from that exit reaches the ocean without crossing active ice again. Compare before and after cutting. Require the unchanged stage to match all three original archives.

## Equation

Use absolute hydraulic head h, with bounds bed ≤ h ≤ bed + 0.917 H. For an outlet outside active ice use max(stage, bed). Start from all eligible boundary faces. When searching in reverse from j towards i, the minimum compatible upstream head is

    max(bed[i], h[j] + max(0, bed[j] - bed[i]) * ((1 + 1.65 C) / alpha - 1))

for a fixed uniform volumetric ratio C and thermal factor alpha. For the pure hydraulic unloaded case this reduces to the maximum of bed and head. Edge penalties are nonnegative. Pop in ascending head, break ties by index and require the flotation condition on every traversed vertex. No source determines the result for any other source. Check against exhaustive simple paths on small random graphs. Cooling is a sensitivity to initial heat content. It cannot supply a general veto.

For the sea-connected arm keep the least-head unloaded forest chosen on the **opening** bed. Allocate only local water and runoff entering the ice for the first time. Test all tributaries together with the actual requested fresh load. Track water and sediment at admissible exits and every excluded source. Use B2 to check the loaded forest and the endpoint-conditioned allowed amounts with the conservative requested-load bound. The selected path may cease to be optimal after cutting or loading. Retain both fresh path searches and fixed-forest results. An unloaded path is a necessary condition in this model. Even a loaded pass does not model the evolution of a conduit. This observer never exports a gram on a hypothetical path.

## Outcome on I1 281115

The independent review identified path choice as a confounder. The [51-step rerouting check](rims.json) confirms that criticism. Compare **failure at either endpoint**, counting each requested source once per advance even if both checks fail. Each row uses exactly the same original cuts. Columns are in millions of cubic metres. The rock subset is local to the 1.5 km observation disk and includes the part that becomes till. Fresh solids are island-wide and exclude that part.

| Routing and load | Disk rock failing of 360.451 | Fresh solids failing of 581.247 |
|---|---:|---:|
| Inherited direction, unloaded | 340.504 | 368.413 |
| Inherited direction, actual requested fresh load | 340.504 | 368.483 |
| Recompute at each endpoint, any exit, unloaded | 108.959 | 108.483 |
| Recompute at each endpoint, sea-connected, unloaded | 188.145 | 186.536 |
| Opening sea-connected forest held fixed, unloaded | 272.445 | 280.507 |
| Opening sea-connected forest held fixed, requested load on reachable paths | 273.335 | 281.308 |
| Same forest with pure-water cooling sensitivity | 352.584 | 381.333 |
| Same forest with air-saturated cooling sensitivity | 355.590 | 405.586 |

The opening sea-connected search alone fails 164.013 million m³ in the disk. Cutting changes feasibility and which path minimizes head. With the opening forest held fixed, the route effect is much larger than the change caused by loading. The [inherited paths](controls.json) send 38.770 million m³ of fresh load out at margins that lead back through ice. The outside-ice test is restrictive and the any-exit test permissive. Neither one reconstructs margin hydrology.

In the fixed alternative forest, 760.370 of 9,105.652 **billion** m³ of entering water has no assigned exit. That water stays outside this diagnostic allocation. It cannot subsidize sediment transport elsewhere. The bounded calculation permits 460.895 of 645.830 million m³ gross excavation with the loaded constraint and checks both endpoints again using this reduced request. This is a counterfactual calculation only. No new cut was applied. The two pressure experiments differ in their water allocations as well as in routing.

The three end archives match the original I1 stage 5. The first replay recorded separate endpoints. A second replay recorded the union as well and recovered all earlier subtotals exactly. Small-graph tests enumerated simple paths on 360 random graphs plus tests of tied and re-entering margins.

```bash
# Use the completed I1 work directory from REPLAY.md
python -B g14/integrated/test_rim.py
python -Bu g14/integrated/rim.py "$W" 281115 rim-either
cmp "$W/rim-either/281115/rims.json" g14/integrated/rims.json
```
