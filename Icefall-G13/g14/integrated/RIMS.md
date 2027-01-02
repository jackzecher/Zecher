# Is there another path?

The reviewed B2 calculation and I4 use one drainage graph. Its directions are inherited from a flood over the full ice surface. The B2 pressure inequalities are local to that choice. A pressure below flotation may permit a lower exit on another path. The 340.5 million m³ failure in the I1 disk describes the assigned paths only. **Use I4 as a restrictive sensitivity experiment.** Do not adopt it as a reconstructed drainage network or interpret its cuts as an upper bound for the real glacier.

Independently test the reviewer's alternative on the same 51 I1 advances on 281115. Keep all cuts and dates unchanged. Freeze ice thickness and external water stage. Count fresh melt-carried volumes, gross excavation and rock removed in the same observation disk. Keep three terminal treatments. The original path and the unrestricted nearest non-ice boundary need not lead out of the ice permanently. In the third comparison admit an exit only if the assigned path from that exit reaches the ocean without crossing active ice again. Compare before and after cutting. Require the unchanged stage to match all three original archives.

## Equation

Use absolute hydraulic head h, with bounds bed ≤ h ≤ bed + 0.917 H. For an outlet outside active ice use max(stage, bed). Start from all eligible boundary faces. When searching in reverse from j towards i, the minimum compatible upstream head is

    max(bed[i], h[j] + max(0, bed[j] - bed[i]) * ((1 + 1.65 C) / alpha - 1))

for a fixed uniform volumetric ratio C and thermal factor alpha. For the pure hydraulic unloaded case this reduces to the maximum of bed and head. Edge penalties are nonnegative. Pop in ascending head, break ties by index and require the flotation condition on every traversed vertex. No source determines the result for any other source. Check against exhaustive simple paths on small random graphs. Cooling is a sensitivity to initial heat content. It cannot supply a general veto.

For the sea-connected arm keep the least-head unloaded forest chosen on the **opening** bed. Allocate only local water and runoff entering the ice for the first time. Test all tributaries together with the actual requested fresh load. Track water and sediment at admissible exits and every excluded source. Use B2 to check the loaded forest and the endpoint-conditioned allowed amounts with the conservative requested-load bound. The selected path may cease to be optimal after cutting or loading. Retain both fresh path searches and fixed-forest results. An unloaded path is a necessary condition in this model. Even a loaded pass does not model the evolution of a conduit. This observer never exports a gram on a hypothetical path.
