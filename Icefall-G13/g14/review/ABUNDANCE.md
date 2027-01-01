# Task 11: how fractured should the rock be?

January 1, 2027. Which published measurements fix the number of fractures and the damage around them, and what follows for G13, F1 and the matched-damage control. Parts 1 to 3 were written before any F2 island was grown.

**F1 corrects the lengths but leaves too few fractures. The same published fit gives both numbers. Used together, they call for 11,936 fractures in the 38.4 km square. G13 assumes 4,200.**

## 1. Length per area: three regions agree

Mapped lines in crystalline rock, at scales comparable to G13's 250 m to 12 km. All values are fracture length per area (P21).

| Source | Rock | Map | Shortest line | Per km² | km per km² |
|---|---|---|---:|---:|---:|
| Ceccato 2022, Bømlo, Norway | granodiorite | lidar, 1:5,000, 17 km² of best exposure | 250 m, read from Fig. 6a | 13.0 | 5.5 |
| | | lidar, 1:25,000, 83 km² | 250 m, read from Fig. 6a | 7.7 | 3.8 |
| | | lidar, 1:100,000, 83 km² | 250 m, read from Fig. 6a | 3.0 | 2.8 |
| | | **fit over all scales, to 12 km** | **250 m** | **8.1** | **4.2** |
| Frey 2022, Tromm, Germany | granite | 1 arc-second radar terrain, 63 km² | 238 m | 2.8 | 3.4 |
| | | 1 m lidar terrain | 74 m | 7.5 | 5.1 |
| | | faults on geological maps | 195 m | 0.5 | 1.4 |
| Ovaskainen 2023, Åland, Finland | rapakivi granite | lidar, 1:20,000, 231 km² | not stated | 2.3 | 3.5 |
| | | lidar and geophysics, 1:200,000 | not stated | 0.1 | 1.3 |

| Model input, 250 m to 12 km | Per km² | km per km² | Longer than 2 km, per km² |
|---|---:|---:|---:|
| Fit, Bømlo | 8.1 | 4.2 | 0.16 |
| G13, whole square | 2.8 | 3.1 | |
| G13, island disc (321492 / 281115) | 3.5 / 3.4 | 4.0 / 3.7 | 0.48 / 0.45 |
| F1, island disc | 3.5 / 3.4 | 1.8 / 1.7 | 0.07 / 0.05 |
| Matched-damage control, 321492 | 0.6 | 0.7 | 0.08 |
| **F2, whole square** | **8.1** | **4.2** | |
| F2, island disc | 10.4 / 9.9 | 5.3 / 5.2 | 0.20 / 0.21 |

- **G13** has about the right total length, but puts it into about three times too many fractures longer than 2 km.
- **F1** has the right mix and less than half the length. It is below every terrain map above at 1:100,000 or finer.
- **The control** is far below all of them. It stays a diagnostic.
- **F2** uses both numbers of the fit. Both islands happen to sit where the model's clustering is dense, so the disc gets more than the square. That was not adjusted.

## 2. What the data cannot settle, kept separate

- **Mapping support and resolution.** The same 83 km² gives 2.8 or 3.8 km per km², depending on map scale. The abundance is uncertain by about a factor of two.
- **Truncation.** Short lines are missed on every map. The Bømlo fit has R² = 0.59 over four scales, and single-scale fits prefer other functions or steeper laws (2.2 and up at 1:5,000).
- **Censoring.** The Bømlo window is 83 km² on an archipelago. No mapped line there is much longer than about 4 km. G13's upper end of 12 km is an extrapolation.
- **Orientation.** Each of the five Bømlo sets has its own exponent, from 1.62 to about 2.2. G13's three sets follow its own foliation. Nothing here tests them.
- **Lithology.** All three regions are granitic. G13 also has paragneiss and schist, which get the same fractures. No measurement for them was found.
- **Lines are not all crushed zones.** At Tromm, faults on geological maps make up 1.4 of the 3.4 km per km². Treating every line as damaged rock is an upper bound.
- **Fiordland.** No mapped fracture length per area was found. This is the most important missing evidence.

## 3. Width and strength: leave them, but do not trust them

**Width.** G13 takes the crushed zone as 1% of the length. Its bell shape and factor of 1.15 amount to 1.5% of fully damaged rock, averaged along the fracture.

| Length | G13 | Laxemar, 0.0094 L | Forsmark, 0.22 L^0.59 | SFR, 0.18 L^0.66 |
|---:|---:|---:|---:|---:|
| 541 m | 8 m | 5 m | 9 m | 12 m |
| 2 km | 30 m | 19 m | 20 m | 27 m |
| 10 km | 130 m | 94 m | 50 m | 79 m |

These are Swedish boreholes and tunnels in crystalline rock. So G13 is right in size up to about 2 km and high above that. But SKB's widths include the less broken outer zone, and SKB itself calls the relation poor (R² = 0.38 at Forsmark) or unusable (SFR).

**Strength.** At peak damage G13 cuts cohesion by 57% and raises erodibility 3.25 times. At Laxemar and Simpevarp, cohesion in fractured rock is only about 15% lower. That is for 10 to 30 MPa of confining pressure, far more than in a hillslope, so it does not settle G13's value either way. **Missing:** strength and erodibility of crushed zones near the surface.

## 4. Registered test, before any F2 run

**F2** = F1's length law with 11,936 fractures ([`fabric_abundance.py`](fabric_abundance.py)). The first 4,200 are F1's own. All other rock fields equal stock on both seeds. Width, strength and clustering are unchanged. Mean damage in the disc: stock 0.218 / 0.200, F1 0.037 / 0.040, F2 0.101 / 0.116.

- **Runs:** full histories, four compiler settings each (`same`, `nofuse`, `o2`, `local`), v4 engine. Seed 321492: F2. Seed 281115: F2, F1 and stock. 15 new runs in all, whatever the first ones show. No others.
- **Measures:** the 29 from the earlier tests, unchanged, plus 14 in [`fabric_extra.py`](fabric_extra.py) for cliffs, lowlands, steep streams, outlet supply and run time. Same rule: a measure separates only if the groups do not overlap.
- **Guess:** F2 lies between stock and F1 in mean height, land above 600 m, median slope, and the share of steep stream length. On 281115, F1 and F2 move these four the same way as on 321492. No guess for the valley measures or outlets.
- **Already seen:** the 14 new measures were tried on the 13 older islands of 321492 ([data](evidence/fabric/extra-before-f2.json)). Those values are not a registered result.

F2 is chosen by the fit alone. If its islands look worse than F1's, it is still the better supported input.

## Sources

- Ceccato et al. 2022, [Solid Earth 13, 1431](https://doi.org/10.5194/se-13-1431-2022): Tables 2 and 5, Fig. 6a. Values "read from Fig. 6a" were measured on the published chart. The raw length table on Mendeley Data was not used.
- Frey et al. 2022, [Solid Earth 13, 935](https://doi.org/10.5194/se-13-935-2022): Table 1.
- Ovaskainen et al. 2023, [Solid Earth 14, 603](https://doi.org/10.5194/se-14-603-2023): Table 3.
- SKB [R-06-14](https://skb.se/publikation/1546537/R-06-14.pdf) section 5.2 and chapter 2 (Laxemar, Simpevarp), [R-07-45](https://skb.se/publikation/1578331/R-07-45.pdf) Fig. 5-16 (Forsmark), [R-10-49](https://skb.com/publication/2307446/R-10-49.pdf) section 5.3.4 (SFR).
