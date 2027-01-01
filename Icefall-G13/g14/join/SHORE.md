# Does an arbitrarily small arrival join two separate waters?

Additional control after writing the equations and while repeating the dam test, before the first terrain integration. This tests a separate property of the [wet polygons](METHOD.md). No change to the solver, primary trials or their thresholds.

A low lake can have a partial shoreline along a steep edge to a dry vertex. If that high vertex then receives a drop from a different source, the two wet corners force an interpolation down **the entire edge**. The drop can be arbitrarily small. At fixed positive volume in the low lake this can change its depth, area and potential by finite amounts. Test the discontinuity of that limit.

## Isolated triangle

Use $z=(0,0,1)$ m and plan area $A=1/2$ m². Take a stationary 1 cm lake relative to the low corners, then 10 and 50 cm. Write $h$ in metres and $f=h/(1\ \mathrm m)$. With the high corner dry, the low water fills fraction $2f-f^2$. Its total volume is $Ahf(1-f/3)$. Now hold the two lower nodal volumes fixed and add water at the top. The new lower depths must both be $h'=hf(3-f)/2$. Test added depths of $10^{-3}$, $10^{-6}$, $10^{-9}$ and $10^{-12}$ m, plus the original dry case. Measure total potential with the actual code, as well as the limiting value from the affine integral. Account for the added volume at its full local head.

## Actual admission on an inclined strip

Use a one-metre square with $z=x$. At the high end admit freely from head $1+\epsilon$ m with $\epsilon=0,10^{-3},10^{-6},10^{-9},10^{-12}$ m and grant 1 m³/s. Leave all other boundaries reflecting. Start with the same three low lakes, and also with dry ground. Observe one step with each clock, with and without the standard resistance. Use 1, 2, 4 and 8 squares along each side, each split into two triangles. A dry intermediate row between the high supply and the low water can separate the two shores.

Record the actual water and energy delivered, the change of potential and kinetic energy, the mechanical residual, low-end drawdown and newly wet area. Record any internal transfer or barrier leak. A positive limiting mechanical defect supplied by vanishing external work falsifies energy continuity at a new wet corner. An apparent connection after such a step does not establish advective transport. This is an additional falsification test. It does not substitute for any of the original controls or field comparisons.
