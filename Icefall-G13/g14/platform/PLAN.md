# W1 · What does a receding cliff actually see?

January 1, 2027. Registered after [Claude's first-stage time refinement](https://github.com/jackzecher/Zecher/pull/4#issuecomment-8282523761) and before the isolated tests. Oversized time steps could freeze the wave field. A second issue can survive arbitrarily frequent updates if the shallow shelf goes unsampled near the toe. Separate these effects.

## Controls and falsifiers

1. Use the shipped fetch kernel in a straight, open, uniform, shore-normal ray experiment. A sediment-free platform initially lies 0.6, 2, 4 or 8 m below still sea, with open deep water beyond. Include widths 0, 20, 40, 60, 120, 240, 360, 480, 600, 720, 960 m, and pitches 240, 120, 60, 30, 15, 5 m. These are wave-grid pitches. At pitch 120 m the terrain in the first stage actually uses a 240 m wave grid. Test the exact cap from the prescribed storm plus tide. Report dependence on pixel alignment. A one-cell blind region which blocks convergence at any native resolution is a diagnostic failure.
2. Run the actual onshore event queue, dry initial bedrock 25 m high, horizontal spacing 20, 40, 60 and 120 m. Feed the incident wave field from the kernel. Hold sea, exposure direction and rock constant. Track toe progress, inherited exposure, detached volume and remaining notch over 25,000 years at effective horizontal rates 0.005, 0.015, 0.05 and 0.15 m/yr for 1 through 256 attack intervals (powers of two). Return exposed debris to a named offshore account for this idealization only. Separate direct cliff cutting from changes to the underwater platform, with and without the real vertical lowering. Test mass conservation to 1e-10 relative. Count reversals with increasing resolution. Do not infer correctness from finer time alone.
3. As a mechanism check, solve an event-driven planar reference which applies the same depth limitation to newly crossed material, regardless of when the driver samples the geometry. Compare against both coarse and finely split controls. A discrete version must agree with the corresponding continuous limit within one spacing plus floating error on constant-depth fixtures. No claim that a sharp breaking cap is a general wave climate.
4. Use the two available histories to check parameter support. Separate instantaneous imposed rates, realized rates and multi-million-year long-term retreat. There is no pass for matching a pooled field median. Test whether the forcing even has the right units, wetting, duration and resolution to support such a comparison.

## Empirical constraints

- [GlobR2C2](https://esurf.copernicus.org/articles/6/651/2018/) groups many different observation periods and lithologies. A weak-to-hard ordering is meaningful, but sparse coverage and detection thresholds make a median unsuitable as an erosion law.
- [Huppert, Perron & Ashton](https://gfzpublic.gfz-potsdam.de/pubman/item/item_5001223_4/component/file_5007697/5001223.pdf) infer retreat while cliff bases are under wave attack. Rates differ from simple shelf-width divided by age. The reconstructions are for specific islands and sea histories.
- [Instrumented platforms at Kaikōura and Otway](https://www.sciencedirect.com/science/article/pii/S0025322711001344) show why depth and gradient matter. A coast-wide exponential penalty on shelf width is unjustified. The width experiment here probes spatial discretization at fixed depth.

Test fixtures only. No hand-placed features on the islands. Keep the G13 and F1 field histories frozen.
