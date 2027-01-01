# E2b · Which intervals have an open path?

1 January 2027 UTC. After the fixed-datum stage-1 result and before reading new highstand estimates. The [main observer](PLAN.md) measures only threshold exceedance. This extension tests whether the reconstructed interval would actually have an open pathway to the frame edge under exactly specified interpolation assumptions.

Hold each 80 m bed and ice sample on the same grid location. Between two saved frames use separate linear interpolation for bed and for ice. Split at prescribed sea knots. On each resulting piece a sample can be connected only while sea exceeds bed plus ice divided by 1.12. Force simultaneous opening of every point on a path to a submerged frame edge. Preserve disjoint time intervals when the route switches. Solve on the full archived 320 × 320 frame. Integrate on the same near and upper footprints as the main observer. Use eight neighbours by default and four as a sensitivity. Repeat at zero ice. Restrict to the two intervals bordering the −124,750 date. As in the main test, also omit the middle bed and ice observations without changing the sea curve.

Check against direct floods on instantaneous interpolations and a separate enclosure built from grid points open throughout or anywhere within time bins. A small synthetic network must demonstrate path interruption even when all points on a path are individually open at some time. A second must demonstrate two disjoint intervals of access.

All inferences are conditional on interpolating across observations 5,250 years apart, on this coarse lattice and on the assumed open frame. Continuous routing on the evolving mesh, water velocities and actual past deposition remain unknown.
