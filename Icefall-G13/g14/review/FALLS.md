# G14 review 03 · Why G13 shows no long free falls

An independent audit of `controls/falls.py` and `controls/impulse.py` on the delivered viewer. `falls_audit.py` launches from every metre of every channel at 30 L/s or more, with no ranking. `cliffs.py` maps the steep ground. Neither shares code with the observers, and nothing was changed outside this folder.

## Verdict by possible cause

| Possible cause | Verdict | Evidence |
|---|---|---|
| The detector misses falls | **No** | My own solver gives 3.53 m and 10.01 m as the best falls. G13 recorded 3.53 m and 10.26 m. |
| Ranking hides falls | **No** | 276,349 launches outside the ranked windows. None beats the ranked best. Best outside: 1.59 m and 0.98 m. |
| Wrong launch direction | **No** | Best of five directions up to 60° either side: 4.80 m and 10.01 m. |
| Launch speed too low | **No** | At 5 m/s in any of those directions the best is 26.10 m and 27.55 m. |
| No drop where rivers run | **Yes** | From any launch point, the ground within 5 m never falls more than 14.15 m and 13.20 m. |
| No cliffs on the island | **No** | 781 and 2,266 neighbouring 10 m ground samples differ by 30 m or more. The largest drops are 64 m and 124 m. |
| The grid cannot show a vertical fall | **Yes, in part** | See below. |

Values are 281115 first, 321492 second.

## The grid hides vertical falls

I put a true vertical cliff on a 20 m mesh, carried it to the 10 m raster, drew it with the viewer's interpolation, and kept the best flight over every launch position and grid phase.

| True vertical cliff | Jet speed | Flight the viewer would show |
|---:|---:|---:|
| 40 m | 2 m/s | 4.4 m |
| 40 m | 3 m/s | 9.6 m |
| 52.5 m | 2.65 m/s | 12.9 m |
| 100 m | 2 m/s | 26.5 m |

**At 2.65 m/s, a vertical cliff must be about 84 m high before it can read as a 30 m fall.** The detector reports the delivered surface correctly, but that surface turns a real 40 m fall into a steep ramp. A zero count therefore cannot tell "no falls formed" from "falls formed below the grid's resolution".

## Unresolved counterexample

Seed 321492, segment 17697, at x 11926.33, y 15222.09. It carries 88 L/s at 2.65 m/s, falls 52.5 m over 40 m of channel, and shows 10.0 m of flight. A 52.5 m vertical cliff would show at most 12.9 m here. So this site fits a large vertical fall, and it fits a steep cascade equally well. **The saved surface cannot decide between them, and it must not be counted as a waterfall.** Finer formation runs around the site could.

## Cliffs and rivers mostly miss each other

| | 281115 | 321492 |
|---|---:|---:|
| Separate steep faces, 30 m or more between 10 m samples | 133 | 196 |
| Median distance from those drops to a channel at 30 L/s or more | 59 m | 69 m |
| Drops within 10 m of such a channel | 14 | 81 |
| Best fall on streams of 8 to 30 L/s | 4.87 m | 8.38 m |

Being within 10 m of a river includes gorge walls beside it, so it does not show that the river goes over the drop. Whether rivers here wear cliffs back too quickly, or never meet them, is a question about the formation history and cannot be answered from the final map.

## Supply, speed and units

- **Units:** speed is mean annual flow over the section area, m³/s over m². Median 0.63 and 0.59 m/s, 99th percentile 2.07 and 2.03 m/s. Both solvers use 9.80665 m/s².
- **The speeds are not low.** For a level approach, the depth at a free brink is about 0.715 of critical depth (Rouse 1936, reported in [this review of rectangular overfalls](https://rd.springer.com/chapter/10.1007/978-3-662-11300-4_1)). For 88 L/s over 1 to 2 m of width that gives 1.1 to 1.3 m/s, by my arithmetic. G13 launches at 2.65 m/s because the approach is steep.
- **If anything they are high.** `connected/export.py` takes friction slope as drop over horizontal distance. On a 69° reach that is 2.6, where drop over flow distance is 0.94. With normal depth re-solved, speed is overstated by roughly a third there, which favours long flights.
- **Flow:** 88 L/s is a small stream. This tests mean flow only. Floods would be faster but not a sustained fall.
- **Terms:** geomorphologists treat a waterfall as a vertical step in the river profile, separate from a change of slope ([Gailleton and others 2019](https://esurf.copernicus.org/articles/7/211/2019/)). G13's 40 m drop ranking mixes the two, which is why many top-ranked windows show under 2 m of flight.

## Checks with known answers

A 40 m ledge gives 40.000 m. A plane of slope 2 at 2.5 m/s gives 5.099 m, as the formula in `impulse.py` predicts. Flat ground gives 0. A shelf 10 m down stops the jet at 10 m.

## Limits

- Surface heights are read every 25 cm with a 25 cm footprint. Launches are 1 m apart, so a brink between two launches can lose a little height. That explains 10.01 m against 10.26 m.
- Rays end 15 m ahead. At three times the modelled speed, 9 and 20 launches were still in the air there, so that variation has no firm maximum. The 5 m/s rows are not affected.
- The cliff test uses a straight cliff and linear mesh triangles. G13's raster adds up to 2.5 m of smoothing, which I left out.
- I could not check the 124 m raster drop against the mesh, because the saved states are not in the repository.
- Air drag, jet breakup and overhangs are left out. Two development seeds only.

## For the next candidate

1. Do not raise speeds, relax the 30 m rule or steepen a site. None of those is the cause.
2. Report a vertical-resolution limit beside every waterfall count.
3. The useful experiment is a finer formation run around steep, supplied reaches chosen by a rule fixed in advance, with equal numbers of ordinary steep reaches as controls. A river surface reconstruction alone cannot settle this.

## Reproduce

```sh
export ICE_CHROMIUM=/path/to/chromium
python Icefall-G13/g14/review/falls_audit.py falls.json demo/Icefall-G13.html
python Icefall-G13/g14/review/cliffs.py cliffs.json demo/Icefall-G13.html
```

About 35 s per seed each on 4 cores.
