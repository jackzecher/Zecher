# One island, two histories

The offline replay holds two development islands, six runs each and five comparisons per island. The 120 m first stage begins 11 million years ago and ends 2.7 million years ago. It does not include the later fine meshes, vegetation or rivers of the present day.

![Paired replay](view.jpg)

Choose either island and press Play. Click on the terrain to track the nearest mesh point through time. Use **B − A** to distinguish bed elevation changes from lighting. **Tracking peak** follows the largest discrepancy at each date, so the marker can jump between different places.

Three comparisons hold the material model constant and vary the compiler settings for F1, C2 or C2 with C7. Two hold the native settings fixed and change the material model, first the supply of loose cover, then the work applied to exposed rock. See [HISTORIES.md](../upwind/HISTORIES.md) for the controlled runs and remaining sensitivity.

The graph and summary statistics use the original double precision elevations on all 332 dates at every vertex, including underwater points. The mean gives one vote to each vertex. The two maps and the point probe use 40 selected dates and elevations rounded to 0.1 m. Each elevation differs by at most 0.051 m from its input. The calendar is sampled irregularly to show times near divergence. A graph click selects the closest saved map. Coordinates were converted to single precision. See [archived field digests and errors](archive.json).

## Reproduce

From Icefall-G13, first run the linked histories and both layer comparisons. Preserve all bed arrays and records. Then run

    python -B g14/twins/pack.py runs/g14-fabric/output runs/g14-finite runs/g14-portability runs/g14-twins/full --layers
    ICE_CHROMIUM=/tmp/chromium python -B g14/twins/test_view.py runs/g14-twins/full

Use the installed Chromium executable path. Open the resulting Icefall-Formation-Replay.html locally in a current browser with gzip decompression support. No server is required. The builder checks time, shape, initial equivalence, field digests and terminal matches before writing. [Browser checks](test.json) exercised 30 states at each of three widths with a maximum observed absolute error of 0.076 m or less between a rounded pair difference and the original peak. These checks validate decoding and interaction. They do not establish accuracy against observed landscapes.
