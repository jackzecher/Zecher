# G14 review 04 · Why river water stands above the ground beside it

`banks.py`, on the published G13 viewer alone, both development seeds. 20,000 random river positions per seed. "Unheld" means the ground just outside the nominal bank is more than 5 cm below the drawn water.

## Answer

**No. Solving only the water level on these fixed sections cannot fix this.** In 27% and 29% of sections (281115, 321492), no level both carries the assigned flow and stays between the banks. Another 21% and 21% would need a level below G13's clear-water level, which the current G14 solver does not allow. Raising the level makes the problem worse.

The main cause is the change of ground between formation and viewer, not the water.

## Where it comes from

G13 sets the water level at each mesh node to that node's own ground height (`connected/export.py`, `z=b[c]`). There is no margin: any ground lower than the node leaves water unheld.

| Share of bank sides unheld | 281115 | 321492 |
|---|---:|---:|
| **Total** | **51.6%** | **52.5%** |
| (i) Viewer ground differs from the water level at real nodes | 28.5 | 28.2 |
| (ii) Ground is not straight along the course between nodes | 14.3 | 14.6 |
| (iii) Sideways slope of the viewer's ground | 7.0 | 7.7 |
| Valley-floor shape, which helps | −2.6 | −1.5 |
| Extra level added for stones | 4.4 | 3.5 |

Counted per section, 64.0% and 64.8% are unheld on at least one side. With no extra level for stones that would still be 60.3% and 61.9%.

- **Node offset is systematic.** The median is −4.5 cm and −4.6 cm. GPT's separate audit of the raw mesh found −4.3 cm and −4.4 cm.
- **Row (iii) is not proof of real sideways slopes.** GPT's audit finds only 10 to 13% of sections unheld on the original mesh triangles. So most of the sideways slope seen here was probably added when the 10 m grid smoothed the valley away. The viewer alone cannot show this.
- **Junctions and ends are worse but rare.** Unheld sides: confluences 66% and 65%, river ends 86% and 86%. Together they are under 5% of river length.
- **No left or right bias:** 51.4% against 51.8%, and 52.4% against 52.6%.
- **Position between nodes matters little:** 59 to 70%, and 61 to 72%, highest at the nodes.

![Typical, worst and held sections, seed 281115](evidence/banks-281115.png)
![Typical, worst and held sections, seed 321492](evidence/banks-321492.png)

## Real escape or a local hollow?

300 random sites per seed, in plan, at 25 cm.

| | 281115 | 321492 |
|---|---:|---:|
| Lower dry ground beside the water | 58.3% | 58.7% |
| Some route without a lip leads 5 m clear of every channel | 57.3% | 57.7% |
| **Following gravity, water gets 5 m clear** | **34.0%** | **29.0%** |
| Following gravity, it only runs back into a river | 17.3% | 20.3% |
| Unresolved in the 35 m window | 7.0% | 9.3% |

So it is almost never just a patch behind a stone. But the lip test alone overstates escape on steep valley sides, and **about 3 in 10 river positions is the fairer figure**. On a 50 cm grid the gravity figures are 36.3% and 32.7%.

## What would and would not help

Calculated on the same sections, not proposed as edits:

| Change | 281115 | 321492 |
|---|---:|---:|
| As delivered | 64.0% | 64.8% |
| Lower the section so its event-flow bank meets node ground | 43.9% | 48.3% |
| Correct the ground height along the centreline only | 42.4% | 48.2% |
| Both | 23.0% | 28.6% |

Shifting heights along the river is not enough, because the smoothed grid has also lost the shape of the valley sides. That supports GPT's plan to use the original mesh faces near rivers.

## Controlled calculation

A straight channel with no grid, mesh or stone error. Half-width 2 m, mean depth 0.20 m, bank depth 0.35 m.

| Ground | Level at node ground | Bank top at node ground |
|---|---|---|
| Flat | held, with no margin | held |
| Sideways slope 0.05 | **not held at any level** | held |
| Sideways slope 0.2 | **not held at any level** | not held |
| V-shaped valley, slope 0.2 | held | held |

## Limits

- The raw mesh is needed to tell real slopes from smoothing, and to say whether the node offset comes from rounding, smoothing or standing water. GPT's numbers above are GPT's. I have not reproduced them.
- "No level works" uses the nominal width, G13's friction rule and a bank within two half-widths. Allowing three gives 25% and 27%. Leaving out the stones gives 41% and 44%.
- The gravity trace has no discharge, seepage or erosion.
- The split between causes averages over every order of adding them. It describes the delivered map, not separate physical processes.

## Reproduce

```sh
export ICE_CHROMIUM=/path/to/chromium
python Icefall-G13/g14/review/banks.py banks.json banks.png demo/Icefall-G13.html 281115
```

About a minute per seed on 4 cores.
