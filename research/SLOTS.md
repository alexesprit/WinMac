# Does avoiding an indirect sampler improve lighting?

**Preliminary negative.** Keep the existing lighting ABI. The [native study](SAMPLERS.md) suggested trying direct sampler bindings on real WinMac compute programs. Removing all 13 external references in HairOnly and eight AIR loads made full coverage about 1–2% slower in both orders. Compiler-emitted constant samplers also lack a repeatable gain. No generic compiler or runtime change follows.

## Intervention and checks

**Source and experimental evidence.** Start with unchanged [PR71](https://github.com/sahib453/WinMac/pull/71) replay fixtures and our earlier isolated [strict archive adapter](replay/scripts/build.py). The [private copy](air/scripts/slot_host.py) adds one loop binding the same four host sampler objects at direct positions 0–3 for *both* programs. It preserves the existing table and resource bindings. The original run script, fixtures and all other host sources [match byte for byte](air/raw/slots/host-inputs.csv).

[Walk each sampler argument](air/scripts/slot_lighting.py) from the typed call to a constant-space load of field 0 at a fixed 24-byte record, rooted at byte 40 of buffer 2. The original table bound separately at 1 is still present. The prototype requires all four records and no unexpected users. Add four sampler arguments and synchronize their AIR kernel types and metadata. The [static alternative](air/scripts/slot_static.py) imports only four constant states and their metadata from a [Metal 3.2 fixture](air/src/slot_states.metal) with the address, compare, mip and filter choices at the tested host. A real command would need a proof that those states never change.

All three unmodified inputs, text round trips with DCE and edited AIR variants pass strict PSO creation. DCE alone preserves the [native text, metadata and relocation lists](air/raw/slots/lighting-native.csv). All checked AIR call multisets and stores survive. The entry-point change is private to the experiment.

| Program | Sampler uses by slot | Main bytes original → direct | Late frame candidate f14 | Relocations |
|---|---|---:|---:|---:|
| HairOnly | 1 / 18 / 48 / 6 | 151,514 → 152,082 | 368 → 368 | 13 → 0 |
| HairOnly with two-slot votes | 1 / 18 / 48 / 6 | 151,438 → 150,180 | 352 → 368 | 13 → 0 |
| NoHair | 1 / 34 / 48 / 12 | 100,786 → 100,660 | 288 → 272 | 1 → 0 |

**Verified.** All 64 paired cases pass the existing lighting checks and match the saved reference planes exactly. This includes two pilots, 26 direct comparisons, 18 constant comparisons and 18 metadata controls. Fixtures include full, multi, center, edge, corner, scattered and empty. The multi case checks both shadow responses, per-tile selection, packed data, disabled lights, allocation counts, the second word and bounded dispatch. These are synthetic scenes with limited filtering, mip and control-flow coverage. The [12 final replay archives](air/raw/slots/lighting-last.csv) all match their independent controls in main, prefix, relocations and `__GPU_METADATA`. Six loader sections and all stats sections differ. Matching entire archives would be too strong a requirement here.

## Timings

**Preliminary.** Median µs on the M5 Pro, each cell shown as baseline → trial. Each comparison alternates order within the run. The right column loads the trial library first. The original technique is the reference within each row, including [two-slot votes](WAVE64.md) when indicated.

| Full-mask comparison | Forward | Reverse |
|---|---:|---:|
| HairOnly direct, 96 samples | 634.40 → 644.48 | 641.17 → 656.29 |
| Two-slot votes direct, 96 | 584.42 → 590.35 | 584.58 → 592.77 |
| HairOnly constants, 88 | 634.85 → 645.21 | 689.25 → 699.17 |
| Two-slot votes constants, 88 | 600.50 → 607.48 | 651.65 → 651.21 |

[Every case, both median and per-iteration ratios](air/raw/slots/lighting-pairs.csv) · [Raw samples, allocation reports and planes](air/raw/slots/runs/). NoHair and sparse masks show mixed directions. Strong time variation across some runs affects both sides. Treat 16-sample equal-text runs as correctness checks only.

## Metadata attribution

**Verified.** Static sampler programs share full native lengths and prefixes with direct-slot variants. Loading the compiler's original `!air.sampler_states` order changes exactly 73, 73 and 95 bytes. Every difference is XOR 3 on the observed location. [All 241 sites](air/raw/slots/lighting-sites.csv) match per-slot use counts and partition regular vs compare calls. Reversing declarations alone preserves all three static mains. Reversing the metadata list alone makes all three mains match direct-slot programs exactly, still with different loader records. Reversing both gives the same result. [Controls](air/raw/slots/order-checks.csv). This observation is independent of the runtime heap-index relocations. It does not by itself prove the instruction frame or operand width.

## Reproduce

Run `bash air/scripts/slot_audit.sh` from `research/` to check [retained evidence](air/raw/slots/audit.log) without new dispatches. Append `run` for a clean rebuild after the [direct lighting](REPRODUCE.md#direct-lighting-replay) and [full MSC census](CORPUS.md#reproduce) prerequisites. The build requires the existing PR71 tool tree, original GPU fixtures and saved reference folders `ssalightA` and `ssalightN`. The [driver](air/scripts/slot_run.py) verifies each final canonical file against them. All code under test, including the host copy and metallibs, stays inside the ignored [experiment tree](air/artifacts/slots/).

**Follow-up.** The [selector experiment](SELECTOR.md) reproduces the lighting resource positions and checks all four direct sampler bits by execution. Explicit sampler arguments also limit the tested indirect command buffer option.
