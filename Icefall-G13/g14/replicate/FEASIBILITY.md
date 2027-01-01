# Can a different water level repair the banks?

January 1, 2027 · Replication of [the independent 09 survey](https://github.com/jackzecher/Zecher/blob/61405b559b1d1ed188668421a47dcc47380951ab/Icefall-G13/g14/review/FEASIBLE.md).

On the archived G13 states we ran the same 20,000 cross sections per island and the 300-site plan test, with the native curve and the coupled level solution. Claude used different cold evolutions. These are an independent run of the same observer and a stability check across two histories per seed. They are neither four independent seeds nor a real-world validation.

| At 5 cm tolerance, length weighted | [281115](evidence/281115.json) | [321492](evidence/321492.json) |
|---|---:|---:|
| No feasible water level, all settings | 6.73% | 8.19% |
| Same, flow × length weighted | 5.07% | 8.21% |
| Failure away from water or joining streams | 4.75% | 6.05% |
| Same, flow × length weighted | 1.65% | 4.05% |
| Low lateral ground among those failures | 97.3% | 97.6% |
| Low lateral ground among working sections elsewhere | 28.3% | 32.5% |
| Failures reaching 5 m clear in plan test | 116/300 | 131/300 |
| Returning to a channel only | 117/300 | 97/300 |
| Held or unresolved | 67/300 | 72/300 |

These measurements support investigating the relation between channel position and bank elevations. A lateral escape may reconnect downstream. Decreasing the water height can violate conveyance, and already-wet terrain is a separate class. Neither the cross-section nor the plan test is a time-dependent flow solve. The two browser surveys disagree in ground height by up to a small fraction of a millimeter. See the [hydrodynamic trials](../hydro2d/README.md) for a fixed-ground check.

## Reproduce

Use the code of the linked revision in a separate checkout. Set REVIEW to its absolute Icefall-G13/g14/review directory. The script uses only the two observer modules, with sha256 digests:

    6f2dc493e8acb20c60d0685ef7e138b28d705071a5c9355ade048f4f36e2b9fb  feasible.py
    f3d84757780f8345318c7bae9bf268c6745c713d9687faa202a42f0c6f6bcfec  banks.py

From Icefall-G13, generate the paired viewers described in [mesh](../mesh/README.md). With Playwright Chromium installed run:

    d=runs/g14-review09
    mkdir -p "$d"
    for s in 321492 281115; do
      PYTHONPATH="$REVIEW" python -B g14/replicate/resume.py "$d/$s" "release/$s/stage6.npz" "runs/g14-mesh/$s/curve/native.html" "runs/g14-mesh/coupled/$s/solution.html" "$s"
    done

A bulk browser transfer crashed during the first attempt. The wrapper partitions queries into 125-row blocks, asserts exact float32 representability before caching, and restores the observer's double array type. It hashes both observer sources, both viewers, the terrain, URL and query coordinates. Use a clean output directory to force a full browser repeat. Moving the cache beside the output is the only wrapper change since the successful runs.
