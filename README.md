# Island Skeleton · Icefall

A landscape evolution simulation for exploring how mountain islands form. The **G13 development baseline** includes two islands, their formation and evaluation code, and the evidence behind the current failures. The public `island-skeleton` branch in [jackzecher/Zecher](https://github.com/jackzecher/Zecher/tree/island-skeleton) is the shared workspace. It contains no deployment workflow.

## Get this branch

```sh
git clone --single-branch --branch island-skeleton https://github.com/jackzecher/Zecher.git island-skeleton
cd island-skeleton
```

When opening the repository in Claude or Codex, select **island-skeleton** as the base branch. Use [the collaboration guide](CLAUDE.md) for contributions. Other branches in this repository contain separate projects.

## Start here

| Goal | File |
| --- | --- |
| Understand the scientific requirements | [Map formation specification](Icefall-G13/SPEC.md) |
| See how G13 handles each feature | [184-entry checklist](docs/Icefall-G13-Checklist.md) |
| Review the measured failures | [Results and acceptance decisions](Icefall-G13/RESULTS.md) |
| Inspect both islands with the final measurements | [Final inventory](Icefall-G13/evidence/controls/inventory.csv) |
| Compile, test or reproduce the simulation | [Original G13 instructions](Icefall-G13/README.md) |
| Coordinate work with Claude and Codex | [Shared guidance](CLAUDE.md) |

## Open the maps

After cloning, open the files in [demo](demo) locally. The [3D viewer](demo/Icefall-G13.html) uses WebGL 2. The [river atlas](demo/Icefall-G13-Atlas.html) traces drainage. The [results page](demo/Icefall-G13-Results.html) shows comparisons, water contact failures and the waterfall tests. The [formation film](demo/Icefall-G13-Formation.mp4) shows the two geological histories. The [searchable checklist](docs/Icefall-G13-Checklist.html) includes evidence for both islands. The version inside Icefall-G13/out is an older reference viewer.

Keep each viewer with its adjacent `data/` directory. Both pages open from a local checkout. To get the original self-contained files, run `python3 standalone.py` from the branch root. This takes no simulation run or external packages. It writes both files to `standalone/` and checks the original SHA-256 digests before saving them.

## What remains open

The development seeds are 281115 and 321492. Both produced substantial gentle lowlands alongside steep terrain. The model produced very little connected lowland grassland. None of 48 screened sites cleared the 30 m free-flight check. At 43 sections, all four local water-path tests failed to find a wet connection. Visual realism, numerical convergence, sediment provenance and population frequencies remain open. Formation took 36 min 23 s and 33 min 24 s on the recorded host. The target is about 15 minutes per island.

## Verify the baseline

The G13 specification is the historical project brief. The owner subsequently authorized publication of this snapshot on this public branch. Development and game deployment remain separate decisions.

The source snapshot preserves the original code and results. Four diagnostic logs use `./` in place of a machine-specific working directory. The source checksum file reflects those substitutions. The two large viewers load the same embedded data from adjacent JavaScript files to fit the upload limit. The other 516 files in the source snapshot are byte-identical to the original source archive.

<details>
<summary>Original SHA-256 hashes of the four logs</summary>

| Log | Original archive hash |
| --- | --- |
| `Icefall-G13/evidence/physical.log` | `a12d890e21ed4ab78221fec49f2cba6beb424dc57e24b674cae464b87f0639c5` |
| `Icefall-G13/evidence/history.log` | `71d4001b2a862fae803fecc47b707811a68f65c57639d603d1d4369f392a2d81` |
| `Icefall-G13/evidence/early/renderer-timeout.log` | `cfbbd9b9f079b312da4ba1872a0c1aa71162010b947fc896a6d3106e4561a28e` |
| `Icefall-G13/evidence/early/stale-run-rejection.log` | `a00b435c83a16b18bef16094c7c8dec45a796f8df40f414a0e364a4a3e521614` |

</details>

From the repository root on Linux, check the source snapshot, offline artifacts and their data files before changing anything.

```sh
sha256sum --check --quiet SHA256-Source.txt
sha256sum --check --quiet SHA256-Extras.txt
```

The simulation can regenerate the two geological histories. The original archives Icefall-G13-281115.zip and Icefall-G13-321492.zip are separate due to size. For an exact replay, use a spare checkout, verify those archives against [SHA256-Archives.txt](SHA256-Archives.txt) and extract them at the repository root. They contain the Icefall-G13 folder. Follow the prefix restoration instructions in the [build guide](Icefall-G13/README.md). For new runs, work in a separate checkout so new outputs cannot overwrite archived evidence. The last set of browser tests requires the additional steps under controls in the build guide.

Reference data sources, original attribution and limitations are documented in the [benchmark notes](Icefall-G13/validation/reference/benchmark/README.md) and [specification](Icefall-G13/SPEC.md).
