# Independent bare-relief scoring

Work from the unlabeled plates only. Each identifier denotes one square under two light azimuths. The heading gives its physical width and data spacing. The two lights show the same terrain. The blue fill marks elevation at or below zero.

For every identifier, judge (1) naturalness of the landforms and their relationships, then (2) visual quality and legibility. Use integer scores from 1 through 5. A 1 is plainly artificial or seriously deficient, 3 is plausible with obvious shortcomings, and 5 remains convincing at this scale under close inspection. Then call the source real or generated with confidence from 50 to 100 percent. Point to specific landform evidence and include uncertainties. Never infer a checklist or ratio of real and generated tiles.

Return one CSV with all identifiers exactly once and a separate filename per reviewer. Quote text containing punctuation. Use this header.

```csv
id,naturalness,quality,call,confidence,observations
```

Write all calls before receiving labels or seeing another review. Treat a crop as one geographic context even though two lights are shown. Retain possible defects and dissent in the record.
