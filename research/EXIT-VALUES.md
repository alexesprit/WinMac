# Seeing a compiler result before it is overwritten

[WinMac specialization](PREFIX.md) · [Twenty-program comparison](PREFIX-PANEL.md) · [Probes](msc/raw/coeff/transfer/middle/) · [Intact runs](msc/raw/coeff/transfer/domain/) · [Diagnostic runs](msc/raw/coeff/transfer/watch/)

**Reason for this test.** All 20 sibling Resolve programs responded to control changes at the final output, even where the matched sites did not execute. An unchanged or changed image can both be misleading. Preserve the original workload for timing. Use separately compiled observers to check internal values.

## Entering the remaining 45 loops

**Verified.** Fifteen of the 20 siblings have three additional lookup loops. The [backward predecessor search](msc/scripts/prefix_middle.py) reached one gate for all three loops in ad87. A positive value in slot 65 byte 1788 alone had no effect. A first texture-only trace missed all 80 slot-89 accesses. The typed-buffer observer found two distinct reads per participating lane from the same four empty positions. Setting one known light-record bit there without the positive value also failed. Both conditions together reached the region.

**Source and host evidence.** On ad87 the positive input and record bit led to a missing array descriptor at b837. A trial array handle passed the kind check, then produced 48 invalid sample diagnostics. These cases stayed on the CPU. In the original program, a nine-bit record field at byte 16 equal to 511 bypasses the array path. The remaining selection depends on the low 13 bits of slot 18 byte 52 and the high half of light record byte 104. See [the full negative controls](msc/raw/coeff/transfer/middle/outcomes.csv) and the [synthetic configurations](msc/scripts/prefix_domain.py). These are test inputs, not inferred scene semantics.

- The special class and matching-record cases use the sentinel. Record zero supplies count two. Record seven supplies count 24. Each selected loop executes once or 23 times in each of 16 lanes.
- A mismatched index requires a valid table entry. The first passing fixture zeroed a coefficient, avoiding the unsupported sample. That made the result weak as a numerical check. Setting the downstream half multiplier to zero allowed the original coefficients to pass through the loop before the multiplication. The second fixture checks nonzero results without changing any code.

**Verified on the device.** Across all 15 programs and eight fixtures, [the intact comparisons](msc/raw/coeff/transfer/domain/complete.csv) match the three host surfaces in 480 dispatch comparisons. [Path checks](msc/scripts/prefix_paths.py) verify actual typed addresses, all branch counts and the independent exit values. Most ordinary final outputs alone would not reveal those results.

## Separate diagnostic builds

**Verified method.** [The observer](msc/src/prefix_watch.inc) is installed only in a copied study compiler. Find the integer store whose original handle resolves to slot 290 on all 32 lanes. Replace only the data operands. Pass a private per-lane value through SSA joins, including loop headers, with no extra binding or output writes. Check every other store, the root signature, layout and slot tables. Validate against the [independent original phi trace](msc/scripts/prefix_phi.py), including sentinel positions and both unmodified surfaces. No timing result in this study uses these builds.

| Diagnostic | Programs | Strict PSOs | GPU comparisons | What was compared |
|---|---:|---:|---:|---|
| [One exact exit](msc/raw/coeff/transfer/watch/checked-word.csv) | 15 | 60 | 480 | 1,920 active values, each checked through four implementations, plus inactive lanes |
| [Rolling checksum](msc/raw/coeff/transfer/watch/checked-fold.csv) | 20 | 80 | 400 | Sequences of 10,080 host results with per-site tags |

All comparisons pass. Each of the 45 middle loops yields exactly 1.0 on the short case and 0.25 on the long sensitivity case. The 15 mismatched-index cases also yield the expected zero when the coefficient itself is zero. The checksum multiplies by 16,777,619 modulo 2³² and XORs the site and value. A collision is possible. These checks exercise diagnostic variants. Inserting extra SSA state can change register allocation and other code generation.

## Checking repeated exits without a checksum

**Verified for these fixtures.** A [third observer](msc/scripts/prefix_sequence.py) takes the existing X threadgroup index, carries an integer count per lane and records the value when the two agree. Eight groups therefore report eight positions in the sequence. This works only when changing the group index preserves that sequence. [The host test](msc/scripts/prefix_ordinals.py) checks this premise for **each lane** on both intact graphs, comparing every (site, word) pair to the original one-group run. The observer must preserve loads, branch visits and other surfaces. It must leave all unwritten positions untouched. The original per-lane traces contain three or six events here.

[GPU readback](msc/scripts/prefix_odevice.py) uses the same strict host and bindings. The wrapper allows eight groups for this one untimed test. It compares each returned value to the corresponding original host word, as well as checking complete surfaces. [All 320 comparisons](msc/raw/coeff/transfer/sequence/checked-ordinal.csv) pass on 64 diagnostic pipelines across the 16 programs that entered these loops. All four variants match 10,080 values at 26 sites and 10,400 inactive positions seeded with `0x468f153e`. The other four programs in the checksum test produced only seeds on these controls.

**Scope.** Together the exact tests cover 12,000 internal events at 71 sites across the sibling set. The checksum observes site tags and order in addition to payloads. Counting the checksum again would duplicate events. This evidence rules out accidental agreement from a later overwrite on the observed paths. It cannot establish unobserved path behavior, prove the exact execution sequence of an intact binary, or validate resource alias assumptions. Timing belongs to [the intact comparison](PREFIX-PANEL.md). See [commands](REPRODUCE.md#internal-resolve-values) to repeat the tests.
