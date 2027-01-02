# Offline field kit

The source in this directory packages a set of separately generated, locally rendered development comparisons. The launcher expects the actual assets in its own folder after extraction. The large reader payloads and videos are distributed separately.

![Extracted field kit](launch.jpg)

Read the [field notes](NOTES.txt) before interpreting the colors. The two terrain sensitivity plots in the replay and [the terminal spatial comparisons](../twins/RESULTS.md) concern the stage ending 2.7 million years ago. The [point and drop tests](../coincidence/README.md) are separate modern-bed experiments.

## Building and checking a copy

Prepare a directory with the twelve readers and the two films named in [the file list](check.json). The [paired replay](../twins/README.md), [survey](../oblique/README.md), [divides](../divides/README.md), [watershed](../basin/README.md), [seasonal records](../calendar/README.md), [ponds](../outlets/README.md), [river mouths](../coast/README.md) and [requirements reader](../desk/README.md) use different experiments and require their matching data. The three diagnostic figures are taken directly from the tracked results. From Icefall-G13 run

    python -B g14/fieldkit/pack.py /path/to/readers /tmp/Icefall-G14-Field-Kit.zip
    python -m zipfile -e /tmp/Icefall-G14-Field-Kit.zip /tmp/extracted
    ICE_CHROMIUM=/path/to/chromium python -B g14/fieldkit/check.py /tmp/extracted runs/verified-kit

The packaging script refuses to replace an existing archive. It checks all expected local links and compares the extracted hashes with the source files. The launcher tests open the extracted local page offline in Chromium with four viewport sizes. They validate all 19 destinations, both videos' metadata, the three expanded figures, and horizontal fit. This is viewport emulation. Actual iPhone file launching and GPU behavior are unverified.

The delivered January 1 build is 256,598,797 bytes, SHA-256 `753ee480bb220b12826828b211573e460f439461a058f7fc96cb1c2c15b2d095`. New local exports can have different hashes due to encoding or compression. Check the data behind an experiment separately.
