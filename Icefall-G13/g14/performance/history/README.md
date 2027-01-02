# Whole-history follow-up, January 1

The reduced five-change v4 matched the two local G13 development histories. The fifteen-minute production target remains open. These runs measure the **original physical model**. Do not apply the timings or identity result to F1, new hydrology, all-island diagnostics or any combination of research branches.

|Comparison|Advances|Matched arrays|Ledger|Recorded original (s)|Candidate (s)|
|---|---:|---:|---|---:|---:|
|[v4 281115, fresh retry](fresh-281115.json)|865|374/374|identical|2183.3|4344.8|
|[v4 321492](v4-321492.json)|865|374/374|identical|2003.6|4496.8|
|[rejected v3 281115](history-281115.json)|865|374/374|identical|2183.3|6126.4|

The first v4 attempt on 281115 was killed during stage six. Its [surviving comparison](v4-281115-first5.json) matched 310 fields. Only the new launch is credited for a full result. The favorable local v3 result does not clear the independently reproduced [rounding failure](../VERIFICATION.md) on another machine. The default excludes that modification.

The reference and candidate wall times were recorded at different times under different host loads. Several workloads ran concurrently. Each timing file records cumulative elapsed and process time through each stage save. Kernel counters are per stage. Compilation, viewer generation and downstream scientific reviews are outside the timer. This is unsuitable for measuring speedup. A separate [external run](https://github.com/jackzecher/Zecher/blob/0627d61dd8ce57a48f49b52c60db9be1c8cea167/Icefall-G13/g14/review/RUNTIME.md) on different hardware reported cold runs through rendering in 627.1 and 537.1 s. A release claim requires a defined target host, matching physical configuration, observed output and repeated interleaved timings.

Use the [fresh-run instructions](../README.md) for each seed. Keep separate folders per candidate. Retain stdout from history.py plus timing.json from the seed folder before reusing any data. The comparisons include typed arrays from stages 1 to 6, available histories and the final sediment ledger. Archived SHA-256 values allow independent byte comparisons.
