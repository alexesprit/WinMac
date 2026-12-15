# Direct AIR coefficient-prefix and native pressure study

The coefficient-prefix pass is available in a separate offline compiler.
The in-game A/B/C/D profiles, Direct AIR manifests, bridge and caches
remain as measured. This work did not launch the title or dispatch GPU
work. The earlier ADDA results were +6.9% at hardware RT and +7.8% at
`RAYS=0`. Those comparisons measured both the compiler passes and backend.
Their logs and artifacts remain under `/private/tmp/winmac-direct-air-adda.wAa4ik`
and `/private/tmp/winmac-direct-air-adda-rays-off.yio4mJ`.
Use the benchmark runner's `--legacy-route` for the previous workload.
The ray-tracing-off run directory contains its `run.py` wrapper, which
sets `RAYS=0` around that runner.

## Prefix coverage and marginal evidence

The completed Rust pass and its mutation controls come from Astra
`afc8d85`, reviewed through `14c8e924a2b241b069607d1868a27c3bd182af76`.
The isolated installer puts it before the symbolic graph and DXIL
serializers. The pass preserves arithmetic order, the 16,384 bound,
the original tail and exit merge, and the entry guard on a count load.
Its equality exit keeps a sticky completion bit. Both serializers see
the same rewrite. The pass is disabled in all normal builds.

| Comparison in Astra's completed intact runs | MSC | Direct AIR |
|---|---:|---:|
| Uneven counts, full prefix over stock parents, duplicate control | −9.00% | −7.07% |
| Uneven counts, full prefix over nested ownership parents, duplicate control | −4.94% | −3.56% |
| Uneven counts, full prefix over nested ownership parents, split panel | −4.81% | −4.38% |
| Two active sites, sibling panel, count two, normalized to its disabled control | −0.44% | −0.39% |
| Two active sites, sibling panel, uneven counts, normalized to its disabled control | −8.32% | −7.23% |

Negative numbers indicate lower GPU time in the retained synthetic tests.
The sibling panel compares the prefix with stock, and the ownership rows
measure the marginal gain over the paired local and nested traversal
parent for the focus shader. Neither timing panel used the complete C/D
six-pass profile from this PoC. `COEFFICIENTS.md` also records a smaller
0.41% MSC and 1.20% Direct AIR incremental median over local traversal
when excluding the count-28 stress case in the earlier fixture. The pass
has useful headroom on long, uneven inputs. The game distribution of
counts, entry guards, and sites is still unknown.

All 133 retained C/D parents reproduced their exact rooted DXIL and
symbolic graph. The pass found **187 sites in 58 Resolve shaders** and
none in Gather or Lighting. Those 58 shaders account for **830,341 indirect
slots and 21,055.5 ms (12.96%)** of the five-minute stock capture's attributed
compute GPU time. This is weight for shaders containing candidate sites.
It does not measure visits to those sites. The other 75 parents were left
unchanged. All 58 changed graphs preserved root bytes, serialized bindings
and geometry, verified as AIR, and created MSC and Direct AIR pipelines
offline. Astra's independent checker proved all 187 local rewrites,
including expression order, unchanged surrounding CFG, both exit forms,
and the retained fallback. The existing runtime coverage is unchanged.

The key unresolved condition is stable, valid and disjoint inputs for
the entire dispatch. A read-only descriptor annotation gives an access
class, and the same memory can have a writable alias through another
view. Current live binding selection has no proof for this contract.
Local-mask and nested first-lane traversal have separate live binding and
convergence requirements. A title-wide opt-in would allow unchecked cases.
The isolated fixture profile produces no game manifest or cache entries.
It can be used for correctness replays with independently checked
bindings and for archive and compiler comparisons.

### Internal-value evidence

