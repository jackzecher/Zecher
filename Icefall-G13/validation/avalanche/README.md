# Ice-borne landslide load

The released histories use a single transfer of landslide volume into a receiving ice cell. The next step sends queued material to the margin or into water transport. A cell's stored volume divided by cell area is an equivalent thickness. It is not an observation of an actual rock pile on the glacier.

In island 321492 at −22,000 years one such equivalent reached 3,969 m. A nearby but distinct cluster coincided with the worst loose sediment divergence in the split-step test. The [2014 Hillary Ridge rock avalanche](https://hero.epa.gov/reference/3010535/) illustrates the issue with the first-contact rule. A moving rock mass can cross a glacier and continue over an icefall before stopping.

This experiment uses static Coulomb stability on the combined ice and bed surface as a minimum condition for resting debris. It leaves fixed bedrock and old sediment untouched during the relaxation. At each supercritical edge the movable donor volume and the amount needed to reduce the excess slope limit the transferred volume. Newly exposed rock at the donor cannot move without failing in the larger model. Each transfer lowers potential energy. Friction uses the existing dry slope of 0.68. The remaining vertical excess tolerance is 1 mm. Material arriving off the ice becomes loose ground. The script checks stock balance and stability at every application.

Run from the root with a compiled simulator and both stage 5 checkpoints.

```sh
python -B validation/avalanche/trial.py 321492 281115
```

The experimental branch equilibrates the loaded store at the start and all new deliveries after the slide solve. It operates on private copies during a single 500-year interval and its split counterpart. The source, state files and displayed islands are unchanged. Compare evidence/avalanche with evidence/recurrence.

The worst nonmarine height disagreement fell from 197.78 to 115.72 m on 321492 and stayed at 25.44 m on 281115. The location of the first maximum shifted. Splitting the time step also changes event timing and marine updates. This evidence supports further investigation of concentrated loads. It does not establish complete attribution. Static friction cannot simulate avalanche momentum, entrainment, thin-ice failure or coupled ice motion. This branch does not qualify for integration as a converged solution.
