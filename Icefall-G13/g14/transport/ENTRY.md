# Can the funded inflow touch the assigned vertex?

This is an additional bound on the completed trajectories. Several early runs admitted the requested water at a mean position far from the nominal perimeter vertex. Their peak delivery head was below the **initial** vertex elevation. To check whether erosion could explain that discrepancy, account for even the greatest possible lowering between output times.

Use every completed daily trial in the [conditioned replay](CONDITION.md), from the first instant of supply through shutoff. Keep every nominal crossing, also where no water enters. Use the same aperture, work and measured delivery. Do not change entry points, observed discharges or solver states.

Let $E_i$ be total erosion of either class anywhere in a receiving triangle of area $A_i$, including re-entrainment, from the beginning of the run to the end of the observation interval. At every earlier time and every point of the triangle the bed is bounded below by

$$z_{\rm bed}(x,t)\ge z_{\rm original}(x)-3E_i/A_i.$$

Each barycentric shape function lies between zero and one. The right side gives the point all excavation from all corners, all of it early, with no deposition. It can even imply lowering below rock. It is deliberately generous to entry near the designated vertex.

Use the greatest measured total delivery head in that interval. At any point receiving positive inward flux it must exceed even this lower bed estimate. Intersect the resulting inequality with each actual aperture subedge. The distance from the designated vertex to this possible portion is a lower bound on the displacement of direct inflow there. Compute the most favorable distance across all admitted subedges and intervals. Also bound the mean displacement using the observed per-face first moments for a lower bound and the farther possible endpoint for an upper bound. Record how much admitted water necessarily enters farther than 1, 5, 10 and 20 m. Keep the sign of the most favorable head margin right at the original vertex, using every incident aperture face in the comparison.

This tests **direct admission** by the modeled source. Water can later approach the vertex from the patch interior. A different source geometry outside the observed patch might produce different inflow. Even a zero lower bound does not establish a registered source.