Reviewed `SELECTORS.md`, `COEFFICIENTS.md`, `PREFIX.md`,
`PREFIX-PANEL.md`, and `EXIT-VALUES.md`. Astra's untouched full-shader
fixtures check complete outputs and guards. Its separate observer builds
compared 12,000 exact internal words at 71 sibling sites against independent
host phi traces, including nonzero middle-path values and inert sentinel
positions. Those observers write through the existing diagnostic output
and are separate from timing. The checksum panel rechecks 10,080 of
those values and their order. Its events are already represented in the
exact count. The checked ledgers are copied in the private study's
`evidence/` directory. The structural checker runs only the pinned pure
definitions from the research checkout. It does not run its artifact
drivers or write there.

## Register pressure and native diagnostics

Imported the bounded `__GPU_METADATA` table view and eight-byte uint
recognizers from Astra `1da8077`. The selected fields match the frozen
data for all 262 archived original reference objects checked locally.
The latest `c9a749d` milestone isolated subword controls but found zero
validated narrow pairs in 1,905 distinct retained mains. No subword
recognizer or speculative pressure rewrite is enabled.

The report joins the five-minute `capture.JgNTWB` workload with the exact
stock and optimized rooted DXIL, and the corresponding Direct AIR
library digests. It decoded 87 objects for **24 shaders**, including 21
with A/B/C/D pairs. Those 21 account for 29,464.0 ms (18.13%) of attributed
compute in the capture. Three unsupported Direct AIR shaders have an
A reference only. The eight-byte matcher reports candidate sites and
exact tested contexts, explicit slot bounds and overlaps. The outputs
also include the register proxy, private frame bytes, static threadgroup
metadata, main and complete text sizes, and relocation counts. MSC rows
include PSO-reported static shared bytes. Direct rows report the archive
metadata from the matching standalone library. The distinction matters
when archive metadata and PSO allocation rounding differ.

| Contrast over 21 paired shaders | Median inferred register delta | Median private bytes | Median candidate reads / writes | Median main bytes |
|---|---:|---:|---:|---:|
| B − A | 0 | +48 | 0 / +6 | −5,352 |
| C − A | 0 | 0 | 0 / 0 | −236 |
| D − C | 0 | +48 | 0 / +6 | −5,860 |
| D − B | 0 | 0 | 0 / −1 | −226 |

Static threadgroup bytes are zero throughout the paired panel. All
21 allocation proxies are 126. At 9a6e the prefix grows main text by
3,000 bytes over C and 2,640 bytes over D, and reduces inferred private
frame bytes by 16 in both. At 8c99 it grows by 1,988 and 1,336 bytes,
and changes the frame by 0 and −16 respectively. Candidate read/write
counts move in both directions. These are archive observations. They do
not establish executed traffic, throughput, stalls or occupancy.

The strongest follow-up candidates in the capture are Gather variant 18
(6,123.8 ms and distinct 512/496-byte frames in MSC/Direct AIR), the
Resolve family including `a5dcdb5ab74beaeb` (2,485.3 ms and frames of
1,600–1,680 bytes), and the still unsupported IrradianceCache Shade
(5,429.2 ms, 544 private bytes and 1,248 PSO shared bytes in A). Primary
Shade accounts for 2,848.4 ms with 272 private bytes. The captured
Primary GatherVBuffer replacement accounts for 2,123.9 ms with a
16-byte frame and no recognized sites. A high weighted cost can have
several causes. Establish a valid replay before using the static counts
to select transformations.

## Offline archives, identity and loops

