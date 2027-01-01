# Can the method carry a known inclined current?

Additional control after finding discontinuous wet polygons and transfers into dry receiving faces. Use a manufactured plane, separately from the island cases. No island bed, source or observer changes.

An exact uniform layer in the shallow water equations has bottom $z=-Sx$, free surface $H=z+h$, depth $h$ and velocity $(u,0)$. For constant velocity and depth the pressure gradient in depth vanishes. The downslope bed force per unit mass is $gS$. The modeled Manning acceleration is $-g n^2 u^2/h^{4/3}$. Their sum is zero at

$$u=h^{2/3}\sqrt{S}/n.$$

Start an isolated strip in this state and retain the original bed. In the interior the exact initial derivative of water volume and each momentum component vanishes. Turn off drag in a second test at the same initial speed. Then the exact initial acceleration is $(gS,0)$. Compare the computed first derivative in the middle half of the strip for both cases, including volume redistribution and absolute momentum errors. Use a single step at three successively shorter clocks. This tests the limit at time zero, before end-wall disturbances can reach the interior physically. Give the side walls zero normal flow and close both ends. Do not assume an established flow at the end walls.

Use grade $S=0.1$, $n=0.043$, three uniform depths 0.01, 0.05 and 0.25 m, and a 32 by 8 m strip. Compare spacings 4, 2, 1, 0.5, 0.25 and 0.125 m. Test regular and deterministically perturbed triangular meshes. Use one step at each of 0.001, 0.0001 and 0.00001 s per metre of spacing. Keep the water inventories and momentum exact initially, with no moving grains or bed exchange. Use the conditioned field equations. Verify closed balances against the original floors. Save all outcomes, including any failure.

## Geometric prediction before the control

On the regular grid each square is split along its rising plan diagonal. All vertical grid lines have a single bed elevation. Their successive levels differ by $r=S\Delta x$. For the triangle with two high corners, raising a horizontal surface to its higher edge requires volume $Ar/3$, where $A$ is the triangle's plan area. Its actual initial water is $Ah$. If $r\ge 3h$, no positive-length passage across this edge is possible. A vertical line of such edges blocks continuous flow through the strip.

If $r<3h$, each lower horizontal pool can reach its higher edge. Each upper pool already reaches its own lower edge and the shared diagonal. Their common contacts then connect the strip. The triangle with two low corners needs $2Ar/3$ for complete coverage. Full area on both triangles therefore requires $r\le 1.5h$. The analytical tilted surface is wet everywhere for every positive $h$.

Measure connected paths from left to right across the whole strip under the **initial** horizontal storage reconstruction. Use exact affine wet areas. Also measure the ratio of the original uniform layer's pressure moment to that of the reconstructed water, its loss of potential under horizontal pooling, and the local and regionally averaged response to gravity and resistance. Keep every perturbation and every spacing. This is a test of the method's assumptions and a resolution estimate for the regular benchmark only.
