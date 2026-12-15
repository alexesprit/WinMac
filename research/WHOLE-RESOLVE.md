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

## Delaying descriptor work across one shading branch

**Source and experiment.** [Compute dominance](rt/scripts/resolve_delay.py) with switch edges, then move only entry computations used entirely behind the single-entry successor. The address-space-2 reads come from immutable root or descriptor data for this dispatch. No device reads move. The two tests sink only leaf loads (87 MSC, 76 direct) or dependent address calculations and loads (559 instructions including 95 loads MSC, 695 including 82 direct).

**Verified control failure.** A renaming-only MSC control grows the extracted main from 288,446 to 288,528 bytes, even with byte-identical [stripped bitcode](rt/raw/resolve/observe/stripped.csv). Reject the first timing comparison. [Restoring numeric IDs](rt/scripts/resolve_renumber.py) reproduces both reference bodies exactly for no-ops. Eight fresh panels then passed all output and ordering checks.

**Preliminary.** [Timestamp medians](rt/raw/resolve/observe/placement.csv) for early exits show a regression from moving loads alone in all eight panels. Moving address chains as well saves 0.56–0.99 µs on MSC at 13–21 µs per dispatch, while adding 806 bytes to its main. Direct results are mixed. These are hand-selected experiments on one branch. Timing the successor itself tests the corresponding cost.

## Active shading with synthetic data

**Verified.** The [deeper interpreter](rt/scripts/deep_code.py) now emits records for all 1,373 blocks and checks dynamic access at run time. An earlier branch whitelist remains available as a control. Address checks include descriptor indices, modeled resource kinds, actual subscript bounds, unsupported stores, conversion domains, sampled coordinates, active lanes and output ownership. This is a host simulation of lowered WinMac SSA with constant, single-level sampled surfaces. It shares the initial translation with the compiled shaders. It cannot establish correctness of the original RDNA2 lowering or predict actual game inputs.

The [input generator](rt/scripts/deep_admit.py) uses a 4,096-element lookup, a constant dynamic surface, an identity matrix and small integer dimensions. [All 15 configurations](rt/raw/resolve/deep/admit-1-16-256.csv) pass the comparison and access checks at 32, 512 and 8,192 lanes. Removing the matrix or zeroing dimensions can feed nonfinite data to comparisons. Even with these checks internal operations such as log2(0) may produce infinities. The cases reach 192 or 226 blocks, with no partial masks and no wave OR calls on the simulated path.

The [GPU host](rt/scripts/deep_device.py) retains the original root convention. It adds cube and array support, full-sized descriptor and format tables, typed R32Uint views sharing the same contents as raw reads, and a sentinel for the unused typed output. All [45 GPU runs](rt/raw/resolve/deep/shade.csv) agree byte for byte with the host across 131,040 written pixels and all untouched pixels. Changing just red in cases 2 and 3 changes just red in the result. Mode 1 produces (0.00650024, 0.01428223, 0.03369141, 1). These uniform colors exercise shading instructions, but offer almost no spatial diversity.

**Preliminary.** [Per-dispatch medians in µs](rt/raw/resolve/deep/timing.csv). Two orderings per set, 8,192 writes, 48 measured intervals per panel, eight dispatches with distinct outputs per interval. All 576 intervals ordered. All eight final snapshots per path agreed. A second MSC pipeline from EarlyCSE has the same main and serves as a control.

| Case | MSC | EarlyCSE | Direct |
|---|---:|---:|---:|
| 1 | 84.52 / 83.91 | 84.07 / 83.91 | 84.85 / 85.86 |
| 5 | 72.00 / 72.23 | 72.34 / 72.00 | 72.60 / 73.32 |

| Separate panel | Original | Broadcast | Delayed chain | Delayed leaf loads |
|---|---:|---:|---:|---:|
| MSC 1 | 83.77 / 83.47 | 83.62 / 83.23 | 85.90 / 85.36 | 97.32 / 96.89 |
| MSC 5 | 73.40 / 72.66 | 72.82 / 73.05 | 74.30 / 74.17 | 85.72 / 85.25 |
| Direct 1 | 85.93 / 86.14 | 86.08 / 85.20 | 85.41 / 85.77 | 99.16 / 99.10 |
| Direct 5 | 75.17 / 74.35 | 74.59 / 73.41 | 73.43 / 73.61 | 86.48 / 85.07 |

The 277,928-byte direct main has no timing advantage over the 288,446-byte MSC main here. Leaf delays regress across all panels. Chain delays cost time for MSC when shading and show modest gains for direct AIR. Leave scheduling unchanged pending data about actual branch frequencies and a much broader set of shaders.
