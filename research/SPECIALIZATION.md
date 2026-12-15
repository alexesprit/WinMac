# A single library for four guarded Gather layouts

**Verified on M5 Pro.** One modified library per program and compiler can serve all four view layouts plus a general fallback. A standalone Metal 4 host executed prebuilt packages, including a sparse package with two missing specializations. All **3,200** output hashes and **10,485,760** diagnostic records matched. The fixture uses synthetic, nonuniform inputs with full translated control flow. See [mixed formats](MIXED.md) for eligibility checks and the separate diagnostic binding.

**Preliminary limitation.** A matching archive still cost a median **103 ms** at first exposure to an unseen function key. Previous sub-millisecond results followed other requests for the same keys. Retain ready pipeline states. A missing specialization should lead to the known general path without synchronously generating every alternative. These measurements concern CPU-side creation. [Paired GPU runs](#does-specialization-pay-for-itself-on-the-gpu) found no general gain.

## Mechanism and controls

[Apple's function constant API](https://developer.apple.com/documentation/metal/mtlfunctionconstant?language=objc) and [language specification](https://developer.apple.com/metal/Metal-Shading-Language-Specification.pdf?changes=_6#page=191) motivated a [synthetic MSL control](air/src/constant.metal). A UInt at index 42 is optional. An empty values object chooses the original per-thread condition, while zero selects a concrete path. The ordinary library handle supplies reflection. Construct a specialized function even for the empty case.

- **Verified.** The donor, a typed round trip and a minimal initializer with no static constructor each passed five strict pipeline loads, 64 result words per load and guard regions on both sides. Archived mains were identical across the three implementations at a given key. The dynamic main was 48 bytes and the two constant outcomes were 26 and 30 bytes. [Synthetic data](air/raw/constant/device.csv).
- **Negative.** Removing `externally_initialized` failed [Apple verification](air/raw/constant/missing-attribute.log). Omitting the public `CNST` entry gave [zero reflected constants](air/raw/constant/no-tag.device). The host declined to dispatch. The [packer](air/scripts/fc_control.py) replaces an eight-byte empty public section by the observed 31-byte record. It checks bitcode, size, offsets, hash and the resource-list endpoint where present. This is restricted to the single-function format tested.
- **Verified.** [The AIR edit](air/scripts/fc_edit.py) requires a complete prior proof for a read pair. Bit 0 describes the class list at root 5 plus 32, bit 1 the two lookup sites at root 4 plus 160. Choose the polarity from the original signed comparison. Preserve the old condition when the key is absent. Keep MSC entry points, argument bindings and original frame data. The direct route uses the study's LLVM 14 writer because it lacks the MSC module flags. The first **40** strict pipeline captures included ordinary and diagnostic builds of each backend on 87df and 8a7b. None of those main images matched the corresponding early-key version. [87df](air/raw/constant/87df99711607dd60-native.csv) · [8a7b](air/raw/constant/8a7b68076089f7a8-native.csv).
- **Verified.** The earlier API's [grid check](air/raw/constant/grid/) matched 1,600 texture surfaces and 5,242,880 four-word CPU records. Reopening the same library in the process still produced distinct function objects. All 160 paired requests hit their matching archives. Of 100 cross-archive requests, only the 20 diagonal ones hit. All 16 unused-upper-bit aliases missed, despite unchanged low bits. [Host trials](air/raw/constant/pinned-reuse.log).

## Metal 4 package and replay

**Source.** [MTL4SpecializedFunctionDescriptor](https://developer.apple.com/documentation/metal/mtl4specializedfunctiondescriptor) expresses both the function and its values directly. [MTL4Archive](https://developer.apple.com/documentation/metal/mtl4archive) can make the compute state from this descriptor. The installed SDK scopes `MTLBinaryArchive.addFunction` to visible or intersection functions. The [host](air/src/fc_four.m) uses the compute path.

**Verified.** The older archives opened via Metal 4, but all five matching synthetic requests failed with [code 5](air/raw/constant/probe4.log). Serializing with both capture flags returned false and no NSError, even [without requesting script export](air/raw/constant/metal4/dual.log). Separate binary-only and descriptor-only runs worked. The fifth serialized script described all five requests. Using the `.mtl4-json` extension and `metal-tt` produced a single G17S archive. All five included states executed correctly and both omitted states missed. See [pilot verification](air/raw/constant/metal4/pilot.csv) and [offline build log](air/raw/constant/metal4/offline0.log).

**Verified.** For the four ordinary translated libraries the device-created Metal 4 route hit 20/20 matching states and missed 80/80 off-diagonal requests in fresh processes. The earlier and newer APIs gave the same [main, preamble, metadata and relocations](air/raw/constant/metal4/native.csv). The offline full packs hit 20/20 included states and missed 8/8 excluded ones. Multiple keys can contain identical full text. In one package several bodies occurred four times. This gives no proof that keys are interchangeable or that any post-link instruction sequence was fetched.

The [grid adapter](air/scripts/fc_launch.py) preserves the Rust admission check, dispatch geometry of 1,024 groups of 8 × 4 × 1 and private versus shared outputs. A missing state yields the same backend's empty-key state. A failed dynamic request stops the run. The full packs include all four keys. Sparse packs include only 0 and 1 plus the dynamic state. Both packages use the original five-request order, so fallback receives exactly the same inputs. Across 320 measured launches there were 64 dynamic controls, 192 layout rejections, 48 admitted hits and **16 eligible keys absent from the pack**. All matched, with the same choices during warmup. The host returns SHA-256 for full surfaces and diagnostic records after dispatch to conserve disk. [Per-program, per-state checks](air/raw/constant/metal4/grid/).

## First exposure versus archive identity

| Program | Route | Five fixed libraries, KiB | Single library, KiB | Full / sparse packs, KiB | First key request, ms | Repeat, µs |
|---|---|---:|---:|---:|---:|---:|
| 87df | MSC | 470 | 98 | 1,232 / 741 | 121 | 55 |
| 87df | Direct | 775 | 157 | 1,858 / 1,117 | 124 | 95 |
| 8a7b | MSC | 350 | 73 | 940 / 565 | 70 | 45 |
| 8a7b | Direct | 568 | 115 | 1,397 / 840 | 69 | 72 |

[Exact bytes and medians](air/raw/constant/metal4/host-us.csv). Host times are the initial and second rounds of the earlier key API across five states. Pack bytes include offline binaries, libraries and descriptors. The single-library saving is on the AIR side.

**Preliminary.** With earlier device builds, the first matching Metal 4 offline archive call took 668–739 µs excluding file open. When the diagnostic layouts first ran via Metal 4, [87df](air/raw/constant/metal4/grid/87df-trace-0-ff/run.log) instead spent 119–146 ms per descriptor. This motivated a prospective test of cache history.

For [the controlled panel](air/scripts/fc_cold.py), two disjoint groups of four previously unused integers per library kept the same low bits as keys 0–3. The complete text multiplicities matched. Each library had four fresh host processes, each starting with the known dynamic state. The first process presented two absent values before the second gave them the correct archive alongside two untouched keys. Order and sets were reversed across library pairs. There was no system cache reset.

| History for this exact key | Current outcome | n | Median create time |
|---|---|---:|---:|
| New here | Hit | 24 | 103.23 ms |
| New here | Miss | 8 | 96.79 ms |
| First exposure was a miss, now in second process | Hit | 8 | 118.8 µs |
| Untouched control in same second process | Hit | 8 | 103.68 ms |
| Previous hit | Hit | 20 | 102.4 µs |

[All 108 requests](air/raw/constant/metal4/cold30144.csv). The second-process untouched controls are a subset of the first row. This tests observed first use in the study. The precise cache owner, lifetime, eviction, and generality outside these programs remain unknown. A failed lookup can itself have a large cost. **Recommendation** — consult a known-key manifest before creating a pipeline, reuse an existing PSO on the hot path and schedule compilation separately. Validate the exact library and binding contract before any fallback.

## Toolchain control

**Verified.** The default tool selection changed mid-study. A verify-only round trip with Apple LLVM 32023.922.4 versus 32023.928.1 gave identical typed AIR text in both readers. Exactly two bitcode bytes per input changed. In all four MSC cases the only bitcode difference is the writer version. The [wrapper](air/scripts/container_air.py) also updates mandated hashes and an optional UUID. The later libraries failed [all 25 previously valid Metal 4 lookups](air/raw/constant/versions/compat.csv), including the synthetic control. This cannot identify which particular field determined the key.

With the device driver held fixed, [all 20 regenerated objects](air/raw/constant/versions/components.csv) agreed on main, preamble, GPU metadata and relocations. The entire extracted object becomes identical after swapping one [96-byte statistics record](air/raw/constant/versions/stats.csv) in memory. The varying positions were 24–26 and 72–74. Their meaning was not inferred. Retain the original metallib for its archive and include exact toolchain identities in reproducibility records.

## Reproduce

From `research/` run `bash air/scripts/fc_audit.sh`. The [saved audit](air/raw/constant/audit.log) uses bounded temporary [restores](STORAGE.md) and leaves timings intact. It verifies the installed compiler pair. Scripts use Apple LLVM 32023.922.4 except for the explicit two-version test. Both versions were present locally at the time of this study.

For a new run, first reproduce [the mixed-layout fixtures](MIXED.md#reproduce). In a fresh private study directory with those prerequisites, run the following with Metal access. A new first-exposure trial needs an unused seed divisible by eight. The original seed is 30144. Never reuse it to claim a cold measurement.

```bash
set -e
bins=(/var/run/com.apple.security.cryptexd/mnt/com.apple.MobileAsset.MetalToolchain-v27.2.*/Metal.xctoolchain/usr/bin)
export PATH="${bins[0]}:$PATH"
a=air/scripts
for mode in prepare device; do python3 "$a/fc_control.py" run "$mode"; done
for job in edit archive; do python3 "$a/fc_$job.py" run 87df 8a7b; done
for mode in build trace plain; do python3 "$a/fc_grid.py" run "$mode" 87df 8a7b; done
python3 "$a/fc_reuse.py" run 87df 8a7b
python3 "$a/fc_metal4.py" run binary init
for mode in binary load script offline deploy; do
  python3 "$a/fc_metal4.py" run "$mode" 87df 8a7b
done
python3 "$a/fc_pack.py" run 87df 8a7b
for mode in build trace plain; do python3 "$a/fc_launch.py" run "$mode" 87df 8a7b; done
for mode in prepare device; do python3 "$a/fc_cold.py" run "$mode" 30152 87df 8a7b; done
python3 "$a/fc_versions.py" run prepare 87df 8a7b
python3 "$a/fc_compat.py" run 87df 8a7b
python3 "$a/fc_versions.py" run capture 87df 8a7b
python3 "$a/fc_stats.py" run 87df 8a7b
```

The early pilot is separate. [The host](air/src/fc_four.m) takes a mode, library, archive prefix, output directory, shape and a series of `requested:stored` pairs. For a compact synthetic rerun after the binary-init command above, use `python3 air/scripts/fc_metal4.py run PHASE init` for `load`, `script`, `offline` and `deploy` in order. Preserve original logs when retesting. The combined audit and summary are for the recorded trial with its original negative controls and seed.

## Does specialization pay for itself on the GPU?

**Verified.** [The timing host](air/scripts/fc_time.py) loads all states before measuring. Each backend supplies two copies of stock, a compiler-keyed library, and the empty and keyed forms of the optional library. The guard checks the live input words, texture formats and every bound heap. Each command submits eight independent output sets. Readback checks every set against the stock image digests after the final timed trial. All 19,200 texture comparisons passed across the panels.

**Preliminary.** For each trial, divide the measured encoder interval by the geometric mean of the two same-backend stocks. Negative percentages are faster. Report the median change per order, then across the 16 orders per backend. The final column compares keyed and empty variants within the same library.

| Backend | Absolute stock-to-stock change | Early key | Empty | Late key | Late vs empty |
|---|---:|---:|---:|---:|---:|
| MSC | 4.39% | −2.45% | +0.34% | +2.20% | −0.14% |
| Direct | 4.70% | +0.93% | +1.09% | +2.09% | −0.59% |

[Paired summary](air/raw/constant/metal4/timing/summary.csv) · [Order checks](air/raw/constant/metal4/timing/directions.csv). No early or late arm beat stock by more than duplicate drift in both orders for any layout. That is a descriptive control only.

The first design rotated all arms but kept many predecessor relationships fixed. A [second design](air/scripts/fc_balance.py) puts each of the ten arms in each position once and each ordered pair of distinct arms next to one another exactly once per layout. [Results](air/raw/constant/metal4/balanced/summary.csv). Direct late vs empty favored the late key on every 87df layout (median −5.19%) and the opposite on every 8a7b layout (+9.67%). Duplicate drift on 87df reached a median absolute 6.65%. These two programs offer no evidence for enabling this transformation generally.

Recheck the timing files after the main audit. Substitute `run` for `audit` in a new experiment, including the two build steps.

```bash
python3 air/scripts/fc_time.py audit build
python3 air/scripts/fc_time.py audit panel 87df 8a7b
python3 air/scripts/fc_score.py audit
python3 air/scripts/fc_balance.py audit build
python3 air/scripts/fc_balance.py audit panel 87df 8a7b
```
