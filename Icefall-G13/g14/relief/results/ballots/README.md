# Blind comparison of G13 against Copernicus relief

1 January 2027. The three ballots were collected from separate model reviewers with no project history or key. Each got the same three plates with both lights and the same rubric. All completed their ratings before unblinding. These reviewers can share biases. They are neither independent human judges nor a vote on scientific validity. See [method and reproduction](../../REVIEW.md). The reference key is now public. Never reuse these panels for another blind test with exposed judges.

|Footprint|Pairs|Naturalness, generated / real medians|Quality, generated / real medians|Mean naturalness gap|Result|
|---|---:|---:|---:|---:|---|
|1.02 km|8|3 / 4|2 / 2.5|−0.292|Fail both medians|
|4.98 km|4|3 / 4.5|4 / 4|−0.500|Fail naturalness median|
|19.98 km|0|—|—|—|Unmeasured|

Classification was weak. Correct calls were 32/48 at the smaller size and 14/24 at the larger size. The repeated measurements cover only 12 generated sites and 12 real sites. The small samples cannot settle a population probability or the frequency of any one feature. Each 1.02 km patch contains only 17 by 17 elevation samples. The low quality of real controls warrants a higher-resolution test as well.

## Where the comparison broke

All three reviewers scored R4980-08 on seed 281115 at 3 for naturalness, below its paired Doubtful Sound example at 5. They identified the smooth curved boundary and the repetitive spurs. That one pair accounts for the entire mean gap at this size. The two lights show a long wall curving inland. In the wider setting, little transverse dissection is visible on its gentler side. The paired real slopes have side valleys of different lengths at several angles. This is a diagnosis of appearance. It does not isolate ice, routing or sediment as a cause.

![Generated, adverse case](R4980-08.jpg)
![Matched reference](R4980-06.jpg)

On the **same island**, all three scored R4980-02 at 5 for naturalness and marked it real. They called out irregular tapering spurs and fine, converging lines. A universal increase in sharpness or extra detail would risk degrading this region. Other disagreements are material too. On R4980-04 two reviewers objected to angular changes of direction and a third judged it real. Every comment is retained in the CSV files, including false alarms on real terrain.

![Generated, highly rated case](R4980-02.jpg)

These JPEGs are post-review location records. The exact ballots apply to the lossless blind images specified by the original [lock](../lock.json). See [paired results](scores.json) and [key](key.json). Regenerate every replay with the original script, passing these three CSV paths in order. No inference here addresses close inspection at ground level, moving water, structural stability or the held-out ensemble.
