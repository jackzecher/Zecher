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

## Matched two-island results with frozen water levels

January 1, 2027. The terrain transfer and the choice of route have different effects. Counts refer to transects. A transect is a cross section at one of three original fractions of a segment. Several can belong to the same dry stretch.

| Seed | Terrain and route | Exposed drop >5 cm | Dry transects | New dry transects | New without any path | Original windows without any path |
|---|---|---:|---:|---:|---:|---:|
| 281115 | Original | 57.81% | 49 | – | – | 28 |
| 281115 | Native, curved | 12.73% | 207 | 164 | 121 | 23 |
| 281115 | Native, straight | 10.63% | 276 | 256 | 197 | 15 |
| 321492 | Original | 58.58% | 31 | – | – | 15 |
| 321492 | Native, curved | 16.10% | 169 | 144 | 122 | 9 |
| 321492 | Native, straight | 13.13% | 196 | 181 | 152 | 14 |

The original windows stay at their original world coordinates. Repeating the straight-route checks at the corresponding moved coordinates gives 14 and 13 unresolved windows. Progress on the original failures would have looked encouraging in isolation. Each trial creates many more failures elsewhere. On the straight routes the tested cross sections move, so a new failure is defined by the segment and position fraction. The exposed-drop survey draws 20,000 stations per run. Its fraction is a sample statistic, not the length of leaking river. The transfer tests on the two native curves alone comprise 258,787 and 228,197 queries and have maximum absolute differences below 0.25 mm.

[Source checks, changed counts, wall strata and every new dry location](evidence/frozen.json). An entry with bits 0000 has no detected connection on any stencil. Reproduce by adding the original and both trials to the surface checks and then running score.py. On 321492 the redundant relocated check on the unchanged curve was omitted. It is mandatory on the straightened routes.

    for s in 281115 321492; do
      for g in baseline curve chord; do
        dst=runs/mesh/$s/$g
        mkdir -p "$dst"
        html=$dst/native.html
        if [ "$g" = baseline ]; then html=../standalone/Icefall-G13.html; fi
        python /path/to/review/surface.py "$dst/surface.json" "$html" "$s"
      done
    done
    python g14/mesh/score.py runs/mesh runs/mesh/frozen.json

## Recompute stage after changing terrain

Run a paired solve at five longitudinal subdivisions and 24 transverse intervals. This preserves centreline, native terrain, sediment and the exported discharge. The test changes the hydraulic control tables after surveying each native bed. Only the packaging order can change in preparation. It is checked field by field.

    for s in 321492 281115; do
      dst=runs/mesh/coupled/$s
      python g14/mesh/coupled.py prepare "$s" "$dst" --native "runs/mesh/$s/curve/native.html"
      python g14/flow/survey.py "$s" --out "$dst" --html "$dst/input.html" --factor 5
      python g14/mesh/coupled.py solve "$s" "$dst"
      python g14/flow/observe.py "$dst/solution.html" "$s" "$dst"
      python /path/to/review/surface.py "$dst/surface.json" "$dst/solution.html" "$s"
    done
    python g14/mesh/score.py runs/mesh runs/mesh/coupled.json --coupled

## A seed is insufficient to pair an archive with the viewer

A collaborator's independent 321492 run produced different routing on another machine. As a result the packer now rejects a mismatch at any original donor or receiver coordinate, receiver identity, or donor discharge, including the midpoint carrying that same flow. The original arrays were assembled before this check was introduced. Replaying the check on the actual inputs verified 15,830 donor links with at most 1.375 mm of position error on 281115, and 10,730 with at most 1.371 mm on 321492. All receiver links and float32 discharges matched. This is a river identity check. Keep the full archive digest as well for the state outside the mapped network.

    python g14/mesh/test_pairing.py
    python g14/mesh/test_pairing.py release ../standalone/Icefall-G13.html