[Upstream PR #183](https://github.com/sahib453/WinMac/pull/183) registers the
configured gameplay Metal cache before native pipeline prewarm workers
initialize the bridge. That fixes persistence for the existing MSC path.
The Direct AIR branch currently builds its own function from an exact
manifest library and bypasses the MSC archive lookup and insertion arm.
Metal's archive APIs can be reused. Use a separate Direct AIR namespace
and a manifest-driven preparation pass that uses the same descriptor
as runtime selection. The current MSC cache path alone cannot prewarm
the substituted function. This study includes an offline archive writer
for inspection; it does not register archives for runtime reuse.

Bind a reusable record to the full container and rooted DXIL identities,
effective options and specialization, metallib SHA-256 and Metal function
identity, required threadgroup dimensions and max threads, device target
and OS/compiler version, and bridge ABI. Preserve Apple's archive
lookup semantics as a separate compatibility check. Record the explicit
required shape if present, since Astra found that a generated pipeline
script can omit it. Some offline targets reject inconsistent required
dimensions and maximum thread counts. Some offline and device compiles
also produce different code with matching AIR. Compare full native
text, including the constant program, symbols and relocations, plus
metadata, with the target and build settings recorded.

The same-function controls in `OFFLINE-ARCHIVES.md` showed that a
strict archive hit can coexist with execution of the first loaded body.
Use a fresh process per native variant and a known output-changing
control before making execution claims. The inspection tools create
one archive/function per process and no command buffer. Their native
differences are diagnostic evidence, and their strict lookup status
cannot establish post-link execution identity.

`DXIL-LOOPS.md` keeps loop metadata useful for targeted diagnostics.
The Matrix two-way hint's benefit fell from roughly 9% to 1–1.5% after
the LDS and view proofs, and successful Gather hint transfers were
limited to specific loop placements. No loop heuristic is enabled here.
Deferred Gather writes, list reordering and multi-dispatch experiments
remain separate.

## Reproduce offline

Use the same installed Metal bridge and converter as the existing PoC.
The retained study is under `/private/tmp/winmac-air-prefix.pns86m`. Run
the following in a fresh output directory. The fixture switch enables
the coefficient rewrite only in the isolated exporter. Omit
`--fixture-contract` and the three PSO options for an exact-parent scan.

```sh
cd /Users/alexey/orca/workspaces/WinMac/direct-air-poc
out=$(mktemp -d /private/tmp/winmac-prefix-repeat.XXXXXX)
census=/private/tmp/winmac-air-coverage.n7vVL1/complete-census.json
optimized=/private/tmp/winmac-air-optimized.xtiTUE/pairs/optimized.json
stock=/private/tmp/winmac-air-refresh.qv0kK8/seed
bridge="$PWD/target/metal-direct-air-refresh/x86_64-unix/winmac_metal.so"
converter="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
export PYTHONPATH="$PWD/target/direct-air-offline/py"

sh tools/metal/direct-air/build-exporter.sh target/direct-air-prefix-study --prefix-study
bash tools/metal/direct-air/smoke.sh "$out/probe"
/usr/bin/python3 -B tools/metal/direct-air/prefix_study.py \
  target/direct-air-prefix-study/target/release/examples/direct_air_export \
  "$census" "$optimized" "$out/prefix" --fixture-contract \
  --probe "$out/probe/smoke" --bridge "$bridge" --converter "$converter"
/usr/bin/python3 -B tools/metal/direct-air/prefix_proof.py ../research "$out/prefix"
```

Use the same shell for the archive diagnostic comparison. Pass
`--prefix-results "$out/prefix/results.json"` to also inspect the prefix
over C and D. The extractor was copied from Astra's completed offline
archive tools and reads only the generated archives. Reports for the
completed run are `pressure/pressure.json`, `prefix-pressure/pressure.json`,
and `prefix/{results,proof,psos}.json`.

```sh
/usr/bin/clang -fobjc-arc -O2 -framework Foundation -framework Metal \
  tools/metal/direct-air/native_archive.m -o "$out/native-archive"
cp ../research/research/agx/artifacts/study/controlled/metal-archive-extractor "$out/extractor"
/usr/bin/python3 -B tools/metal/direct-air/pressure_report.py \
  "$census" "$optimized" "$stock" "$out/probe/smoke" "$bridge" "$converter" \
  "$out/native-archive" "$out/extractor" "$out/pressure" --top 20 \
  --shader a53a7977fe762268 --shader 2fe078146e7045ff --shader 3592426e3e9142d8 \
  --shader 9a6eb0b35e956927 --shader 8c9910d177e922b6
```
