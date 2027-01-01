# Native bed diagnostic

A controlled experiment on the original river export. Use the triangular surface from the final physical state in both shading and measurement. Retain the prior regular height grid for historic frames, interface lookups and off-domain samples. The transfer check compares a double precision independent triangle locator against the actual fragment shader, with the same float32 vertices and query frame. It is separate from error due to packing the original physical coordinates.

## Replay

At the repository root run `python standalone.py`. Then change to Icefall-G13. Use a fresh G13 release directory containing the original standard stage6.npz for each seed. Point ICE_CHROMIUM to Chromium with WebGL2 support.

    set -e
    for s in 321492 281115; do
      for route in curve chord; do
        folder=runs/mesh/$s/$route
        python g14/mesh/pack.py release runs/mesh/$s $s --route $route --html ../standalone/Icefall-G13.html
        python g14/mesh/compare.py "$folder/native.html" $s "$folder"
        python g14/flow/observe.py "$folder/native.html" $s "$folder" --relocated
      done
    done

The curve variant preserves the original centerline. The chord variant uses the straight edges of the formation mesh, retaining original knot order. They both keep the prior water tables as an experimental control. They require new hydraulic calculations and are unsuitable for release.

## First findings on 321492

The first implementation missed 302 of 32,758 edge queries due to subtracting the camera origin before the local sample. Computing a shared integer origin from the query removed these failures. All five groups now agree within 1 mm. Both runs are recorded below. This device allocated 111,968,256 additional texture bytes for the direct native representation. The spatial index shares a texture with the stream spans and indexes triangles by bounding box. It does not duplicate vertex values in every covered tile.

The original river course on the native bed has **169 dry reference transects**, up from 31. Of 144 new failures, 122 have no detected path on any of the four local grids. Yet 20,000 independently placed cross sections show an exposed drop above 5 cm at 16.1% of sites, down from 58.58% on the smoothed terrain. These results show the cost of using old water levels on the new terrain. Do not infer that a lower wall count alone improves river quality.

The wall test is the independent surface.py at collaborator commit 081ebd580c9c240700a3c3d196e2eb8eb16dbe29. Run it with an output JSON path, the viewer HTML and seed. Defaults in the standalone offline archive may point to a different location than a web checkout.

* [Original precision failure](evidence/321492-roundoff.json)
* [Corrected precision replay](evidence/321492-compare.json)
* [Curved route and matched G13 observer](evidence/321492-curve.json)
