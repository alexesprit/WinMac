# Where the missing half conversions went

[Call counts](air/raw/rtcv/calls.csv) · [Coverage](air/scripts/rtcv.py) · [Archive comparison](air/scripts/rtcv_native.py) · [Device check](air/scripts/rtcv_loop.py)

**Verified at IR level.** The direct selector initially emits one widening per corresponding WinMac call. Most of the [apparent gap](RT-SSA.md) appears during cleanup. Among 124 distinct Resolve programs, counts of scalar half to float calls are as follows.

| Stage | Calls |
|---|---:|
| WinMac SSA, DXIL and raw direct AIR, each | 22,376 |
| Original MSC AIR | 22,375 |
| MSC with same-block reuse only | 18,061 |
| MSC with only Apple early CSE | 16,548 |
| Cleaned direct AIR | 16,574 |

Only one program accounts for the original difference of one. Early CSE on MSC matches the cleaned direct widening counts in 114 programs. It also drops 12,031 loads and 174 fma calls. Matching counts do not imply the same SSA or native bodies. All stages have 48 widenings across seven Gather programs.

**Method.** The narrower experiment only redirects repeated pure conversion calls with the same flags, SSA input or matching chain of truncation, bitcast, shift or constant mask. It restarts at each basic block, retains the first call and both producer chains and uses same-type bitcasts to keep the numbered identifiers valid. It skips 49 literal operands. A second variant round-trips through the same text printer with no edits.

**Verified negative at execution.** The [21-block loop](SLICE.md) loses 18 of 46 widening calls under this local edit and 22 under early CSE. All five variants, including the unmodified input, round trip and full cleanup, have identical 8,636-byte main sections. All 240 saved arrays including comparators match in [long](rt/raw/cv-mix.csv) and [short](rt/raw/cv-short.csv) tests. Inputs and outputs also match the earlier host-checked trials. **Preliminary** median paired differences across case and order fall within ±1%. This provides no reason to add this rewrite for the loop.

**Verified at archive level.** All 372 additional strict M5 PSOs succeeded. [620 comparisons](air/raw/rtcv/native.csv) include the unmodified and direct references. Reprinting MSC preserves all 124 main bodies exactly. Removing 4,314 same-block calls also preserves all 124 exactly. Early CSE preserves 123, shrinking one from 276,056 to 276,044 bytes. That same hash a5dc is the one with the single missing widening in the original MSC result. It also loses six FMA calls and 131 loads in early CSE. The 12 bytes cannot be attributed to a specific change. The layout-specific [synthetic conversion recognizer](agx/scripts/cv_view.py) found zero exact forms in the five sets. It cannot count these conversions in a large program.

**Inference.** This edit alone cannot account for the 521,584-byte cumulative reduction seen in direct Resolve. No full-program speed, synchronization or post-link identity claim follows. A higher-value comparison will hold the graph, binding and control flow steady and vary one resource or arithmetic lowering at a time.
