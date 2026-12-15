# Reuse complete Wave64 votes in the same block

[Direct experiment](direct/scripts/light_reuse.py) · [Private lowering](msc/src/reuse.inc) · [Installer](msc/scripts/reuse_build.py) · [Device controls](msc/scripts/reuse_test.py) · [Commands](REPRODUCE.md#same-block-wave64-votes)

**Decision.** Keep the two-slot branch scratch experiment. In addition, reuse exact two-word ballot values at their original program point. Keep every barrier the existing lowering requests. This is useful independently of the scratch coloring experiment. The private-source-only form is simpler and performs similarly to including branch results on HairOnly.

### Why a caller-level change helps

**Source.** Under WinMac's [exact halves lowering](../crates/winmac-shader/src/emit/lower/exchange.rs) a first-lane read under a narrowed EXEC can generate a ballot, publish both halves, find the first lane and exchange its value. The data version of a mask may have already published those words. The compiler also constructs lockstep branches from related predicates. Reusing only the hardware ballot leaves the cross-half stores and loads intact.

**Verified.** The [retained lighting graph](LIGHT-AIR.md) has 15 same-block repetitions with the same predicate and relabelled lane, including two previous lockstep results. The direct test requires an 8 × 8 × 1 group, fresh two-word target storage, the complete publication shape and no escaped addresses or intermediate uses. Seven single-edge perturbations rejected the affected match. With original barriers, the direct control left 349 AIR calls but only 329 recognizable [native group windows](agx/scripts/sync_view.py). Explicitly coalescing adjacent synchronization under a conservative memory-effect check left 328 calls and 328 windows. The count difference is consistent with downstream elimination of empty intervals. It does not prove which compiler pass is responsible.

**Source.** The private Rust variant runs earlier during the two calls to exchanged_ballot. It accepts only complete 64-thread groups already taking the exact split path, with the same block and same boolean SSA value. The key names a dynamic occurrence within that block. Inside a loop, the producing instructions execute again before each use. There is no state across iterations. The branch option also records the raw halves before their OR from exactly one ballot. Lane-zero tests and composite votes are excluded. The compiler still budgets the skipped reservation and emits the same rendezvous and loop protection. It does not introduce different alias or resource assumptions. It inherits the baseline's participation, defined-value, numbering and same-value concurrent store assumptions. For the latter see the [single-writer controls](WAVE64.md#which-stores-and-loads-matter). A general implementation would need an explicit SIMD width and full-dispatch contract and tests for code motion or alternate block construction.

### Device evidence

**Verified.** [18 direct](direct/raw/light-reuse.csv) and [20 emitter](direct/raw/emit-reuse.csv) pairs passed on six PR68/71 replay patterns. Raw planes, allocation counts, patterned two-light results, sample medians and manifests were checked. Variants used the same fixtures and host ABI. No captured frame was replayed.

**Preliminary.** Median GPU µs. Rows with reversed order show the baseline on the left for readability. The first full-mask pair through MSC was elevated for both sides. Compare within a row.

| Pair | Full HairOnly | Two lights |
|---|---:|---:|
| Direct, two slots, reuse | 566.81 → 537.15 | 126.50 → 119.67 |
| Same reversed | 567.33 → 537.46 | 126.15 → 119.46 |
| Direct, remove selected barriers too | 567.50 → 536.81 | 126.17 → 119.75 |
| MSC, original scratch → reuse | 630.63 → 590.92 | 137.27 → 129.00 |
| MSC, two slots → reuse | 679.75 → 653.50 | 128.23 → 122.46 |
| Same reversed | 580.15 → 558.50 | 128.00 → 123.69 |
| MSC, reuse private results → also branch results | 559.31 → 557.94 | 123.79 → 124.46 |
| MSC, two slots → upstream fast-first | 580.00 → 593.90 | 128.02 → 131.67 |
| MSC, two slots and reuse → add fast-first | 557.85 → 575.17 | 122.27 → 128.52 |
| Same reuse and two slots, MSC → direct | 558.25 → 537.23 | 122.63 → 119.46 |

**Negative.** Fast-first alone left 307 group calls vs 349 and ran slower. [Stage counts](direct/raw/emit-reuse-stages.csv) show 299 group windows for fast-first plus reuse vs 329 for reuse. There is no reason here to enable that switch. The direct advantage persists at comparable vote counts. Its cause remains unresolved.

### Independent oracle and reach

**Verified.** [Synthetic GFX10](msc/src/reuse_tests.rs) loops generate 64 successive predicates for 2,048 groups with singleton, split, empty and dense masks. Three walker programs return the active count, the first lane and optionally a different first-lane value. The fourth naturally selects lockstep and hashes the two VCC halves on taken branches with lane 40's input. The [C oracle](msc/src/reuse_oracle.h) constructs each mask. Python checks the last effective write or sorted label sets independently. All 144 rotating device comparisons and guards passed. Four programs each have 131,072 output words. Both 48- and 128-thread compile-only guard inputs were unchanged. The 64-thread synthetic cases have one repeated ballot from a branch or one to two from an exact data exchange.

**Preliminary.** [One](msc/raw/reuse/one/) first read plus mask count measured 428 → 348 µs, [two](msc/raw/reuse/pair/) 734 → 443, a [changing prefix](msc/raw/reuse/prefix/) 733 → 443 and [branch reuse](msc/raw/reuse/branch/) 266 → 238. Two-read native bodies grew from 1,432 to 1,770 bytes. Mechanisms such as occupancy or instruction scheduling have not been measured.

**Verified.** 31 of [770 inputs](msc/raw/reuse-census.csv) changed DXIL. Disabled bytes matched their prior reader-profile counterparts. The 229 reported hits span multiple lowering attempts. [Final output](msc/raw/reuse-impact.csv) has 142 fewer ballots in both DXIL and AIR, no change in barrier counts, 30 different archived mains, fewer group windows in 17 and less static group memory in 22. The one identical main lost a ballot of constant true that [already had no AIR users](msc/raw/reuse-live.csv). These 62 PSOs were loaded strictly without dispatch. No changes among the 124 Resolve or seven Gather inputs.
