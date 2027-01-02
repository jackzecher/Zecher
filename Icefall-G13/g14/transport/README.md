# Can moving sediment make the water follow the valley?

**The bed moved, but the apparent river was usually a sequence of disconnected pools.** On the high-rainfall day only one of 14 eligible primary trials had a continuous wet path from inlet to another perimeter edge at shutoff. That trial admitted just 3.01% of its already incomplete supply. The same result holds when a path requires 1 mm of water at each crossing. None of the original 12 low banks among 42 stations regained support.

The experiment couples momentum, pressure, finite water, mobile sand and granules to the evolving bed on the two development terrains. It demonstrates how to account for water, work and moving grains on the actual faces. **Reject the present formulation as a predictive model of channel geometry, outlet position or sustained flow.** The effect of moving sediment on outlet allocation never exceeded the variation from changing the numerical calculation. No original map, formation field or acceptance criterion changes.

[Protocol](PLAN.md) · [Equations](METHOD.md) · [Controls](CONTROLS.md) · [Admission and tributaries](ADMISSION.md) · [Wet paths and transfer events](CONTACT.md) · [Numerical sensitivity](SENSITIVITY.md) · [Audit](AUDIT.md) · [Replay](REPLAY.md)

The separate [pond outlet experiments](POND_RESULTS.md) use all three measured reservoir sources that the ordinary trials excluded. At 321492 low grade, a 60 m window admitted nearly 19 m³/s. The continuous wet route at shutoff could carry at most 0.529 m³/s in a steady flow at the available head. An observer inside each accepted update shows where the rest of the water went.

## What changed in the experiment

The [native geometry survey](../valley/README.md) identified channels whose downhill edge lies beside a still steeper transverse slope. Water can leave that edge. The earlier pressure model allowed that escape but lost the arriving momentum. Here every accepted transfer carries both horizontal momentum components and each moving grain class. Integrated pressure, drag and changes of potential are recorded. Resistance supplies limited work for grain pickup. Settling returns material to the same local stock. The resulting change to the actual bed alters wet area, pressure and subsequent fluxes. The solver receives no guidance from the old polyline, nominal widths or bank elevations.

* Use the two original G13 archives before the subgrid channel cut. Preserve the three-dimensional planes, fixed rock beneath the archived loose stock and actual limits of exposed ground. Subdivision introduces no new source topography. After mobilization, the bed is linear within a triangle and may step at its edges. Flow must clear the higher bed.
* Test each of the four previously identified finite [starting pools](../valley/INLET_RESULTS.md) without adding any water. Separately, deliver the [actual archived S1 daily mean](ADMISSION.md) at a measured exterior tributary for 120 s and let the patch drain for another 60 s. The daily experiment uses at most one 720th of that day's measured volume. No sediment enters from outside. A day-mean supply under a conditional head ceiling cannot establish the timing or duration of a real storm.
* [Freeze mesh and clock choices](CLOCK.md) after closed and analytical controls. The primary mesh splits each original edge in two. The step is 0.05 s. Compare native triangles, four subdivisions, a shorter step, reverse order, a fixed bed, two pickup efficiencies and alternative boundaries. Some pool tests reach eight subdivisions. Retain all failures.

The first matrix produced 101 complete trajectories, 34 numerical failures and 13 unavailable sources. A [separate arithmetic replay](CONDITION.md) avoids division by extremely small masses when selecting the direction of flow. It completed the 44 pool and 91 eligible daily cases. The 13 unavailable sources remain. All counts below refer to this second calculation. These overlapping windows and repeated trials are development controls. They give no population frequencies.

## What actually moved

Orange marks the supply legs. The dashed route is an independent observation of the original map. Blue within the patch is water depth at shutoff. A blue rim marks **cumulative** outflow through 180 s. Red and green show lowering and raising of the bed at 180 s, measured separately over their true subareas. The values below each change map are the cut and fill volumes, in m³. Small wet patches can be below the size of one image pixel.

![Three 321492 patch comparisons. The steepest bank loses water laterally. The strongest Q times slope trial cuts over seven cubic metres and has isolated wet corners. The largest rate meets limited capacity at the inlet.](evidence/321492-terrain.jpg)

