# Full Resolve, measured on a synthetic early exit

[Reproduce](REPRODUCE.md#whole-resolve) · [CPU admission](rt/raw/resolve/admission.csv) · [Dispatch evidence](rt/raw/resolve/masks.log) · [First-lane controls](rt/raw/resolve/observe/) · [WinMac Wave32 tests](WAVE32.md) · [RT graphs](RT-SSA.md)

**Verified scope.** We dispatched the intact captured 9a6e program, using the most expensive Resolve hash by the retained profile field (0.3591 ms). That field is historical and does not describe the synthetic fixture. [The census](rt/raw/resolve/inventory.csv) shows 16 other candidates with no typed buffer stores, but their graphs have many unresolved descriptor origins. The selected path has fixed output slot 294. The CPU interpreter has a restricted path whitelist. It rejects a branch to unmodeled shading work. The device gets the full shader. No game inputs, scene validation or frame-rate claim.

**Source.** The [host stream](rt/scripts/resolve_code.py) uses the original WinMac SSA before serialization. Its [interpreter](rt/scripts/resolve_build.py) reuses the Gather CPU walker and adds typed, structured and ballot operations. Each group has 32 contiguous lanes. Constants fill 32 bytes, then the raw view-format SRV pointer at byte 32 and a static sampler table pointer at 40. Slots in buffer 0 use 24-byte records, dynamic samplers are at buffer 1 and the root is at buffer 2. The [fixture](rt/src/resolve_inputs.hpp) supplies raw and structured data, R32Uint typed buffer views, two RGBA32Float input textures and a 128 × 64 output. The entry index checks include all 110 b0 handles. Only a restricted subset of the bindings are dereferenced on these routes.

**Verified.** The dense CPU path visits 37 of 1,373 blocks with 8,192 unique stores. Additional modes permute the coordinates, with a shortened final group or per-pixel restrictions. The admission tests reject a cross-lane alias, an out-of-range typed index and a branch to b78 before dispatch. First-pass negatives that hit the unmodeled normal return b1371 led to checking that block and permitting the return. A closed-form address and mask oracle agrees with the CPU interpreter. The complete original MSC, early-CSE and direct libraries all reload strictly with matching archived mains. All 15 combinations match the CPU grid and untouched background on three dispatches each. These outputs exercise a constant RGBA write. They alone say little about the active-lane value.

## First-active data and control

**Verified.** In a second fixture each lane reads a varying integer. The [side output](rt/scripts/resolve_observe.py) records four words from the first active branch, the ballot, trailing-zero count, source and selected value. Both AIR producers match the independent reference on 29,985 active lanes and all guards. The first lane was nonzero in 309 of 1,280 waves. Original, reassembled and traced variants all preserve pixels. Uninstrumented reassemblies reproduce the corresponding archive body.

**Source.** The b77 ballot computes a conjunction of the two conditions required to reach this block. MSC retains it and the direct cleanup folds it to true. The [single-site test](rt/scripts/resolve_first.py) replaces the ballot, ctz and shuffle with broadcast-first. The result-only trace no longer references the old mask. The selected values and pixels match in all five modes. The archived MSC and direct bodies shrink by 144 and 134 bytes. The [fixed-mask counterexamples](WAVE32.md) remain relevant to any generalization.

**Preliminary.** [Ordered MTL timestamp medians](rt/raw/resolve/observe/time.log) in µs per 256-group dispatch. Forward and reverse runs used 12 samples per path with eight distinct output copies per sample. Every final copy was checked. No overlapping intervals were observed. No trace stores were present in the timed shaders.

| Mode | Active writes | MSC | MSC broadcast | Direct | Direct broadcast |
|---|---:|---:|---:|---:|---:|
| 0 dense | 8192 | 13.19 / 13.18 | 12.91 / 12.77 | 12.95 / 12.83 | 12.70 / 12.67 |
| 3 typed mask | 5440 | 23.76 / 23.83 | 21.19 / 23.14 | 23.14 / 22.14 | 23.39 / 23.03 |
| 4 combined | 3260 | 20.76 / 20.81 | 20.50 / 20.29 | 20.33 / 20.79 | 20.37 / 20.37 |

The small MSC reduction is worth recording. The mixed changes across compilers, one graph and limited coverage do not justify a generic transformation.
