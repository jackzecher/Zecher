# How credible is the upstream pressure?

Registered after recovering the pond footprints, rating and the conditional supply comparison, before examining earlier discharges, additional native links, pond-side terrain volumes or alternative paths from the ponds. Use all three gauged reservoirs on both days. This observer reads archived ground and discharge. No stage, flow, gate or geometry changes follow from it.

## Source timing

For a positive recorded outflow the previous S1 end storage can also be inverted from the previous day's rate. If that rate is zero, use the range from zero to full below-sill storage. Account for half a float32 increment on positive readings. Daily conservation gives

$$I_d=S_d-S_{d-1}+86400Q_d,$$

where $I_d$ is the integrated input net of evaporation. Compare its interval with the already credited $D=120Q_d$. If even the lower bound exceeds $D$, a bookkeeping allocation can renew the reservoir during the last two minutes by reserving $D$ of that daily input. A constant input $Q_d$ and the rating can then coexist with a constant end layer $Y$ during that interval. The remaining earlier input and storage must also cover the earlier export and end storage. This is a necessary daily mass check for the proposed timing. It provides no evidence about when the actual runoff arrives, about the feasibility of the rest of the day's hydrograph under the continuous rating, or about the velocity at the ordinary perimeter.

## Fixed footprint and lateral spill

Recover every stage-connected mode-2 member. Count direct links from those vertices to ordinary or ocean neighbors below the imposed **diagnostic** level. Exclude ice, unrelated pond vertices and all links ending at the recorded receiving vertex when testing alternatives. Look for a route to the ocean using actual native edges through exposed ordinary vertices. Disallow the original receiving vertex, even at later points of the route. Minimize the maximum vertex elevation on a path, allowing all original pond members as possible origins. Stop above the largest conditional grant head for that pond. Check every edge in the resulting witness. Report any failure to reach the ocean within this threshold. On affine edges the highest endpoint bounds the entire edge. This tests the topographic opportunity for a bypass under unlimited static spreading. A path can be substantially longer than the original spill, require storage en route, converge with the original river or require a head the actual flow cannot retain.

Separately take all original native triangles incident on any member and wholly on pond or exposed ordinary ground. Exclude any triangle touching the designated receiving vertex. This intentionally leaves room for drawdown at the exit. On the remaining incident triangles calculate exact area and volume below the sill $Z$, the inferred $Z+Y$, and the initial conditional grant $Z+Y+D/A$. Use the actual affine bed, including all corners above the level. These regions are connected to the pond through their member corners for positive excess head.

Compare the local static volume increment with the lumped increment in S1. Also compare the total local static volume with the entire S1 stock, granting it even the water in the omitted outlet sector. If the former exceeds the latter, the water cannot stand at this level even over this subset of the incident triangles without walls or gradients. This is a test of a spatially uniform static head. It places no lower bound on the volume needed by a moving jet, a local pressure maximum or a nonuniform transient flow.
