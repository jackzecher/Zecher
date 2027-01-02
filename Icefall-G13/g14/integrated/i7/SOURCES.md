# Follow either branch of a river

The offline **Water sources** panel is part of the same map. Select **River → Water sources**. At any exposed site, under ice or at a potential pond, it shows the mean annual flow, the area draining to the selected point and two parts of the water account. Select **Largest side branch on this route** to find the junction with the greatest second inflow. Select a named branch to follow its upstream donors. The downstream arrow returns to the junction, including when the clicked branch is below the 30 L/s threshold for blue lines.

**Explore → Inspect → Water sources** works away from the main channel too. At the final marine point the panel describes the last terrestrial outlet. At a source with no upstream donors the entire contribution is local. The groundwater term includes return flow entering anywhere upstream on the routed surface. Some of that water can originate across a surface divide. Annual supply cannot establish daily persistence, hydraulic channel width, a detached jet or a maintained lake.

## Verification

The [builder](../sources_view.py) adds navigation and preserves the full base64 map payload and the metadata byte for byte. In the [client](../sources.js), a count of unsummed donors determines when to send the accumulated land area, quick component and return component to the next downstream point. Each land vertex contributes once. The queue terminates before the marine receiving cells. It checks that all land vertices were visited and that the discrepancy against the supplied discharge fits rounding. Only the controls and selection state can change. The source arrays are cached separately from the terrain.

The [independent browser test](../test_sources.py) starts with the unrounded inputs and uses the saved downstream-first permutation in reverse. It checks topological order and all annual sums, reconstructs the main route and independently identifies the junction. It checks both components and area against the actual browser values at the source, mouth, junction, its branches and every nonmarine survey record. It follows the side channel and rejoins the main one. The source lookup, first donor, outlet and section controls must remain usable. Browser tests prohibit external network requests.

After [the river build](REPLAY.md), retain the original file and run the following commands with the same variables.

```bash
python -B "$d/sources_view.py" "$p/river.html" "$p/sources.html" "$s"
python -B "$d/test_sources.py" "$z" "$s" "$p/sources.html" "$p/sources-desktop"
python -B "$d/test_sources.py" "$z" "$s" "$p/sources.html" "$p/sources-phone" --phone
```

The original map has its own [terrain and route checks](DELIVERY.md). The extension has a different HTML hash. File storage and bookmarks depend on the local browser. For a portable location, record the vertex number and the seed.

## 321492

The [two layouts](321492-sources.json) agree with the raw flow reconstruction. The maximum relative error in the browser sum is below 9.44 × 10⁻⁸ over all 323,106 nonmarine vertices. At **477372**, 1,297.21 L/s of quick supply and 203.51 L/s of groundwater return arrive from 7.6214 km². At **402497**, the strongest side branch **402504** contributes 270.92 L/s to a total of 741.78 L/s. The adjoining main branch supplies 470.73 L/s and the balance enters locally. The first donor on the main branch supplies 0.044 L/s. A 30 L/s display cutoff would hide it.

An early narrow-screen test timed out trying to use the desktop inspection control while following a river. The narrow layout hides that control. The corrected test uses the visible river footer, then switches to Explore and selects the same junction by ID to exercise the map inspector. Both layouts completed the test. Small positive fractions that round to zero are now marked below 0.05%. The full-precision accounting is unchanged.