On 321492 at peak Q × slope the bed releases 22.875 m³ of solids. Of this gross exchange, 16.596 m³ settles back, including material that can move again. The net geometry contains 7.111 m³ below and 0.831 m³ above the initial surface. The difference of 6.280 m³ leaves the patch to the precision shown. Both substantive erosion and deposition occur, yet the largest change in ground elevation is only 16.18 mm. Adjacent bed traces differ by as much as 15.55 mm across one face. Those steps are a numerical limitation.

![Three 281115 windows. Small areas hold water on the steepest bank. At peak Q times slope some discharge exits far from the mapped line. The highest Q window is retained without an invented source.](evidence/281115-terrain.jpg)

At the steepest bank on 281115, only 2.45 m² is wet at 120 s. A total of 15.57 m³ has entered. A diagnostic boundary separates triangles whose centroids are within 10 m of the original route from those beyond. Outward crossings carry 31.12 m³, and 16.91 m³ returns. The outer region exports 14.21 m³ of water and 0.0392 m³ of solid. Gross crossings can exceed supply because the same water crosses repeatedly. The volume-weighted distance of water exits from the original point forecast is 19.33–22.54 m. On 321492 the corresponding distance for the steepest bank is 57.44–63.31 m.

The same calculation runs at 5, 10 and 20 m. The solver can also receive water outside these regions. At highest Q on 321492, 686.89 m³ enters the region beyond 10 m directly from the exterior. Counting that quantity as a lateral escape would inflate the estimate. The [audit](AUDIT.md) checks these regions separately.

## Did erosion restore the banks?

[The survey](SURVEY.md) retains three stations on the originally selected straight edge, both original half-widths and the measured water elevation knots. A gap above 5 cm at either end of a section flags the station. Also repeat the calculation while moving the old datum vertically with the axis, allowing for every incident triangle's bed step. Neither comparison applies a water level to the solver.

![Middle cross sections of the four steep tests. Upper elevations are in metres relative to the original water datum. Lower changes are in millimetres and preserve the discontinuities between neighboring faces.](evidence/sections.jpg)

The 12 original low stations on each daily set are the steepest bank and peak Q × slope controls on both islands. Their initial deficits span 0.347–0.734 m. On day 268 their largest reduction at 180 s even under the most favorable moved-axis interpretation is 8.44 mm. Every gap remains above 5 cm. Across all 810 station observations, counting repeat configurations at both output times, neither the fixed nor the moving datum gives a single definite change of the endpoint classification.

There is a different result if a path to that low bank must also clear the intervening crest. On day 268 only five of those original 12 low sides met that additional condition. After the pulse eleven meet it at the fixed datum. The initial crest margins were within 22 micrometres of zero. The result is sensitive to small steps and to precision in the packed water elevations. A datum that follows the shifted axis leaves nine crest comparisons ambiguous. Endpoint gaps remain large in either interpretation.

At 120 s the simulated wet polygons touch only **18 of 42** original axis stations on day 268, including four of the twelve low stations. At those 18, considering all possible incident surface elevations, 12 definitely have a modeled surface over 5 cm above a bank, four are ambiguous and two do not. The remaining 24 dry stations have no modeled datum to compare. Day 54 has contact at 14 of 42 stations. At 180 s on each day there are 14 positive contacts, but only three on day 268 and one on day 54 remain deeper than 1 mm.

[Station table](evidence/stations.csv.gz) · [281115 sections](evidence/281115-sections.csv.gz) · [321492 sections](evidence/321492-sections.csv.gz) · [Original knots](evidence/bank-knots.json)

In the figures, “No gauged inlet” means no eligible gauged ordinary exposed tributary. The [source inventory](ADMISSION.md) also identifies pond outflows excluded from the primary method.

## What to carry forward

Retain the signed transfer and work accounts, integrated sloping-edge geometry, separate ground stocks, fixed-inventory controls and explicit upstream exclusions. The main unresolved issue is [transport across a dry part of one sloping cell](CONTACT.md). A future formulation needs to resolve an advancing wetted strip within the triangle, or subdivide it sufficiently to transport that layer with finite travel time. In 10 of 14 primaries on day 268 even the cheapest connection to a nonadjacent exit would take more water than remained in the window. The [known inclined current](CONTACT.md#a-known-inclined-current) independently reproduces this loss of continuity on perfectly uniform ground. A discharge at the perimeter alone cannot establish the continuity of the approach.
