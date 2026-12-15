# M5 Pro compiler study
[Report](REPORT.md) · [Commands](REPRODUCE.md) · [Wave64 controls](WAVE64.md) · [Stock AIR and MatMul](AIR-MATMUL.md) · [Architecture](ARCHITECTURE.md) · [Wave32](WAVE32.md) · [Texture loops](TEXTURES.md)

[Chronology](PROGRESS.md) · [Evidence](FINDINGS.md) · [Handoff](RESUME.md)

Each directory contains src and scripts plus local-only raw measurements and artifacts. All runs are offline. No runtime edits.
- agx — native framing and controlled differentials
- air — MSC container round trips and transformations
- direct — alternative emission and WinMac frontend analysis
- msc — attribution against equivalent implementations
- replay — offline correctness and GPU comparisons

- rt — Resolve and Gather analysis, synthetic masks

**Leading results** — [FP16 use analysis](REPORT.md#moving-the-proof-to-winmac) reached the same 11,962-byte AGX main from AIR or from WinMac, at 189 µs vs 3,783 µs stock for a 64 × 1536 × 128 replay. [Two-slot Wave64 votes](REPORT.md#2-wave64-vote-scratch) improved full HairOnly by about 8% on offline replay. See the [replay table](replay/raw/summary.csv), [coverage](msc/raw/demand-summary.txt) and [synthetic controls](direct/raw/). All results are local to this M5 Pro and input set.

## Status updates (latest per direction wins)

- 2026-12-14 22:32:13 · inventory — Local resources found

- 2026-12-14 22:33:25 · inventory — Prior evidence and PR revisions pinned

- 2026-12-14 22:35:38 · air — MSC typed round trip executed

- 2026-12-14 22:35:45 · air — Identity preserves native body

- 2026-12-14 22:37:58 · direct — GFX10 SSA to executable AIR without MSC

- 2026-12-14 22:38:09 · msc — Four paths match, streaming timings noisy

- 2026-12-14 22:40:44 · replay — MatMul ABI identified, exact VSH2 absent

- 2026-12-14 22:42:06 · replay — Real shader controls pass PR58/68/71

- 2026-12-14 22:43:04 · air — Apple CSE pipeline largely neutral

- 2026-12-14 22:43:40 · direct — Experimental LLVM backend builds and runs

- 2026-12-14 22:44:45 · direct — Generic argument-buffer path runs, nested and texture paths limited

- 2026-12-14 22:45:18 · replay — NaN-only sign reconstruction promising

- 2026-12-14 22:46:01 · replay — Sign-select speedup survives reversal

- 2026-12-14 22:46:36 · replay — Special values in MatMul compared

- 2026-12-14 22:46:57 · air — Raw conversion disproves unchecked narrowing

- 2026-12-14 22:47:21 · air — Unordered compare inconclusive

- 2026-12-14 22:48:25 · agx — 103 controlled kernels CPU-checked

- 2026-12-14 22:49:04 · agx — 66 compiler-derived archive substitutions executed

- 2026-12-14 22:50:14 · agx — Region recognizer checks 115 kernels and prior controls

- 2026-12-14 22:51:37 · replay — Colored vote scratch improves initial HairOnly runs

- 2026-12-14 22:52:32 · replay — Reverse HairOnly confirms direction

- 2026-12-14 22:53:23 · rt — Adaptive traversal works in a synthetic lane-local body

- 2026-12-14 22:54:52 · rt — 12 real pipelines compiled with strict hits

- 2026-12-14 22:56:23 · agx — Offline G17g and G17S comparison enabled

- 2026-12-14 22:57:14 · agx — Matched AIR offline G17g vs G17S

- 2026-12-14 22:57:40 · agx — Specialization strict misses and unresolved Resolve discrepancy

- 2026-12-14 22:59:10 · direct — Four-way MatMul exact on six fixtures

- 2026-12-14 23:01:26 · direct — LLVM fork executes vector GEMM and special values pass on typed path

- 2026-12-14 23:02:23 · direct — Segment heap is not the large MatMul cost in the raw-pointer control

- 2026-12-14 23:02:59 · air — Texture-buffer fence ablation is small after narrowing

- 2026-12-14 23:03:42 · direct — Fences dominate vector texture kernel but barely affect translated one

- 2026-12-14 23:04:35 · direct — Per-iteration input fences isolate the vector slowdown

- 2026-12-14 23:05:32 · msc — Isolated WinMac DXIL sign-select prototype emits

- 2026-12-14 23:06:36 · msc — Measured DXIL variant retains most of the AIR gain

- 2026-12-14 23:07:50 · audit — Independent saved-result audit passes

- 2026-12-14 23:09:14 · architecture — Frontend reuse boundary and upstream comparison

- 2026-12-14 23:11:18 · inventory — Local decoder and input backups checked

- 2026-12-14 23:14:08 · report — Performance and ABI comparison recorded

- 2026-12-14 23:15:15 · replay — PR71 source variants and original fingerprint recovered

- 2026-12-14 23:16:04 · replay — Upstream combinations agree, allocation cost measured

- 2026-12-14 23:16:52 · replay — PR71 reversed and combined results complete

- 2026-12-14 23:19:40 · msc — Semantic vote tags agree with AIR and respect a storage cap

- 2026-12-14 23:20:27 · msc — Pre-DXIL vote allocation works on hardware

- 2026-12-14 23:21:04 · msc — Two slots lead the paired HairOnly comparison

- 2026-12-14 23:23:16 · msc — Coverage scan in progress, multiple candidate modules detected

- 2026-12-14 23:24:59 · agx — Saved translator stages preserve external sampler relocations

- 2026-12-14 23:27:30 · msc — All 340 multi-emission inputs disambiguated

- 2026-12-14 23:28:27 · msc — All 770 compute inputs accounted for

- 2026-12-14 23:30:46 · msc — 28 strict hits beyond original replay pair

- 2026-12-14 23:33:42 · direct — Full WinMac synthetic probes generated from native programs

- 2026-12-14 23:36:44 · direct — Full programs reach AIR assembly

- 2026-12-14 23:39:29 · direct — Seven full programs matched with descriptors 5 and 6

- 2026-12-14 23:40:32 · direct — Narrow then widen and raw-bit counterexamples

- 2026-12-14 23:41:27 · direct — Audited complete direct programs and negative controls

- 2026-12-14 23:43:18 · air — Immediate widening removes 170 of 208 repairs

- 2026-12-14 23:44:45 · air — Packed flow preserves all 16 escaping repairs

- 2026-12-14 23:45:33 · air — Demand tests and differential evidence preserved

- 2026-12-14 23:47:47 · msc — Rust emitter removes the same 192 sites, identical AGX main

- 2026-12-14 23:49:05 · msc — Returned-module coverage across the compute set

- 2026-12-14 23:50:11 · msc — Ten paired archive comparisons across affected and unaffected programs

- 2026-12-14 23:53:03 · msc — Complete 32-bit input sweep for narrow then widen

- 2026-12-14 23:53:36 · msc — Eight independent composition tests passed

- 2026-12-14 23:56:00 · msc — Literal shift-count extension has no measured reach

- 2026-12-14 23:57:54 · agx — Signed operand corpus and candidate FMA fields

- 2026-12-14 23:59:04 · agx — First held-out FMA field predictions

- 2026-12-14 23:59:49 · agx — 37 field-isolated synthetic substitutions

- 2026-12-15 00:00:23 · agx — Cancellation discriminates fused behavior

- 2026-12-15 00:01:45 · agx — Variable FP16 regions and 24 more independent field checks

- 2026-12-15 00:03:09 · agx — Store displacement separated from FMA context

- 2026-12-15 00:04:07 · agx — Unexpected conditional active mask

- 2026-12-15 00:05:07 · agx — Divergence distinguishes ballot from reduction under one-sided control flow

- 2026-12-15 00:06:35 · agx — Branch shape and explicit masks isolate the divergence effect

- 2026-12-15 00:08:17 · msc — DXC branch controls built via the same converter

- 2026-12-15 00:09:11 · msc — D3DMetal reproduces the conditional ballot result

- 2026-12-15 00:09:45 · air — Prepared matched AIR membership experiments

- 2026-12-15 00:10:40 · air — Membership placement controls correctness on both ABIs

- 2026-12-15 00:11:10 · msc — Selected WinMac cross-lane hardware controls

- 2026-12-15 00:12:07 · msc — Portable export of the existing Windows cross-lane fixtures

- 2026-12-15 00:12:56 · msc — All 29 upstream cross-lane cases passed Metal

- 2026-12-15 00:14:06 · msc — Reproduced nonzero first-lane error with actual WinMac GFX10 lowering

- 2026-12-15 00:16:01 · msc — Explicit EXEC read fixes all 62 active-lane errors

- 2026-12-15 00:18:13 · msc — Static reach for nontrivial first-lane masks

- 2026-12-15 00:19:34 · msc — Dynamic masks reveal a narrower first-lane hazard

- 2026-12-15 00:24:50 · msc — Wave32 narrowed-read exposure after DXIL liveness

- 2026-12-15 00:29:10 · msc — Nested descriptor selection at every guarded site

- 2026-12-15 00:31:33 · msc — Two-level texture selection costs time on M5 Pro

- 2026-12-15 00:35:06 · msc — First inner-loop proof failed on retry masks

- 2026-12-15 00:35:53 · msc — Verify loop-carried retry by SSA identity

- 2026-12-15 00:37:19 · msc — Synthetic GFX10 nested texture selection accelerates on hardware

- 2026-12-15 00:38:39 · msc — Captured inner-loop AIR and archive panel

- 2026-12-15 00:40:15 · msc — Reordered descriptor loads and conservative fallback tests

- 2026-12-15 00:41:41 · msc — Per-lane descriptor distributions and partial waves

- 2026-12-15 00:42:53 · air — Guarded AIR sampling reverses the random-key loss

- 2026-12-15 00:45:01 · msc — WinMac and AIR guarded variants converge on the same native main

- 2026-12-15 00:48:36 · msc — Final guarded panel and audited texture experiments

- 2026-12-15 00:51:06 · msc — Explicit LOD and four-channel checks

- 2026-12-15 00:53:41 · air — Post-process MatMul from the original MSC library alone

- 2026-12-15 00:54:39 · air — Matcher transferred beyond MatMul

- 2026-12-15 00:57:04 · air — RNE integer leaf and isolated fence ablation

- 2026-12-15 00:57:56 · air — Cross-program AIR matching and combined texture controls

- 2026-12-15 01:00:15 · air — Known RGBA16Float on synchronized MatMul

- 2026-12-15 01:01:36 · air — Every RGBA16Float encoding, read versus raw storage

- 2026-12-15 01:03:04 · air — Typed read and bounded load alternatives in real MSC AIR

- 2026-12-15 01:04:59 · air — Stock AIR and resource milestone audited

- 2026-12-15 01:07:28 · msc — 63 upstream halves cases exported

- 2026-12-15 01:08:33 · msc — Wave64 Metal port locates an unwritten oracle word

- 2026-12-15 01:08:51 · msc — Initial state control clears all upstream halves cases

- 2026-12-15 01:09:46 · msc — Lockstep activation depends on observed cross-wave effects

- 2026-12-15 01:11:38 · msc — Whole-wave VCC divergence isolated before MSC

- 2026-12-15 01:13:53 · msc — AMD branch definition and candidate masks

- 2026-12-15 01:15:08 · msc — Identical GFX with lockstep as a positive control

- 2026-12-15 01:15:47 · msc — Captured VCC candidates narrow to shared-address reads

- 2026-12-15 01:17:45 · msc — Scaled GFX10 branch controls compile

- 2026-12-15 01:18:12 · msc — Lockstep replay under independent group load

- 2026-12-15 01:18:56 · msc — Reverse order weakens the three-slot outlier

- 2026-12-15 01:19:54 · msc — Barrier position and paired trials explain the apparently large slot change

- 2026-12-15 01:21:10 · msc — Wave64 scratch traffic controls

- 2026-12-15 01:21:40 · msc — Synthetic partner-load gain does not transfer to HairOnly

- 2026-12-15 01:22:11 · msc — Single-writer HairOnly and reverse replay

- 2026-12-15 01:24:17 · msc — Wave64 case matrix independently audited

- 2026-12-15 01:25:24 · agx — Shorter synchronization signature recovers missing HairOnly sites

- 2026-12-15 01:26:33 · air — Scope of s_barrier matters after FP16 optimization

- 2026-12-15 01:27:04 · agx — Broad barrier and texture-fence signatures separate

- 2026-12-15 01:28:06 · agx — Eight group and SIMD scope controls

- 2026-12-15 01:29:09 · agx — Controlled atomic fences and 128 synchronized exchanges

- 2026-12-15 01:30:55 · agx — AIR scope field isolated at the native level

- 2026-12-15 01:33:31 · agx — Constant threadgroup word addressing, training controls

- 2026-12-15 01:34:12 · agx — Threadgroup held-out field predictions

- 2026-12-15 01:34:41 · agx — 72 execution-verified address changes

- 2026-12-15 01:35:18 · agx — Wider threadgroup displacement and six-byte transition

- 2026-12-15 01:35:47 · agx — Split 12-bit constant offset predicted through word 4095

- 2026-12-15 01:36:08 · agx — 74 wider-address substitutions correct

- 2026-12-15 01:37:36 · agx — AIR controls native duplication and higher GPU cost

- 2026-12-15 01:38:27 · agx — Positive AIR unroll controls with a size tradeoff

- 2026-12-15 01:38:58 · agx — Same unroll choice can reverse under Wave64 lowering

- 2026-12-15 01:39:13 · agx — MatMul internal loop with llvm.loop.unroll.count

- 2026-12-15 01:39:31 · agx — MatMul pointer specialization changes the optimum

- 2026-12-15 01:40:24 · agx — Loop order reversals and four-way MatMul replay

- 2026-12-15 01:41:10 · agx — 330 further cross-target comparisons

- 2026-12-15 01:41:54 · agx — Pressure controls did not explain the 1000 suffix

- 2026-12-15 01:42:44 · air — Separating device and texture cost from rendezvous

- 2026-12-15 01:43:42 · air — Audit of extended artifact sets

[Barrier and loop evidence](SYNC.md) · [Constant address fields](agx/README.md#threadgroup-constant-addressing)

- 2026-12-15 01:44:47 · air — Checkpoint before WinMac lowering

- 2026-12-15 01:46:32 · msc — Pre-barrier and post-barrier access traced in WinMac

- 2026-12-15 01:47:48 · msc — Private WinMac barrier decision compiled

- 2026-12-15 01:48:06 · msc — DXIL mode and MSC lowering isolated

- 2026-12-15 01:49:10 · msc — Conservative typed scope coverage on 770 captures

- 2026-12-15 01:49:42 · msc — Binding-guarded DXIL replay

- 2026-12-15 01:50:40 · msc — Same-input AIR and WinMac scope candidates converge

- 2026-12-15 01:50:58 · msc — Two further scope-eligible archive pairs

- 2026-12-15 01:52:01 · msc — Checkpoint before broader loop and RT work

- 2026-12-15 01:53:04 · air — Inner-loop eligibility before a general selector

- 2026-12-15 01:54:33 · air — Fixed-trip LDS/FMA hint recognizer and full profile emission

- 2026-12-15 01:55:24 · air — Adverse loop controls

- 2026-12-15 01:55:55 · air — Unroll selection on tagged WinMac and 131 RT hashes

- 2026-12-15 01:57:05 · rt — Checkpoint before classifying mask traversal

- 2026-12-15 01:58:11 · rt — All 131 archived and HLSL controls converted

- 2026-12-15 01:59:47 · rt — MSC mask controls executed including a counterexample

- 2026-12-15 02:01:00 · rt — Reverse order, full CPU model and missing ownership test

- 2026-12-15 02:02:52 · rt — Mask traversal screen finds 85 narrow candidates

[Resolve and Gather traversal](TRAVERSAL.md) · [Loop hint selection](SYNC.md#selecting-the-loop-without-ids)

- 2026-12-15 02:03:59 · rt — Profile and negative controls audited

- 2026-12-15 02:05:11 · rt — Negative result in CFG completeness

- 2026-12-15 02:05:55 · rt — Rechecked 280,636 unique CFG edges against emitted predecessors

- 2026-12-15 02:07:03 · rt — Recovered split and combined update forms

- 2026-12-15 02:07:56 · rt — All 85 candidate bodies contain an internal cycle

- 2026-12-15 02:08:48 · rt — Bounded inner-loop recognizer admits 84

- 2026-12-15 02:09:11 · rt — Verified opposite nested termination form

- 2026-12-15 02:10:38 · rt — Exact-shape proof exercised on GPU

- 2026-12-15 02:11:29 · rt — Adverse mask rule tests

- 2026-12-15 02:11:59 · rt — AIR mask recognizer across the full profile

- 2026-12-15 02:13:54 · rt — Remaining assumptions on account of reconvergence and resource data

- 2026-12-15 02:14:45 · rt — 106 strict profile alternatives created

- 2026-12-15 02:17:15 · rt — Pass-through ownership and low-bit clear ablation

- 2026-12-15 02:18:06 · rt — Profile and fixture audit
