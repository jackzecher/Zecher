# A translating disk leaves water behind

![The numerical disk at release and after one second with exact circular contours and exact trailing lines](evidence/recession.jpg)

The [compact circular solution](RECESSION.md) advances and recedes simultaneously without external work. After 1 s its positive tail should be at −1.3235 m along the direction of translation and the leading limit at +3.5596 m. Their initial values are −2 and +2 m. The wet area grows to 18.7281 m². At 1 mm depth the expected final limits are −1.3053 and +3.5414 m.

The moving construction fails the registered retreat test. On level ground a previously wet edge has no independent recession law. The donor limit retains a positive fraction of the available water and the old positive reach cannot contract. Both finest trials extend their trailing support slightly backward even as the exact trailing line moves forward 0.6765 m.

| Grid (m) | Clock (ms) | Initial tail (m) | Tail after 1 s (m) | Tail above 1 mm (m) | Nose (m) | Wet area (m²) | Water behind the exact tail (L) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | 50 | −2.460 | −2.526 | −2.477 | 4.383 | 28.984 | 16.255 |
| 0.5 | 25 | −2.460 | −2.493 | −2.469 | 4.393 | 28.871 | 16.162 |
| 0.25 | 50 | −2.236 | −2.264 | −2.070 | 4.129 | 27.105 | 7.275 |
| 0.25 | 25 | −2.236 | −2.250 | −2.071 | 4.180 | 27.179 | 7.291 |
| 0.125 | 50 | −2.124 | −2.137 | −1.745 | 3.998 | 25.791 | 2.779 |
| 0.125 | 25 | −2.124 | −2.130 | −1.746 | 4.032 | 26.121 | 2.791 |

The [recorded polygons](evidence/recession.csv.gz) show a separate response above 1 mm. The finest trailing endpoint there begins at −2.085 m and moves about 0.34 m forward. It remains 0.44 m behind its own analytical reference. The leading edge also advances too far. On the finest 50 ms run, 2.78 L of roughly 628 L remain behind the analytical zero-depth line. At release only 0.059 L are already behind that initial line because of sampling.

| Grid (m) | Relative depth error, 50 / 25 ms | Relative discharge error, 50 / 25 ms |
|---|---:|---:|
| 0.5 | 0.460 / 0.487 | 0.609 / 0.644 |
| 0.25 | 0.320 / 0.330 | 0.431 / 0.445 |
| 0.125 | 0.207 / 0.228 | 0.278 / 0.303 |

The [six trials](evidence/recession.json) start with sampled amounts of 0.62500, 0.62734 and 0.62827 m³ against 0.62832 m³ analytically. No adjustment was applied. No positive work is measured in any trial, yet the integral errors remain substantial. At one second the finest 50 ms trial retains 0.05620 m⁴ of mechanical energy, with horizontal momenta per density of 0.62423 and 0.31171 m⁴/s. The exact momenta are 0.62832 and 0.31416 m⁴/s.

The reference disk stays strictly inside the square. Four numerical boundary vertices become wet on the coarsest mesh at both clocks. Two do so on the intermediate mesh at 25 ms. The finest trials have no observed boundary contact, so their failure to retreat persists away from the wall.
