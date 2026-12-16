# Findings by evidence level

- **inventory · Local resources found** Verified on disk. Compatibility and feasibility bundle location pending.

- **inventory · Prior evidence and PR revisions pinned** Source review. PR 56 cc4615f and 58 33bdbb2 merged. Local 8d32b8d includes exact 68 13609fb and 71 5164453 plus alternate library support. Prior unsigned site sweeps and guarded FP16 tests mean those alone are insufficient novelty. xcrun metal reports missing component.

- **air · MSC typed round trip executed** Verified. Strict archive hits, 14 rotated trials × 1,048,576 exact CPU comparisons per variant. UINT_MAX changed 4f800000 → 4f000080 as predicted. Modern rewrite failed at archive creation with XPC interruption, cause unisolated. Only timestamp counter set enumerated.

- **air · Identity preserves native body** Verified. Same 186-byte main for A and typed reserialization. Four bytes differ at zero-based 151/157/163/169 after scaling, allowing localization without assuming operand layout.

- **direct · GFX10 SSA to executable AIR without MSC** Verified by execution. Hand-specified heap I/O and full EXEC. No DXIL, MSC, Apple offline compiler or template required by C. This backend covers just a straight-line fragment. Handwritten reference attribute moved before kernel after compile diagnostic.

- **msc · Four paths match, streaming timings noisy** Verified CPU equality. A/B/C/D medians 35.79/35.17/33.41/44.06 µs, native main lengths 186/122/84/166. Overlap precludes a speed claim. WinMac lower.rs:7508 introduces decomposition for WARP. MSC retains it. C bypasses dynamic descriptor selection.

- **replay · MatMul ABI identified, exact VSH2 absent** Verified local rooted DXIL 90564 bytes 428010019af0ee3a vs PR58 e78e489732c0cf68. Same 16² B,C,A,params layout by inspection. Explicitly label alternate input. Apple 32023.922 available via sibling of xcrun -f metal-as. metal-objdump lacks agx3 instruction printer.

- **replay · Real shader controls pass PR58/68/71** Verified. Rendered outputs match bytewise for single and multi-light HairOnly. MatMul stable, guards intact, 8192/8192 CPU matches per shape. GPU times affected by concurrent LLVM build. Strict archive lookup enabled for alternate libraries.

- **air · Apple CSE pipeline largely neutral** Verified outputs and strict hits. Hair library 228232→185384 B, main 151514→151378 with 13 relocations in original. 463 barriers/197 ballots survive. Paired medians within 2% in all patterns. Matrix main 78554→78658, effectively flat. Build load concurrent.

- **direct · Experimental LLVM backend builds and runs** Verified. Pinned imperatormk d817b702, LLVM 23.0.0git AIR-only llc, -O0/-O2 MTLB from opaque IR with prebuilt kernel metadata both pass strict hits and bit comparisons. Reversed stream trial A/B/C/D 17.69/17.83/17.58/19.59 µs confirms no useful B win.

- **direct · Generic argument-buffer path runs, nested and texture paths limited** Verified. Both pre-baked fork outputs and independent emitter share identical 84-byte main. Automatic kernel metadata handles two device pointers in a 16-byte argument buffer, max 1024 vs 64. Generic constant heap indirection failed in ValueEnumerator::addType/ptrTypeIdx. Apple reader rejects fork MatMul texture argument inferred as i32 pointer. Do not submit that file.

- **replay · NaN-only sign reconstruction promising** Verified all A/B outputs equal CPU, intact guards. K=520 current 1447→guard 446→select 393 µs and K=1536 3789→1160→1012. Preliminary 11–13% extra win selecting original sign/payload only on NaN. Aggregate K=1536 exit 2 is separate half4 MSL 1/8192 error, reference exact. Unsafe diagnostic 77 µs K=520 lacks NaN guarantee.

- **replay · Sign-select speedup survives reversal** Verified. All six shapes matched guard bytewise. 392.375 vs 445 µs K=520, 1018.354 vs 1160.208 K=1536. Candidate 26838 vs 28980 main bytes. Only half4 triggered aggregate failure at K=1536.

- **replay · Special values in MatMul compared** Verified byte equality to stock for guard, select and even the unguarded diagnostic. These edge fixtures replace expected with an initial sentinel. Aggregate failure is intentional. Use vs_dxil, actual buffers and guards. Matrix stores can obscure NaN differences.

- **air · Raw conversion disproves unchecked narrowing** Verified. Of 1048576 words, guard/select/orderedness test zero errors, bare fptrunc 11176 errors. 0x7fc02000 expected 7e01 got 7e00. Matrix comparison alone missed it. No unguarded production change.

- **air · Unordered compare inconclusive** Verified equal outputs. Relative to integer NaN test, fcmp uno ranged from 3.1% faster to 1.8% slower. Retain integer condition for now.

- **agx · 103 controlled kernels CPU-checked** Verified all 64 active lanes and 448 guard slots per case. Isolated 10-byte unsigned reduction region uses 27 00 04 0a 27 80 a3 02 00 02 for rsum. Shifted selector relative to G17g descriptors needs cross-checks.

- **agx · 66 compiler-derived archive substitutions executed** Verified reduction selector and exclusive mode in two sources, fixed lane and XOR immediate edits, FP32 add/FMA signs, FP16 add/multiply, logic, load/store offsets and TG neighbor choices. Probe mem_none vs mem_threadgroup has identical arithmetic and cannot prove ordering.

- **agx · Region recognizer checks 115 kernels and prior controls** Verified 8 held-out immediates and cross-half barrier chains 1/2/4/8 plus all 103 initial cases and four prior collectives. Public G17g tool consumes 12 bytes at rsum+40 instead of the candidate 10-byte region. applegpu/profiler miss first word. Mesa test times out. Preliminary 459 barrier signatures in HairOnly vs 463 AIR calls.

- **replay · Colored vote scratch improves initial HairOnly runs** Verified exact resolved output. 145 paired vote sites, 175 possible next writes, four slots and one retained self-edge barrier. 463→319 AIR calls, 459→316 candidate native signatures. Preliminary 1.7–5.7% faster. Same barrier count with unique storage fails to reproduce benefit. Storage-only and single-slot controls generally slower.

- **replay · Reverse HairOnly confirms direction** Verified bytewise agreement on 6 reverse cases. Full 601.54 vs 635.88 µs and two-light 132.27 vs 138.60. Assigning four scratch arrays is a modest directional win with barrier removal. The upstream site is Lower::lockstep_stay in emit/lower/exchange.rs.

- **rt · Adaptive traversal works in a synthetic lane-local body** Verified outputs equal original union loop. Random two-bit scattered 138→38 µs with ratio cutoff, shared dense 143→136, mixed sparse/dense 191→133. Per-lane sometimes faster. Not proof for derivative or collective-using bodies. Prior 174dd03 already tested duplicate OR elimination.

- **rt · 12 real pipelines compiled with strict hits** Verified. Unmodified typed AIR gives byte-identical main on all seven cases. Resolve 144 samples, 17 first-lane, 14 OR in both DXIL and AIR. Gather 39–40 samples retained. Hair 463 barriers and 197 ballots already in DXIL. Apple cleanup slightly increases all four RT main sizes. No safe full RT replay with original inputs available.

- **agx · Offline G17g and G17S comparison enabled** Verified subtype 339 and 355 offline GPU_EXECUTE, identical 186-byte synthetic MSC conversion body and local runtime. Extracted runtime MTLB slice avoids frontend drift. Default target rejected AIR 2.7 and -S did not print native instructions.

- **agx · Matched AIR offline G17g vs G17S** Verified 123/123 identical mains across offline targets, 122/123 match runtime. Resolve 288446 bytes both, 66 mismatched bytes in [53538,53624), far from text relocation 0x231a − main 0x2300. HairOnly has 13 external sampler index relocations within main. Hardware parity outside sample unknown.

- **agx · Specialization strict misses and unresolved Resolve discrepancy** Verified both specialized archives produce 64 correct results, distinct 26/30 byte mains and opposite keys miss. Removing the shape constraint leaves runtime Resolve unchanged. Offline discrepancy persists. No exact post-link buffer obtained.

- **direct · Four-way MatMul exact on six fixtures** Verified guards, stable CPU and cross-path equality on six finite PR58 fixtures. Wide K=520 medians 1444.8 / 392.2 / 43.0 / 43.1 µs. C independently emits typed vector AIR using the D algorithm and simple buffers. It is a control and not an automatic decompiler.

- **direct · LLVM fork executes vector GEMM and special values pass on typed path** Verified all fork outputs on three CPU-referenced shapes, median 55.292 and 118.188 µs for K520 and 1536. Typed direct matches 65,536/65,536 half values on each of five edge cases against DXIL. No independent edge CPU oracle.

- **direct · Segment heap is not the large MatMul cost in the raw-pointer control** Verified exact on all five shapes. Preliminary median K520 44.229 µs heap vs 43.417 direct, K1536 122 vs 119.958. Heap reads 24-byte entries from buffer 0 and segment root at 2, with the original useResource list and barriers. Both use raw pointers, excluding texture view cost.

- **air · Texture-buffer fence ablation is small after narrowing** Verified A/B full bytes equal. The separate upstream half4 failure at K1536 remains. Preliminary K1536 1018→993 µs removing eight read-only fences, 1018→988 removing all twelve. Stock typed 3800→3757. No general alias proof.

- **direct · Fences dominate vector texture kernel but barely affect translated one** Verified both pairs exact on all five. Preliminary K1536 121.5 raw heap →135.25 texture, 135.646→842.958 µs adding a fence before every read, unlike the MSC ablation. Corrected previous units to half values.

- **direct · Per-iteration input fences isolate the vector slowdown** Verified all exact vs paired baseline, including five edge cases with viewf. Preliminary K1536 medians input-only 836 vs 136 µs, output-only 145 vs 137, single pair before loop 136 vs 137. Source analysis explains different exposure. The translated cooperative LDS loop advances K by 64 (current-select.ll lines 135,6189), direct by 4, both with eight static input reads. No timing extrapolation across algorithms.

- **msc · Isolated WinMac DXIL sign-select prototype emits** Verified builds and rooted DXIL generation 56,348 bytes dguard, 55,144 dselect. No runtime edits. Numerical and GPU evidence pending.

- **msc · Measured DXIL variant retains most of the AIR gain** Verified 10 tests pass. Exact outputs on 6 finite CPU fixtures and against stock on 5 edge fixtures. Archived bodies 29022→26826 bytes, AIR select 26838. Preliminary K1536 1171.021→1026.875 µs, reversed 1165.875→1034.687. Paired AIR select 1015.75 vs DXIL select 1034.604. No CPU truth on edge fixtures. Evidence for known-RNE-only experiment, no general release.

- **audit · Independent saved-result audit passes** Verified first 137 reports, 74 ordinary CPU, 31 differential edge, 32 lighting. All A/B slots and direct/reference outputs agree. Ten differences confined to the additional half4 comparator, including six 1-element K1536 errors. Bare narrowing still fails the stand-alone conversion corpus even with edge MatMul passes. Synthetic edge aggregate match is intentionally false.

- **architecture · Frontend reuse boundary and upstream comparison** Source analysis places the backend seam after resource and guard analysis, before DXIL-valued semantic lowering. PR95 adds a bridge timing test. PR75 covers class tests, normalization and med3. Neither replaces the PR71 replay or the FP16 and scratch experiments.

- **inventory · Local decoder and input backups checked** Verified four copied decoder sources run independently of /tmp and reproduce the first-instruction failures and timeout on rsum. The copied Mesa subtree contains its ISA tools only. Preserved private inputs under ignored paths.

- **report · Performance and ABI comparison recorded** Verified both local HairOnly VSH2 hits match the exact e073d4e5… SHA in PR71. This enables testing interaction with the upstream sampler reuse variant. The missing MatMul VSH2 is a different artifact.

- **replay · PR71 source variants and original fingerprint recovered** Verified original rooted DXIL identical to retained A-hair.dxil, 281460 bytes. Uniform, ballot, lighting and multi variants converted. Identical analysis finds 143, 143, 138, 128 pairs with four colors and one self-edge each. metal-binary-perf only advertises loading times.

- **replay · Upstream combinations agree, allocation cost measured** Verified all 16 pairs exact. Strict state reports A 1520, colored 1536, unique 2672 static bytes. PR71 multi 1376→1408. MatMul translated paths 16384 vs 0 direct. Preliminary PR68 lighting full 580→533, two-light 126→115 µs. PR71 multi full 556→527 and two-light 120→119, a much smaller effect.

- **replay · PR71 reversed and combined results complete** Verified PR71 causal split. Reversing multi sampler variant improves full 552.875→524.0 µs but two-light 119.75→119 is marginal. PR68 lighting still 124.56→116.23. Entire stock→PR71+color stack 632.812→523.521 full and 137.646→116.813 two-light, mostly prior work. All outputs agree.

- **msc · Semantic vote tags agree with AIR and respect a storage cap** Verified. Original rooted outputs reproduce HairOnly and NoHair bytewise. NoHair unchanged enabled. The annotated compiler found 145 sites, 175 directed edges. Caps 1/2/3/4 remove 31/114/143/144 trailing barriers. Caps 4 and 8 identical. All 65536 directed graphs of order 4 times four budgets satisfy the collision check. This tests the coloring invariant, not GPU convergence.

- **msc · Pre-DXIL vote allocation works on hardware** Verified all 16 pairs exact, no memory increase for 1/2, +16 bytes for 3/4. Preliminary full 634→640 one, 632→583 two, 631→600 three, 633→598 four. Two-slot scattered 94→100 potentially slower, recheck. G17S barrier signatures 429/347/317/316 vs 459.

- **msc · Two slots lead the paired HairOnly comparison** Verified all outputs exact. Preliminary two slots in reverse order full 631→583, two-light 138→127, center 93→90, scattered 79→75 µs. Earlier scattered loss did not repeat. Two vs four slots full 582 vs 596, two-light 127 vs 130. More removed barriers did not predict faster GPU execution.

- **msc · Coverage scan in progress, multiple candidate modules detected** Verified from logs that one input can reach several write_with_uses calls. Mark such rows multiple rather than count a discarded candidate. First-pass line count should reach 771 including header.

- **agx · Saved translator stages preserve external sampler relocations** Verified six translate/package pairs, byte-identical mains and same 1 or 13 unresolved sampler relocation records. Archive AIR slice and original library, SDK 27.0/27.2 produce identical offline outputs. Resolve still 66 differing bytes vs runtime at 53538..53623. No post-link equivalence. Deployment 15.0 terminated without diagnostic for both.

- **msc · All 340 multi-emission inputs disambiguated** Verified 340/340 ambiguous cases resolved. Provisional 743/744 active inputs complete. 199 with RNE sites and 34 vote allocations. All 131 historical RT entries complete, 89 of 124 Resolve contain 463 total RNE casts and no Gather or Resolve have vote coloring. The 9a6e entry is unaffected by both.

- **msc · All 770 compute inputs accounted for** Verified eligible native fptrunc in 199 of 744 earlier active compute shaders, 2345 surviving casts. 34 have marked vote patterns, 2643 sites and 1872 trailing barriers dropped before DCE at cap two. Four overlap. Both counts are conditional on fixed compiler options and the active list, not GPU cost or fleet coverage.

- **msc · 28 strict hits beyond original replay pair** Verified 34 rooted outputs, 28 libraries after checking two unchanged controls. All hit strict replay archives. 4653 Resolve 45 extra casts in AIR and main 272448→256468. All four mixed cases compile both transformations together. 5567 has 1016 barrier calls vs 1044 native signature candidates, so static scans cannot count calls. No dispatch or time claim.

- **direct · Full WinMac synthetic probes generated from native programs** Verified generated unsigned DXIL exactly equals the previous 2588-byte synthetic probe. The latest PR58 converter produces a different MTLB for it. Nine distinct GFX10 programs yielded eleven DXIL variants. Only RNE and arithmetic change with the option enabled. Direct lowering in progress.

- **direct · Full programs reach AIR assembly** Verified Rust selection and LLVM verification for seven full single-block programs. RTZ and packed mixed arithmetic are refused on the direct path. The prior uint-base reads inline root constants. The current converter expects a CBV descriptor at buffer 2.

- **direct · Seven full programs matched with descriptors 5 and 6** Verified. All seven supported direct programs matched WinMac bitwise with guards intact. RTZ and packed arithmetic correctly declined direct lowering. Signed RNE and packed arithmetic matched stock (packed case has no CPU oracle). Both widening paths canonicalized all 2,046 half NaNs to 0x7fc00000, 32,720 disagreements with a payload-preserving CPU cast including repeats. Different CBV and inline layouts of the same uint DXIL produce identical 186-byte main bodies. Direct dynamic descriptors gave the same 122-byte main as the earlier AIR fold. Archive body only.

- **direct · Narrow then widen and raw-bit counterexamples** Verified on M5 Pro. Bare narrowing immediately followed by widening matched all 1,048,576 output words including edges. With a reused value also stored raw (mixed) or independent raw writes (split), unguarded code failed once per observable NaN difference, [2841,0,2768,0] errors by component in each test. Guarded direct and signed matched stock and CPU. The widening contract is toolchain dependent.

- **direct · Audited complete direct programs and negative controls** Verified. Ten direct native-program outputs, two rejections, the three observability controls, 770 emitter records and 28 archive panel rows passed. ABI limited to the explicit synthetic contract.

- **air · Immediate widening removes 170 of 208 repairs** Verified. Complete use checks remove 4/4 round repairs, 0/2 mixed, 2/4 split. Saved 5.out equals 1.out and CPU on all three despite cumulative false after 4.out, the intentional failure. All six numeric shapes match CPU and all five NaN stress outputs and guards match stock bytewise (expected nonfinite CPU rejection). Preliminary GPU medians at M64 N128, K520 397.00 → 91.81 µs and K1536 1031.73 → 224.88 µs from signed selection. No opcode whitelist or finite-input assumption.

- **air · Packed flow preserves all 16 escaping repairs** Verified. Removed 192/208, retained all 16 final raw paths. All direct controls and six numeric plus five exceptional replays matched, including NaNs vs translated reference. Archived main 26,826 → 13,814 → 11,962 bytes. Preliminary K1536 225.46 → 188.88 µs vs immediate. Reverse-order 188.77 vs 3,783.13 µs stock, K520 77.94 vs 1,442.29. M5 Pro case only. Hardware and optimizer NaN contract still requires validation.

- **air · Demand tests and differential evidence preserved** Verified 15 transfer tests including partial overlap, unknown use, live raw store, two loop exits and a disjoint pack. All 216 saved replay reports pass the audit including known expected failures.

- **msc · Rust emitter removes the same 192 sites, identical AGX main** Verified. Disabled emits identical 55,144 bytes. Enabled 45,876 DXIL and MSC 25,812 MTLB. Same 11,962-byte archived main SHA256 82a2813b… as packed AIR. RNE, packed and mixed controls unchanged DXIL, split and round changed safely vs stock. Six ordinary and five stress cases exact. Preliminary at K1536 signed 1032.92 → emitter 189.13 µs. Reverse 190.33 AIR vs 190.17 emitter. No AIR rewrite needed for this case.

- **msc · Returned-module coverage across the compute set** Verified static reach only. Of 217 programs with 2,606 native conversions in the 770-input union, 155 permit at least one removal and 91 all. Total 1,261. Active set 143/744 and 1,028/2,345 sites. Resolve 67/124 and 383/463. No sites in seven Gather variants. All selected modules retained their cast count. No frame speedup inferred.

- **msc · Ten paired archive comparisons across affected and unaffected programs** Verified compile and archive only. Five Resolve and three other active cases changed native bytes. The 140 and 196 conversion controls kept identical SHA-256 for each body. AIR quiet-payload constants dropped by the predicted 44/42/41/9/3 and 44/32/32. Two distinct active inputs produced the same size reduction from 9,504 to 5,118 B. No speed or runtime equivalence implied.

- **msc · Complete 32-bit input sweep for narrow then widen** Verified. All 4,294,967,296 f32 inputs, including 16,777,214 signed NaNs, matched on stock WinMac, tagged emitter and direct unguarded AIR, zero descriptor violations. Includes positive and negative zero and all half ties. Limited to this specific producer-consumer, compiler and GPU. Does not imply payloads are safe to discard before arbitrary uses.

- **msc · Eight independent composition tests passed** Verified complete output equality for all eight on both signed and tagged builds, 1,048,576 words per shader. Preliminary 12-step serial 363.79 → 75.32 → 29.55 µs, 31-step mixed 514.56 → 118.55 → 36.21. Small cases near streaming floor and noisy identical controls. Compiler missed pack because the guest shift count was encoded as and(16,31).

- **msc · Literal shift-count extension has no measured reach** Verified negative. Recognizing AND of two constants removed 4/12 in pack, 1,084 → 810 B archived, no escaping values changed. Correct on both synthetic tests. Zero new removals in all 126 previously incomplete capture programs. Small timing difference matched control noise. Keep separate.

- **agx · Signed operand corpus and candidate FMA fields** Verified 64 kernels for 64 lanes and all untouched guard words on two datasets. Preliminary FP32 16-byte region at +70 seems to encode three operands at different bit offsets and independent sign flags. FP16 has compact and extended forms. Literal 2020a302 absent in sampled production and synthetic translated matrices, so avoid loose scans.

- **agx · First held-out FMA field predictions** Verified. 200 more GPU cases passed two 64-lane datasets each including guard words. Predicted 100/100 FP32 held-out expressions up to multiplicand exchange. Predicted 16/100 FP16, rejected 84 repeated-operand cases as unknown. No incorrect accepted results. Local offsets and allocations only.

- **agx · 37 field-isolated synthetic substitutions** Verified. Nine FP32 swaps exercised x, y and z slots separately, twelve FP32 and twelve FP16 independent sign effects, four compact FP16 implicit-role switches (+96 1a ↔ 1b). All 37 full output buffers matched including canaries. No arbitrary opcode edits.

- **agx · Cancellation discriminates fused behavior** Verified all 4,096 results matched fused arithmetic, all differed from the separately rounded prediction on both FP16 and FP32. Distinguishes execution behavior, leaves exact packet boundaries open.

- **agx · Variable FP16 regions and 24 more independent field checks** Verified 264/264 expressions after adjusting for repeated operands, 6 expected older positives out of 115. The former 84 unknowns are now training evidence. Added 24 independent FP16 substitutions including source-slot changes. Initial and second conversion selector substitutions failed the isolation check because the compiler reordered earlier loads. No claims for those fields alone.

- **agx · Store displacement separated from FMA context** Verified. Fixed adjacent anchor rejected 32/32 displaced stores. Allowing two predicted bit fields recovered them. All 41 new kernels at offsets 2,3,5,6,7 matched without further changes, arithmetic bytes and tails invariant. 22 strict substitutions validated the store offset decoded as low two bits at +1 plus bit 5 at +3 scaled to bit 2 relative to the neighboring region. Only this layout.

- **agx · Unexpected conditional active mask** Verified observation. For a dynamic odd-lane predicate, 33 selected lanes reported 0xffffffff from simd_active_threads_mask() instead of the branch participants. Cause unresolved. Treat syntactic divergence as an unverified oracle until compared with explicit masking and optimized AIR.

- **agx · Divergence distinguishes ballot from reduction under one-sided control flow** Verified. Active mask, ballot(true), predicated ballot, broadcast-first and leader in a simple conditional matched full SIMD32 results, totaling 523 words different from source participant predictions. Eight reductions and prefix forms plus four multi-arm joins all matched the participating subset. No guard damage. Branch, phi and convergent intrinsic remain in the embedded AIR, placing the distinction after MSL frontend optimization for these cases. Cause and applicability to WinMac unresolved.

- **agx · Branch shape and explicit masks isolate the divergence effect** Verified. All 60 context controls matched participating lanes. A conditional store, an additional reduction or a dynamic loop was enough to restore participation without changing the ballot intrinsic. The explicit full-group predicate was also correct. 36 successful swaps (18 distinct binary pairs) at +78 and +81 validate the prior reduction controls under divergence. Preliminary attribution to a later control-flow transformation, mechanism unknown.

- **msc · DXC branch controls built via the same converter** Verified compilation. Branch ballot remains conditional in DXIL and AIR, MSC uses i32 ballot and direct MSL uses i64 followed by truncation. Short-circuit conjunction in the guard HLSL produced two separate conditional ballots in AIR. WinMac lower.rs exec_ballot already hoists to the defining block for known hazards.

- **msc · D3DMetal reproduces the conditional ballot result** Verified. All conditional results equal the MSL payloads. Simple and short-circuit vote main SHA-256 both 69d3d29f…, each with 51 differences from participants. Eager bit-test ballot corrected all 51 despite identical 116-byte native size. First/leader mismatched two sparse words each and explicit membership fixed both. Sum/prefix always correct. All guards intact. Input is DXC, not a claim of errors in a WinMac shader.

- **air · Prepared matched AIR membership experiments** Source and compilation experiment. Restricted to pure mask and compare clones with a dominating input. No speculation of memory effects. Same ABI within each group.

- **air · Membership placement controls correctness on both ABIs** Verified. All twelve libraries loaded under strict archive checks. Every identity and in-branch membership edit had identical native bytes to its own baseline and missed 51 participating words across three inputs. Hoisting the pure predicate and ballot to the immediate parent recovered every word on active and vote for flat and heap ABIs. Native vote region grew 20 bytes. Does not prove a general hoisting rule.

- **msc · Selected WinMac cross-lane hardware controls** Source. Reuse DPP16, DPP8FI and DS_SWIZZLE test programs with guarded, nested and branch patterns. Avoid drawing conclusions about real WinMac problems from the simpler HLSL tests.

- **msc · Portable export of the existing Windows cross-lane fixtures** Verified. Four portable Rust tests passed. All 29 upstream Wave32 GFX10 compute programs reached MSC AIR. It dereferences user dword zero via a CBV record at 2. No Windows driver or game execution used.

- **msc · All 29 upstream cross-lane cases passed Metal** Verified. 18 DPP16, 5 DPP8/DPP8FI and 6 DS_SWIZZLE Wave32 shaders matched all 928 expected lane words and 13,920 untouched dwords. All strict reopens identical. No evidence of an incorrect upstream result on these inputs.

- **msc · Reproduced nonzero first-lane error with actual WinMac GFX10 lowering** Verified. All ten EXEC controls passed. All ten first-lane cases returned lane zero instead of the first active lane, 62/62 active output words wrong. Inactive words, guards and reopens exact. Guard form already calls WaveReadLaneFirst outside any branch in DXIL, branch variant retains a conditional AIR broadcast. Synthetic lowering uses actual WinMac code, no evidence of a specific game failure.

- **msc · Explicit EXEC read fixes all 62 active-lane errors** Verified. The original console_lanes selection omits Wave32 v_readfirstlane in isolation. Opt-in correction changes ten failing DXIL outputs, leaves ten EXEC controls byte-identical and passes all twenty outputs and strict reopens. No performance justification implied. Source model follows AMD RDNA 2 first-active semantics.

- **msc · Static reach for nontrivial first-lane masks** Verified static counts over all 2,734 compute programs. 340/404 active Wave32 inputs have at least one nonconstant-TRUE or otherwise nonfull EXEC first-lane site outside known resource waterfalls (4,084 sites, 126 additional guards). 122/340 active Wave64 inputs also have such sites. These are pre-lowering candidates, possibly dead or already uniform. No shader failure count follows.

- **msc · Dynamic masks reveal a narrower first-lane hazard** Verified. Two dynamic guard forms each missed 63,182 first-result words, the nested branch plus guard missed 29,747. Two simple dynamic branch forms passed unmodified, unlike earlier small constant-input branches. Corrected versions passed all 5,242,880 words. Every inactive, EXEC and carry control matched. Timings at 47.7–50.4 µs support no performance claim.

- **msc · Wave32 narrowed-read exposure after DXIL liveness** Verified static census. 1560 of 1573 Wave32 translated. Thirteen inactive shaders failed with a lane-mask join of an untracked mask. In 404 active subjects 3519/4084 narrowed calls have uniform sources by both analyses. 565 unresolved calls in 218 programs include 126 guarded reads across 14. Four of 124 Resolve and zero of seven Gather have the guarded subset. All 126 agree with the reach/EXEC check. This is a screen, not game validation.

- **msc · Nested descriptor selection at every guarded site** Verified. All 126 sites select a texture in an inner loop with a sampler selected externally. All hit the resource proof refusal for a nested/split waterfall. Fourteen pairs compile with 9 fewer first, 9 more ballot, indexed and ctz calls each in DXIL and AIR. Body change −1510 to +4014 B. Unverified output and speed.

- **msc · Two-level texture selection costs time on M5 Pro** Verified synthetic. CPU exact every word and guard on nested indexed selection, per-lane image with outer sampler loop, and both indices per lane. Branch diagnostic lost 63488/65536 at 32 image choices. Preliminary timings for 32 choices 112.60 → 39.58 µs, reverse 24.31 → 8.90 µs. Large clock shift, similar paired directions. Four sampler groups × eight images 117.37 → 38.12 vs 53.35 both per lane. No game timing.

- **msc · First inner-loop proof failed on retry masks** Verified negative. All six synthetic programs refused the new path. Eight loops in the Resolve sample reached the existing retry proof and failed. One has another SSA use and must remain untouched. No baseline byte changes.

- **msc · Verify loop-carried retry by SSA identity** Verified compilation. Six decoded nested GFX10 programs now have exactly one nonuniform image handle and retain the outer sampler loop. The six stock programs have none. AIR retains the inner conditional back edge as constant false on transformed cases. Baseline has its original 16384 iteration cap. No execution result yet.

- **msc · Synthetic GFX10 nested texture selection accelerates on hardware** Verified. All six fixtures passed both paths in every trial. No guard damage. Preliminary medians with default limits 8 images 34.44 → 17.04 µs, 32 images 115.42 → 31.81 µs (reverse 108.56 → 31.71), four samplers × eight images 92.83 → 35.25 µs. Different HLSL branch diagnostic failed. The GFX10 baseline passed. Fourteen of 429 captured translations changed. 110 of 126 loops selected, 415 programs byte-identical.

- **msc · Captured inner-loop AIR and archive panel** Verified. In the 14 affected pairs, 110 first reads disappeared from DXIL and AIR and 110 image handles became nonuniform. Sampler flags and total 2D sample sites did not change. 110 AIR branches became constant false. Native body delta −2968 to +790 bytes. No timings or output data for these shaders.

- **msc · Reordered descriptor loads and conservative fallback tests** Verified compile-only. 114/126 loops pass with alternate order, 12 escape to phis. 2 expected positive programs and 8 negatives behaved as intended, including wrong key, wrong initialization, wrong retry, operand feedback, coordinate overlap, escaping offset and descriptor, extra write. All 36 upstream resource tests passed.

- **msc · Per-lane descriptor distributions and partial waves** Verified exact including guards at diagnostics and default limits. Full waves with mixed choices 50.90 → 33.73 µs and reverse 51.15 → 33.98. Unique image and one sampler per wave 89.31 → 45.50. Uniform 18.79 → 18.19. Negative fully random 90.40 → 92.50 and reverse 90.77 → 92.52. Masked mixed also improved. Timings preliminary.

- **air · Guarded AIR sampling reverses the random-key loss** Verified controls bitwise across the 18 seeded cases. Preliminary full random base 87.48, inner 91.48, clean 90.73, guard 50.88, both 51.44 µs. Reverse 87.27, 90.81, 90.88, 51.02, 51.46. Partial random inner 56.10 vs guard 32.13. Explicit control dependence on the outer match produced an effect beyond LLVM cleanup. No measured game speed.

- **msc · WinMac and AIR guarded variants converge on the same native main** Verified. Branch in WinMac and edited AIR yield byte-identical archived main bodies in three programs. All eighteen dispatches per variant passed. Full random base 88.69 vs guarded WinMac 50.96, guard AIR 51.12 µs. Reverse run changes GPU clock halfway through random-key trials. Use paired ratios. 114 selections also guard at DXIL source in the captured set.

- **msc · Final guarded panel and audited texture experiments** Verified. The 114 sample sites occur on the taken branch with a bypass path and constant-false retry. Unchanged sampler flags. 78 phi input rows reach other instruction consumers across 12 skipped sites. All 7332 translated synthetic dispatches and recorded controls pass. Preliminary fully random median time ratios 0.581 and 0.593 compared to baseline. No claim on game performance.

- **msc · Explicit LOD and four-channel checks** Verified 1152 dispatches including partial waves, four RGBA16Float mip levels, 7 integer and fractional LODs, 32 textures, 4 samplers, all float channels and output guards. Preliminary fully random 97.63 → 43.71 and reverse 97.25 → 47.79 µs. Uniform choices show no gain.

- **air · Post-process MatMul from the original MSC library alone** Verified. Entire integer RNE graph matched 136 low and 72 high sites. Conservative 128 removal grew to 192 using a local shift proof. Six CPU shapes pass. All five stress shapes have identical GPU output and expected CPU-fixture mismatch. Preliminary 64×1536×128 3783.63 stock, 190.48 edited AIR, 121.04 direct AIR, 121.50 Metal µs. Edited vs emitter 188.71 vs 188.77 µs. Equal native size 11962 yet 2561 bytes differ.

- **air · Matcher transferred beyond MatMul** Verified. All nine match 1,048,576 stock words each. The serial and MAC cases accept 88 of 96 narrow repairs for removal. The long case accepts 240 of 248. Raw-store consumers retained. Unmodified load bit patterns fail the final bitcast requirement on 4/4 RNE and 2/2 mixed, while RTZ rejects earlier at the overflow expression.

- **air · RNE integer leaf and isolated fence ablation** Verified. Eight additional GPU fixtures match stock including raw NaNs. RTZ is rejected. 37 altered nodes, 7 targeted mutations, 6 program and 4 exact-shift controls pass. 25 original AIR libraries contain 329 matched graphs and 100 prunable repairs. Preliminary removal of 8 input fences 188.21 → 175.50 µs at K1536 with known disjoint allocations. All fences removed 189.50 → 172.92 in a separate pair. No general removal rule.

- **air · Cross-program AIR matching and combined texture controls** Verified static. Of 25 panel originals, nine match the RNE graph. All nine rewrites and two guarded texture combinations compile and archive with unchanged dispatch geometry. 4653 has 44/45 removable vs 42 in the private WinMac analysis. Native size is not a speed measurement.

- **air · Known RGBA16Float on synchronized MatMul** Verified GPU. The extra optimization pass alone preserves all 11962 archived bytes. K1536 medians in µs 189.33→186.54 for tag folding, 189.38→184.04 for input half-grid simplification, combined 188.88→180.71 (8248 B). All six shapes exact with CPU checks, five edge sets exact between slots 1 and 2 (sentinel reports expected false). Kept 12 fences. Fixture-only, no dynamic format proof.

- **air · Every RGBA16Float encoding, read versus raw storage** Verified GPU. No non-NaN differences across paths. Half-texture and raw bit observations preserve all 262144 inputs. Widening either path agrees with a float read. Explicit RTZ, narrow and float texture store all agree, but differ from unconverted halves at 8180 NaNs per policy. Plain promotion of packed data is unsafe.

- **air · Typed read and bounded load alternatives in real MSC AIR** Verified. Half read compiled to identical archived bytes with and without input fences. Bounds-checked pointer preserved all six shapes and five edge comparisons. K1536 179.81→175.10 µs with 12 fences, 168.88→164.50 µs with 4. Longer native code was slightly faster. Texture fence does not prove pointer synchronization. Only for disjoint, resident, aligned nonempty allocations.

- **air · Stock AIR and resource milestone audited** Verified. 309 retained replay reports and 1064 mode records audited including expected exceptions. Stock-library transformation, differential raw outputs, two 65536×4 view tests and eleven panel builds checked. Replays show useful post-processing is possible without emitter modification.

- **msc · 63 upstream halves cases exported** Verified construction only. 23 upstream Rust tests ran with the GPU callback replaced by a fixture writer in a private tree. 63 original GFX10 programs and CPU vectors converted through MSC. Unrooted table CBV at buffer 2 must point to a zero DWORD base. The UAV at DWORD 16 maps to heap slot 2.

- **msc · Wave64 Metal port locates an unwritten oracle word** Verified. 62/63 exact. All 63 archive reloads agree and all checked padding is intact. Exactly 64 differences in halves_062 are lane word 7. Its upstream oracle expects zero but halves_tests.rs::in_halves only stores slots 0..6. DXIL contains seven stores. Distinguish untouched output from computation.

- **msc · Initial state control clears all upstream halves cases** Verified. All 8758 oracle words agree with the correct initial state. The earlier sentinel mismatch is retained. Group sizes 32, 64, 96, 105, 128 include one native Wave32 control and 62 Wave64 runs. These are general cross-lane controls. They do not directly validate the separate lockstep vote pass.

- **msc · Lockstep activation depends on observed cross-wave effects** Source and compilation. Plain single, pair, odd and chain take form, no scratch transform. Adding a conditionally executed cross-half read activates lockstep with 7, 6 and 13 sites on full, partial and acyclic controls. A two-slot cap retained one barrier on the odd cycle.

- **msc · Whole-wave VCC divergence isolated before MSC** Verified GPU. All 80 distinct lockstep executions across 3 shapes match the scalar model and guards. Four ordinary forms fail 8/10 patterns each, 511/640 wrong words per shape. All their words match the independent-per-lane negative control. DXIL branches directly on a lane-local icmp before MSC. No game impact established.

- **msc · AMD branch definition and candidate masks** Source and preliminary. Official XML SOPP 6/7 use VCCZ, intrinsically a scalar test for an all-zero register. 14245 VCC branches in 510/770 recorded shaders. All original EXEC queries returned unknown because branch operands contain only VCC. Four ordinary direct-compare simple skips in three programs need producer and effect classification. No timing or correctness conclusion for captures.

- **msc · Identical GFX with lockstep as a positive control** Verified. All 160 distinct library/input cases correct (28 configurations reference 16 binaries). All GFX byte-identical to corresponding original tests. Odd loop 10→6 or 5 barriers at cap 2 or 3, exact single loop retained both barriers at all budgets. 12-site even chain 24→12. No inference from the counts about speed.

- **msc · Captured VCC candidates narrow to shared-address reads** Source. Three compare operands come from LDS reads at constant byte offsets 0 or 4. The fourth tests a bit of an LDS read at offset 0 in predecessor block 25. The four sites do not establish a varying predicate. Execution reach, aliasing and prior writes would need validation. No claim of a captured defect or basis for forcing a global mode.

- **msc · Scaled GFX10 branch controls compile** Verified compilation. All 8 case families × 3 scratch configurations used form=lockstep. DXIL imports group and thread IDs and computes distinct input and output addresses. Tests cover scalar conditions, narrowed EXEC, nested VCC, loop self-edges and a cross-lane exchange.

- **msc · Lockstep replay under independent group load** Verified GPU. All 432 dispatches passed over 131072 words each plus guards. Preliminary µs at stock exact, two, three slots. Self 129/130/129, pair 169/132/132, chain 430/353/353, forced lane 338/267/153, nested 219/206/193, EXEC 624/552/532. Synthetic, no captured timings.

- **msc · Reverse order weakens the three-slot outlier** Verified. All reversed outputs and guards match the CPU model. Preliminary. Chain 365→299 µs and nested 218→205→193 repeat. Forced exchange 488→402→387 is inconsistent with the prior size of the 2→3 speedup. Do not use the original 153 µs as the expected cost.

- **msc · Barrier position and paired trials explain the apparently large slot change** Verified. All 16 paths match the CPU and guards. Preliminary. Restoring a barrier at any position costs 2.9–4.6% versus three slots without the extra barrier. Raw times change together within a run. Pairing each trial gives force two/stock 0.824 and 0.823, three/stock 0.798 and 0.797, unlike separate medians. Pair and chain improve 22% and 18%, self remains unchanged.

- **msc · Wave64 scratch traffic controls** Verified. All 576 dispatches matched the CPU and guards. Preliminary. Peer loads save 6.4% on chain and 6.9% on the cross-half case. Single lane writers cost 9.7% and 10.5%, respectively. Peer-only loses 2.2% under tested EXEC manipulation. This does not rule out a single-writer requirement for robustness.

- **msc · Synthetic partner-load gain does not transfer to HairOnly** Verified GPU. All 18 image pairs exact. Preliminary. Partner-only full 580.17→598.96 µs and multi 127.52→130.94 µs. Single-writer full 579.17→594.35 and multi 128.00→130.71. Both 581.19→594.63, 127.79→128.38. Synthetic improvements alone give a misleading recommendation here.

- **msc · Single-writer HairOnly and reverse replay** Verified. All images agree across 12 further comparisons. Preliminary. One writer on both sides 633.88→594.50 µs full, 138.60→129.94 multi. Single-writer two-slot vs unmodified DXIL reversed 594.96 vs 629.15, 130.00 vs 137.29. Reverse partner load 598.23 vs 579.77. Prefer the barrier study, reject partner-only as a default.

- **msc · Wave64 case matrix independently audited** Verified. All 339 replay reports and 1124 mode records checked. 63 upstream tests plus the initialization control, 280 unique small-case dispatches across ordinary/forced suites counting each suite separately, 1728 scaled dispatches including ablations, hashes, guards and expected negative controls passed.

- **agx · Shorter synchronization signature recovers missing HairOnly sites** Preliminary. HairOnly 459 old matches plus two 0c00 and two 1000 suffixes give 463. Two-slot 347+1+1=349. In synthetic tests candidates can be 2/4/8 times AIR sites. MatMul mode 11 yields air.atomic.fence(7,4,3) then wg.barrier(0,1) twice, with 0f2f0006 and 07510006 candidate regions. WinMac selects mode 11 if any UAV writes exist anywhere.

- **air · Scope of s_barrier matters after FP16 optimization** Verified. No path from any of the four device writes reaches either barrier for this single kernel. All six shapes and five GPU edge cases exact in the central test. Preliminary K1536 189.58→181.73 µs, 190.38→186.06 first, 190.50→186.90 last. Main shrinks 18 bytes per site. Combined bound/read ablation 163.79→156.65. Unmodified conversion 3784.75→3760.33. Do not infer safety from writes alone if reads can alias a later write.

- **agx · Broad barrier and texture-fence signatures separate** Preliminary. The 8726/871e pair occurs 14 times with 12 texture fences and 2 broad barriers. Replacing one or both broad sites reduces the pair to 13 or 12. Removing the input or all texture fences leaves 6 or 2 with both broad sites. This motivates differential controls for device, texture and shared scopes.

- **agx · Eight group and SIMD scope controls** Verified. All 16 masks preserve both GPU outputs. WG flags 0/1/2 give 0751/0f69/2751. Texture gives 8767 plus 875f. Composite WG scopes concatenate these forms. SIMD flags 0–3 show no such sequence on the arithmetic test, 4–7 yield 8726/871e. A standalone unqualified memory_order_acquire is unavailable under this runtime language mode.

- **agx · Controlled atomic fences and 128 synchronized exchanges** Verified. 15 arithmetic scope controls and 48 kernels with true cross-SIMD dependencies passed. 128 explicit WG sync calls map to 128 2751 regions. Device component present at 64 sites as 53 0f69…0000 and 11 0f69…0c00. Texture 8767 has analogous suffix variation. Atomic device scope is 2 in this MSL, not the MSC tuple 7,4,3.

- **agx · AIR scope field isolated at the native level** Verified. 7 masks × 2 orders × 3 scopes. Strict replay of each witness and its serialized archive agrees with expected bits. The MSC 7,4,3 tuple yields 0f2f/8726/871e/0751. Scope 2 yields 0f2b in place of 0f2f. Arithmetic output equality is no memory consistency test.

- **agx · Constant threadgroup word addressing, training controls** Verified 48 train cases on GPU and all four differential patterns k = (u16le(+6) >> 7) & 63. Training vectors include repeated values. Narrow templates only. No proof of instruction width.

- **agx · Threadgroup held-out field predictions** Verified 48/48 held-out logged executions and exact predictions. One candidate per positive and no matches in 416 arithmetic and synchronization controls. Six-bit window may be part of a wider field.

- **agx · 72 execution-verified address changes** Verified 72/72, changing 64 output words for each broadcast or exactly two for each redirected single writer. All spare words intact. SHA and paths in agx/raw/tgo-swaps.csv. Establishes word selection for these layouts.

- **agx · Wider threadgroup displacement and six-byte transition** Verified 20/20. Low six bits preserved. Reads differ at relative byte 13 for powers ≥64. Writes grow from 316 to 322 bytes and set bit 63 of the window when index exceeds 63. Bit 63 cannot identify load versus store.

- **agx · Split 12-bit constant offset predicted through word 4095** Verified exact full body predictions from the zero-index control on 46+34 cases including 60 new GPU-checked cases. Predict six-byte insertions from the short write form. Untried with dynamic offsets, halfwords, or different registers.

- **agx · 74 wider-address substitutions correct** Verified all 74 changed the intended result and matched the independent donor and CPU model, including word 4095. Window expansion tested through compilation only.

- **agx · AIR controls native duplication and higher GPU cost** Verified all 16 loopref bodies equal original. Disabling unrolling matches tg prefixes to static AIR in all 16. Changes 10/16 from factors 2,4,8 to one. All exact. Self v0 shrank 878→302 B yet slowed 129→205 µs. HairOnly 1000 suffix interpretation still preliminary.

- **agx · Positive AIR unroll controls with a size tradeoff** Verified 720 dispatches exact. All 32 requested factors recovered from native window ratios. Matching default factors reproduced byte identity. Chain 2× saved 10.37%, force 2× 8.93%, diamond 16× regressed 11.47%. SCC absolute times shifted, paired comparisons only. MatMul first pass stopped at two backedges.

- **agx · Same unroll choice can reverse under Wave64 lowering** Verified 720 more correct dispatches and all 32 factors. Chain factor two changed from -10.37% with dual slot to +4.36% with single slot. Force factor two -5.31% with single. No universal count rule.

- **agx · MatMul internal loop with llvm.loop.unroll.count** Verified all 12 comparisons equal. Inner factor two 182.33→166.50 µs at K1536, 75.25→69.77 at K520. Inner four 182.13→184.50 and outer hints no meaningful change.

- **agx · MatMul pointer specialization changes the optimum** Verified all 12 equal. K1536 inner four 156.63→148.08 µs. Inner two improved 229.75→205.96 with direct reference also elevated, requiring a repeat. Both stock outer hints produced identical native bodies.

- **agx · Loop order reversals and four-way MatMul replay** Verified six numeric and five stress layouts byte-equal. Non-finite stress exits 2 as expected. K1536 stock-exact 188.60→172.04 µs with inner2 alone, reversed 188.90→173.06. Fully conditional combination 140.38 vs 3778.29 original, 119.23 direct, 119.42 MSL. Same game shader with synthetic inputs. No game frame extrapolation.

- **agx · 330 further cross-target comparisons** Verified byte-identical main for G17g vs G17S and G17S vs runtime archive 330/330 on this input set. No G17g execution. Same archive body cannot establish runtime relocation or specialization.

- **agx · Pressure controls did not explain the 1000 suffix** Verified all 72 CPU comparisons, 648/648 2751 windows ended in 0000. 0c00 seen with constrained WinMac loops, 1000 remains a HairOnly candidate. No suffix semantics inferred.

- **air · Separating device and texture cost from rendezvous** Verified all 39 report pairs equal. Both components matter. K1536 after inner2, dropping only device 173.25→169.63, only texture 172.35→170.02, both 172.02→165.88. Scope2 alone within noise. Reversing the original local test 189.25→182.02. No evidence for non-disjoint resources.

- **air · Audit of extended artifact sets** Verified 327 new MSL probes, 42 AIR variants, 146 donor substitutions, 2,016 loop dispatches and 330 cross-target sets. Overall 480 replay reports, 1,688 mode records, expected edge flags and half4 discrepancies preserved.

- **air · Checkpoint before WinMac lowering** Verified archive and replay evidence summarized in SYNC.md. Scope benefit remains conditional. Inner unroll benefit also exists on unspecialized stock-exact.

- **msc · Pre-barrier and post-barrier access traced in WinMac** Verified private emitter baseline equal to demand.dxil (45,876 B). Eight typed input loads before two barriers use table byte offsets 0 and 64. Four product loads and four stores use 32, all after the loops. Constants use 96. The product is both read and written, so whole-program read/write separation is insufficient.

- **msc · Private WinMac barrier decision compiled** Verified unchanged fallback byte-identical to demand.dxil. Specialization selected original s_barrier sites (18,5) and (20,0) on each of three compiler attempts. Emits 45,876 B in either mode. No global flag or other barriers changed.

- **msc · DXIL mode and MSC lowering isolated** Verified aside from shader hash only two mode operands change in DXIL. Each 11→9 yields exactly the tested local AIR barrier, removing the adjacent atomic fence, plus removal of the unused declaration. No dependence on postprocessing for this rewrite.

- **msc · Conservative typed scope coverage on 770 captures** Verified 730 lack an eligible broad source sync, 36 rejected for resource or ordering constraints. Four static cases, three distinct variants with 14 sites total. All 124 Resolve and seven Gather unchanged. Counts are selected cases, no real dispatch estimate.

- **msc · Binding-guarded DXIL replay** Verified valid disjoint segments 1,2,3,6 selected the narrower pipeline and all five injections selected the original state. All numerical outputs exact, nonfinite stress retains upstream exit 2. K1536 189.50→182.13 µs. Disabled variant equals original demand AGX. Enabled 11,926 B differs in hash from postprocessing stock-exact.

- **msc · Same-input AIR and WinMac scope candidates converge** Verified 11,926 bytes identical for the same tagged starting point. Exactly 2,561 differing bytes against stock-exact-local, consistent with its distinct repair path. 128,000 three-block graph comparisons with independent transitive closure and explicit program-order and loop-carried tests passed. Graph tests concern reachability only.

- **msc · Two further scope-eligible archive pairs** Verified both 4×64×1, SIMD32, 2,048 B threadgroup memory and all 6 sites each changed. Main 7,410→7,302 and 8,268→8,160 B. No performance or app correctness result for these two.

- **msc · Checkpoint before broader loop and RT work** Verified saved outputs, forced fallback, all 14 barrier operands and three archived pairs. High-value next step is a shape-based AIR loop hint with no memory assumptions, then RT traversal origin tests.

- **air · Inner-loop eligibility before a general selector** Source. Optimized MatMul has two induction variables in a single-block loop. A +2 recurrence hits 16 in eight iterations, well before the 16,384 watchdog. HairOnly has a barrier and ballot in a superficially similar loop. An unrestricted metadata policy would mix these.

- **air · Fixed-trip LDS/FMA hint recognizer and full profile emission** Verified the accepted loop has eight trips, 32 LDS loads and 64 FMA calls. Two generated metallibs byte-identical to the hand-selected stock-exact and conditional inner2. Untouched software and HairOnly forms rejected. Emitted 127 additional rooted DXIL modules for 131 total hot hashes.

- **air · Adverse loop controls** Verified 22 text-only rejections, three other trip counts, idempotence and SSA renaming, plus both exact MTLB matches. The loop hint never edits the controlling conditional or existing trip guard. No external production contracts assumed.

- **air · Unroll selection on tagged WinMac and 131 RT hashes** Verified 127 extra typed conversions and 604 recognized self-loops on 124 of 131 hot hashes. Zero qualify. All 17 MatMul checks bit-identical. Tagged reduction K1536 189.46→173.13 µs. Combined 273.50→238.56 under an elevated reference clock regime. Narrow message means candidate permitted in this tool, not a scope rewrite in tileTagged.

- **rt · Checkpoint before classifying mask traversal** Source. In the first 9a6e loop the original load result only feeds the two union reductions. A first-lane call and bit-index loop follow. Prior work found descriptor indices tied to the chosen bit in a different loop. These are separate reasons to check lane-local eligibility.

- **rt · All 131 archived and HLSL controls converted** Verified 124 Resolve 32×1×1 and 7 Gather 8×4×1. No dispatch of game-derived shaders. All seven synthetic HLSL modes compiled. AIR unpacks heap offsets 0,24,48. Prior study compiled but did not execute the HLSL controls.

- **rt · MSC mask controls executed including a counterexample** Verified repeat stability and guard words. Preliminary sparse case 2 HLSL union 169→39 µs lane traversal, byte-identical where ownership is tested. Without an ownership test, a differing lane answer is observable. MSL and translated results need cross-precision checking.

- **rt · Reverse order, full CPU model and missing ownership test** Verified 13×9 outputs stable in both orders. Four AIR candidates match corresponding HLSL mains byte-for-byte. Worst double-reference scaled error 7.70e-7. Without the predicate replacing union changes 901120/1179648 words. Guarded sparse two-bit MSC 169.00→38.60 and 168.76→38.72 µs. Dense random regressed 239.13→252.04.

- **rt · Mask traversal screen finds 85 narrow candidates** Verified 451 Resolve and 3 Gather live broadcast traversals plus 3 direct ctz uses, one dead OR per live. Of 454 DXIL loops, 279 lack the tested predicate, 69 reach uniform-flag handles and 21 more have collectives, leaving 85 candidates in 53 Resolve hashes. The ten handles at 9a6e %45751 agree with earlier work. Screening alone proves no rewrite.

- **rt · Profile and negative controls audited** Verified 393 hashes plus matched per-stage counts for 454 mask loops and the same candidate multiplicity per hash. All seven Gather shaders excluded at this point.

- **rt · Negative result in CFG completeness** Verified initial traversal covered branch predecessors only and missed switch edges in the AIR. Screened counts require rechecking. Direct SSA operand uses still apply.

- **rt · Rechecked 280,636 unique CFG edges against emitted predecessors** Verified 194,597 printed labels in 262 modules, 423 switches and all 280,636 predecessor edges exact. Corrected 175 per-IR loop sizes and 41 collective counts. The 85 candidates and all exclusion buckets remained the same.

- **rt · Recovered split and combined update forms** Verified all 85 have three externally visible phi values and one of two update forms, 84 split and one combined. Recovered 21 blocks for the last 9a6e loop with switch edges. No eligibility decision based on shape alone.

- **rt · All 85 candidate bodies contain an internal cycle** Verified 85/85 decline an acyclic-only policy. The last 9a6e traversal includes a nested arithmetic self-loop at %53749. Need a finite-trip argument rather than simply permitting cycles.

- **rt · Bounded inner-loop recognizer admits 84** Verified structural check admitted 84 of 85 and rejected one unrecognized inner loop. Does not prove runtime inputs immutable. No changes to original libraries.

- **rt · Verified opposite nested termination form** Verified 85 structural matches on this subset. Bounds only. Need independent positive and negative proof tests. No dispatch claim.

- **rt · Exact-shape proof exercised on GPU** Verified 234 saved output and guard sets equal to the separately compiled HLSL pass1. Synthetic split + nested case 2 172.39→39.49 and 172.55→39.53 µs. Dense case 4 239.10→255.92 and 240.09→254.20. Removing just the broadcast has a smaller effect.

- **rt · Adverse mask rule tests** Verified 70/70 refused with unchanged text. Both hint modes on all four fixtures were idempotent. These tests do not prove every defined shader or resource binding.

- **rt · AIR mask recognizer across the full profile** Verified new libraries assembled and all required counts and CFG conditions met. Rejected modules retain originals. Profile variants are archive-only.

- **rt · Remaining assumptions on account of reconvergence and resource data** Verified 38–70 static load sites per candidate and two or three outside pointers, all defined in the entry block. Every case can return to the traversal and reach five texture write sites. 32 can reach quad operations. This is conservative reachability including reentry. Neither immutability nor downstream mask behavior is established.

- **rt · 106 strict profile alternatives created** Verified all 106 strict archive loads and SIMD32 widths. Broadcast removal median main delta −42 bytes with 12 larger, lane median −46 with 15 larger, range −750 to +1474. No full shader timing. A 9a6e loop boundary has 13 external values and all 70 address expressions are structurally recoverable.

- **rt · Pass-through ownership and low-bit clear ablation** Verified 180 buffers match. Preliminary, 01 dense union 239.54/240.10 µs, lane 255.73/255.10, both edits 244.10/244.77. Up to two bits 172.35/172.41 to 38.86/38.70. Dense still loses. This fixture cannot predict a real loop.

- **rt · Profile and fixture audit** Verified the same 85 matches, 106 edited PSOs and no additional accepted sites. No profile dispatch.

- **rt · Prove buffer ranges for isolated Resolve loop** Verified 18,169 addresses for 70 load instructions within three synthetic regions. Bytes 0..126863, 0..8191 and 1804..1807. First group must clear bits 0..7 to keep the negative displacement in bounds. No claim about actual game bindings.

- **rt · Build a bounded AIR slice** Verified 2,401 normalized source and printed AIR lines match through the original outer increment and comparison. 27 labeled blocks and 43 distinct edges in wrapper. Seven libraries assembled including a deliberately wrong ownership control. Synthetic inputs replace upstream values.

- **rt · Slice probe uncovers a second ownership path** Verified 84 outputs equal variant-for-variant with passing canaries, including the intended negative control wrong. Scattered dense had 1,536 nonzero components. The control only removed the branch and nine other predicate uses remain. It is inconclusive. Timings are a single sample only.

- **rt · Retained Resolve arithmetic changes the density tradeoff** Verified 192 saved outputs including guards agree bitwise. Making the owner predicate always true on the union changes 335,146 words across both orders. Preliminary forward two-bit 540.06 to 129.00 µs on lanes, dense 610.54 to 1178.33, adaptive 128.08 and 593.88. Fast math, synthetic buffers, 21 blocks only.

- **rt · Independent host traversal for the slice** Verified 5,583,404 record visits. 240,774 of 294,912 payload words bit-exact vs GPU, zero non-finite. Worst abs error / max(1,abs(cpu)) 6.55e-6. Arithmetic IR shared, traversal and math implementation independent. No game correctness claim.

- **rt · Vary switch paths without changing masks** Verified all four paths reached on host (66,078 / 227,514 / 175,871 / 300,836), GPU 192 exact controls, 332,000 changed words on negative, CPU error at most 2.39e-6. Preliminary adaptive two-bit 135 vs 538 µs reverse, dense 603 vs 607. Both tables give 103,592,492 nested iterations on CPU due to float exponent as count.

- **rt · Control nested loop bias** Verified nested counts fall to 990,134 and 10,485,639, all four switch arms reached, 384 accepted output buffers exact, 652,924 changed words for the negative. Worst host error below 2.39e-6. Short reverse sparse union 72.0 vs adaptive 24.7 µs. Dense 132.8 vs 130.8. Lane alone 151.0.

- **rt · Break the twice-longest decision** Verified 288 outputs exact. Preliminary full union with 14 bits and long inner counts loses about 35% under adaptive vs original. With counts 0..3 the same rule saves about 34%. A given mask alone is insufficient to predict cost. First cases have GPU clock effects.

- **rt · Holdout with partial overlap** Verified 288 buffers exact. Preliminary 31-way union of 11-bit masks costs 20% more with twice-longest at mid counts. Capping three-times-longest at eight still costs 10% on 27 of 8. Ratio four misses most wins. Case zero is clock-sensitive.

- **rt · Conservative cap protects dense cases but misses wins** Verified 288 exact outputs. Preliminary reverse 2-bit 538.96 to 135.12 µs for 3× and maximum 4. Dense 605.60 to 605.38. Another sparse distribution 596.10 to 598.02, compared with 427.71 for 2×. Tradeoff unresolved.

- **rt · Slice audit and profile integration** Verified 1,632 matching outputs, 1,320,070 changed words across negative controls, identical archive main for synthetic and rule-generated 2× selection. All 85 sites selected and typed AIR reprinted. Archive job in progress.

- **rt · Retained Resolve loop milestone** Verified strict archive hits in all 53 eligible full programs. Native byte delta −808 to +1,736, median +22, 34 grew. Full RT dispatch remains unavailable. The 1,632 correct slice comparisons use synthetic data.

- **agx · Controlled FP16 conversion regions** Verified all 12,288 lane results and guards across two data sets with normal finite half operands. Preliminary 12-byte windows show stable source, high/low and sign fields in widening. Some narrowing modifiers change region length.

- **agx · Fit conversion windows before displaced tests** Preliminary all training cases fit. No such suffix in stock-exact or scope-dx MatMul, despite AIR narrowing. A lone 42 00 pair also occurs in the old baseline for unrelated reasons. Do not extrapolate a decoder to these bodies.

- **agx · Displaced-output tests match all predicted fields** Verified all 96 displaced layouts as well as 96 unchanged. All 24,576 lane comparisons exact. Raw register-like identifiers depend on prefix and layout. No inference of disassembly from consumption.

- **agx · Strict conversion field substitutions and load-order caveat** Verified 57 substitutions of sign, absolute value, low/high and negate-vs-abs reproduce the donor output. No source-only pair met the condition. Separate scalar loads moved when their use order changed. Standalone direct low-to-high also changes a buffer read.

- **agx · Vector loads isolate an operand** Verified 128 more kernels × two inputs. None matched the scalar-only templates, but all four components stayed live. Preliminary source field p1 bit 1 / p3 bit 4 or p5 bit 6 with no extraneous changes in initial examples.

- **agx · Exact vector-component substitutions** Verified 96 of 96 predicated component changes under strict archive hits, with 32 unmodified cases. The source is p1 bit 1 plus p3 bit 4 or p5 bit 6 in the modified form. Logical component identity requires this vector prefix. See agx/raw/cv-vec-edits.csv.

- **agx · Exceptional conversion inputs** Verified all 4,800 numeric lane results and every extra guard or echo. 288 narrow NaNs canonicalized to 7e00, 1,056 extended or round-trip NaNs to 7fc00000. This is a bounded set of Metal source contexts on this device.

- **agx · A rounding selector in compact half FMA** Verified 45 explicit controls. All 576 lanes of the plain half multiply-plus-add differed from separate rounding and matched fused. Every plain expression and explicit half FMA share the same native body. Converted inputs differ between native half and packed by byte +94, 10 vs 11. Raw low/high give different lengths.

- **agx · Disabling contraction resolves ordinary half expression** Verified all 576 lanes now agree with the separate-rounding answer and differ from fused. Each archived main grew four bytes. The earlier MTLMathModeSafe alone did not preserve these intermediates.

- **agx · Boundary on the rounding selector** Verified all 48 pairs had 64 distinct results each. Ten pairs reduced to a single-bit change at the start of a 4 or 8 byte FP16 region. Strict archive substitution gave the packed answer in every lane. The other 38 change lengths, source order or other fields.

- **agx · Confirm contraction at the AIR stage** Verified native half FMA contains air.fma.f16 and packed uses air.fma.f32 then fptrunc. Plain arithmetic already contains llvm.fmuladd.f16. Pragma-off contains fmul followed by fadd. The opportunity for contraction predates the AGX backend.

- **agx · Map 64 MatMul AIR FMAs with precision changes** Verified the control matches stock-exact byte for byte. Full replacement changed 11,962 to 11,942 bytes. Single sites 0/17/63 changed thousands of aligned byte positions, even at unchanged length for 63. Cannot attribute the arithmetic through a single local difference.

- **agx · A working localization method in optimized MatMul** Verified five individual addend markers flip just bit 4 of one byte each. All addends flip 64 bytes, no length change. Single product markers at the same sites add two bytes, consistent with the longer compact form. This identifies anchors independent of a whole-function decoder.

- **agx · All 64 MatMul addend positions found** Verified 64 distinct single-bit addend changes, matching the combined offsets. Sixty-three product markers grew two bytes, changing 81/C1 to 82/C2 at that offset and inserting 02 00 four bytes later. Site 2 already has 83, with one bit changed at +4. Candidate filter gives 64 unique hits in this main.

- **agx · PR58 sign marker sanity case** Verified baseline and both independent paths agree. The combined AIR addend change inverts all 4,096 elements on the four cases with guards intact. The runner reports an expected mismatch. Archive main matches the separate pipeline study.

- **agx · Recover AIR index from tile and K coordinates** Verified each K pair maps 4,096 elements to 16 sites with exactly 256 uses per site. Recovered index (pair mod 2) + 2*(column mod 4) + 8*(row mod 4) + 32*floor(pair/2). Other 19 controls complete, awaiting end-to-end audit.

- **agx · Held-out replay and native reconstruction** Verified 100 whole replay checks, including all guards, unchanged translated/Metal/direct path answers and the deliberately different controls. 64 sites each have 256 mapped uses per 64×8×64 dispatch. The tie fixture changes exactly from 3076 to 3074 at the targeted coordinates.

- **agx · Generalization to unseen tiles and K segments** Verified all 25 PR58 replays bit for bit under the earlier formula, including the two-segment tail and partial 64×64 tiles. Same native main as the smaller replay.

- **agx · Native attribution milestone** Verified 153 conversion substitutions, ten new rounding substitutions, the contraction control and 125 numerical MatMul attribution replays. New local anchors are specific to the tested pipeline.

- **msc · Locate packed MatMul operations in decoded input** Verified 555 decoded GFX10 instructions, 64 VGPRs, Wave64 and 32 v_pk_fma_f16 each producing a low and high half under zero sign modifiers. The initial contiguous-code assumption failed. native.rs inflates the embedded payload. PC means offset in the unpacked shader.

- **msc · Marker survives from GFX10 through native code** Verified unmarked DXIL and archived main match demand. Six individual markers at the RDNA2 level produce the same single-bit offsets as AIR edits. All, six bit groups and the held-out subset give exactly as many changed bytes as tagged signs. DXIL fsub from negative zero becomes AIR fneg.

- **msc · Complete GFX10 to native attribution** Verified all 73 inputs across 32 decoded packed FMAs and 64 individual halves. Every DXIL and AIR function body normalizes exactly, the extracted marker set always equals the source mask, and every native byte is predicted. The tagged build and stock-exact differ at 2,561 positions starting at 8,238, after all 64 markers.

- **msc · Source-level marker replay** Verified 60 more full replays with the predicted sign changes and guards. Each independently archived body matched the corresponding non-replay compilation. The unmarked tagged shader, MSL, direct AIR and CPU expected buffers agree.

- **agx · Sign signatures across alternative MatMul builds** Verified all six non-unrolled builds flip 64 bits exactly. The strict low nibble 1 test localized all 64 on four optimized builds but none on original or signed, whose low nibble is 9. Two sites escaped even the broad test in original. All four unrolled changes shifted length by 16 or 20 bytes, requiring independent singles.

- **agx · Evaluate replication with independent sign changes** Verified 58 of 64 unrolled controls yielded exactly two 0x10 sign differences. Five gained four bytes and one changed a 0x10 bit and a 0x40 bit. In the non-unrolled versions byte 0 low nibble 1 vs 9 separates narrowed and still-observable FP32 results. The adjusted filter misses several unrolled markers.

- **agx · A displacement model from the five four-byte expansions** Verified 19 distinct new MSL kernels on 64 lanes and guards. All 38 predicted PCs land exactly after the repeated header or at the common exit token. The same pattern fits loop1 and the long WinMac matrix. Preliminary branch interpretation pending longer held-outs. No edited branches executed.

- **agx · Nested and long loop hold-outs** Verified 19 more device outputs and 56 additional edges across 10 long and nine nested loops. Forward spans reach 65,196 bytes. Seven backward targets follow the observed 9e60012e0020 variant, the others 9e60000e. No blind assumption of a fixed-length header.

- **agx · Reconcile the full unrolled marker including distance carries** Verified 100/100 synthetic loop edges match exit and header tokens in 41 device-checked kernels. Range −171,172 to +235,898 bytes. In the 13,810 B MatMul main, 122 bit-4 sites, five four-byte expansions and one bit-6 site explain all 128 replicas. Only three branch distances moved in the all-site test.

- **agx · Distance and product controls on 131 complete RT mains and one MatMul** Verified 13 combined addend profiles and 65 product profiles including +126 B fit the entire predicted layouts. All 240 one-bit corruptions rejected. All 43,628 candidates in 124 Resolve and 7 Gather archives land in range beside the target markers. Corroboration only. No proof of branch conditions, all edges, timing or post-link bytes.

- **agx · Cross-stage and distance analysis saved** Verified the original marker maps, 60 RDNA-sign replays and unrolled carry controls from disk. The 65,894 B inner distance becomes 18,226 B on signed, 3,232 B on use analysis and 5,104 B for two iterations after hinting. This is localization only.

- **replay · Join actual dimensions and the three current compiler inputs** Verified 902 records across 24 frames for 2,592 dispatches. Four wide shapes, 32 R16 shapes with N=3 and 32 small RGBA shapes. All three IDs retain 16/208 repairs. The scope-emitter output equals tagged in both 8×8 variants. These 68 combinations describe dimensions only.

- **replay · Three compiler paths reach the two smaller layouts** Verified six new rooted inputs passed DXC and MSC. Both AIR rewrites remove 192/208. The earlier 16×16 profiles reproduced exactly. Both 8×8 variants have nine mode-9 barriers instead of two mode-11 barriers and the loop selector correctly refuses the inner barrier. Source supports an implicit split-wave LDS origin. Neither smaller shader contains a source s_barrier detected by the scope pass.

- **replay · Five-way hardware pilot with captured dimensions** Verified 15 stock/signed/tagged/AIR/MSL outputs at one size per ID with zero guard or stock differences. Strict archive hits with 16/4/4 KiB. Preliminary medians at 200×128×128 are 336/91/20/16/10 µs, at 53×32×3 are 90/34/15/15/7 and at 53×32×32 are 84/27/8/9/5. Seven rotated trials, 32 serial calls. Counter sampling at dispatch boundary unsupported.

- **direct · Direct AIR reaches all three matrix contracts** Verified all 108 cases matched stock bitwise and kept guards. Host differs on 247,320 NaNs including all variants. Preliminary nine rotated medians in µs at M200, M53 scalar, M53 vector are 8.15/2.50/2.95 direct vs 15.95/15.24/7.82 tagged and 10.23/6.41/5.16 MSL. Direct uses raw pointers, no shared memory, no overlap, N=3 specialization, K divisible by 4 and nonempty slice.

- **replay · Matched six paths on the full recorded distribution** Verified 816 saved full-buffer checks, 1,175,100 output halves, host and GPU bitwise equal, guards intact. Seven trials × 32 serial dispatches per timing. Preliminary 2,592-count weighted sums in ms shared/separate are stock 352.68/344.82, signed 109.65/107.00, tagged 33.15/32.20, stock AIR 33.34/32.06, heap Metal 17.91/17.64, raw direct AIR 9.84/9.67. These are synthetic estimates. R16 now accounts for roughly half of the tagged cost.

- **direct · Select two end-to-end binding controls** Source observation only. The other measured independent variant needs rebinding. Direct AIR using the existing descriptor table can distinguish argument indirection from typed texture access for these layouts.

- **direct · Hand-authored AIR reads the live replay heap and texture views** Verified 126 output checks including 288,540 host-only NaN encoding differences. Every candidate matches the translated baseline. Preliminary raw / heap pointer / heap texture / heap texture with per-read fence µs at M200 are 8.15 / 8.26 / 10.37 / 52.96 and M53 R16 are 2.47 / 2.58 / 4.45 / 44.16. Extra indirection is cheap here. These kernels have immutable input ranges, single-owner C and serialized dispatches.

- **direct · Matched direct heap results on every retained shape** Verified 544 more checks with 783,400 output halves and no guard or host differences. Count-weighted sum across all 24 samples in ms shared/separate 346.93/344.85 stock, 10.00/9.91 heap pointer, 14.67/14.58 heap texture and 92.92/93.57 texture with a fence per read. Timing preliminary. The bindings match the three captured layouts, with additional assumptions about formats, K, N and disjoint regions.

- **replay · Reproducible per-layout and frequency-weighted comparison** Verified 1,958,500 half values over the complete sweeps, no differences. Archive sizes and candidate spans saved in replay/raw/shapes/regions.csv. The three-column path contains 72 texture reads with a fence each. A further opportunity beyond the proven arithmetic change.

- **air · Separate input fences and output fences in translated AIR** Verified 336 whole-buffer checks and guards against stock. Preliminary R16 M115 tagged 15.10/15.09 µs, without input fences 10.08/10.13, without C fences 13.28/13.21 and without any 8.37/8.36. M53 forward suffered a common slowdown including the identity control. Removing input fences had smaller gains on RGBA. These tests alone do not authorize unguarded deletion.

- **msc · Qualify read-only typed handles before DXIL** Verified disabled profile reproduces all tagged DXIL files. The three SRV variants pass DXC and MSC. Two resource annotations change 4106→10 per shader. Read and write call counts stay fixed. Texture fences drop from 12/72/12 to 4/16/4. MSC also changes the final input-read argument 3→0. This differs from fence deletion alone.

- **msc · Input-only SRVs reproduce the measured benefit before MSC** Verified 432 additional controls, matching stock including NaNs. Changing 3 to 0 leaves all three mains identical. DXIL SRV and switchover by AIR match the entire R16 main and differ at eight positions on each vector case. Preliminary M53 R16 14.92→10.04 and 14.80→10.01 µs. The 16×16 case at M200 is 15.88→14.86 and 15.88→14.84. Conditional on descriptor validity and disjointness.

- **msc · Reach of the narrow typed-load proof** Verified 13/770 final DXIL changes. 734 layouts refused, 16 eligible, 20 rejected for other reasons. Matrix ID0 is in the panel. IDs 1 and 2 are additional fixtures. No changes on 124 Resolve or seven Gather inputs. Static reach only.

- **msc · Archive each changed non-matrix pair** Verified 12 more strict pipeline pairs, no dispatch. Width, group memory and 126 read/74 write call counts unchanged. Input fences fall 126→19. All 12 mains changed, aggregate 60,486→56,616 bytes. No timing or numerical evidence for those 12.

- **replay · Reject unsafe texture and allocation combinations at binding time** Verified 189 GPU outputs and guards. The SRV option was selected 27 times, the tagged UAV fallback 36 times including 9 actual overlap cases. Rejected 297 synthetic record corruptions without dispatching them. Conservative fallback rejects even safe ranges within one allocation. Limited to this controlled runner.

- **msc · Typed SRV milestone recorded** Verified the aggregate case with a narrow compile-time proof and a separate conservative binding test. Full shader measurements require valid synthetic replay bindings. No runtime change.

- **msc · Trace split-wave decisions in the source CFG** Verified both smaller kernels use the normal split_wave_barriers plan, group 64 Wave64 and 1,024 shared words, no lockstep plan. One barrier precedes the first write pair, seven sit at block ends before divergent paths and the ninth precedes a read inside a self-loop. ID0 has zero implicit sites. Source: barriers.rs conservatively orders extra writes before divergent successors.

- **air · Exhaustive address and path model for one 8×8 tile** Verified for each layout all modeled paths encounter the same 16 store sites in order and never enter midway. Every one of 1,024 shared words has exactly one writer and eight readers. The source CFG confirms no intervening LDS read. With contiguous halves 2,048 reads cross the half boundary, so retain the rendezvous before the first read and the one before writes.

- **air · Barrier minimization did not transfer the unroll win** Verified 768 validation buffers and all guards, including three dispatches and special values. Preliminary K32 R16 M53 SRV 10.04→10.11 µs combined. Small RGBA 7.18→6.99 µs. The two-way hint slows both and four-way nearly doubles RGBA time. No generic barrier pass warranted from these results.

- **air · Many-tile and native checks of phase experiments** Verified 1,956 more GPU buffers, no disagreement with stock. The seven deleted sites have matching reductions in the TG prefix count. Inner distances with two-way unroll are 6,178/6,278 versus 3,222/3,232. Preliminary M35 K256 combined 31.52/28.40 µs for R16/RGBA vs 32.76/30.05 SRV. Two-way 32.56/28.84 and four-way 60.17/61.52. Avoid transferring the 16×16 hint.

- **air · Removing all 48 proven LDS checks changes the result** Verified 352 more numerical and guard checks. R16 inner native span 3,222→1,830 B, small RGBA 3,232→1,842. Preliminary M53 R16 10.08→7.84 µs and RGBA 7.02→6.27 without touching texture types. Aggregated M53/115 in both orders confirms the gain. This extends the earlier negative 10-of-48 experiment.

- **air · Conservative partial evaluation at fixed group geometry** Verified the general recognizer found all 48 on each of three layouts × three compiler stages, idempotent with original barriers retained. Guard values and domain sizes in air/raw/lds-proof.csv. Requires the actual group geometry from the pinned PSO, since max threads alone cannot distinguish dimensions.

- **air · Full range proof on the original shaders** Verified 592 output checks, including repeat and exceptional inputs. Preliminary M200 16×16 tagged 15.99→13.08/15.92→13.09 µs, SRV 14.90→12.07/14.94→12.03. R16 M53 SRV 10.07→8.21/10.11→8.19. A further unroll changes 12.05→11.78/12.07→11.82 for M200.

- **air · Synthetic range and refusal tests** Verified 255 accepts and 420 rejections exactly match the independent unsigned trace. Corrected an initial test expectation for 16×4, where OR of x and 8y reaches 31 and the +1 predicate stays in range. All adversaries pass.

- **air · Device counterexample to total-thread specialization** Verified 4,096/4,096 words on correct PSO shapes. Reusing the 8×8 result with 16×4 produces exactly 512/1,024 wrong words despite identical max group size. Canaries intact.

- **air · Aligned K up to 1,536 with all 48 checks accounted for** Preliminary tagged 189.60→153.13 µs with the range pass plus two-way loop hint, 188.94→139.54 with SRV as well. Narrow barrier 165.10→145.21. Large absolute drift in the pointer run including MSL 168.98 vs 119.73. All finite and differential checks compared separately.

- **air · Control baseline drift and isolate the loop hint** Verified 54 finite and 20 exceptional paired runs. Edge inputs are GPU differential only. Preliminary tagged 188.67→154.44 µs, SRV 175.38→142.58, hint 142.13→140.10. Pointer plus barrier with proof and hint 121.83 vs direct 119.63. The earlier large drift affects both references and candidates.

- **air · Threadgroup proof milestone saved** Verified the geometry counterexample, separate barrier and range evidence, and full PR58 output equality for matched inputs. Preliminary improvement justifies a pre-DXIL pass.

- **msc · Find the original guards in the lowering** Source. Mark only the existing aligned DS check where the dword index is probed against lds_dwords. DXIL already contains local IDs and direct integer operations. No need to infer the program or recognize a shader name.

- **msc · Tagged check elimination before DXIL** Verified disabled output byte-identical on all six profiles, enabled 48/48 each, no other comparisons targeted. The 16×16 case takes 21,843 operand pairs, smaller groups 5,487. Details msc/raw/h*-src*.txt.

- **msc · The six marked modules survive DXC and MSC** Verified DXC translation and MSC conversion of 6/6. Rooted sizes changed by only 232–248 bytes. GPU and general applicability remain separate checks.

- **msc · First source coverage and comparison with AIR** Verified exact proof cardinalities and endpoints at 288/288 matrix sites, same order. 120 modules report marked guards, 81 change DXIL. All 81 revert to their existing hash when disabled. No marked access on Resolve or Gather. 33 inputs have multiple lowering attempts with different counts, so avoid using summed last-attempt counts as final output coverage.

- **msc · Rust transfer produces equivalent matrix results** Verified 1,584 buffers and guards intact. Four of six archive bodies are byte-identical to AIR postprocessing. R16 bodies equal in length but differ. M200 K128 preliminary tagged 15.96→13.11 and SRV 14.89→12.02. M53 K32 R16 SRV 10.30→8.17.

- **msc · 68-shape source and AIR ablation** Verified 1,224 more buffers (1,762,650 halves) matched. Preliminary weighted synthetic sums over 2,592 recorded dispatches in ms. Tagged 32.152/31.929→28.285/28.095, SRV 25.813/25.422→21.909/21.723. AIR and Rust are close in both cases. MSL 17.721/17.489 and direct heap texture 14.875/14.723. No FPS inference.

- **msc · All changed modules through strict archive lookup** Verified 162/162 loads on 81 changed pairs. The last-attempt proof counts agree with the final unsigned DXIL test deltas for every pair, total 3,302, removing 2,220 conditional branches. AIR barrier counts and TG allocation unchanged. 40 final mains identical, 35 smaller, three larger and three different at equal size. Static changes alone would overstate gains.

- **msc · GFX10 guard controls built** Verified Rust translation on 64 and 128 threads. Both retain all unknown or crossing checks and prove that the subtract-four/add-four address is in range, even for local ID zero.

- **msc · Mixed-address GFX10 controls survive execution** Verified 30,720 CPU words over 40 device dispatches including invalid-write suppression, reads outside the allocation returning zero and a 32-bit wrapping address. Checks reduced 11→5 and 10→6. Archived main 486→368 and 418→366 B. No performance claim.

- **msc · Localize redundant proofs to compiler stages** Verified 18 changed DXIL pairs already yield identical typed AIR. Twelve more, including 1,625 proofs in two modules, match after simplifycfg. Ten differ even after that cleanup but reach identical native mains. All 41 changed mains differ at both earlier stages. R16 post and pre variants differ at just two exchanged pairs of halfwords per body, meaning unassigned.

- **msc · Emitter bounds milestone and audit** Verified all retained 770 rows, changed native hashes, 40 controls and 2,808 matrix buffers. Source proof remains a disabled private change. A broader host integration would need a correct exact-geometry cache contract.

- **rt · Select a texture-fed Gather region** Source and static evidence. Five sample_texture_3d calls, 14 constant-offset buffer loads, 14 FMA and 46 exponent masks. The earlier legacy studies tested same-source and finite operands, descriptor reuse and general cleanup. No binding-complete Gather fixture available.

- **rt · Retain all 400 AIR instructions and 3D samples** Verified the typed printer preserved the 400 instructions after SSA renaming. Output captures all 13 distinct floating live-outs, the branch flag and two additional predicates. The new arguments replace upstream control and data. No run yet.

- **rt · CPU oracle and 3D texture fixtures** Verified seven host datasets, 32,768 lanes each. Coherent coordinates visit all 32³ voxels, scattered 20,729, constant one, clamped 289. Both arithmetic branches visited. Five ordinary sets and the subnormal set finite. Nonfinite suite has 54,642 exceptional outputs. Shared host IR tests sampling and intrinsics, not an independent implementation of the original equations.

- **rt · First 3D-sampling device reference and negative controls** Verified all repeats stable, guards intact. Ordinary cases 0–3 and 6 have zero flag errors, max absolute error divided by max(1,|reference|) ≤1.68e−8. Subnormal and nonfinite cases have 4,779 and 1,233 predicate differences. Preliminary large gap between constant and scattered samples with first-run clock drift.

- **rt · Change only host arithmetic to flush denormals** Verified all 688,128 branch flags agree. Subnormal case drops from 9,146 differences to five tiny roundoff differences. Exceptional suite has 39,067 NaN encoding differences and one small finite error, zero finite/nonfinite mismatches. Strong support for FTZ on this isolated path.

- **rt · Compare exponent tests on texture-bearing arithmetic** Verified ordered compares and shifted integer predicate preserve device output bits over all seven fixtures and reversals. Negative controls diverge in the exceptional suite, 985 and 1,463 words. Preliminary FTZ does not help end-to-end here. Reverse medians 12.53→12.47 µs coherent, 38.67→38.67 scattered, 90.22→90.17 trilinear. Initial sets drift. No source pass warranted.

- **rt · Stage comparison for exponent alternatives** Verified the shifted-integer arm and original share a complete archived native body. FTZ is also 1,698 B with a different hash. Dropping checks gives 1,070 B with minor time change and incorrect results.

- **air · Streaming all-bit controls pass a pilot** Verified 16,777,216 input words per path including negative NaNs, strict lookup, no mismatches or canary errors. The four batch types do not establish full coverage yet.

- **air · All binary32 patterns, six strict pipelines** Verified 4,294,967,296 inputs on each of six pipelines. Zero predicate, conversion or canary mismatches. The predicate compares ordered equality with the exponent mask, unsigned shift and ordinary zero controls. The complete GFX10 round-trip uses stock integer, signed, demand, stock AIR rewrite and direct AIR. Widened NaNs canonicalized. Does not authorize raw half substitution.

- **rt · Gather scheduling controls prepared** Verified each map bijective, all group-preserving maps visit complete 32-lane sets. The membership-breaking control is limited to the isolated block without collectives.

- **rt · Separate group and lane address locality** Verified exact device output for 70 arrays. Preliminary coherent case 12.55/12.50→11.13/11.01 µs by group permutation. Scattering lanes across 32 groups costs 29.75/29.71. It has little effect on the constant texel control 4.56→4.40 or already scattered input 38.68→38.64. No simple Morton advantage. No inference on full Gather.

- **rt · Texture result and address substitutions** Verified two new libraries. First read variant was rejected until the existing air.read_texture_3d declaration was reused. Half variant retains sample and explicitly extends its result to FP32. Point variant reads integer coordinates, valid only under controlled size, clamp, coordinate and sampler assumptions.

- **rt · Texture view device results** Verified both modes match the nearest fixtures. Point read under trilinear changes 360,377 words per run despite a small maximum error, 4.80e−5. Half-to-float output unexpectedly matches filtered end results. Reverse medians 12.52→12.49/12.47 µs coherent, 38.69→38.73/38.64 scattered. The only large saving, 90.29→38.55 on filtered point substitution, is invalid.

- **rt · Agreement precedes the arithmetic** Verified nearest exactly. In trilinear filtering, all 524,288 retrieved components match between half and float versions. They differ from 178,764 exact averages, and from 85,324 averages rounded once to nearest half. Largest absolute error 0.000244140625. The integer read still yields nearest samples.

- **rt · Raw filtered results have a tie pattern** Verified all 85,324 deviations from nearest half were equally distant from the exact value and larger in magnitude. All raw float components in both RGBA16Float inputs are half-representable. This grid alone cannot tell the behavior on both signs.

- **rt · Counterexamples to half sampling on wider formats** Verified zero numerical sign reversal errors on all 1,048,576 mirrored components. Nearest wide 491,673 half-vs-float differences, including 81,569 disagreements with host nearest-half conversion. Nearest unorm differs in 520,192 components. No general sample narrowing from this evidence.

- **rt · Six layouts over identical texture footprints** Verified all 84 arrays equal. Preliminary simple group scramble helps row and 4×4×2 patterns, does little or regresses 8×4 (12.20→12.44 µs forward), and helps little on preshuffled rows. Within-group scattering consistently harms these workloads. Large drift and an outlier in the reverse series preclude averaging across runs. No generic schedule proposed.

- **rt · Gather scheduling and texture audit saved** Verified 273 GPU arrays from nine runs and 13 implementations, with negative controls accounted for. Sample format changes and group scrambling are not general improvements.

- **direct · Symbolic module escape before DXIL** Verified — four GFX10 controls and twelve native container variants exported before DXIL. 75–180 live blocks on the three matrix families, 48 fewer comparisons under the bounds proof. No device test yet. Logs direct/raw/module-*.log and direct/artifacts/module/*.ssa.

- **direct · Direct AIR emitted for both host layouts** Verified — 16 AIR libraries packaged from the selected graphs, no MSC or serialized DXIL inputs. Includes load masks, heap records, typed read modes, conditional LDS stores, 9 and 11 synchronization and FP16 legacy expansion. LLVM acceptance alone gives no GPU conclusion.

- **direct · First shared-memory GPU matches without MSC** Verified — direct/raw/module-controls.csv. 30,720 words and 40 sentinels match the CPU and prior MSC, all four mains differ. Bounds 64 threads 474→356 bytes, 128 threads 416→354. No performance inference. Twelve cleaned matrix libraries also LLVM verified.

- **direct · Retained matrix shaders execute via the symbolic backend** Verified — 45 PSOs, 270 device arrays and 2,470,950 halves exact vs current. Only CPU NaN bits differ under stress. No MSC/direct graph archive pair byte-identical. Preliminary weighted three-shape sums 6.536/6.559 ms tagged MSC/direct, 4.794/4.765 with both optimizations. The bypass works, with no substantial gain yet.

- **direct · 68 layouts show no material MSC bypass gain** Verified — 1,088 arrays, 1,566,800 halves exact CPU and GPU, guards clean. Preliminary — over recorded frequencies tagged MSC 32.472/31.996 vs direct 32.552/32.108 ms. With SRV + bounds 22.003/21.501 vs 21.743/21.603. Cleanup 22.093/21.521. No stable win, hand-designed 14.827/14.652. This is synthetic total work, not frame time.

- **direct · K segments, exceptions and matched archived regions** Verified — direct/raw/ssaLong.csv, ssaEdge.csv, module-region.csv. Four GPU paths bitwise equal in all 11 cases. Six full CPU matches. Five placeholder CPU reports fail as expected, preserved. All 12 SSA/DXIL call inventories agree. 36 different archived mains. Preliminary 143.229/143.625 µs matched MSC/direct backend at K1536, 119.75/119.708 hand MSL/AIR.

- **direct · Controlled typed-view ablations** Verified — 720 device arrays matched, including NaN payloads vs current. Preliminary — five-shape 640-dispatch sum ssaBRC 6.196/6.187 ms, thr 5.859/5.840, thrp 5.567/5.573, thrpf 4.935/4.936. Product fences still cost about 1.8 µs on R16. No general proof of removal yet.

- **direct · View specialization confirms a product-fence lead** Verified — all 612 buffers matched current over 68 layouts. All peer outputs match in six PR58 and five stress runs (expected CPU failure in five). Preliminary ssaBRC 21.583 ms → formatted 20.403 → bounded 19.390 → diagnostic no product fence 16.420. MSL 17.583, tiled AIR 14.708. K1536 142.125→129.042 with bounded reads and retained fences.

- **direct · Split the output proof from data-dependent input loops** Source and inspected graph — all 4/16/4 read-write pairs are in same-block ordered pairs in an acyclic suffix. A conservative analysis may assume every invocation enters it. Unknown live-ins and accesses outside the contract must reject.

- **direct · Exclusive output on the retained dispatch set** Verified — direct/raw/module-owners.csv. All 68 slot-39 cases cover the full expected interval without a duplicate, 10,000 + 4,965 + 13,240 address instances. The 13/37/13 block suffix is independent of the earlier data-dependent branches. Requires immutable parameters, distinct views, and serial segments. No inter-dispatch guarantee.

- **direct · Reject unsafe graphs, find context-dependent library hashes** Verified — direct/raw/owner-negatives.csv has 51/51 refusals. Initial selector stopped on nonidentical regenerated library hash (owner-context-failure.log). Pre-clean AIR was identical. Shared LLVM contexts added suffixes .5, .12, .19 to opaque texture type names.

- **direct · Isolated repeat builds agree** Verified — three cleaned modules match after normalizing the numbered type alone. Six paired encodes give three repeatable library hashes. Dispatch-key include, host source, executable, graph and candidate hashes in direct/artifacts/module/selector.json.

- **direct · GPU selector backed by finite ownership evidence** Verified — 77 accepted and 66 fallback decisions, 429 output arrays bit-identical to current. 1,573 independent rejection probes on local CPU copies. All three normalized-context libraries reproduce the original whole archive mains. Logs direct/raw/owner-guard, owner-dispatch.csv. No on-device corruption, runtime guard or cache costs measured.

- **direct · Live graph and guarded direct backend saved** Verified — retained direct MatMul and finite ownership proof reproducible. Source and laboratory prototype only. No production changes.

- **direct · HairOnly and companion live graphs match DXIL call inventories** Verified — 3,412 baseline HairOnly, 3,298 two-slot and 3,171 non-Hair calls match existing disassemblies. HairOnly requires 27 DX operations including atomics, 2D, 3D and array access, comparison sampling, ballot, reduce, shuffle. PR68/71 uses root word 4 and 5 tables, t255 at byte 32 and a sampler table pointer at byte 40.

- **direct · Lighting subset lowered to AIR** Verified — three libraries LLVM accepted. Barrier counts 349/0/463. All 38 distinct HairOnly and 37 companion AIR intrinsics represented after cleanup. Cleanup removes 422 or 501 arithmetic calls relative to MSC. No execution or timing conclusion from these counts.

- **direct · Direct lighting pipelines accepted** Verified — three strict archive hits with physical width 32 and 1,520/16/1,520 bytes of static group memory. No correctness inference before dispatch.

- **direct · First complete HairOnly direct execution verified** Verified — center byte-for-byte equal, 528 active and allocated, 50,688 shadow response. Initial 390/386 µs high relative to previous runs, 8 samples unsuitable for speed conclusions.

- **direct · Lighting and NoHair pair complete** Verified — 19 paired reports and binary outputs exact, including two responses 50,688 and 42,240, nonempty patterned masks, disabled controls and bounded dispatch. Preliminary full two-slot 583.75→568.90 and 580.56→567.73 µs reversed. Multi 127.13→125.38 and 127.65→125.63. Single-slot full 628.13→603.88. Empty companion 158.46→153.40.

- **direct · Common LLVM cleanup does not explain lighting gain** Verified — 11 paired payloads agree. Preliminary full 581.13→571.23 µs for bypass without extra passes, 580.19→594.19 with cleanup only on MSC, 595.00→567.50 comparing both cleaned. Direct raw→clean 572.08→567.19 full but 125.15→126.63 multi. Smaller AIR was a poor predictor.

- **direct · MSC pass isolation and sampler observations** Verified — six reports equal. MSC places just four sampler loads in AIR. Direct emits 73 before and 42 after standard LLVM passes. Preliminary full identity 580.81→579.79, GVN+DCE 580.96→590.48, instcombine+CFG+DCE 581.56→583.40 µs. No improvement just from shrinking IR.

- **direct · Sampler placement alone gives no clear gain** Verified — 8 pairs with exact multi and full payloads. 42 sampler loads reduce to 4 on eager builds, with comparable times 566–568 µs full and 125.9–126.5 multi. Require immutable valid sampler table and equivariance with the extra binding. No evidence to pursue this alone.

- **direct · SIMD probe caught a missing control path** Verified harness issue — the original source, AIR and native bytes had the identical nondivergent path. Preserved direct/raw/any-missing-branch.csv. Added the explicit early return to the authored kernel.

- **direct · SIMD reduction controls passed** Verified — all live words and inactive sentinels match. Offline MSL emits air.simd_any and air.simd_all vs i64 ballot. Runtime archive bodies were 144 vs 132 and 182 vs 170 bytes. No speed conclusion. Hair uses an i32 ballot, so an actual AIR test is separate.

- **direct · Lighting audit and exchange census** Verified — both 197 ballots feed stores directly. Rerouting direct zero tests would find none here. Same predicate and block accounts for 15 redundant ballots before checking pair shape. Early data from the graph, no performance implication. All 45 matched payloads pass the independent audit.

- **direct · Same-block exchange safety plan** Source — each duplicate uses a distinct two-word scratch array. The uncapped case generally has another WG barrier preceding it. At cap 2 some intervening loads remain between barriers. A barrier may protect another allocation after scratch coloring. No indiscriminate deletion.

- **direct · Duplicate-vote controls** Verified in SSA and LLVM. 15 redundant two-word publications. Keeping all barriers leaves 349. Requiring no intervening shared access or write to coalesce barriers leaves 328 on two-slot and 436 on original. No timing inference.

- **direct · Apple coalesces most empty vote intervals** Verified all ten pairs exact including multi. 197→182 ballots with 349 AIR barriers gave 329 native group windows vs explicit 328 AIR/328 native. Preliminary 566.81→537.15 µs full, 126.50→119.67 multi, explicit removal 567.50→536.81 full. Keeping barriers in AIR saves a proof obligation with near-identical timing.

- **direct · Reverse-order vote result** Verified all 18 comparisons byte-identical. Preliminary reverse full 537.46 vs 567.33 µs and multi 119.46 vs 126.15. Explicit barrier edits vs retained 537.15 vs 537.94 and 119.23 vs 119.71. Keep synchronization in the compiler experiment.

- **msc · Earlier exchange reuse reproduced** Verified disabled emits identical original and two-slot HairOnly DXIL. 13 prior exact exchanges and two uncombined lockstep source pairs. With the upstream halves_fast_first option eight hits remain. No hardware claim for these new paths yet.

- **msc · MSC passes through both exchange variants** Verified five converted. AIR preserves the 349 or 463 barriers and the 182 ballots for both-source reuse. Fast-first alone produces 197 ballots and 307 barriers, with reuse it produces 189 and 307.

- **msc · Ballot reuse transfers to MSC and fast-first loses** Verified exact on six fixture cases. Preliminary reverse 580.15→558.50 µs with two slots, stock 630.63→590.92 µs. First full pair elevated for both. Existing fast-first with two slots 580→593.90 even at 307 barriers. With reuse 575.17 vs 557.85 without fast-first. Chosen direct path still quicker 558.25→537.23.

- **msc · Mask-changing synthetic fixtures assembled** Verified compilation and decode of three targeted programs, one or two private hits each. Both 48 and 128 thread guard controls byte-identical with the switch off or on. These are the walker path. No forced lockstep.

- **msc · Reuse census** Verified 31 DXIL changes, 0 of 124 Resolve and 0 of 7 Gather. 217 private and 12 lockstep hits counted across compilation attempts, not yet verified in final writeouts.

- **msc · Full changing-mask CPU differential** Verified all 108 GPU arrays on three workloads with 2,048 groups × 64 lanes and 64 changing masks, 393,216 unique reference positions. No errors. Preliminary 734→443 µs for two first reads and count, 428→348 µs one, prefix 733→443. Paired archive grew 1,432→1,770 bytes. An example of a faster larger shader.

- **msc · Archive outcomes of earlier vote reuse** Verified 142 final ballot removals, DXIL and AIR agree, zero changes in group barrier counts. Native bytes differ in 30 pairs, group windows fall in 17 and PSO shared bytes in 22. No corpus dispatch. Branch with a data read of VCC and remote lane 40 selects lockstep naturally, one hit only when enabled.

- **msc · Branch reuse and neutral native result** Verified 36/36 branch arrays (2,048 groups) exact, private-only compiled identically to off. Preliminary branch 265.69→238.06 µs despite larger main. Single identical main removed an already unused ballot(true) in AIR. Of 142 fewer AIR ballots, 141 had SSA users.

- **msc · Vote reuse milestone** Verified all seven single-edge hazards rejected while retaining 14 unaffected sites each. The two independent MSC and direct experiments, synthetic correctness and archive review are saved.

- **direct · Direct RT graph cut and comparison** Verified first six graphs, three per family, have identical root bytes and dx.op multisets to the previous DXIL. Each has eight inline dwords and the formats SRV, six to nine static sampler records. Compute sizes 8×4×1 and 32×1×1.

- **direct · All 131 RT graphs match their stage references** Verified 131/131 roots byte-identical to hot DXIL source layouts and operation multisets identical across all 131. All have 32-byte inline constants, SRV255 space 1 and a variable sampler table. Compile-only constraints remain.

- **direct · RT operation and ABI inventory** Source and static inspection. 112 Resolve graphs use a separate dynamic sampler heap and 124 mark some resource selections nonuniform. 69 have implicit 2D samples and two have implicit 3D. MSC maps 1D sampling to 2D at y=0.5 and includes quad shuffles on implicit samples. Explicit zero-LOD handling alone is insufficient.

- **direct · Image selector, first RT attempt** Verified LLVM and packaged first Gather. Resolve failed before emission at a structured buffer read with a register-valued byte field. The lighting selector accepts only constant fields. Inventory now resolves forward references to metadata constants.

- **direct · Dynamic Resolve addresses and full graph packaging** Verified LLVM modules for six distinct programs including dynamic 3D gradients, atomic minimum and raw/structured dimensions. Four dynamic offset families. One combines the element index times 20 with a masked induction variable bounded by input data. Alignment is proven for accepted fields. In-bounds addressing requires valid runtime data and no overflow.

- **direct · Six strict RT pipelines** Verified strict archive reload on both Gather and four Resolve programs with 32-wide execution, no static shared bytes. Complete AIR signature sets agree per program, 27–48 signatures each. No execution yet.

- **direct · All 131 full RT AIR modules built** Verified all 131 LLVM verifications and library builds. Zero signature additions, omissions or type differences relative to the retained MSC AIR. This equality does not establish operand semantics or equivalent execution.

- **direct · 131 live RT graphs reach strict device pipelines** Verified 124 Resolve and seven Gather full programs, each successfully reloaded with MTLBinaryArchive miss failure enabled. All width 32 with zero static threadgroup memory. No full program dispatch and no GPU speed claims.

- **direct · Paired binding fixture source** Verified synthetic DXIL and directly constructed AIR available. No timings or semantic claims yet. Raw UAV output enabled for this fixture only. The complete RT corpus uses typed UAVs.

- **direct · Complete RT archive and binding controls** Verified matching sample, gather, texture read/write, atomic and SIMD counts across all 131. Direct Resolve uses 16,574 vs 22,375 convert calls. Mains smaller for 121 of 124 Resolve, four of seven Gather larger. All 44,020 candidate direct branches in range. No performance inference.

- **direct · First paired fixture launch blocked in host** Negative. Output volume requested depth 32 with default 2D type. Changed only the synthetic host descriptor to 3D as required and rebuilt.

- **direct · Binding fixture exposes quad-order discrepancy** Verified 768/1,024 lane IDs and 576 firstbit values per case differ for 8×4 with implicit derivatives. Other fields and atomic, typed and 3D results agree across three cases. The MSC layout places physical lanes in 2×2 logical quads. Initial direct selection was linear. All retained implicit programs are 32×1. No retained 8×4 uses dx.op.sample.

- **direct · Quad mapping confirmed in binding probe** Verified corrected mapping gives zero main-word mismatches for two control programs × three sampler cases vs MSC. Row ordering changed 768 2D and 512 3D samples on an unclamped vertical gradient. Input clamp cut this to 256 each. No retained program enters 8×4 implicit rule.

- **direct · Independent binding oracle and interpolation** Verified all fields on 24 runs after modeling positive half-texture interpolation with ties away, including precise prediction of negative layout differences. Unrounded CPU mismatched 640 implicit samples per linear run. Examples 640.75→641, 896.625→896.5, 897.25→897.5. No such differences for nearest.

- **direct · Quad scope controls** Verified all 12 new runs exact, including reported physical lane, numeric probe values, sample levels and guards. The 32×1 implicit and 8×4 explicit-only cases both require row order on this device with this toolchain.

- **direct · Four paths agree on all RT binding controls** Verified all 48 outputs × 41,984 words agree with the independent CPU model and MSC plus guards. Native sizes are retained. These single-dispatch validations are too short for speed evidence. The probes use hand-constructed WinMac SSA, not recovered RT program inputs.

- **direct · Deterministic four-path controls** Verified identical SSA, layout and DXIL on re-emission for four programs. All four cleanup variants have identical native main hashes to the corresponding MSC program. Single-run costs are retained as diagnostics only.

- **direct · Full RT backend and quad probe milestone** Verified material saved for all 131 strict pipeline reloads and 84 controlled runs. Direct selection remains experimental.

- **air · Single-pass widening attribution** Verified 309 MSC → 235 early-CSE in 9a6e, the same as the retained longer cleanup and direct 309 → 235. A single pass suffices on the anchor. No timing result.

- **air · Widening from 131 graphs to AIR** Verified IR only. Resolve has 22,376 widenings each in SSA, DXIL and unoptimized direct, 22,375 in MSC, 16,574 cleaned direct. Early CSE on MSC yields 16,548, matching cleaned direct individually for 114/124, changing 12,031 loads and 174 fma calls as well. Local matching alone saves 4,314 with 49 half literal calls intentionally excluded. Gather stays 48. The prior isolated Resolve loop has 18 duplicate widenings of 46.

- **air · Isolated Resolve reduction disappears at final compile** Verified negative. Widenings 46 original, 28 after local commoning, 24 after early-CSE and 24 after the combined pipeline. All five produce the exact same 8,636 archived bytes. 240 saved arrays match including both orders and old reference. No machine-code basis for optimizing this loop this way. See rt/raw/cv-{mix,short}.csv.

- **air · Start full widening archive panel** Preliminary. First 24/372 PSOs succeeded. The loop had identical archive mains and median paired changes under one percent. No general speed finding.

- **rt · Static Gather descriptor feasibility** Verified graph facts. 776d and 8bbc each have 52 heap slots, 11 raw tables, eight static samplers, one format-driven buffer view choice, ten output textures, six backedges and a single dynamic raw-buffer offset. A bound-checked synthetic fixture now looks feasible. No captured launch arguments are present.

- **rt · Host instruction stream and static bounds** Verified on graph. Both 232-block programs have 209 raw loads, highest exclusive end 3,412 within each planned 32 KiB slot. Exactly 17 image reads by coordinate and 12 image writes require dynamic checks. Stream includes 9,425 operations after static handle resolution. No GPU or arithmetic result yet.

- **rt · Draft bounded host data for the two Gather variants** Source only. Inputs are not yet approved by the host run. Stream files and static checks are retained. Full widening archive job completed 372/372.

- **air · All 124 Resolve widening controls preserve archived native bodies** Verified. Every text-only and isolated reuse main is identical to its original. Early-CSE changes only a5dc by −12 bytes. Zero exact native synthetic conversion probe forms applied, so no native conversion count is implied. The direct −521,584 aggregate bytes need other explanations.

- **rt · First CPU traversal of both Gather paths** Verified host pilot on 776d. One 8×4 group visited 22/232 or 55/232 blocks with zero bad operations, equal wave-first arguments, 68 maximum loop visits, all ten outputs, 136 volume writes per volume. The interpreter still needs validation against the GPU. It does not represent every path.

- **rt · Scale CPU traversal to all 1,024 tiles** Verified host only. 44,558,302 or 132,366,212 lane operations in each program. Each 2D target received 32,768 writes. Each volume received 242,760. Zero checked address, numeric conversion, conflicting owner or first-lane disagreements. All outputs finite but mostly simple. 55 blocks of 232 is limited coverage.

- **rt · Adverse binding controls** Verified. All four controls rejected before GPU use, including 7,072 conflicting owner checks for the equal-extrema probe and a single invalid conversion for the NaN. See rt/raw/whole/reject*.txt.

- **rt · First whole unmodified Gather execution on synthetic resources** Verified. All ten texture byte arrays of stock MSC, early-CSE and direct AIR matched the independent WinMac SSA interpreter exactly, including untouched areas. MSC and direct archive hashes match the preexisting PSOs. Only 22/232 blocks on the CPU path. No captured input or timing claim. See rt/raw/whole/tiny0.

- **rt · Active one-group control** Verified. Host visits 55 blocks and reads additional sampled images. All 12,714,496 bytes per GPU build match the host on this single-group test. These include many untouched output bytes.

- **rt · All tiles for two whole Gather programs, three builds** Verified on bounded synthetic data. 240 saved surfaces (8 panels × 3 builds × 10) match the host byte for byte, including all guard regions. All 240 dispatches including initial controls match each respective first result. Preliminary times noisy due to CPU resets between commands. Even identical native code varies by over 20%. These timings are unfit for ranking.

- **rt · Reject initial timestamp scale** Verified negative. Output bytes still match. Device reports only timestamp. The first host implementation multiplied an already-nanosecond CPU sample by the Mach ratio 125/3, giving impossible reported us values. Do not use the us column of time-pilot1. Its raw clock pairs agree exactly, and enclosing Mach duration is 16.7 ms. GPU duration 15.703 ms.

- **rt · Clock calibration corrected, per-pass timing still noisy** Verified. CPU and GPU timestamp pair deltas 27,514,459, Mach wall 27.516 ms, command buffer 26.550 ms. Resolved intervals are in ns here, while queryTimestampFrequency reports 24 MHz. Early-CSE and original bodies identical but medians 161 vs 203 µs during per-iteration allocations and blits. Noise prevents a ranking.

- **rt · Reject overlapping stage timestamps** Verified negative. Separate outputs per variant allowed GPU scheduling of independent passes to overlap or reorder. Even despite all eight copies of every output matching the CPU for all three builds, these timing comparisons cannot rank the variants.

- **rt · Ordered stage panel on whole 776d** Verified. Zero overlaps in either set of 39 timed encoders. Sample intervals sum to 45.0 of 72.0 and 46.7 of 74.5 ms. Eight copies of each final output agree with the CPU for all three. Preliminary per-dispatch medians 142/151 µs MSC, 138/142 identical early, 150/152 direct. No speed gain established.

- **rt · Independent whole replay and timing audit** Verified. Both full graphs and profiles exactly match CPU and MSC in eight serial and eight original panels. Each serial final readback also compared the eight copies. All timed intervals disjoint. Preliminary active-path medians original 142–151 µs vs direct 150–153. Paired identical-body differences span −9.2% to +7.2%. No direct advantage.

- **rt · Controlled branch toggles on CPU** Verified. Offsets 992, 1000 and 2848 in slot 117 plus slot 291 byte 60 increase blocks 55→70. No increased output variety. Initial reporting code tried to index owner metadata on read-only images after traversal. Fixed by skipping slots with no writes. Initial diagnostics in search-pilot-failed.jsonl.

- **rt · Reject uniform and random raw table failures** Verified on host. 68 controls passed, 79 reported problems. 111 blocks reached across valid profiles. Uniform float injection produces unsuitable volume dimensions and negative log inputs. One rejected seed had 144 blocks and 331 summed distinct nonzero channel words. No rejected fixture dispatched.

- **rt · Recover finite sampled coordinates** Verified host. 76 of 76 one-group profiles passed bounds, uniform first-lane and finite output checks. Seed 13 visits 144 blocks. Seed 7 with toggles 3 has 99 distinct nonzero words in slot 287 across the 32 lanes. No timing or device results yet.

- **rt · A one-group pass does not establish grid safety** Verified negative. Five of six have an image bound or nonfinite sampled coordinate on the full grid. Group 24 of seed 13 reaches x=64 on the 64-wide slot 278. Seed 7 reaches a nonfinite 1D sample at group 193. Uniform 0.25 with corrected extents passes 116 blocks, >339 million executed host lane instructions.

- **rt · Six full-grid seed controls pass** Verified CPU. Six pass. Seed 7 with change 3 and signed origin −16 reaches 135 blocks, 435,473,261 lane operations and 189,354 summed distinct nonzero output words. The −4 variant fails at group 710. No hardware speed result.

- **rt · Select stress data** Verified host. Seed 13 reaches group 709 before a −16 failure, passes all groups at −32. Seed 7 passes with and without the branch changes at −16. Profiles 1,7,13 now combine different arithmetic, data variance and coverage.

- **rt · Freeze deterministic stress cases** Verified. All eight runs exact search step counts and no rejected access, invalid numeric conversion or lane disagreement. Max 135 visited blocks and 435,473,261 steps. See rt/raw/whole/*-frozen*.txt.

- **rt · Full Gather stress pilots** Verified device. All four stress pilots agree bitwise across all ten textures on the three independently built device paths. CPU and device differ numerically on some images. Differences over 1e−4 scaled absolute error confined to slot 287 in modes 2–4. Worst 0.003703 on mode 4. Original payloads, including untouched regions, preserved.

- **rt · All ten full outputs identical across device paths on four new profiles** Verified device. All 240 saved image surfaces including the comparators agree byte for byte across the three paths. Zero observed finite/nonfinite disagreements. The independent CPU interpreter is not an exact oracle for the new inputs. Errors above 1e−4 only occur in slot 287, up to 1.73911 and 1.898224 for modes 3 and 4 respectively. Do not claim full CPU correctness.

- **rt · One-tile value traces preserve output** Verified. Probe outputs all match the original device tile. Reassembled uninstrumented control exactly equals direct library. Mode 4 accumulator 3.4935e−7 host vs 3.5643e−7 GPU leads to projection denominator 0.0010474 vs 0.0016478 and final y 14.734 vs −13.235. Mode 3 shows similar amplification. Final scalar traces alone cannot identify the first faulty operation.

- **rt · Per-iteration exp2 in the actual Gather loop** Verified. Iteration presence matches CPU/GPU on all four selected tiles. Among 774 identical exp2 inputs, 353 differ in result by exactly one binary32 step. Observed maximum trip counts 3,3,5,1. Probe outputs match unmodified tile. An association with the slot 287 errors is plausible but unproven.

- **rt · Substitute only 54 measured exponential results** Verified intervention. 54 unique measured inputs map deterministically on four tiles. Mode 4 slot 287 max scaled error drops from 1.898 to 7.45e−9 on all 1,024 workgroups. Mode 3 drops from 1.739 to 0.001639. Modes 2 and 3 still have unseen arguments. 5,496 distinct full grid inputs total.

- **rt · Synthetic V_EXP control through WinMac** Verified. 84-byte GFX10 compute program produced 2,496 bytes of DXIL and a direct body with four Apple fast_exp2 calls via real WinMac range and resource analysis. See rt/artifacts/whole/exp and rt/raw/whole/exp/rust.log. Device checks pending.

- **rt · Independent exponential map explains whole-Gather numerical sensitivity** Verified device. All 1,048,576 outputs in all six variants identical in both orders. Original, direct, air.exp2 with flags and without all have identical 122-byte archive mains. MSL fast/precise share one 70-byte main. 5,496 observed inputs, 3,384 nearest, 1,974 one below, 136 one above and two two below. All 54 shader observations match. Substituting only these exp2 outputs over 670,848 calls in four host runs reduces slot 287 errors above 1e−4 from 30,679 to one. Median timings 48–52 µs no gain. No captured observation or RDNA2 hardware reference.

- **rt · Stress timing and independent audit** Verified. All stress outputs agree bitwise against the original MSC shader, including the alternate Gather hash. 162/232 blocks reached on host over six profiles. All 300 new timed intervals ordered. Preliminary 776d mode 3 medians MSC 311/332 vs direct 331/320 µs. Near equality within identical-body noise, no demonstrated direct-path win.

- **rt · Gather sensitivity milestone** Verified alongside the source report. The six standalone math runs and ten serial stress panels do not show an optimization. The numerical intervention is useful for validating later experiments.

- **agx · Unary regions for the full exponential control** Verified. 18 compiled forms agreed within 2e−6 scaled and at most two binary32 steps. Fast and precise log/exp pairs have identical mains. Four repeated ten-byte candidates differ only at byte 6 for log2 vs exp2. Square root, reciprocal and precise reciprocal square root produce other layouts. Fields remain unverified.

- **agx · Operand pilot distinguishes live source from folded load** Verified measured data. The single-use bare kernels share the same apparent math window for each of four indices. Saving the vector exposes differences in proposed bytes 1 and 3. High component bit differs between exp/log and rsqrt. Operand interpretation must be restricted to the observed contexts.

- **agx · Mixed exponential controls and reciprocal layout** Verified output, preliminary format. All 67 controls passed. Saved single-result offsets change byte 39, outside the math candidate. Four-lane exp2/log2 varies byte 6 in 10-byte-spaced candidates. Fast reciprocal gives A1 where approximate reciprocal sqrt gives A3. Division under safe flags has a much larger sequence.

- **agx · Execute predicted reciprocal, exponential and operand substitutions** Verified 372 control outputs, predicted and executed 168/168 modifications. All differed from their corresponding source output and matched the independent donor bit for bit. Components 48, scalar ops 64, vector masks 32 and crossed ops 24. Restricted to these layouts. See agx/raw/elementary/{predicted,edits}.csv.

- **agx · Controlled unary cross-target and audit** Verified all 186 G17g offline, G17S offline and M5 Pro archived main triples byte identical. All 168 edits independently replay-audited. Zero raw matches in 115 corpus and 1199 operands bodies. The four-op signature rejects all 40 single-high-bit flips and truncations. Individual signatures do occur in much larger shaders. Source identity is ambiguous when the load is folded.

- **agx · Transport native edits across six synthetic PSOs** Verified 20/20 donor predictions on both offline targets. On M5 Pro six controls and 54 edits under the six original PSOs passed two 1024-word dispatches each, bit-exact to the signed-probe reference. Inputs finite positive with shifted descriptors. See agx/raw/elementary/{donors,paths}.csv and agx/artifacts/elementary/paths/. This establishes edited-region effects, not arbitrary post-link bytes.

- **agx · Map three traced weight operations to native bytes in intact Gather** Verified offline baselines equal archived originals. All six one-site substitutions change only A5→A4 at MSC offsets 39470,39566,39494 or direct 40732,40808,40750. Both schedules put the third site before the second. agx/artifacts/elementary/sites/*/sites.csv. No mutated graph dispatched.

- **agx · All unary differentials in two matched Gather pairs** Verified 4 matched baselines and 148/148 individual exp2/log2 selector-only changes. Four rsqrt→log2 changes affect selector and addressing field. Compile-only. Per-graph sites.csv under agx/artifacts/elementary/sites, log agx/raw/elementary/gather-sites.log.

- **agx · Group attribution with independent checksums** Verified all four Gather maps equal all 148 individual substitutions. Resolve 9a6e MSC offline control differs from runtime at 66 bytes, consistent with prior cross check. Direct offline control exact. Full swap changes 162 selector bytes for 164 AIR calls, but the alternating mask changes length by 58, so rejected. See agx/raw/elementary/codes.log.

- **agx · Bisected four interacting Resolve calls** Verified exact matched controls and 162 selector changes from the joint 164-site swap in both paths. Only branches leading to 44,48,127,128 split to anomalous leaves. Log2 indices 44,127 each perturb direct size by +58 bytes, MSC +40. Exp2 indices 48,128 by +6 and −4 respectively. IDs index only those two call types in AIR order. See segment logs.

- **agx · 162 native sites for 164 Resolve AIR calls on each path** Verified all 28 masks, baseline and every full-body change on both paths. Each distant log2 pair and each exp2 pair changes just one selector, both pairs together change two. The two analogous chains in direct b542 and b1178 read the same pointer. Consistent with shared compiler output, exact merging stage and dynamic savings unknown. See agx/artifacts/elementary/sites/9a6e*/map.csv.

- **agx · Freeze the six-program unary fit and start held-out panel** Verified 472/472 fit sites exact. Preliminary held-out 87df gives 39/43 and zero extras per path. The held run is continuing. Mismatched unmodified controls have no valid score.

- **rt · Census of potential full Resolve replays** Verified all 124 use 32×1×1 groups. 16 have zero typed buffer stores, 69 have no dx.op.atomicBinOp, 52 have no ballot. 37–140 annotated heaps per graph remain dynamic or unresolved under the Gather example. This is a selection heuristic, not a bound.

- **rt · Short Resolve write paths identified** Source. Zero typed buffer stores correlate with much larger graphs and dynamic output descriptors. 9a6e has a fixed output slot, a ballot-controlled entry and a final branch that writes a texture without typed stores. This suggests an earlier safe test before implementing all cases.

- **agx · Resume held-out compiler comparison** Verified negative in agx/raw/elementary/panel-held.log. No existing score was replaced. The 29be pair alone lacks a peer declaration among the 126 remaining cases.

- **rt · Bounded Resolve interpreter front end** Verified bytecode generation for 80 of 1373 blocks. Static slot inventory for this subset resolves 19 resources. CPU and device outputs not yet verified.

- **rt · Whole Resolve 9a6e bounded CPU walk** Verified 37 blocks and 9,363,456 lane operations at 256 groups. Exactly 8192 distinct writes to slot 294 with no alias, bounds or path error. All 110 b0 descriptors evaluate to fixed offsets under the new root. CPU only. See rt/raw/resolve/{trial,pilot256}.txt.

- **agx · Offline held-out results complete** Verified 199 controls matched runtime and cleanly swapped. 56 MSC and one direct archived main missed the offline control, excluded from this score. Retain both files for localization.

- **rt · Intact Resolve dispatch on three compiler paths** Verified one group on the unmodified 9a6e MSC, early CSE and direct programs, each with a repeat. All wrote exactly 32 selected pixels to 0,0,0,1. All 8160 untouched pixels and three archived main bodies matched. This reaches a real ballot but a short output path. rt/raw/resolve/probe and rt/artifacts/resolve/probe.

- **rt · Admission tests for partial and irregular lane masks** Verified 5 full 8192-lane fixtures write 8192,8179,4914,5440,3260 unique pixels. CPU rejected duplicate output, out-of-range typed read and path outside the 81-block whitelist in cases 90,91,92. See rt/raw/resolve/admission.csv. No rejected fixture dispatched.

- **rt · Partial active Resolve execution verified** Verified 15 full-shader and fixture combinations × three dispatches. All output and untouched bits matched CPU and a separate closed-form reference in all paths. Archived mains matched. This tests control and a guarded store. The early exit writes a constant and uses a uniform shuffled value. rt/raw/resolve/masks.log.

- **rt · Nonconstant first-active Resolve fixture** Verified 29985 active lanes in 1280 waves. The first active lane is nonzero in 309 waves. All five CPU trace buffers and output grids are exact. rt/artifacts/resolve/observe, rt/raw/resolve/observe.

- **agx · All 128 held-out unary pairs validated** Verified 22828/23742 changed A4/A5 selectors recognized, zero extras in this joint-swap test. Identical exp and log site totals between the two paths for every held pair. 38/57 unmatched offline controls had equal length. See UNARY.md and agx/raw/elementary/summary.log.

- **rt · Intact Resolve first-active trace** Verified 30 pipeline/grid combinations × two passes. Zero trace, guard or pixel mismatches on the tested dynamic masks. All 20 original and unmodified round-trip archive controls matched. 29985 active lanes per path with nonzero first in 309/1280 waves. Does not resolve the previously observed fixed-mask divergence. rt/raw/resolve/observe/actual.log.

- **rt · Broadcast-first substitution on real Resolve** Verified all 20 masked pipeline tests with repeats. Both observers captured the right source and first value for 29985 lanes each. The uninstrumented archives shortened 144 bytes on MSC and 134 on direct. Does not show a time benefit. No evidence about fixed masks. See rt/raw/resolve/observe/first.log.

- **rt · Initial Resolve timing on the early write** Preliminary six ordered comparisons without overlaps. Replacing the active ballot chain reduced MSC dense 13.19/13.18 to 12.91/12.77 µs and combined mask 20.76/20.81 to 20.50/20.29. Smaller and mixed changes on direct, including regressions on mask 3. Archive shortening overstates reliability of timing. No generic compiler decision.

- **rt · Whole early Resolve milestone** Verified the retained full early-exit Resolve path and completed the held-out unary coverage audit. No timing result extends to typical scene shading.

- **rt · Late placement of constant descriptor loads in 9a6e** Verified 87 MSC and 76 direct load-only moves. With dependencies, delayed 559 instructions including 95 loads and 695 including 82 loads respectively. No device-memory load moved. Initial branch-only CFG rejected due to missing switch cases. See rt/raw/resolve/observe/delay-build2.log.

- **rt · Control failure in named AIR** Verified negative. MSC original 288446 bytes, named no-op 288528 bytes. All outputs passed. Reject attributing the original timing gap to placement. A complete LLVM IR definition renumbering is needed to control for this perturbation.

- **rt · Corrected controls separate address chains and leaf loads** Verified stripped named and plain MSC bitcode identical, and the no-op now reproduces both original archives. All grid snapshots pass. Preliminary, 8 panels with zero overlaps. Delaying loads alone regressed all eight. Delaying chains cut MSC median by 0.56–0.99 µs on 13–21 µs, direct mixed. No timing for the executed post-cut work yet. See rt/raw/resolve/observe/placement.csv and stripped.csv.

- **rt · Deep Resolve host walker reaches dynamic typed data** Verified the baseline early path with the expanded walker. Preliminary deeper path through b84 reads raw slot 300 then rejects missing typed slot 302 at v2199. CPU only. See rt/raw/resolve/deep/{base,deep1}/cpu.log.

- **rt · Deeper Resolve dynamic-address negatives** Verified failures include missing texture zero, 128-wide lookup table yielding −256, then four nonfinite or conversion errors per lane. A 4096-wide table at slot 179 and constant 2D view at 0 reach block 1356 and all 32 writes after 205 blocks, but with errors. No deep GPU work yet.

- **rt · First CPU pass through the full shade branch** Verified the 32-lane CPU walk, 205 blocks and 639616 lane steps, all final stores without recorded bounds, coordinate or conversion issues. Values are still black. This is not a GPU execution result.

- **rt · Controlled nonzero Resolve shading input** Verified 53 pass the implemented CPU checks and 6 fail. Only sweep-s65-1928 produced positive RGB, approximately 0.00650,0.01428,0.03369 for all 32 pixels after 239 blocks, 8 visits maximum, no recorded issue. Initial surface and coefficient controls are in input.cfg.

- **rt · Full-grid candidate and nonfinite flags** Verified all 30 input ablations complete on CPU, 11 nonzero. Six output cases pass bounds, guards and store ownership across three grid sizes. They still have 51–125 nonfinite operand comparisons in the first lane, rooted in part in inverse square root of zero in b168. Saved colorTrace and raw checks. No deep GPU dispatch yet.

- **rt · Finite comparisons on the deep branch** Verified on CPU. Identity by itself left nonfinite comparisons in b573. Supplying integer dimensions eliminates all such comparisons in traced lane 0 for both colors with expected outputs. Some internal rsqrt, log2 and division operations still return nonfinite results.

- **rt · All-lane admission on 15 Resolve fixtures** Verified CPU uses 129 single-valued handle sites and 192 or 226 blocks. All lanes pass, no partial mask, nonfinite floating comparison, unsupported read/write or address fault. No wave OR executed. Color varies with synthetic inputs. Mathematical exceptions in unused or masked computations remain possible.

- **rt · First nonzero shading on intact Resolve across three paths** Verified MSC, EarlyCSE and direct outputs match all 8192 CPU pixels exactly, 32 nonzero. Strict archive bodies identical to prior runs. Typed guard unchanged. No timing conclusion from single dispatch.

- **rt · Five nonzero cases and three group counts** Verified 45 GPU comparisons over 131040 written pixels. Every RGBA byte including untouched regions agrees with CPU, across two unique archived mains. The OR at the shortest detour is four CFG steps from b743. The previously extracted last mask loop is farther away.

- **rt · Cost of descriptor scheduling on active shading** Verified all exact with zero overlaps. Preliminary MSC case 1 83.91–84.52 µs, case 5 72.00–72.23. Direct is similar or slightly slower. Leaf delays cost about 11–14 µs per dispatch, address chain delays add 0.9–2.1 µs MSC and save 0.4–1.7 µs direct. Reject global load delay.

- **rt · Branch steering toward actual OR reductions** Verified on CPU. First test fails nonfinite sample at v83240. Other cases reach 256 and 261 blocks. Last traversal still skipped by v63712 comparing root word 7 plus a constant to 2. See WHOLE-RESOLVE.md for the previous cost tables.

- **rt · Typed Resolve reaches the last OR mask loop** Verified CPU at 32 lanes. Both 290 and 292 written at (x<<7)+y. Bits in slot 286 no longer select this path. Slot 93 reaches b1110. View 89 reaches the v78399 and v78401 pair eight times, 299 blocks, zero address errors, 1376 nonfinite comparisons. No GPU dispatch yet.

- **rt · Finite mask traversal and intermediate contributions** Verified CPU. angle10 clears all 1376 comparison exceptions. Slot 73 record enables b1144. Colored inputs with W=4 generate (0.03979,0.07958,0.15915) at v81344/38/32, yet both final buffers stay constant. Changing slot 301 as position data caused a bounds failure and was rejected.

- **rt · Mask-dependent final packed output on host** Verified 32 lanes, zero recorded errors. The missing factor is 1−exp(−0.5)=0.393469 at v83780. Toggling slot 89 bit 8 changes first packed output 292 from 1683024437 to 1699867446. Output 290 remains float bits for one. This supplies a meaningful traversal oracle.

- **rt · Typed CPU coverage from zero to 31 lights** Verified all 18 CPU walks. Both outputs have exactly the expected 32 or 8192 changed addresses, with untouched 294, no nonfinite comparisons, descriptor drift, partial masks or address errors. Active body visits exactly match popcount × lanes. Striped case yields four distinct packed responses. Uniform masks remain a limitation.

- **rt · Mask-dependent whole-shader execution on the M5 Pro** Verified first typed execution with mask 0x100. Both typed outputs including packed 6551eb36, guard regions and RGBA sentinel agree byte for byte across CPU, MSC, EarlyCSE, direct, broadcast removal and lane traversal. All archive mains equal previous extractions.

- **rt · Checked five-path traversal on the complete 9a6e shader** Verified byte-identical results for 50 comparisons covering 737600 written 32-bit words across four unique archived mains. This includes eight-word mask addressing and nonuniform output, but masks are still coherent in each wave. Table-index trial tile-d0 confirmed one selection despite four colors.

- **rt · Steering per-lane mask ownership** Verified 32 CPU lanes. Depth alone leaves v78294 fixed. Positions near 1 can cause a negative float-to-unsigned index and were rejected. ok-band uses seven masks, one bit per lane. The union loop enters 224 times for 32 actual records, 192 visits skip the body. All address checks pass. Eight distinct packed outputs.

- **rt · Eight typed table cells at fixed view geometry** Verified CPU. The first sample of 32 x values at extent 32 hits eight cells, including IDs 36,100,420,484,932,996,1444,1508. Extent 20 fails float-to-unsigned checks. Raw map.csv in the cells-* directories.

- **rt · Independent single-cell and per-lane controls** Verified one group at 17 input settings. All typed bytes and guards agree. With eight distinct one-bit masks the full union makes 256 visits per group, 224 falling through the per-lane guard. Composing eight coherent controls by actual selected IDs also reproduces every one-bit result.

- **rt · M5 Pro divergent mask probe** Verified every compiler path produces packed first word 67669999, matches host union, separate local traversal and per-cell controls. No changed guard. The single-group GPU pass is a correctness test only.

- **rt · Full-grid control composition passes** Verified 17 paired CPU cases at 8192 lanes each. fan8 visited 65536 union iterations and 8192 useful. triple visited 196608 union, 24576 useful. Every lane has the expected ordered subset, all outputs and guards exact. No GPU claim for full-grid divergent runs yet.

- **rt · Whole Resolve per-lane execution on both compiler paths** Verified 63 differential GPU checks and 1032192 written words plus guards, with exact agreement on all inputs. Repacked direct bytes differ but reproduce its 277928-byte main. Own-mask direct drops 40 bytes, MSC drops 18. No speed conclusion from sizes.

- **rt · First whole-shader mask timings** Preliminary. With positions fixed and one useful record per lane, per-lane MSC times stay around 104 µs as union count rises 1→8, while original MSC rises from 103–104 to 108–109 µs. First triple case 120.04→105.43 µs. No captured mask frequencies.

- **rt · Whole-shader traversal saves about 12 percent on disjoint triples** Verified all snapshot comparisons and native identities with no overlaps. Preliminary across both orders. MSC saves 11.68–12.25 percent and direct 11.98–12.33 percent for two layouts of disjoint triples. Shared and variable length cases nearly tie. Broadcast removal alone gives little. Hypothesis, union minus maximum lane count predicts better than total skips.

- **rt · Four controlled distributions reach identical aggregate work** Verified all four have 196608 original checks, 32768 owned visits and 163840 skips at 8192 lanes. Exact even with unbalanced record counts.

- **rt · Peak lane work is an effective cost signal** Verified 384 ordered intervals and exact final output comparisons. Preliminary equal total work at fixed union gives about 13–15 µs saved for a lane peak of 4 versus 1.8–2.9 µs at 24, from about 120 µs. Suggest tracking union versus peak in future profiling. Scene distribution unknown.

- **msc · Before serialization, OR result census** Verified 457 used OR reductions across 72 programs. 158 carry five phis with the small traversal header and at least 15 have eight phis. This is a candidate list only.

- **msc · Independent pre-DXIL split-latch filter** Verified 84 candidates in 52 programs. Named comparison against AIR counts misses one program with a combined latch. In 9a6e a nearby similar loop fails due to an internal first-lane operation. Use inside the true branch is legal and common.

- **msc · Pre-serialization and AIR loop counts align** Verified 85 live candidates across 53 programs, same multiset of 85 program/read/root counts as AIR. This is structural agreement. It cannot prove reconvergence or immutability for arbitrary bindings.

- **msc · Mutation controls reject 81 invalid applications** Verified all target sites rejected without new matches. Conditions include altered masks, branch predicates, payload identity, loop caps and extra state users, barriers, atomics, samples and other wave operations. The script checks the full multiset of static reads/roots by module against AIR.

- **msc · First Rust emitter test and root signature control** Verified all live SSA for off and inspect match previous export. First adapter emitted bare DXIL, shorter by 396 bytes. Six common chunks identical, missing 384-byte RTS0 plus framing. Local traversal and membership ablations generated, but do not use bare libraries.

- **msc · Corrected emitter baseline is byte-identical** Verified the complete 519228-byte baseline and the inspection-only output equal the reference. One match, all five modes have the same root and layout. Four changes are independent experiments. The intervening translation through a Python selector is for research.

- **msc · Both routes recompile from the generic pre-serializer hook** Verified reference metallibs byte-identical on both routes. Original counts 14 OR and 17 first-lane calls. First-only 14 and 16. The three lane-local variants have 12 and 16 in WinMac SSA, emitted DXIL, MSC AIR and direct AIR.

- **msc · Compiler-generated local masks match both manual native bodies** Verified byte for byte including all native archives previously measured for equivalent OR removal. MSC-local matches MSC lane, direct-local matches own. All ten outputs exact. Compact saves 124 bytes MSC and 130 direct, without a timing claim yet.

- **msc · Corpus isolation and intact 5-way device timing** Verified 78/78 declined modules and 53/53 off controls are byte-identical through DXIL. All 100 full shader results exact. Preliminary disjoint triple off → local MSC 118.70→103.16 and 118.00→104.38 µs, direct 120.90→105.28 and 120.01→106.52. Removing ownership checks and reusing x-1 contributed little. With a lane owning 24 bits, savings collapsed to ~2 µs.

- **msc · Matched live SSA, DXIL, MSC AIR and direct AIR** Verified 424 stage comparisons for 106 revised programs. Each site eliminates two OR reductions and one broadcast at each stage, with no other named intrinsic count change. This measures compilation only.

- **msc · Every local mask loop can be revisited** Verified static evidence. All 85 have a path back to the loop. 31 have a reachable ballot, 32 have a sample or gather. Even lane-private accumulation needs a participation argument before a general switch. Reachability overestimates feasible paths.

- **msc · All 53 MSC candidates reproduce the hand-edited native body** Verified 212 modified PSOs. All 53 local-pass MSC mains equal the corresponding AIR-edited mains byte for byte. None of the 212 mains match stock. Local grew in 15/53 modules on each route, compact in 23/53 MSC and 21/53 direct. Compact median size change −124/−118 B is not a performance finding.

- **msc · The inner ballot distinguishes compiler paths** Verified for 6 instrumented libraries. Eight expected partial masks with union traversal and one full mask with local traversal. All 32 lanes report full participation on all eight exits. Ballot insertion itself can affect scheduling.

- **msc · Participation controls through two serialization routes** Verified 393216 lane comparisons. Every final owner mask was predicted correctly. The intersection of all eight exit ballots was all ones in every lane. Limited to instrumented paths. All eight configurations have at least one bit per lane on the first visit.

- **msc · First zero-mask trial leaves before entering the outer loop** Verified. A fully zero cell is excluded at b1110. 7,168 of 8,192 lanes entered b1112 in the candidate. The original expects all lanes to enter. A low-bit presence flag can force an otherwise empty cell to visit a separately bound zero word.

- **msc · Admitted both zero-cell encodings** Verified on CPU for 20 paths. Five absent configurations and their explicit zero-word counterparts produce identical outputs in both traversals. Union visit counts differ. In the one-of-eight case the original visits 1024 vs 8192 times. Local does 1024 visits in both.

- **msc · Reachability after actual compilation** Verified static evidence. All 85 edited sites still have reachable first-lane calls. For 53 sites they are the only identified potentially sensitive calls. On 9a6e, closest is b1342, 56 CFG edges away, absent from the current path. 31 other sites can reach ballots.

- **msc · All partial participation diagnostics agree** Verified 10 × 6 instrumented rows with zero ownership and intersection errors. Distinct masks as predicted, including zero lane 0 and all zero cells. Awaiting independent uninstrumented output control.

- **msc · Full zero-cell device control and compiler milestone** Verified 60/60 additional uninstrumented runs and 60/60 instrumented runs. Partial participation including missing lane 0 and a completely empty wave preserved. No change to the runtime.

- **rt · Reached both residual resource-selection loops on CPU** Verified on CPU for the latter two probes. All 32 lanes enter both loops, and the original mask branch executes. Both direct and MSC use texture_2d for the 1D views. The previous TEXTURES study addressed nested sampling. These loops query width and mip count using the same repeated operand.

- **rt · Late CPU trace separates descriptor choice and mask ownership** Verified on a 32-lane host group. Typed index is x*128+y, so unshifted records have one choice and shifted have eight. The two loops each require eight rounds in the latter case. Subscripts all zero in this first probe, although distinct colors affect final output.

- **rt · Width-dependent addresses in a live mask workload** Verified on CPU. With 12 every lane clamps to width-256 for eight width choices. Slot 52 field 112 alone had no effect. The second result is shifted by 16 and masked at bits 12–15, yielding zero. Two AIR level and null calls survive in direct IR.

- **rt · Four independent host executions for 14 dimension fixtures** Verified 56 simulations, all exact. 32 choices require 528 visits per loop in the original, 32 with per-lane addressing. Width-only control changes 30/32 outputs in slot 292. Mip-only control changes zero. Tests include partial participation in both loops and a separate earlier mask.

- **rt · Complete host panel and resource AIR controls** Verified host reference for all 56 large inputs and 12 assembled experiment libraries. Original and both serial and parallel address predictions agree for every store and guard. Suppressing only one broadcast leaves 16, removing both 15 and combining with local 14. No device conclusion yet.

- **rt · Validation failure before pilot dispatch** Verified negative. The harness assigned mip count to image depth as a temporary field. This requested an invalid 2D texture depth of two. Keep mip count separate and recheck upload.

- **rt · Paired dimension queries in every retained Resolve graph** Verified static evidence. 248 calls are paired width and level-count queries with the same descriptor selector in 124 different Resolve programs. Four other retry sites request fields 0,1,3 on another resource type. These counts alone do not prove safe substitution.

- **rt · Pilot verified width sensitivity and dead mip loop** Verified 14/14 correct builds match. Two wrong-uniform builds disagree at exactly 29/32 words. Both routes give stock native bytes for repack and mip-only changes and identical native bytes between width-only and both. The width change saves 180 B via MSC and 226 B via direct. No timing claim.

- **rt · One and 32 descriptor measurements** Preliminary. At 32 choices MSC stock, width, local and combined measured 131.14,122.83,116.57,108.88 µs. Direct measured 132.51,124.50,118.56,110.79. With one texture width alone saved less than 1 µs. No output mismatches.

- **rt · Field extraction, not an explicit size instruction** Verified compiler trace. Width uses v_readfirstlane, compare, x8 scalar load, v_alignbit, mask retry and branch. The second loop uses scalar bit extraction at bit 12 instead. Source evidence shows descriptor_data builds dword 3 from 0xFAC, type at 28 and last level at 16, clearing exactly bits 12 to 15. This does not prove that real RDNA2 data always has a zero base mip.

- **rt · Existing proof accepts descriptor-data width extraction** Verified 9a6e. The original WinMac resource::waterfall checker accepts the existing compare, membership and retry if v_alignbit is the access. Inspection preserves all bytes. Active mode drops first from 17 to 16 and marks the descriptor nonuniform. Combined with mask change leaves 15. No changes to the runtime.

- **rt · Width timings and wrong-uniformity control complete** Verified 176 clock rows and 1584 ordered intervals exact. Wrong width output agrees with the CPU forced-512 reference, 7424 mismatches to stock in 8192 lanes. Preliminary reverse MSC at 32 choices 130.69→122.78→108.44 µs for stock, width and combined. With 1 choice stock 123.12→123.08. Other choices lie between.

- **msc · Resource extension hits every paired query program** Verified one fewer first-lane call and one more nonuniform index on each of 124 Resolve programs. All 7 Gather controls remain byte-identical. Mask and width together also compiled for the focus program. Air and archive comparisons pending.

- **msc · Every proposed DXIL index is marked nonuniform** Verified 375 stage comparisons across 125 variants, one additional nonuniform resource handle and one fewer first-lane call per width site, with expected additional mask counts in the combined variant. All other named intrinsic counts unchanged.

- **msc · Counterexample in the inherited retry proof** Verified negative. Selection alone can pass with a retry that reintroduces served lanes. Original lane mask and initial todo match on entry, but the original mask persists on the back edge. Two different indices can alternate until the step cap. Restrict this extension beyond the existing proof.

- **msc · Strengthened retry condition and minimal GFX10 corpus** Verified one positive, 11 rejected mutations, 36 passing resource tests. Six synthetic programs compiled from identical GFX10 inputs in both modes. On the modeled bad retry, more than one group of indices alternates between the first two sets instead of draining. See retry-model.log.

- **msc · All compiler products survive the new guard** Verified all 132 DXIL, SSA, layout and root sets byte-identical before and after guard tightening. All 124 width-only mains changed on both routes. MSC delta −708…+334 median −226 bytes, direct −1358…+918 median −210. Focus width and combined edits match all four manual mains.

- **rt · Actual compiler libraries match all device controls** Verified 20/20 complete program checks through MSC and direct. Cases covered 1 and 32 choices, earlier zero cells, reordered indices and a uniform width table. All four alternatives give exactly 7680 changed words of 8192 on width control, zero changed for mip-only. Preliminary combined speed gain at 32 choices was 16.39–17.16%.

- **rt · Six routes on the same synthetic GFX10 inputs** Verified on device, 32/32 and all guards exact for stock and patched MSC, edited AIR, two direct paths and MSL. See rt/raw/water/synth-pilot. Timing of this single group has high fixed overhead.

- **rt · One dispatch per interval is frequency sensitive** Verified all 1152 samples passed joint output and 64 guard checks. AIR post and WinMac width mains equal for all counts. Preliminary timing at 32 choices stock/post 23.69/7.38 vs 105.71/30.83 µs in reverse. Absolute drift and outliers at 16 limit interpretation. rt/raw/water/synth.csv.

- **rt · Larger independent groups isolate a real width cost** Verified all 1152 further dispatches exact. Preliminary stock 292.65/292.54 µs at 32 choices, width 68.25/68.63, post 68.33/68.50, direct stock 291.0/291.25, direct width 68.46/68.46, metal 68.27/68.25. At one choice no consistent gain. Absolute drift still visible for 1 and 4. rt/raw/water/large.csv.

- **agx · One fewer backward distance in all 248 Resolve pairs** Verified candidates. Stock synthetic mains contain one backward distance, 336–342 bytes, all other routes none. For 124 Resolve programs on both backends, exactly one fewer each. Previous spans identical in 112 MSC and 107 direct pairs. A fitted last-site screen has 338–350 byte spans, no transfer guarantee. See rt/raw/water/*edges*.csv.

- **rt · Width investigation audited and documented** Verified saved artifacts and all tests passed. Strong synthetic index dependence. Unknown real input distribution. Runs are archived locally under rt/raw/water and rt/artifacts/water.

- **rt · Other intact graphs need distinct layouts** Verified original bytecode reproducible. 8c99 and 6c86 compile with a few different static bindings. 4799 and 77af fail the existing host compiler. See rt/raw/siblings/initial.csv.

- **rt · Static sampler counts split otherwise compatible root layouts** Verified 11 total host compiles including the focus. 96 exact-layout refusals differ in the static sampler count. Eight did not bind slot 294, two used a different kind there, six had a nonconstant sampler, one used an unsupported host op.

- **rt · Typed scanner finds a 24-program set** Verified 13 additional compilable host programs with eight static samplers. 22 use zero static samplers. 24 total compiled including the original. Two differ at required inputs 97 or 275. Other failures include thread IDs, high operand counts, output layout and sampler forms.

- **rt · One-group CPU pilot reaches both other 70-read programs** Verified 8c99, 6c86 and the original complete one-group execution. 369, 391 and 367 blocks visited. No out-of-range, nonuniformity or nonfinite comparison errors. No GPU yet.

- **rt · Unchanged input fails early type checks on sixteen programs** Verified six matching host executions including 9a6e. Sixteen stop at a 1D handle to the existing 2D placeholder in slot 0. The two traced selectors use byte offset 8 in buffer 97. The original uses offset 4.

- **rt · Changed selector offset recovered four more programs** Verified four additional CPU passes. The other twelve all use eight static samplers. Additional comparison at depth slot 172 uses fixed sampler 0. Slot 109 now needs sampler 3. Original six-sampler paths need only depth 109 and sampler 1.

- **rt · All 22 candidate paths now complete one host group** Verified twelve additional runs. Last traversal site active on all 22, earlier site skipped in all fifteen two-site programs. View 292 has three different CPU reference hashes across the set. No GPU results yet.

- **rt · Twenty-two one-group host admissions** Verified 88 CPU runs match predicted lane masks and all three expected buffers. Data in rt/raw/siblings/admit-all-u32-1.csv. Three output groups. No GPU dispatch yet.

- **msc · Combined compiler products for twenty-two programs** Verified 66 matched DXIL and AIR deltas. Beyond width, an extra first and two OR reductions per matched guard disappear. All other named counts agree. rt/raw/siblings/{products,intrinsics}.csv.

- **rt · Eight-thousand-lane admission across 22 programs** Verified all 88 runs. 196608 stock mask lane probes and 135168 width lane visits per program. Four policies agree on addresses, exact values, descriptor ranges and guards. rt/raw/siblings/admit-all-u32-256.csv.

- **rt · Three resource profiles pass initial GPU controls** Verified 32 complete kernel executions and repeat checks covering all three CPU output groups on M5 Pro. All bit-exact. rt/raw/siblings/probe.log.

- **rt · Original timing host declines eight simultaneous libraries** Verified negative. The typed timing harness limits samples to 48 and libraries to six. The first host stopped before execution after loading 8 PSOs. No timing data from this attempt.

- **rt · Found an input that executes the earlier traversal** Verified host transition on 2302, 896c and 6a20. The earlier of the two mask sites becomes active. No SSA edits or binding changes. CPU visits 272, 274 and 288 blocks respectively. Timing panel a is in progress.

- **rt · Earlier path provides both positive and placebo controls** Verified earlier site reached for all fifteen two-site graphs. No selected site runs on the seven single-site graphs on this branch. The same view 292 hash occurs in every program. Useful for cost controls, needs a separate output-sensitivity check.

- **rt · Earlier branch confirmed across the larger dispatches** Verified 176 CPU admissions including controls. All 22 programs still reach the late width query on every lane. All expected hashes agree.

- **rt · Inactive selected masks do not imply inactive lighting** Verified in all 44 base cases including the seven inactive controls, sharing the first triple changes 28 of 32 words on 292. Empty and intensity controls each change all 32. Output 290 unchanged. Suggests another active traversal even in the controls.

- **rt · All 176 strict program configurations pass the first large panel** Verified 22 programs by 8 compiler products at 8192 lanes. Both buffers and guard exact, all 1056 intervals ordered. Preliminary median stock-to-combined reduction across programs 16.90% MSC and 16.09% direct. rt/raw/siblings/device-all-u32-256-a.csv.

- **rt · Shared triples retain all useful visits** Verified all four policies on 22 programs and both sizes. 24576 mask probes in each large dispatch, unchanged width count. Clock panel b reused the original PSOs via strict archive lookup.

- **rt · Reverse and early panels separate active and inactive loops** Verified all snapshots exact across both runs on both paths. Preliminary late combined median reductions 16.90/17.04% MSC and 16.09/16.27% direct. Early 15 programs 18.77/19.00% MSC, 18.20/18.24% direct. Seven controls show inconsistent sub-microsecond median local savings, preserved 7–8 µs width effect.

- **rt · Shared bits eliminate almost all local-mask benefit** Verified 176 matched snapshot pairs change 7168 output words each. No CPU or guard errors. Same three useful bits per lane. Preliminary shared median mask saving −0.15 to +0.25 µs across both backends and orders. Width 7.49 to 7.90 µs. Review log in progress.

- **rt · Multi-program Resolve experiment audited** Verified 6336 ordered intervals across 132 panels and 176 distinct path keys. All outputs and guards correct. The 22 hashes account for 28.1% of the rounded historical Resolve family weights, without a scene-level prediction.

- **rt · Nested scalar selection reached and differentiated on CPU** Verified original b516 skipped in plain. Four and 24 active lane visits per inner call in first and all. Leaving the nested broadcasts while changing outer traversal gives 12 input mismatches each at v33783 and v33807. Whole output 292 still equal. Removing both restores own values. No GPU yet.

- **rt · Three nested reads depend on the current record** Verified in shift, 96 visits per inner site, zero differences before changing traversal, 84 each at two sites on the local-only model. Whole 292 still agrees. Source dependence reaches fixed slot 73, ctz of the current uniform bit and v32179, a counter from zero. A shared triple eliminates the mismatches.

- **rt · Observable failure when traversal moves without its consumers** Verified CPU. Traversal alone changes 12,20,4,4 of 32 words. The nested-only and joint per-lane controls match stock in each case. lit-shift executes the three nested calls 96 times each. Some inputs now also reach the later mask and only part of the width selector.

- **rt · Independent address and predicate checks for eight nested inputs** Verified 32 cases including exact nonzero predictions. Otherwise identical inputs with different coefficients can hide 84 wrong operand choices per site. Late width retry sometimes splits into two partitions. The model checks disjoint coverage and orders within each partition.

- **rt · Manual AIR variants rebuilt for both routes** Verified library assembly only. One negative variant leaves the three inner broadcasts in place. The combined variant maps all six sites to their operands. GPU check pending.

- **rt · Device confirms the exact nested mask counterexample** Verified all 64 one-group snapshots and repeats. Both backends give exactly 12,20,4,4 corrupted words on the traversal-only negative. All 64 including these match their own CPU model bitwise. Larger CPU admits succeeded. Predicted 3072,5120,1024,1024 errors.

- **rt · Larger execution exactly reproduces both models** Verified 56 stock-exact rows and 8 deliberate negative rows. For both routes all rows, including the negatives, agree with the corresponding CPU predictions. Corruption counts 3072,5120,1024,1024. Guards intact.

- **rt · The combined nested fix saves GPU time** Preliminary. In lit-plus MSC 166.83/166.78→150.02/150.65 µs. Direct 168.31/169.28→151.65/151.76. Shared near zero gain. lit-shift MSC has one high stock median, 195 vs 179, keep both. Inner only does not consistently help. Verified wrong control changes 5120 of 8192 on both backends.

- **rt · Narrow uniformity screen finds twelve extra sites** Verified structurally on 457 sites. 12 candidate loops with 2 or 3 nested first operations each, 85 ordinary loops unchanged, 8 rejected for 20 preheader values, 1 other latch. Conditional on defined calculations, stable inputs and wave convergence. No dispatch authorization from structure alone.

- **rt · Latch and preheader variants expose nine external terms** Verified negative at this step. All nine extra loops read an add outside the ownership body. No increase in accepted count. The add is near each bit preheader.

- **rt · Uniform word arithmetic raises conditional coverage to nineteen** Verified structural. 19 conditional loops beyond 85 ordinary, including all seven earlier unmodified loops in the 22-program panel. Two chains depend on nested broadcasts and remain refused. Initialize no runtime changes.

- **rt · Selector rejects all 237 graph mutations** Verified. All five originals produce one record. Every listed corruption produces no record. Conditional graph tests only, no floating-point or alias proof.

- **rt · Private WinMac compiler emits the nested unit** Verified 9a6e emission. Two selects and the unused OR disappear on dead code elimination. The remaining OR and four first operations become identities. All other live definitions, positions, control edges, layout and root signature match.

- **rt · Nineteen nested compiler hits with 112 unchanged controls** Verified. Eleven three-broadcast regions and eight two-broadcast regions. The remaining 112 preserve DXIL and live SSA exactly. No changes to layout or root constants.

- **rt · Both backends drop precisely the planned calls** Verified in 57 comparisons across DXIL, MSC AIR and direct AIR. Remove two ORs plus the control broadcast and 2 or 3 nested broadcasts in each. All other counted intrinsic totals unchanged.

- **rt · Guarded compiler reproduces manual native bodies** Verified all 38 archive bodies change. MSC byte deltas range from -4510 to +448, median -102. Direct deltas range from -1018 to +628, median -36. Both 9a6e mains exactly match manual edits, including a direct main 628 bytes larger than stock.

- **rt · Counterexample crosses all seven compatible programs** Verified CPU. On each program the naive path has 12 and 20 wrong words on lit-shift and lit-plus respectively, zero for shared. Paired changes and inner-only remain bit-exact on all programs. Six use one comparison slot and one uses two.

- **rt · All eighty-four compiler replay controls agree** Verified. All outputs match the independent per-program host model, including both typed buffers, unchanged sentinels and the guard. Saved native hashes match the precompiled originals and transformed programs.

- **rt · Large nested host panel admitted** Verified 84 rows. At 256 groups naive lit-shift and lit-plus produce 3072 and 5120 wrong words per shader. Paired edits are exact. Only baseline and paired compiler changes enter the next time comparison.

- **rt · First ordered compiler measurements** Verified 84 clocked rows satisfy CPU output, sentinel, native hash and timestamp checks. Directional measurements pending reversed order.

- **rt · Reversed nested replay also matches** Verified 84 more changes and controls pass snapshot, ordering, input and native checks. Intact libraries from the live compiler.

- **rt · Nested panel verification and directional benefit** Verified all saved controls and timed rows against their intended models. Preliminary per-program median reductions under lit-shift MSC 10.87/10.98%, direct 10.94/10.91%. Lit-plus about 10% both. Shared -0.83 to +0.46%. Existing hardware controls so far exercise word zero.

- **rt · Trace the record selector beyond word zero** Source. Flag i selects reading word i+1. The address calculation uses (32 * word + bit - 8) * 512. Word 7 bit 31 should select record 247 within the 128 KiB slot 73 allocation. Prior slot 89 case checks only word zero.

- **rt · Nine multiword host pilots** Verified host 9a6e. Last path reaches word 7 bit 31 with byte offset 126464. All-word, empty-gap, zero-flag, partial and skew controls complete. No bad or nonuniform accesses. Earlier headers lacked OP_trace.

- **rt · Independent CPU check for nonzero words and partial exits** Verified on focus. All 27 CPU rows agree with expected membership, range and bounded hardware inputs. With all words populated, bit header participation goes from 2048 to 256 lane visits for identical 256 body visits. On partial group exit naive still changes 8 words.

- **rt · All seven programs admit every mask position test** Verified 189 CPU rows for 63 inputs. Every guarded host result equals stock. Wrong control stays on CPU for this extension.

- **rt · All-word and gapped workloads ready at larger scale** Verified 8 CPU rows. On eight, both policies visit b516 65536 times in lane units. Stock header count is 524288. Local is 65536. Shared control has identical header and body counts.

- **rt · All 252 one-group GPU results match the multiword model** Verified including first word empty, final bit, gaps, 12 lanes skipping the loop entirely, and present-but-empty secondary words. No CPU disagreement or guard change.

- **rt · About 22 percent faster with eight populated words** Verified all snapshots and native bodies. Preliminary eight-word disjoint MSC 238.45/238.13 to 185.37/185.05 µs, direct 234.47/234.13 to 182.81/182.91. Shared slightly regresses. On skew, modeled lane visits fall 320→56 while total elapsed changes under 1%. This weakens lane count as a time predictor.

- **rt · Freeze two cost predictions before further device trials** Hypothesis. 0.92943 µs per sum of word-level steps removed, compared with 0.91275 µs per average lane step. Three ownership redistributions of the same 64 records hold total visits fixed. Forecasts are 44.61/29.74/0 vs 51.11/51.11/51.11 µs saved.

- **rt · Eight prediction controls pass device output checks** Verified 32 device rows. Untouched measurement plan. A missing CPU record correctly blocked an unintended additional shader before any GPU work.

- **rt · Frozen fixture hashes and model visits matched at 8192 lanes** Verified. CPU paths agree for all 16 rows. Every chunk case uses exactly 64 group steps and 256 useful visits per wave in the reference. All three cut the same count of lane visits.

- **rt · Ownership permutation distinguishes two cost models** Verified outputs, 64 timed rows. Preliminary observed savings 45.259 / 30.652 / 0.415 µs on chunk2, 4 and 8 despite identical lane visit counts. Mean absolute prediction errors 2.596 µs for word maxima and 11.976 for lane counts. Mirror and two have large order spreads.

- **rt · Third timing panel detects a large change in GPU conditions** Verified outputs, preliminary unstable timing. Stock chunk2 jumped from about 235–240 to 878 µs. Mirror savings ranged from 4.58 to 18.68 µs. First two orders of chunk8 were near zero but third lost about 13 and 41 µs. Preserve this as a failed absolute-cost transfer.

- **rt · Independent clocks confirm the timing change** Verified calibration and whole-command change, third chunk2 407.01 ms vs 132.36 ms. Preliminary auxiliary observation 40 then 68 percent device utilization after the tests, no thermal warning recorded. Other GPU activity is plausible but attribution remains unverified. Per-route mean absolute model error by order 6.83, 1.96, 96.88 µs.

- **rt · Multiword milestone and switch to native analysis** Verified 252+32 and 32+96 GPU rows with unchanged control outputs. Conditional model success and negative replication recorded. No runtime change.

- **agx · Expanded exp and log training set recovered** Verified 24214 joint selector observations including six training controls, 6126 distinct ten-byte contexts. The prior recognizer missed new byte-5 values and additional upper fields in bytes 1, 2, 8 and 9. 124 non-RT hash candidates with original IR and archived bodies exist in the local MSC panels.

- **agx · Expanded selector detector frozen on all prior RT observations** Verified in-sample. 24214/24214 vs 23300 before. No extra positions in fit. Includes 914 previous misses and does not establish unknown instruction framing.

- **agx · Independent archive and AIR inventory confirmed** Verified 41 positive modules with 2084 calls and 83 modules without targeted AIR calls or detector matches. Original scanner predicts 1955 positions. Revised predicts 2061. Neither denominator is differential ground truth yet.

- **agx · An independent program has more selectors than targeted AIR calls** Verified preliminary artifact result. 1c4b seven marked AIR operations to ten differential sites, all ten predicted. Two 0452 misses end with 5000. Need per-call probes to distinguish a copied operation from unrelated data.

- **agx · One AIR call reaches four native offsets** Verified static perturbation. 1c4b AIR value 6941 at line 7681 flips exactly four native selectors at offsets 33890, 35578, 37828, 39668. Each of the other six flips one. In fd46, 7→5 joint edits, four single edits shift length and require grouped controls.

- **agx · A second program maps one exp call to six selectors** Verified. 11 AIR operations cover 19 unique selector offsets. One exp has six under observed backward arcs, another has four outside such arcs. In 1c4b, the earlier 3 comparison selects an output case. Need actual CFG cycles before interpreting copies.

- **agx · Shared operands resolve the seven-to-five case** Verified fd46. Same-source log pairs 3 and 7, 4 and 6 flip one selector each, at 1890 and 1930. All four cross-pair edits change length by -210 bytes. All five positions accounted for. Of the 41 candidate hashes, 31 have exact offline controls and clean joint swaps. Ten controls differ.

- **agx · Two further controls show a single log lowering twice** Verified. 17af value 8336 and 5567 value 8552 each affect two addresses, both inside candidate backward spans. 1c4b value 6941 has no enclosing numeric label backedge in an initial source scan. Treat all branch attribution as tentative.

- **agx · Runtime PSOs recover ten mismatched controls and reveal two unstable edits** Verified 39 clean aggregate swaps total, 4a55 and 6a19 controls agree but edits change length by -1402 and +1258. 1c4b block 6834 and ff6f block 9168 have no path to themselves at AIR level and each yields four selector changes. ff6f value 9049 is inside two loops.

- **agx · Upstream edge interventions change noncyclic duplication** Verified 11 clean single-site contrasts. Forcing each of the first three incoming paths separately reduced four log selectors to one. Forcing the last left two. A nominal three-way join can still yield four copies. This rejects a simple predecessor count or source-loop interpretation. No dispatch or speed inference.

- **agx · Ninety-nine percent selector recall and a full negative set** Verified 1681/1691 changed positions with correct op, zero unmatched predictions at 39 exact-control hashes. Earlier detector 1589. Of 311 sites with unseen contexts, 301 detected. 83 other programs containing 1014898 main bytes produced no detections. All 10 misses are exp2 with suffix 50, 51 or 52 followed by 00. Two unstable controls excluded.

- **agx · Terminal exp triples are independent of the length failures** Verified opposing hypotheses. Final three alone each give exactly three clean selector flips. Prefix swaps retain -1402 and +1258 byte differences and three missing aggregate predictions. The last three calls cannot explain those losses.

- **agx · Instability persists across large subsets, missed exp calls have a sign input** Verified 8 additional changes disturb native length. Both included programs contain a constant log2(0) at ordinal 29. All six missed exp selectors in the three individual controls map to immediate fneg inputs. Hypothesis that byte 8 encodes the sign or source treatment.

- **agx · Zero-input log is independently unstable** Verified. The sole constant swap triggers a different length by itself. The complement still moves by -1402 and +1258 respectively. There are at least two sensitivities and splitting does not certify whole-body offsets.

- **agx · Six compiled sign interventions change one bit each** Verified 0452, cbf9, 73ac. Every switch alters only byte +2 relative to the established A5 selector. Values 50,51,52 become 10,11,12. No size or other byte changes. No game-derived dispatch.

- **agx · Sign and magnitude pilot separates three encodings** Verified 56 outputs. Relative to the selector, exp/log negation toggled +2 mask 40 and abs toggled +3 mask 80. Rsqrt used -1 mask 08 and +3 mask 40. Fast reciprocal abs used +3 mask 80, while negation grew saved/vector forms by 10/40 bytes.

- **agx · Freeze 194 additional signed predictions** Verified 16 changed pilot bodies predicted. Eight controls unchanged. Forecast file hashes 221454a546e00c2da0063390b1e19580cfddca80b326d1fcbb8ddef115fda267 and 94cf433ab87f2ef16ae8600dcbf76d614b5a8c3c1653e29a1eaaaf2630410c34 for other and mix. No negative reciprocal edits submitted.

- **agx · Frozen signed controls predict all supported donors** Verified independent 72/72 other and 122/122 mix predictions including 24 unchanged controls. Across all 272 donors, 54 negative reciprocal cases excluded before testing. All ten missed game-derived exp selectors have individual fneg toggles at +2 xor 40.

- **agx · Signed modifiers verified by 372 strict edited archive executions** Verified 186 modified bodies match full independent donors and CPU results with unchanged guard words on both datasets. 32 unchanged controls, 54 exclusions. Exp/log +2 xor 40 and +3 xor 80, rsqrt -1 xor 08 and +3 xor 40, reciprocal abs +3 xor 80 within the layouts.

- **agx · Signed selector milestone and compiler handoff** Verified audit of the saved dispatches, all prior and new controls, negative results and selected AIR CFGs. Earlier notes called the separate cohort non-RT. It is disjoint by hash, not necessarily by family.

- **msc · Ten source negations recovered on Wave64 GFX10** Verified via imported WinMac decoding. Ten VOP3 v_exp_f32 sites, each neg=1 and abs=0, and six VOP1 positive controls. The native programs are not uniquely addressable as uncompressed strings in their source containers.

- **msc · Five DXIL controls reproduce with all 75 perturbations distinct from baseline** Verified 80 emits and reread every PC, mask and digest in msc/raw/signs. All five mask-zero builds exactly recover the earlier DXIL, each other mask changes DXIL, input container digests stay fixed. No modified program dispatched.

- **msc · 256 source-to-IR chains preserve both fields** Verified all 80 MSC conversions and 256 exponential calls in msc/raw/signs/intermediate.csv. Every original library and AIR digest reproduced. Each of the four neg and abs states appears 40 times among the variable calls. Six positive controls retain both fields clear over 16 masks. DXIL uses fsub from negative zero and unary 6, AIR uses fneg and fast_fabs.

- **msc · All 240 full mains match a prediction from two source fields** Verified exact archived body predictions on 80 variants × three routes including every baseline, all ten individually bypassed AIR fneg references and all four-bit combinations. Each route has 160 changed bytes at the predicted A5 offsets only. Game-derived variants were compiled only. No new post-link or speed claim.

- **msc · Source attribution complete, move to intact Gather** Verified exact ten-site attribution through WinMac and MSC. Frozen window score unchanged. No additional compiler rewrite justified by these sign fields.

- **rt · A sparse volume-store loop dominates modeled Gather texture visits** Verified exact original host hit counts and step totals on 12 complete fixtures. Preliminary model in rt/raw/flow shows 3,570 owner lanes and 69,632 b221 visits for 242,760 lane iterations per dispatch. Its two 3D stores account for 139,264 of 162,816 to 213,762 modeled texture operations. Mean active fraction 10.9%. No GPU occupancy measurement.

- **rt · First store controls assembled for MSC and direct AIR** Verified offline assembly of twelve libraries covering two programs and two ABIs. metal-opt rejects direct input for a missing air.max_device_buffers flag. The existing metal-as plus pack route preserves the direct container. No timing inference.

- **rt · Zero-start specialization did more work on first resident test** Verified all 40 surfaces and exact neutral reassembly main. Preliminary 116.4 µs original, 118.4 neutral, 149.5 with the peeled branch, 164.0 unroll. No evidence of improvement from unrolling.

- **rt · Unroll regression survives order reversal and direct emission** Verified 130 further surfaces including all ten on the stress profile where CPU math differs. Neutral rebuilds reproduce the respective 48,042 and 48,776 byte native controls. Preliminary mode 0 reversal 126.0→166.1 µs with MSC 4×, direct 114.9→159.6. Mode 3 MSC 316.4→327.9. Same-code controls sometimes differ by over 10%.

- **rt · Full-group column sharing regressed by up to 8× despite exact outputs** Verified 100 complete GPU surfaces against original, calibrated clocks on 8-trial panels. Preliminary MSC 126.8→1,030.8 µs in mode 0 and 336.8→1,379.2 in mode 3. Direct regressions comparable. Reject 131.2/341.5. Hypothesis that filling lanes by spreading stores in z is useful here is rejected.

- **rt · Changing physical axes isolates most of the cooperative slowdown** Verified 120 normalized surfaces including guard layers and exact outputs. Preliminary swapped axes 1,403→216 µs cooperative, 157→117 stock. Reverse order 1,436→224 and 147→134. Mode 3 1,474→212 and 364→181. Axes change the consumer ABI so this is evidence about locality only. Need independent guards and order controls before interpreting.

- **rt · Physical image guards survive the transpose test** Verified all 24 physical images, including 14 extra sentinel layers and the original padding. Every rotated raw image differed prior to normalization. The result alone gives no layout-independent optimization.

- **rt · Isolated GPU command durations confirm the layout sensitivity** Verified 160 output surfaces, 32 physical images and command timestamps within host clocks. Preliminary mode 3 shared original 323→179 µs and private 328→179 after transpose. Cooperative across z remains 1,371/1,339. Shared mode 0 156→122, private 160→132. Storage mode alone does not explain the effect.

- **rt · Identical native code still shows a large change with one coordinate bit** Verified each paired library and native SHA, host switch trace and all surfaces including 30 physical images. Preliminary mode 3 original 334→181 µs on MSC 776d and 333→175 on direct 8bbc. Cooperative 1,361→218 and 1,344→218. Same main eliminates a compile-time code layout explanation. Mode 0 on original showed only a small effect.

- **rt · Tile order alone moves GPU time by several times at fixed shader and output layout** Verified five unique permutations per case and exact native and output equality on 200 surfaces. Preliminary strided permutation 1,208 vs row 137 µs on mode 0 and 1,285 vs 331 µs on mode 3. Morton mode 3 260 vs 331 and 268 vs 322 on private, mode 0 237 vs 137 and 218 vs 156. Reordering whole groups has a strong input-dependent effect.

- **rt · The first full volume suite passes all retained checks** Verified 90 build runs, 900 post-run surface checks and 720 timed samples across 20 panels in rt/raw/flow/full.csv. No known time overlap, content or native identity failure. Blit and compute schedules differ across hosts.

- **rt · The volume fixture reconstructs from a compact column record** Verified modes 0/3 both write 242,760 voxels per texture from 3,570 owners with zero start and cutoff. Owners obey pixel = 3 × column + 2 in each dimension. Groups have 2, 3, 4 or 6 writers. Every saved column agrees at all 68 layers. Colors originate from GPU outputs, so the intended test checks write scheduling and leaves shading accuracy to prior tests.

- **rt · MSL store-only replay reproduces the expensive schedules** Verified all 28 physical images against the previous MSC outputs, identical archived MSL body f747a917351b. Preliminary ordinary 39/40 µs, strided permutation 1,045/1,181 and cooperative 1,688/2,103. Dense destination order 27/26 µs, excluding work to produce it. The expensive schedules occur without the translated arithmetic.

- **rt · MSL inversion separates direction of stores from lane population** Verified every physical image against the stock reference for both axis orders. Preliminary MSL alone on mode 3, row 39→70 µs, cooperative 1,719→157, dense 24→997. Heavy full program ordinary writes had the opposite preference to isolated row. No universal advantage from a physical axis change. The fast dense XYZ case motivates testing a second pass.

- **rt · Twelve two-pass producer variants assemble and keep the original slow path** Verified assembly for both routes and programs with all, even-X and first-X eligibility. A separate PSO consumes the list. The original entry resource layout still needs a host-provided temporary descriptor. This is a qualified fixture intervention.

- **rt · Dense second pass wins the first complete synthetic test** Verified 50 surfaces and full records plus sentinel bytes. PSOs for stock and empty-clear match the original. Preliminary MSC mode 0 baseline 182.6 µs, empty second pass 173.5, 42 columns 218.4, alternating columns 365.6 and all 3,570 columns 67.9 µs. Evidence supports evaluating the complete split beyond this fixture.

- **rt · Timing gain survives direct AIR, private volumes and a second complete shader** Verified 200 additional complete images and exact intermediates. Preliminary mode 3 row MSC 358→189 µs and direct 351→188. Private sibling 382→226 and 352→220. Mode 0 reversed 144→65. Morton and scattered order also improved with full deferral. Both inputs use 3,570 zero-start writes. No actual-frame claim.

- **rt · All six synthetic modes improve with complete zero-start deferral** Verified 160 further surfaces and all intermediate lists. Preliminary MSC mode 1 207→138, mode 2 310→170, mode 4 304→142, mode 5 188→150 µs. The shared dependence on table 24 bytes 592/596 being zero is a major limitation. The existing fixture deliberately left them at zero.

- **rt · Two short probes expose an earlier interval and nonzero starts** Verified 16 host fixtures, 32 groups each. All touch 5,780 voxels per output. Some now reach the earlier loop and begin the second at 15,16 or 17. The zero-start path would often fall back. This host-only screen uses one row of groups.

- **rt · The first loop can issue almost all writes** Verified host screen. Full emits 5,855 of 5,916 writes in the earlier loop. High spans seven different starts, mix has only 391 earlier writes. No overlapping voxels in the small screen. A general late-only split needs a fallback when there is little tail work.

- **rt · Thirteen full synthetic grids contain one to five runs per owner** Verified host counts for all 13 grids, no overlap or cross-lane alias, exactly 0 through 67 once in order per column. Earlier loop writes range from 0 to 207,624 per volume. The 33-group screen overestimated how much early work dominates on full. Repeat counts are fixture-specific.

- **rt · Single-dispatch tail path is ready for variable starts** Verified four new producer assemblies and a compiled writer. The command driver now supports one complete shader invocation plus the optional clear and post-pass. The original 41 build runs, 410 images and 328 timing observations pass defer_suite.py audit.

- **rt · Variable tails are correct in a single-command replay** Verified all 50 images, 194,917 deferred voxels, 47,843 earlier writes, zero deviations from CPU bounds or cutoff. Preliminary MSC 251 µs vs 194, direct-tail 211. Empty second pass 246. Prior zero-only version 200 defers just 39,168 voxels. This result requires a wider panel.

- **rt · Tail-only cost depends on the interval distribution** Verified 480 additional images, records exactly match host expectations even with nonzero starts. Sibling host interval counts agree. Preliminary paired MSC tail deltas range from −27.7% to +5.6% with large clock variation on short commands. t-full only −2.8% with 35,136 of 242,760 writes moved, t-mid2 slower. Earlier ranges now merit a separate treatment.

- **rt · Both volume loops can emit bounded lists in AIR** Verified eight new producer library assemblies and a Metal consumer. The checked bindings require one thread per writable column, valid XY, independent output volumes, no intervening reads and scratch at descriptor 319. On-device results pending.

- **rt · All intervals and the one-slot fallback execute correctly** Verified 80 additional images. Six slots preserve all writes. With one, 3,570 records cover 100,530 layers, remaining layers and exact bitsets agree with the original. Preliminary high MSC 338→347 µs, paired median −3%, direct 357→325. One-slot GPU time varies by route. No general advantage demonstrated yet.

- **rt · The initial range list loses its benefit when writes split repeatedly** Verified 280 more surfaces, no span mismatches. Preliminary six-slot MSC −24.9% on the single-range case, +45.6% on short and +17.9% on b4, slower for all the other multi-range cases too. Reject this implementation as a general optimization.

- **rt · The second encoder is the main source of the multi-range regression** Verified all 150 images. A strict no-overlap check failed. Saved measurements show tiny timestamp overlaps, maximum 0.089 µs per invocation after warmup. Keep command duration as the performance metric and subtract the overlap when computing the union. Preliminary second-encoder medians 46 µs base, 311 short, 122 high, 143 full and 281 b4. Short producer took 198 vs stock 314, so optimize the consumer first.

- **rt · Five alternatives compiled for identical producer records** Verified all five MSL libraries assembled and prior checks still pass. Each plan has its own native archive and dispatch height. No result inferred from compilation.

- **rt · One thread per voxel recovers the writer cost without changing the producer** Verified 350 images and exact producer body and records. Preliminary short second pass 282→44 µs, b4 269→37, full 193→66. Paired total vs unmodified MSC −30%, −54%, −4%, −36%, −12% respectively. Four- and seventeen-layer variants often regress. The base run was unusually slow overall, so do not compare absolute times between panels.

- **rt · All 32 variable-depth cases are recoverable** Verified 139 build runs and 1,390 image checks, 1,330 timed samples, 50 rows with per-encoder times. See rt/raw/depth/panel-scores.csv and panel-stages.csv. The earlier zero-start suite is separate.

- **rt · Apple mem2reg produces three counter phis on MSC input** Verified MSC promotion with three phis. Stock opt rejects the air64 architecture. Apple metal-opt rejects the direct module due to missing max_device_buffers metadata. No device speed inference.

- **rt · Target-neutral LLVM finds matching phis on both IR paths** Verified stock opt rejects all four unchanged target triples. metal-opt accepts both MSC inputs. After renaming SSA values in block order, both tools agree on every incoming edge. The temporary target-neutral route works on direct too. Four libraries assembled after inserting only the three phis, replacing count uses and dropping two reads. No native register claim.

- **rt · Counter promotion preserves all records with mixed timing evidence** Verified identical intermediate bytes and consumer bodies with 300 additional exact image comparisons. Eleven of twelve producer medians declined, but the unchanged consumer also varied materially. Whole-command paired promotion changes ranged from −15.4% to +10.2%. The SSA switch is a working option, not a proven standalone speedup.

- **rt · An overlapping write makes the overflow mask observable** Verified 172,105 overlapping layer writes per volume. Original and masked one-slot variants match on both routes. Removing only mask writes causes exactly 1,094,478 and 388,140 wrong bytes in volumes 284 and 283 respectively on each path. Six-slot lists and voxel, cursor and selection variants agree exactly. This is an intentionally modified shader for correctness only.

- **rt · Paired single-dispatch test across eight input and list combinations** Verified 400 more image comparisons, with 8 panels × 5 builds × 10 measured command times. All voxel records match across routes. Preliminary 15/16 paired medians favor the split. 8bbc short MSC regressed 3.7%, random-order 776d high improved 71% on both. Unchanged shader plus empty second pass ranged from −8 to +37%.

- **rt · All seven store pairs match, three MSC signatures move the heap** Verified by offline inspection. All 14 AIR modules contain the paired loops. 87df, 8a7b and bc6c use MSC heap argument %7 instead of %6. Applying the older two-program rewrite blindly would select the root argument. No such mismatched module was dispatched.

- **rt · Store and exit checks reject 322 local mutations** Verified offline on the 14 originals and 14 renamed inputs. Rejected 23 edits per module, including branch, channel, threshold, extra effect, alias use and loop budget changes. Some mutations are deliberately malformed. Admission remains conditional on unique XY, nonaliasing bindings, bounds and dispatch order.

- **rt · Build a heap-independent pair of producer variants for every Gather** Verified assembly and container reconstruction for 7 MSC and 7 direct AIR inputs, with original binding locations 0–2 and no heap slot for temporary data. Compilation alone does not establish that a pipeline accepts the new ABI.

- **rt · Metal reflects the new range argument after strict archive reload** Verified M5 Pro. 14 originals have bindings 0–2. All 14 transformed PSOs show an additional used read-write buffer named ranges at index 3. All 28 strict lookups succeed at width 32 with zero static threadgroup memory. No dispatch in this probe.

- **rt · Dedicated buffer ABI reproduces saved images and range bytes** Verified 80 exact image checks on 776d curve and 8bbc mix, including the old saved results. The four new lists match the prior heap records and reconstructed intervals. Preliminary paired reductions 19–45%. The curve command took over 1 ms here and far less in the old run, so do not compare absolute timings between runs.

- **rt · Static layouts differ in sampler, constant and indirect reads** Verified from the seven graphs. The comparison sampler is 6 on four programs and 7 on three. Constant tables span 70 to 78 entries. 87df, 8a7b and bc6c require an extra typed resource at 21 and each contain 32 reads with dynamic offsets into buffer 116. All constant raw extents end at or before byte 3412.

- **rt · CPU rejects the initial 64-layer auxiliary mask texture** Verified host rejection on 87df, 8a7b and bc6c. The first group accesses layer 197 of the 64-layer mask and 31 first-lane values differ. No GPU submission for these inputs. Other four programs accepted both one-group probes.

- **rt · Auxiliary mask bounds explained and checked on 33 groups** Source and host. The saturated index times 32 selects bins 0–32 with six layers per bin, including +5. The first-lane source is the linear thread ID, and the upper bits are zero for all 32 invocations. All seven host walks passed for 87 columns each. The three extended paths reached layer 197 and used 4,876 lane reduction operations.

- **rt · Full host walks cover exactly 3,570 columns on all seven programs** Verified in the restricted host model on synthetic zero-mask inputs. All 7 grids passed. Each wrote exactly 242,760 voxels per volume, with one owner for the full 68-layer history of each column. The three larger layouts evaluated 150,436 reduction lane-operations each, with no reads of typed slot 21. No device claims yet.

- **rt · Positive and negative dynamic mask controls** Verified in the host model. Bit 0 reaches 284 additional typed operations, raw end 176 and maximum layer 197 for each. The float-one bit pattern is an invalid selector word with high bits set. Host rejection includes layer 215 and offset 109,328. The earlier 197 upper limit applies to the initial bin lookup and to the valid fixture masks only. Do not dispatch the rejected case.

- **rt · One-bit selector passes full host access checks** Verified host walks. 150,436 typed operations and 300,872 lane reductions each, maximum end 176 bytes in raw buffer 116. All have 3,570 unique columns. The zero-valued extra payload might hide work or numerical differences on hardware.

- **rt · First full executions of 87df and 84ea match across GPU paths** Verified 120/120 exact device comparisons with and without the one-bit mask. All predicted 12,528 records per grid agree. Host disagreements above 1e-4 concentrate on 287, 10,602 floats on 87df and 46,668 on 84ea. Preliminary matched split gains 11–45%. Mask sensitivity is unproven.

- **rt · All seven complete Gather programs now execute through both backends** Verified 400/400 exact output surfaces relative to original MSC, 20 complete list comparisons with 12,528 records each, and independent native hashes on all. Preliminary 20/20 paired medians improve 11.5–47.8%. CPU errors above 1e-4 occur on surface 287. The additional zero payload is not a demonstrated output sensitivity case.

- **rt · Observed exponential table explains 87df, misses smaller siblings** Verified CPU intervention. Four larger-program panels drop from 10,602 to 1 differences above threshold per grid, including both masks on 87df. Other six panels still have 46,668. Only 2 of 225,654 inputs hit the table there. Toggling the mask alone with zero typed payload leaves all ten outputs unchanged on both host and M5.

- **rt · All six exp2 kernels agree on the additional 5,965 inputs** Verified complete GPU output equality and unchanged control suffix. Of 5,965 new inputs, 2,716 rounded to nearest, 2,124 were one step higher, 1,118 one lower and 7 two lower. This is a standalone numerical control.

- **rt · Expanded exp2 lookup reduces smaller-shader errors to six words** Verified on the host. All 225,654 requests per grid were covered and 87,041 output words of exp2 changed. On each of the six panels, disagreements above the 1e-4 diagnostic threshold fell from 46,668 to 6. Block visits, resource counts and interval events stayed identical. This leaves residual model differences.

- **rt · Per-lane typed-read traces match across 12 diagnostic PSOs** Verified 12 sets of 32,768 exact lane records and 120 unchanged images. Mask 1 causes 150,436 unsigned reads per grid with index sum 75,218. Mask zero causes none. Both paths match the host including per-lane sums of the returned markers. This supplies evidence of real typed operations despite identical final surfaces. Diagnostic clocks excluded.

- **rt · Full-family audit passes, move to sparse dispatch costs** Verified saved family artifacts on this device. The measured split gains come from a full row-major list of 1,024 groups. Smaller or scattered lists still lack a cost threshold. No runtime or shared implementation changes.

- **rt · Sparse prefixes expose a cost crossover and little benefit from a smaller clear** Verified 300 surfaces, intact guards and all poison records. Preliminary both clears lose for 16 and 64 groups. Random 256 improves 21–23%, random 1024 improves 76%. Row 512 regresses 5–6%. Header-only clear changes paired times by −4 to +3% versus full clear.

- **rt · Both sparsity and order determine the value of deferred volume writes** Verified all 900 surfaces using full-grid predictions masked to the dispatched tiles. Preliminary both clears slow all 16- and 64-group panels. At 256 groups, full clearing regresses 7–16% packed but improves 17–28% random. Header-only versus complete clear has a median paired change of −0.66%. A group-count-only choice would miss the crossover.

- **rt · Eight candidates per tile suffice for the checked geometry** Verified 672 tile footprints of six possible columns and 352 of eight. The map is injective within each footprint, subject to a single owner of each output column. Six assembled producers and a writer await execution. Only the active prefix of scratch needs to be allocated.

- **rt · Compacting the writer restores the scattered-store cost** Verified 360 surfaces. Preliminary. At 64 groups the list writer is 7% faster than dense but 10–12% slower than stock. At 1,024 scattered groups it is 296% slower than dense. With the producer about 160–164 µs, the consumer grows from 32 to 621 µs, losing almost the whole gain. The same number of compact groups on packed rows takes 31 µs for the consumer.

- **rt · Compaction penalty reproduces on direct 87df and MSC 84ea** Verified 560 more exact image comparisons. Preliminary on 1,024 scattered groups, writer time increases from 30 to 580 µs on 87df and 33 to 561 on 84ea while producer times differ by under 6 µs. Following the list keeps scattered stores. Compaction loses on 256 groups in both scattered cases too.

- **rt · GPU list ordering recovers most of the locality loss with unchanged MSC** Verified 420 image checks and identical main hashes for the ordering controls. Preliminary full scattered median 787 µs stock, 778 copy, 226 preordered, 233 rank, 240 network and 190 dense split. Rank helper median 3.7 µs. Morton input regressed about 27% in a noisy panel. Reordering is restricted to the synthetic independent tiles.

- **rt · GPU ranking transfers to private 87df direct and private 84ea MSC** Verified another 910 image checks. Preliminary full scattered medians 828→305 µs direct and 811→246 MSC. Copy controls 852 and 797. At 256 scattered groups rank saves 16% and 14% respectively. On orderly lists it can regress. Measured rank encoder time around 3.7–3.9 µs at full scattered grids.

- **rt · Holding tile membership fixed separates order from workload** Verified all 360 surfaces. Preliminary on the full shuffled grid, stock 785 µs, row 258, column 252, Morton 283, block 285 and dense split 222. Sixteen-key chunks still cost 656 µs stock. Fresh targets improve 56–65% on those chunks. At 256 already ordered keys, every reranking regressed.

- **rt · Order controls transfer at fixed membership** Verified another 780 exact image checks. Preliminary on all three full shuffled panels, column ranking drops GPU time by 66–70%. On 256 already ordered keys, row-ranking adds 3–6% and column-ranking adds 9–20%. No universal order established.

- **rt · Order controls audited, expand static scope beyond active Gather variants** Verified 39 saved ordering panels, 2470 surface comparisons and unchanged archived shader bodies for the ordering controls. The retained log lists more Gather variants than the timing table. No measured benefit may be assigned to dormant programs.

- **rt · Static coverage expands from seven timed to 32 registered Gather variants** Verified local inventory. 2,682 first-seen compute IDs all have containers. Of the 124 name-selected programs, all 32 Gather and 82 other graphs exported. Ten helpers hit an unsupported AtomicRmw in the study serializer. Every Gather program uses 8×4 groups, 12 static texture stores and either two or six buffer reads. Only the original seven have timing attribution here.

- **rt · Atomic effects recovered in ten producer candidates** Verified static export of 10/10 former panics, with 13 LDS Add, 3 Or and two dx.op.atom declarations/calls in live graphs. Two controls have identical SSA, root and layout hashes. No atomic execution or CAS behavior inferred.

- **rt · Live-plan inventory covers 2666 of 2682 compute registrations** Verified static graphs for 1488 of 1490 programs with AMD buffer stores. Both missing writers hit an unnamed struct in the export adapter. Others include WinMac lane mask join rejections. A registry entry alone gives no proof of runtime execution.

- **rt · All 1490 writer graphs and all 635 timed compute hashes recovered** Verified static coverage 2669/2682. Two formerly blocked writers emit CAS and eight raw stores each. A control with local atomics retains byte-identical SSA, layout and root. All 635 timed keys present with total historical 35.6343 ms/frame as summed from that file. The 13 remaining trace programs reject lane-mask joins. No claim of exact runtime flag parity or shader performance.

- **rt · One close classification writer among 25680 buffer payloads** Verified static matching. 115 hashes have an 8-bit candidate and 26 of them a nearby atomic index. Requiring both within one edge leaves four typed alternatives from only 690e (CS_ClassifyRayTiles). All six CS_ClassifyTiles variants directly pack at bit 16. Source inspection suggests matching dimensions and 32 classes on 690e. Runtime association unknown.

- **rt · Classifier and 25 extra consumers compile on both routes** Verified 26 matching root blobs, 26 matching live call multisets at DXIL, 52 libraries. The classifier in each AIR has five SIMD OR and four max calls, including apparently duplicated inputs, plus two atomic adds. No dispatch results yet.

- **rt · Frozen volume pass accepts all 50 new consumer modules** Verified transformation and library emission on all 25 additional consumer graphs via MSC and direct. This is compile coverage only. Host-side alias, list, and extent checks still required.

- **rt · 102 out-of-sample strict pipeline lookups and reflections pass** Verified on M5 Pro. Both classifier PSOs and 50 base consumers reflect slots 0..2, the 50 extra transformed consumers also expose active read-write buffer 3. SIMD width 32 and zero static scratch throughout. Successful creation establishes no runtime speed or image result.

- **rt · 34 candidate list address and coordinate relations checked by solver** Verified against the exported graphs for all 32 consumer ordinals and two producer streams. 364 selected checks include shift and division conditions. Both sides use raw heap 117 bytes 2416 and 2420. Consumers index groupX + W*H*class and mask X/Y to one byte each. Requires synthetic binding identity, lane range, 8-bit group coordinates and uniform list data. No proof of runtime association, resource bounds or store independence.

- **rt · Unreduced solver cases and 100 negative controls** Verified unsatisfiable mismatch queries for 34 original slices. All 68 counterexamples found including wrong class base, changing Y extraction to bit 16, halving the counter stride, and allowing x=256. All 32 extra group-ID uses reject. Operand histories and masks on unrelated paths are outside these queries.

- **rt · Checked host classifier with complete synthetic bindings** Verified CPU model across 15 cases and 13840 groups including non-power-of-two dimensions. 1171 operations, 19 raw sites, maximum byte end 2800, 8 texture reads. Checked class formula and XY uniqueness, integer typed branch, division/shift and bounds. First-lane differences on the flat ID are expected before masking. Upper half zero on stream 280 so far. Stream 279 has four FP16 patterns.

- **rt · 184630 classifier records match the CPU on M5 Pro** Verified 150 GPU dispatches, 1730 nonempty lists. Per-class multisets, counters, unused elements and guards pass. All ten 1024-tile class-18 lists have distinct order hashes. Preliminary median consecutive Manhattan step 13.185 tiles and only 0.5% right neighbors. 560-tile mixed class shows similar disorder. Standalone dispatch times include substantial command overhead.

- **rt · Direct sharing of a GPU-produced list validates 840 Gather surfaces** Verified 14 panels, 6 paths, 10 expected surfaces per final snapshot, unchanged classifier backing and scratch checks. Includes 31x17, 2 through 1024 entries and high-half data. Preliminary column rank saved 43–59% on four 1024-tile panels. Dense split saved 49–70%. Both generally cost time on small classes. Device clocks varied substantially. Classification outside timing, no live link inferred.

- **rt · Fresh classification plus GPU indirect dispatch retains large-grid gains** Verified 1092 commands with fresh classification, 443976 selected entries, 840 final image checks. All four full synthetic panels saved 44–56% with column rank and 51–69% with deferred writes. Both beat their route in all 48 paired full-grid trials. 560 entries retained 31% and 35%. Two 256-entry bands regressed 1–5%. Large roughly 240 us fixed main stage in tiny indirect trials needs a matched direct control. Timings preliminary.

- **rt · Classification checkpoint and standalone audit pass** Verified the census, 102 holdout pipelines, solver counterexamples, classifier output sets, command timings, archive hashes and both linked dispatch panels from preserved data. A previous dynamic log redirection was prevented by the shell protection hook. The audit used an explicit append-only evidence log.

- **rt · Matched indirect controls reject a 240 us explanation** Verified 624 fresh commands and all 480 final surface checks. Preliminary two-entry case measured the main at 243.04, 244.44 and 242.92 microseconds for direct count, preset and GPU indirect alike. The 18-entry main measured 61.71, 61.79 and 61.75. Paired differences change sign. No fixed indirect penalty established. Device clock, cache and fixture dependence remain open.

- **rt · Seven-class composite reference closes every output column** Verified host partition in all six scenarios. Each has 1024 distinct tiles, 3570 disjoint columns, 12528 interval records. Rows and mixed use the same counts 148+6×146. Heavy and band use 640+6×64. Also single-class and four-class cases. No GPU multi-program results yet.

- **rt · Bounded GPU reorder across seven or more classes passes fault controls** Verified 480 class cases on M5. 232 ranked, 196 copied, 15 empty. 22 malformed coordinates or duplicates detected and copied, 15 overfull counts flagged without writes. An invalid count remains unsafe to dispatch and must be rejected by the caller. No mutation of source or guard regions.

- **rt · One classification feeds seven complete Gather programs** Verified 936 commands, 6552 indirect calls, 958464 key memberships, 1440 surface checks on synthetic resources. All range scratch records matched. Preliminary split saved 36–42% on interleaved near-equal classes, 30–35% on interleaved 640+6×64, 28–29% on bands with those same counts, and 52–59% on one full class. Equal-count contiguous results noisy with copy controls spanning −17% to +14%. The threshold cannot detect spatial cost.

- **rt · Queued rotations confirm the spatial cost and reject a count-only model** Verified an independent 936 commands and 1440 bookend image checks. Measured within-rotation gaps fell to 69–138 us. Preliminary split saved 37–45% on equal mixed classes versus 5–11% with just 7/12 wins on contiguous classes at identical counts. Column rank gained little on these interleaved small lists. Split saved 37% with one 640-entry scattered class and 28–29% in bands. Effects hold on both routes. Copy controls remain noisy, especially for rows.

- **rt · Classifier milestone and upstream review handoff** Verified saved audits complete. Seven indirect dispatches can share a final pass for disjoint synthetic tiles under the tested contracts. Guaranteed exclusive ownership and real producer connectivity remain unresolved.

- **replay · Replay and research refresh through PR 182** Source. Heads of 56, 58, 68, 71 unchanged. 4c2f38d concerns shadow blur. PR59 at 9d483d5 shares all seven matrix sources with our replay base except a bridge-only switch. PR158 leaves counted paths alone. PR comments citing earlier numbers do not constitute independent reproduction.

- **replay · Guarded PR59 and compiler comparison pilot** Verified 24 arrays matched CPU and each other, eight samples per arm. Eligible K1536 used the guarded kernel on every segment, 80×264×72 took CPU fallback. Preliminary K1536 stock 3962, source 150, guarded stock 134, modified AIR 126 µs. Tiny runs depend on device speed.

- **replay · Guard hit and miss costs under one descriptor layout** Verified 176/176 complete arrays match CPU. 2496 guarded native, 576 CPU fallback, 832 forced GPU fallback segments across both guarded modes. Preliminary K1536 in µs, 3797–3968 stock, 146–148 WinMac passes, 146–148 direct graph, 123–125 specialized AIR, 134–135 guarded stock, 121–122 MSL. Forced misses took 170 with the compiler fallback and 4002 with stock.

- **replay · Exceptional inputs on supported mixed-kernel grids** Verified 120 stable arrays with no differences vs translated stock. Including NaNs, all guards intact. CPU comparison is intentionally a placeholder in this group. No inference of universal mixed-precision equivalence.

- **replay · Guarded matrix milestone to native image stores** Verified all 320 arrays including pilot and the seven archived main hashes across all five panels. Results concern aligned layouts and do not test the bridge fingerprint.

- **agx · M5 store signature misses a related form** Preliminary. At offset +9, 0x81 instead of 0x80 occurs 575 times among 2247 loose candidates. No other byte there. Gather 776d has 19 candidates in each build and 12 static AIR write calls. This identifies an experiment, not a count of instructions.

- **agx · 36 control programs for native store framing** Verified 36/36 runs, 44 source writes and 44 matching regions. Ten read or buffer controls have none. Four adjacent writes on an 18-byte stride followed by stop. +5 bit 4 distinguishes observed 3D stores and +3 bit 2 tracks half vs float. These are correlations. No 0x81 yet.

- **agx · Destination permutation isolates different stages** Verified 174 programs on two seeds, 438/438 store regions. 60 bare-binding pairs change only +8 and/or +10 at one or more stores. Heap permutations can leave main identical while changing the constant program. No isolated color permutation in this set.

- **agx · Main versus constant program destination fields change execution** Verified 90 edits × two seeds, all CPU and donor image bytes correct. 30 change main only, 60 change only constant_program. Skipped 30 direct array or texture-buffer pairs. Their main prediction matched but the constant program differed as well. An archived main alone is insufficient for comparing work.

- **agx · Four-image destination predictor on unseen formats** Verified 90 held-out programs × two inputs. Full text predictions passed for 30/30 constant and 18/30 direct pairs, all 96 edited executions matched donor and CPU. The 12 direct misses were 2D arrays and texture buffers, skipped per full-text gate.

- **agx · Descriptor pressure breaks two more public byte gates** Verified 36 device passes. Public signature sees 221/336 writes. Preliminary extension accepts 0x3d at byte 0 and 0x82 at +7 and finds all 336. No 0x81 at +9, so texture count alone is insufficient. Still need independent negatives and exact substitutions.

- **agx · Unobservable high-bit swap rejected by test oracle** Verified negative. A repeating 0123 palette cannot see a swap by four. The changed-output assertion refused the ninth pair. The first eight changed on both seeds. No evidence from the vacuous pair.

- **agx · Thirty-two bound textures and two extended store forms** Verified 32/32 unforeseen assignments of 5–32 dense direct 2D or 3D textures. 480 redirected stores include 49 with +7=82 and 44 with leader bit 3. Both seeds on all 32 exact donor edits agreed with CPU and donor and changed output. The field is not a stable user slot.

- **agx · Audit complete GPU text and relocation symbols in 453 earlier pairs** Verified 411 equal-main pairs all have equal complete text, relocation records, GPU metadata and architecture-specific link metadata. All differ in stats metadata. Three 9a6e pairs differ in GPU link metadata length, 408 vs 400 bytes. Six of 41 changed LDS bodies also differ in the prefix. Runtime post-link equality remains unknown.

- **agx · Live constant sweep does not reproduce 0x81** Verified 22×2 arrays and 88 locations. +10 changes from 0x60 to the 0xc0 family between 29 and 31 vectors, while +9 stays 0x80. Preliminary widened selector matched 2274 source writes across the earlier 382 controls vs 1921 public gates.

- **agx · Mip level isolates byte 14 independently of heap stride** Verified 112 selected-level outputs. Mip 1 or 2 changed +14 by 0x20 or 0x40 in all four groups with no other text changes. No +9=81 form. A read-write annotation alone also did not set the bit shared with arrays in WinMac controls.

- **agx · All-level mip edits verified on identical resources** Verified all 24 directed level permutations × 2 seeds. Only +14 bits 5 and 6 changed at 96 stores across direct and heap paths, moving the expected 8² or 8³ updates. No other text delta.

- **agx · Mip artifact recheck caught filename collisions** Negative. The first 24 paired executions verified at runtime but only half of the distinct files survived. Do not rely on the initial archive set. Previous experiment names had no internal dots.

- **agx · Mip edit evidence restored with unique names** Verified all 24 records are recoverable. Separate audit reads the original synthetic archive, all three levels per texture, each donor output and each edited archive. 48 edited dispatches pass both oracles.

- **agx · Full image controls agree on both offline targets and local archive** Verified 472/472 identical complete texts across G17g, G17S and local M5 Pro archives. 2634 synthetic writes, public signature matches 2279, restricted extension matches 2634, with 10 negative controls. This cannot compare hardware behavior on G17g.

- **agx · Texture store methods and corpus check** Verified 2634 matching coarse dimension and type predictions. 194 synthetic edits across main, prefix and level tests, each on two seeds. Ordinary 1D/2D and buffer writes overlap. No inference of signedness or texture format.

- **agx · Extended descriptor reproduced at selector 64** Verified 16 programs and 32 GPU outputs. +9 bit 0 flips at store 58 (zero-based) in the 64–112 cases on both strides. Preliminary packing of +3,8,9,10 gives consecutive indices from 6, crossing 63 there. 128 changes the start to 7 and seven high stores switch class.

- **agx · A repeated heap slot is hoisted** Verified sixteen readbacks. Changing lone target 0 to 64 moves the selected descriptor first and reassigns the other 64, changing both main and prefix. No donor substitution attempted for this confounded test.

- **agx · Equal frequencies isolate main, prefix still moves** Verified 16 arrays. Exactly two bytes in the first arm of the main differ by bit 0 of +9, but the constant program is allocated in reverse order of second-arm use and differs too. No edits executed.

- **agx · Opposite-arm schedule stabilizes the preamble** Verified six pairs differ only at +9 bit zero at two 18-byte regions for each pair, constant program included. Both input sets agree with the CPU for all eight kernels. No native substitution executed at this stage.

- **agx · The 0x81 store variant selects across 64 entries** Verified 12/12 edited runs redirected exactly the two intended textures in this allocation. Store selector 73 ↔ 9, 72 ↔ 8 and 71 ↔ 7 at 8 and 24-byte strides. The code preserves preamble and all other native words. No claim that selector 73 is logical slot 73.

- **agx · Packed seven-bit selector passes independent 2D and 3D edits** Verified 35/42 exact predictions, all 70 dispatches correct. Each bit isolated on five layouts including 3D float and uint, 2D float, half and signed integer. One high-bit repeat overlaps prior training. Texture buffer changed adjacent code and all seven edits were skipped.

- **agx · Matched volume writes in all complete Gather pairs** Verified static correlation. Every Gather has four 3D AIR calls and sixteen alternating 3D regions with two selectors. Original and split retain eight other regions too. Resolve 110/110 arms with one 3D AIR call have one matching window. All 138 arms without one have none. This is static evidence, not dynamic cost.

- **agx · Large-heap corpus cross-target validation** Verified 88/88 complete texts identical with runtime archives on both offline targets. 11384 synthetic write sites in this set including repeated controls. 4649 meet the original gate. The extended detector matches counts and coarse dimensions on all inputs. No claim of universal sensitivity.

- **agx · Native destination milestone to AIR** Verified the restricted high bit and coarse dimensions in controlled experiments. Seven texture-buffer substitutions were skipped. Exact post-link bytes, allocator invariants and untested encodings remain unresolved.

- **air · First unroll probe stopped at the ordering harness** Negative. The name check stopped after one warmup. No measurements used. Preserve the log for the next integration.

- **air · Apple unroll intervention isolates 8+8 native writes** Verified 50/50 images. Original and reprint have 16 3D sites in two backward spans (682,812 bytes). Each independent hint reduces exactly its 8 to 2, both to 4 total (184,200 bytes). Preliminary single run late 98 vs 149 µs. Strong clock variability. Do not score before reversals.

- **air · Late unroll hint vs explicit factors** Verified 500/500 summarized surface comparisons including controls. One late copy yields 10 native 3D stores total vs 12, 16 and 24 at factors 2, default and 8. Preliminary late-disable medians −20.0 to −44.7% in 8/8 private fixture-0 panels on two backends. Factor 2 mixed, 8 regresses. On shared fixture 3 late improves 3.7–12.1%, early-only within ±2.2%. Early loop inactive here.

- **air · Seven Gather programs with active early and late loops** Verified 1,100 image checks across 110 builds, 20 panels, ten timed single-grid commands after warmup. Native store counts 16→10 or 4 in all. Preliminary median of paired changes across panels early +2.95%, late −7.56%, both −8.28%, split −32.34%. Only split improved all 20. Large scatter. Equal store counts do not imply the same work.

- **air · Loop shape does not predict a general speedup** Verified 800/800 image checks. Preliminary row order both hints −6.4%/−10.6% late-only, +3.8%/+2.7% short prefixes and +10.1%/+2.6% mostly early, mixed mid2. In shuffled order ≤5.7% absolute across hints. Split improved all sixteen. Reject blanket disabling and retain this as an attribution probe.

- **air · Matched native evidence across backends and configurations** Verified 215 saved bodies from 49 panels. Same program, route and hint always repeated its native main including no-op reprint. Inferred backward spans always 682→184 early and 812→200 late on disable, 404 or 1,628 at explicit late factors 2 or 8. These are byte distances between recognized records.

- **air · Loop probe checkpoint to DXIL** Verified AIR proof. Speedup is input-sensitive. Keep the default for now. Unresolved whether the DXIL/MSC boundary retains a valid loop attachment.

- **msc · DXC reads genuine WinMac loop attachments** Verified 776d off is byte-identical at 71,864 bytes, one hint +80, both +92. Two distinct self-referencing nodes point to a single unroll-disable property. DXC places them on exactly the expected two conditional backedges. This checks disassembly, not independent DXIL validation.

- **msc · All 28 WinMac DXIL listings differ only by design** Verified 28/28 exact normalized listings, 7/7 exact binary controls, 28/28 same resource layout and root signature, 28 distinct loop IDs across 21 variants. See msc/raw/loop/dis.csv.

- **msc · Converter carries both Gather loop hints into AIR** Verified all 28 listings still pass. Seven re-emissions reproduce original metallib bytes, 21 changes each retain the expected number of loop hints and all four AIR texture writes. No conversion errors.

- **msc · Full local validator accepts attached DXIL** Verified default IDxcValidator call and result both S_OK, zero diagnostics in all 28 cases. This applies to the installed dylib. Independent negative control pending.

- **msc · Independent negative DXIL validation** Verified original returned success. IDxcValidator refused the 4,096-thread declaration with status 80aa0009 and a specific 1,024 limit diagnostic. See msc/raw/loop/oversize.log. Earlier 28 passes have an active semantic check.

- **msc · All post-MSC Gather hints reproduced from DXIL** Verified all 28 native mains match byte for byte, all 280 surfaces matched including references. All 21 edited metallibs differed in bytes despite matching native mains. An emitter can request this hint without an AIR round trip. No new speed claim.

- **msc · Live WinMac loop detection and count emission** Verified disabled builds recover all 12 prior DXIL container hashes across three matrix layouts, two view selections and with or without LDS proof. Four changes, all eight-trip loops with 32 shared loads and 64 FMad calls on h0, at different instruction positions. h1 and h2 unchanged. Repeated serializer calls give identical picks.

- **msc · DxcValidator accepts fixed two-way counts** Verified 24/24 statuses zero, no diagnostics. DXC shows a self-referencing loop with llvm.loop.unroll.count and a constant i32 2 on the intended backward branch, including the LDS proof path.

- **msc · Emitter matches independent two-way AIR placement** Verified normalized AIR listings match for all four. No other instruction or attribute changed. Container bytes differ, so test native output and actual replay. msc/raw/loop-matrix/converted.csv.

- **msc · Two provisional matches, one final changed container** Verified 768 no picks, final f842 changed and recovered with optimization off. fd46 first lowering selects a four-iteration arithmetic loop, later writer reports three barriers and its final container is unchanged. Its trace needs module checking. Do not conflate pass hits with selected binaries.

- **msc · Byte-checked candidate selection at return** Verified fd46 provisional module 18,548→18,632 bytes never returned. Both cases return the same 24,936-byte module with three barriers. All three writes of f842 equal its selected module, 45,268→45,348. Raw msc/raw/loop-matrix/modules.csv.

- **msc · Two-way count has little residual benefit with proven ranges** Verified 192 complete guarded outputs exactly match, all native pairs match by mode. Preliminary 64×1536×128 baseline 189.9→173.6 µs and SRV 176.0→160.1. With the LDS proof 154.6→152.5 and disjoint SRV plus proof 143.1→141.1. Reversed differences 8.6/8.9 vs 1.0/1.5%. Larger native code ran faster.

- **msc · K128 frequency-weighted loop comparison** Verified 528 GPU buffers stock-exact, 5,280,000 half positions, guards intact. 1,375,000 CPU mismatches are all NaN-to-NaN. Preliminary sum over 480 recorded dispatches 7.640→6.960 and 7.639→6.967 ms tagged. After LDS and SRV 5.757→5.663 and 5.754→5.651. Small incremental value.

- **msc · Loop controls complete to offline native discrepancies** Verified direct DXIL propagation gives the same native results as AIR treatment on all tested cases. Size is a poor proxy. The remaining marginal effect has narrow reach.

- **agx · Cross-target cohort started and 9a6e reprints checked** Verified G17g and G17S agree for each copy/same/early. All three offline mains match the original offline hash. Every runtime main matches the original runtime hash. Prefix, sampler relocation and GPU_METADATA match between original offline and runtime, while GPU_STATS_MD and GPU_LD_MD differ. macOS 26.6.2 uses the 26.x platform family.

- **agx · Official translator pass traces without native disassembly** Verified all five diagnostic settings preserve the synthetic archived main. -print-after-all emitted 56 AIR pass dumps and no machine code. -print-after-isel and -stats returned no text. Plugin pass manager trace works. This opens a direct stage attribution test beyond raw MSC output.

- **agx · Displacement pilot finds remote changes with matching targets** Verified ccb2 537 vs 537 identified records. 430 shift +4, three earlier distances change by +4 to matching end regions. a5dc 484 records, 330 shift −2 and three earlier distances change. 9a6e 546 match unshifted. Very high positional mismatch counts would misrepresent local changes.

- **agx · Operating system and descriptor controls** Verified 25 offline successes. All five preserve earlier 26.6 bytes with 26.6.2 and SDK 27.3, omitting max threads or printing the last AIR pass. A conflicting maximum of 64 is rejected for each kernel. 27.0 and 27.3 targets give equal bodies within the newer family, different from 26 and runtime in every case. These are compile-only targets.

- **agx · Apple-built offline archive runs on the M5 Pro** Verified strict hit and 512 words exact, including untouched lanes. Archive body equals prior metal-nt G17S. This establishes an unmodified official route for the synthetic control. The logging shows applegpu-nt then air-pack. Runtime post-link bytes are unknown.

- **agx · Full 131 MSC target panel and three reprints** Verified 131/131 original G17g-G17S text matches. Runtime agrees in 7/7 Gather, 67/124 Resolve. Of 57 differences, 38 equal sized, 19 unequal. Ordered branch anchors agree on 55, with a single cropped region in 49 cases. 73 changed displacements target the same branch ordinal neighborhood, 68 have literal 16-byte landing agreement. 9dc1 and d013 fail count equality. Prefixes all match.

- **agx · Offline packaging preserves disputed 9a6e region** Verified the Apple wrapper produced exactly the earlier offline 288,446-byte main. The local runtime archived the other version. No byte patch and no inference about final linking.

- **agx · Standalone native slice and descriptor matrix** Verified all archives opened. Original device only hit with 32 plus 32×1×1. Unfixed runtime, packaged metal-tt and thin metal-nt G17S hit only with max 32 and no required dimensions. Unbound G17S only hits default. Wrong function and G17g miss all three, even when G17g has the same main bytes. Use these controls to reject implicit fallback.

- **agx · Required shape is a hidden difference in exported scripts** Verified exported JSON for both contains the same maximum with no required shape. The extra field documented by the installed metal4-pipelines-script(5) is accepted in the minimal script. The resulting fixed.gpu now hits only the exact descriptor and has the original offline main, still 66 bytes different.

- **agx · Original script now reproduces the archive key after one field** Verified native mains identical to fixed.gpu including the 66-byte discrepancy. The original export matches only max 32. Restored script matches only the max 32 plus required 32×1×1 descriptor. This is a concrete lookup failure independent of instruction content.

- **agx · Direct AIR 131-program offline comparison** Verified 131/131 full offline G17g vs G17S text and relocation matches. Runtime agrees on 130/131 bodies. One equal-length ad87 difference in nine cropped regions. Original MSC version of ad87 also differs. Counts cannot rank backend performance.

- **agx · Prebuilt G17S archives dispatch the complete Resolve program** Verified 49 final arrays of 8,192 RGBA values exactly equal to the CPU fixture, guards untouched, all archived hashes checked, ten measurements each excluding warmup. Preliminary paired medians across panels thin +2.61%, restored −1.30% vs runtime with wide scatter between identical native bodies. No speed attribution or proof of post-link bytes or disputed region coverage.

- **agx · Correction — same-key PSOs followed the first body** Verified 54/54 outputs equal the FIRST body loaded in each process. Only 18/54 follow the individual archive selection. Earlier tt/device.csv still verifies matched output but is inconclusive as a same-key native A/B. Withdraw variant-specific timings. Check exact replay object lifetimes and all single-process tests.

- **agx · Isolated Resolve archive dispatches** Verified on GPU. 35/35 isolated trials across five synthetic inputs, four max-only and three fixed archives, matched the full CPU RGBA32F buffer plus previous guard checks. Two distinct archive body hashes. Unpaired timestamps only. Reachability of the altered region and exact linked bytes remain unknown.

- **agx · New function requests vs actual function identity** Verified. All 18 fresh-process patched results correct. In-process new descriptors, function requests and repeat source compilation returned identical function objects (even with different library objects) and 162/162 results matched the first body. Separate file copies of identical AIR returned different functions and 54/54 ran the donor. Distinct originals 18/18. Equal GPU resource IDs even across controls are uninformative. The prior Resolve host used separate files, so the first-body inference needs refinement.

- **agx · Object lifetime predicts the first-body effect** Verified here. Retaining the first function with the same URL, separate in-memory data or repeated access to one library gives 216/216 first outputs. Letting URL libraries and functions leave scope, keeping PSOs only, gives all 108 intended results even with one URL. Source compilation still shares the function. In the actual Resolve host all 10 subsequent creations had both first weak references nil. Preliminary support for its loading pattern. Isolated runs remain the correctness evidence.

- **agx · Descriptor lookup vs dispatch identity** Verified strict lookup distinguishes default, max64 and required 64×1×1 plus max64. 54/54 synthetic outputs fit the first body for each maximum, combining fixed and unspecified shapes. Only 36 fit grouping by all three descriptors. The air-nt plugin key also groups by maximum. A connection to a particular cache layer is preliminary.

- **agx · Fixed width must match the declared maximum in this offline path** Verified negative. A fresh kernel reading threads_per_threadgroup compiles with max64. Adding a required 16×1×1 caused metal-nt to reject the 16 vs 64 count mismatch. No GPU dispatch with that descriptor.

- **agx · Unmodified thread count queries** Verified all four native mains identical at 144 bytes. All 288 dispatches returned exact sizes, dependent arithmetic, global and local indices with all guards intact. No evidence so far of a user-visible issue on normally emitted archives.

- **agx · Constant thread count with three distinct 2D layouts** Verified 288/288 exact GPU results with four byte-identical 152-byte mains. Combined with the 1D control these 576 unmodified dispatches show no size-related correctness problem. No general statement about specialized kernels.

- **agx · Strict key recovery and diagnostic field audit** Verified all 40 recorded strict misses carry the HASH from the MTLB function. The required shape changes the air-nt field and a maximum changes the plugin field. All 54 same-function synthetic outputs fit first-by-maximum. This is an observation of this device and API, not a cache specification.

- **agx · Two ambiguous alignments and all sampler relocations** Verified 1,556 paired constant sampler references agree on type, symbol and following eight bytes. 246 offsets move in eight programs. Only d013 differs in GPU_METADATA at offsets 208 and 220, 144→160. 9dc1 and d013 allow five and two drop points preserving target ordinal. Candidate indices 273 and 218 win a distance tie-breaker. Neither resolves instruction semantics.

- **agx · Metadata table hypotheses** Preliminary. Root inner table field 28 tracks 256, 1024 and 2048 known shared bytes. Fields 14 and 41 agree on 1616 for 9a6e and 1680 for runtime d013, zero on small kernels. Field 0 reaches 126 on large shaders. No assignments of spill or register meaning yet. Public profiler estimates liveness via its own decode.

- **agx · Native cohort and archive control audit** Verified all saved audit commands exited successfully without launching new compiler or GPU work. The report now distinguishes the initial small comparison from the full cohort and isolated device checks.

- **agx · Known shared sizes separate two metadata quantities** Verified 24/24 exact GPU buffers. All 12 shared cases have f28 equal to source bytes rounded to 4, side2 one quarter that, and Metal reporting bytes rounded to 16. All private cases have zeros there. Large private arrays raise f14=f41 in steps of 16, 128 uint →528. Small uint arrays keep zeros and grow f0. Preliminary private-memory interpretation.

- **agx · Array-free live values reproduce private field growth** Verified 10/10 exact GPU outputs. 32 and 64 live uint give f0=34 and 66. 128 and 160 reach 126 with f14=f41 of 32 and 160. The ushort forms stop at 69 and 85 with zero private fields. Evidence for a compiler allocation metric and spill storage, no hardware counter yet. AGX2.xml stack 35/b5 bytes absent on the 128-private control.

- **agx · Private array and array-free thresholds** Verified 211 new exact GPU outputs. Across all 33 shared arrays f28=align4(bytes) and API length=align16(bytes). Nonzero private fields fit the +4 model across element widths. 16 to 17 uint and 32 to 36 ushort switch from zero to nonzero. All 52 live uint controls fit the f0 model, moving to nonzero f14 at 125. 41 half-width cases miss the same simple model. f14=f41 in all.

- **agx · Held-out private and allocation field predictions** Verified 164/164 additional output arrays. All specified predictions matched over 409 cases. f0 was predicted only for 32-bit live scalars. Private arrays with >64 bytes or >1 byte element of uchar use align16(bytes+4) here. At 249 live ushort we see a nonzero frame. This supports storage and allocation interpretation under these layouts, not hardware occupancy or per-dispatch traffic.

- **agx · Reject direct reuse of the published stack matcher** Verified negative. No 0x35 or 0xb5 at any tested even position in the sampled live uint 124–320 and 128 private program. 0x26 frequency rises with pressure but words can repeat without the expected offsets. No valid stack decode follows from this association.

- **agx · Two constant private memory access forms found** Verified 24 full GPU buffers with f14=528. Reads at k=0..32 tested here change only byte 143 in a 172-byte main, adding 2k. k=63..127 use a longer form. Constant writes change only the eight-byte window at 178. Offset k+1 explains probe bit changes, consistent with the extra four private bytes. No independent donor confirmation yet.

- **agx · Eleven private-slot displacement bits** Verified 54 checks. Read switches four to eight bytes between k=62 and 63. k+1 through 1024 maps to distinct bits in the extended read and store. 1,024-word write register context differs from 128, with the same layout shift. No assumption of other registers yet.

- **agx · Private slot predictions matched all 128 new main sections** Verified 128 new complete GPU arrays and exact whole native bodies for uint reads and writes across two allocation sizes, both short and long reads. Covers all predicted values. This step validates the controlled layouts only.

- **agx · Execution-verified private uint offset substitutions** Verified 128/128 strict archive substitutions reproduced the exact predicted CPU and donor array and changed every one of 64 lane results. All seven guards per lane unchanged. These are synthetic-only edits. No inference about execution of arbitrary matching bytes.

- **agx · First automatic spill substitutions and a negative control** Verified changing either side alone matches exchanging scalar inputs 0 and 7 in all 64 hash outputs. Changing both restores all originals. Duplicating a previously read slot alone disagrees on all 64. Inverting the final multiply gives a zero contribution in the inspected lanes. Do not assume ordinary reusable stack loads from the exchange result.

- **agx · Slot permutations across six pressure levels** Verified 78/78 additional exchanges match CPU and guards on 132–320 live uint programs. 73 change all 64 lane results, five coupled read/write exchanges restore the original. The separate duplicate control acts exactly like a zero last operand across all 64 lanes. Do not rely on repeated spill reads.

- **agx · Compiler loads differ by one bit for repeated scalar uses** Verified 12/12 exact GPU outputs. For 144, 160, and 192 live uints and two same-order hashes, 20, 36 and 67 slot pairs have masked byte 4 of 22 then 26 hex. Other schedules use other layouts or move values. Preliminary last-use bit at bit 34 of these eight-byte reads.

- **agx · One bit restores the missing scalar** Verified. The two duplicate archives differ by exactly bit 34 at the earlier read. With the bit cleared the duplicate gives the correct slot-1 value on all 64 lanes, versus an exact zero contribution with the bit set. Clearing it without a later duplicate preserved all outputs. No hardware implementation mechanism established.

- **agx · Repeated-use transfer to more operand pairs** Verified 40/40 exact full buffers. The retain-only controls have no changes and every repeated read gives the predicted substituted scalar. The isolated last-use comparison has only one direct zero-after-final observation. Scope is this static uint layout.

- **agx · Narrow scalar signatures on 1,735 synthetic objects** Verified 0 hits on 1,510 objects with zero private fields, no overlaps or offsets outside the reported frame. All 17 held-out pressure-positive uint programs matched, none of 14 pressure-positive ushort. Dynamic private arrays can also use other layouts. These are conservative candidates.

- **agx · Original RT and direct libraries match the pressure hypothesis** Verified 188 nonzero frames out of 262 objects. Every one has f0=126 and f14=f41. Both routes show 87/124 Resolve and 7/7 Gather. Nonzero median Resolve fields 1600 and 1648 bytes. 187/188 have a candidate, zero of 74 zero-frame objects. One direct cdfefd at 16 bytes missed. No out-of-frame or overlapping candidates. Exact contexts much rarer, especially Gather.

- **agx · Retained variants and false-positive controls** Verified 1905 distinct mains. Zero of 846 zero-frame objects had a candidate. 1054 of 1059 nonzero objects have one and 861 have at least one exact masked context. No out-of-bounds or overlapping matches. Every retained nonzero frame has f0=126, f14=f41. HairOnly 368→352 bytes with coloring while MatMul remains zero. Co-occurrence is evidence, not a per-instruction decoder accuracy rate.

- **agx · Same volatile load set and hash, opposite direction** Verified all 672 full output and guard buffers. Merely emitting independent loads in first-use order (reverse) changes f0 from 126 to 68 at 124–320 live words, f14=0 vs up to 800. A first timing pass showed large gaps but 169 adjacent intervals overlap, invalidating independent latency estimates.

- **agx · Independent load order changes pressure and GPU time** Verified 672/672 exact arrays, all ordered. 192 live volatile loads and the same barrier precede the first XOR in both inspected AIR inputs. Preliminary medians 320 words go 102.63/103.58→20.71/22.71 µs with first-use ordering, 256 go 59.29/64→17.21/17.67. At 64 words no clear benefit. Association with pressure, no causal isolation yet. Reordering volatile operations is not a generic optimization.

- **agx · Ordinary immutable loads remove the large order effect** Verified all 672 arrays and ordered intervals. f14=0 for all 28 ordinary builds. Preliminary 320 ascending vs first-use medians 27.92 vs 23.58 µs and 17.29 vs 19.33 reversed. First-use is slower at 192 and 256 on both orders. Do not add a general load reorder.

- **agx · Fence-free pure loads show the same negative result** Verified 672 full arrays with zero timestamp overlaps or private bytes. At 320 the paired first-use change was +1.36% and +1.47%. At 192 the sign flips. No evidence that rearranging ordinary reads helps.

- **agx · Known narrow values reduce storage without changing load order** Verified 672 full arrays with zero overlaps. Volatile, 320-word case f14 falls from 800 to 144. Preliminary medians 106/109 to 40/34 µs. At 192, 288→0 bytes and 38/36→15/15 µs. This requires a proven value bound and does not allow narrowing general input.

- **agx · Compiler stage evidence from 112 AIR modules** Verified every module preserves the intended number of loads and XORs. All up-front variants retain the full read set before first consumption. Removing volatile preserves 21/28 mains and changes exactly the seven ascending cases. The observed reduction of private storage therefore occurs downstream of the measured AIR.

- **agx · Pressure milestone and audit** Verified audit exit zero. 2,688 ordered GPU buffers and timestamps on four pressure comparison panels. Forty-one failed simple half-width predictions in the training set and the duplicate-slot negative control are documented. All held-out field predictions passed.

- **msc · Volatile scheduling effect has no direct counterpart in the retained IR** Verified no volatile tokens in any of 399 functions. The writer sets volatile bits to zero. Resolve has 110 atomic sites and 8,728 read plus 10,922 sample/gather sites on each route. Direct AIR has 160,519 ordinary loads vs 175,351 MSC. No general load reorder motivated. Resource and atomic semantics need independent proof.

- **msc · First pressure peaks in SSA** Verified static. MSC Gather 776d has 301 names at its maximum, one proven small and 104 loads. Resolve 9a6e has 289, 13 small and 121 loads. HairOnly has 207, 21 small. Direct AIR has 295 and 318 names on those first two programs. These are SSA counts without uniformity, coalescing or native register allocation.

- **msc · Liveness coverage and table-driven arithmetic opportunity** Verified 265 static scans. Peak live SSA names in Resolve have median 286 MSC and 309 direct. Only 9 and 8 respectively met a small integer proof at the peak. In the reference peak 28 device words feed a loop of four parallel selections. A similar loop is already in the checked slice. Hypothesis that loaded table rows can be consumed on demand or selected with one shared index.

- **msc · Checkpoint before the Resolve selector experiment** Source evidence. The selected inner loop uses an incrementing index starting at one. Four synchronized chains select one of seven sets of coefficients or a fallback. The 8-bit count, 16,384 safety limit and carried accumulator must be preserved. The numeric values of the existing replay fixtures permit a direct comparison.

- **air · Checked eight-row lookup model in the retained Resolve slice** Verified. Each of 7,936 word addresses matches byte 160 + 32*row + 4*channel in its 512-byte record. Columns arrive in a permuted order. Only the four row-zero words feed the preheader. Indices above seven take row zero. Confined to synthetic bindings.

- **air · Three alternate libraries with preserved scalar operation order** Verified compiler acceptance. Scalar and vector versions go from 76 loads to 52 and 49. Peeling has 83 and adds six KiB of library. These counts give no timing inference.

- **air · M5 Pro strict probe catches incorrect row choices** Verified. All six alternatives match both baselines exactly on 12 masks, max scaled CPU error 2.39e-6 across 636,303 nested iterations. Wrong row-zero control differs on nine masks per traversal. Scalar and vector forms give identical native bodies. f0 proxy goes 77 to 66 or 63 for peeling, f14 stays zero.

- **air · Lookup and guarded peeling timings** Verified 9,437,184 output words across both orders including IDs, controls and both baselines, max scaled CPU error below 2.39e-6. Preliminary median of paired changes over masks 0–8 and two orders. Peeling at counts 0–63 reduces union 30.5% and lane 39.1%, all 36 directional wins. At 0–15 union regresses up to 7.57%, lane up to 6.10%. Selecting load addresses costs up to 21.63% for union despite reduced footprint.

- **air · Selector boundary control and three additional schedules** Verified 245,760 words including IDs and baselines, independent CPU max scaled error below 2.39e-6. A single trial per mask is a smoke test. Synthetic count distribution and immutable data are explicit preconditions.

- **air · Predicating a finite prefix and letting Apple peel a bounded loop** Verified 15,728,640 matched words including controls and IDs. Split tail and explicit peeling have byte-identical archived bodies for both traversals. Preliminary over masks 0–8. Predication wins all 36 order and traversal pairs for 0–8, fixed 8 and 0–63 separately. Medians −6.2%/−11.2%, −15.3%/−17.0%, −41.3%/−47.2%. Fixed count 2 reverses the trade by +1.7%/+3.1%.

- **air · Host histograms explain count coverage and quantify fallback work** Verified 843,112 count decisions per 4,096-lane sweep. All counts 0–8 reached in r9, no fallback, 2,835,701 steps. For r64, 47 counts reached, 19,998,888 of 25,352,412 steps used the fallback. The edge table reaches both 254 and 255, count 1 covered by the other trials only.

- **air · Retained exit placement and stable middle split** Verified additional 15,728,640 exact output words. Preliminary keeping only step-three exit wins all 144 comparisons over masks 0–8 and both orders across four patterns, medians −5.9/−8.4%, −13.5/−16.3%, −7.1/−12.1%, −39.1/−46.8% (union/lane). This is in-sample schedule selection, smallest observed gain 0.55%. One-step exit occasionally regressed on r9.

- **air · Held-out bypass control** Verified 1,572,864 matched words. Preliminary 0.0% and −0.3% medians on the inactive path. The larger native body has little visible impact when every lane skips the inner loop.

- **air · Held-out record types, data and count distributions** Verified 7,864,320 matched words with active profiles and no observed GPU difference. Preliminary over 180 active direction, mask and order pairs, 168 reductions. Uneven median −16.6% union and −24.8% lane. Fixed count five regresses up to 3.70% and 2.23% even with favorable medians. No in-game distribution assumed.

- **air · Reproduced selector study and checkpoint for source coverage** Verified audits. Within-order inactive case 4 is within 1% but absolute GPU time differs by about 4× between orders. Timing conclusions use paired trials. SSA pressure measurement counts names and cannot by itself localize register costs.

- **rt · The intact replay can expose coefficient-selection errors** Verified. Zero earlier walks reached any selector. 166 reached the gate to b1131. The flag enables b1131. Count 3 or 4 with a zero fourth coefficient produces 64 or 96 visits to b1134 and different final typed colors in slot 292. One, zero and flag-off controls skip the inner loop, count nine takes the default row. No game resources needed.

- **rt · Selector chains precede both GPU backends** Verified 187 signatures in 58 Resolve programs, 6.767 ms of rounded historical program times. Matching case signatures in order at each stage, zero Gather hits. 34 sites retain one in-loop raw load through MSC, zero direct. Eleven MSC peak-name blocks match these signatures. This is neither an eligibility proof nor a runtime frequency estimate.

- **rt · Complete typed host pilots** Verified 13 profiles, 26 one-group walks. The repeat case makes the ninth count reuse row zero and its color differs from count eight. Reducing step-three coefficient also changes output. An initial assertion rejected normal partially active blocks in divergent tests. It now checks nonuniform operations separately and retains the zero-partial check for coherent inputs.

- **rt · All group-level reference checks pass at 8,192 lanes** Verified 26 walks. The uneven profile reaches 548,864 inner steps with 221,184 fallbacks. The uniform long profile reaches 1,769,472 steps and 1,310,720 fallbacks. No other matching block executes on these layouts. Three smaller counts share visible outputs by design and are covered by visit proofs.

- **rt · Conditional full-program AIR variants assembled on both frontends** Verified two repacks reproduce the prior controls bit for bit. The MSC count-only form, three schedules per frontend and two deliberately incorrect libraries assembled. Compilation does not show runtime equivalence.

- **rt · Full 9a6e probe and count-hoisting null result** Verified 22 accepted pipeline and case combinations match both typed buffers and the unused texture. Both intentional wrong-row controls alter all 32 active color words. MSC count-only and both repacks reproduce the corresponding baseline archived main exactly. All six schedules change native output.

- **rt · First whole-program selector timings show substantial dilution** Verified all active GPU words and native hashes. Preliminary MSC middle 115.50 to 115.23 µs at count 8, 116.70 to 115.17 µs uneven, 132.42 to 118.00 µs long. Full predication 117.10 µs long but 109.06 versus 107.78 µs on the bypass. Similar long result direct. Single-site gain is small without many fallback visits.

- **rt · Full selector panel and mask interaction candidate** Verified all 260 timed program/layout/order combinations match CPU and guard outputs, no reported timing overlap. Preliminary count-eight spread across 24 records improves about 4.05% MSC and 4.7% direct with predication. Explicit peeling costs about 5.06% and 4.58%. Count five middle split regresses about 1% on MSC. Repacked control shifts can approach 1.5%.

- **rt · Independent traversal and coefficient schedules combine correctly** Verified 12 strict pipelines match both CPU traversals at all outputs, and the six shared controls have the same native bodies as the prior pilot.

- **rt · Conditional structural screen and applicability** Verified structurally 123 of 187 loops in 48 programs pass on each frontend. Six coincide with an MSC peak-name block. The 64 with cases 2–7 remain ineligible including five MSC peaks. Only 9a6e has been executed with these changes. Immutable resources are a caller precondition.

- **rt · Non-additive whole-shader gains with local ownership** Verified 312 more CPU-matched pipeline and order combinations. Preliminary spread MSC times 142.56 baseline, 136.98 predication alone, 109.00 local only, 109.42 both. Long stress 132.98 local to 117.43 combined. The practical spread gain is overwhelmingly attributable to ownership, so skip blanket specialization.

- **rt · Selector timing and native audit** Verified 572 timed combinations across 13 profiles, 19 distinct library labels including controls. All variants keep f0 at 126. f14 changes 1616 to 1600 bytes for MSC middle, unchanged for MSC pred and direct. Preliminary excluding long, median additional gain of predication over local ownership is 0.41% MSC and 1.20% direct. No reliable spill causation.

- **rt · Equality site uses a different fallback and can run with the later site** Verified on CPU. Count eight and nine at half row-one weight change the final color. The early profile also reaches b1134 on half the visits. Constant 28 exceeded the prior per-block CPU cap at 257 and is rejected without GPU work. The earlier equality exit cannot reuse the monotone predicate as written.

- **rt · Shared flag activates two distinct selector exits** Verified 26 one-group reference walks across 13 admitted labels. Early and late visit totals for count eight are 672 and 336. For uneven they are 804 and 488. Full stock and paired-ownership outputs match. Count 28 stays outside this fixture.

- **rt · Equality guard counterexamples and full-reference coverage** Verified. Applying the range-loop schedule to equality without retaining the exit loses counts 2,3,5,6,7 in the middle schedule and 2 through 7 in full predication. Retained-exit model agrees for all 2,048 traces. All mutations refused. No intentionally unbounded library was dispatched.

- **rt · Full nested reference panel** Verified all 26 walks at 8,192 lanes, including the two different fallback choices, with exact ownership and output checks. Uneven reaches 205,824 early and 124,928 late steps. These layouts also execute the prior nested selection and divergent dimension tests.

- **rt · Equality-safe dual-loop pilot** Verified all 16 strict pipeline variants match the divergent fixture on both typed outputs and texture. Rebuilt late-only libraries are byte-identical to their previous controls. Raw results under rt/raw/coeff/early.

- **rt · Small full-program boundary suite completed** Verified all 208 one-group pipeline cases, including count 2 and 3 where non-monotonic exits matter. No typed or guard discrepancies. The long case remains excluded.

- **rt · Joint two-site effect survives the faster ownership path** Verified 416 additional 8,192-lane comparisons including strict archive hits, output guards and texture. Preliminary uneven MSC 221.51 → 202.99 µs for schedules, 179.02 → 171.58 on faster ownership, −4.27% incremental. Direct 211.93 → 198.72, 174.02 → 167.21, −3.81%. At eight, −2.09% and −2.50% incremental. At two, close to neutral. No real count distribution or frame-time claim.

- **rt · Extended selector screen** Verified both frontends can produce conditional edits in memory for all 187 sites each. This does not establish legality on arbitrary buffers, real reachability, pipeline creation or performance beyond the measured programs.

- **rt · Checkpoint before independent WinMac SSA specialization** Verified full reanalysis passes for both input families, including structural guard refusal, sticky exits, CPU and GPU outputs and counter checks. Conditional candidate counts are independent of real activation. No production change advised.

- **msc · Disposable compiler inspection and no-change controls** Verified byte identity of both SSA exports, wrapped DXIL, layouts and roots with the original and nested-owner compilers. Five live self-edges use separate empty exits on this module. Exported blocks 498 and 1134 are raw blocks 304 and 693. All incoming phi edges here are live.

- **msc · Live-graph edit placement** Source. Empty loop entries and exits on the pilot are real blocks. It is possible to emit the finite prefix into the entry with a new continued edge to the original loop and an exit merge. Keep the original bounded tail, split critical edges and check all uses of the old exit result.

- **msc · Live Rust selector guard** Verified scan-only output bytes match. The live detector finds the same five sites, one equality and four UGE with an invariant SRV count. The pilot checks the empty exit assumption rather than reconstructing source IDs.

- **msc · Prefix emitted at live WinMac SSA** Verified two exact unchanged controls, six altered DXIL and graph pairs with unchanged layout and serialized root. The full five-site transform changes the pilot from 1373 to 1388 live blocks and 75476 to 76976 live instructions. No performance inference from these counts.

- **msc · Both serializers accept the live-graph change** Verified 16 libraries. Four off controls are byte-identical to the two previously retained libraries per frontend, including nested ownership. Each changed graph survives DXIL disassembly and MSC, and independent direct AIR verification. GPU behavior remains to be checked.

- **msc · Original host interpreter executes edited WinMac graphs** Verified 104 CPU graph and layout combinations at one group. Full outputs, 154 handle checks and sentinels match. Original host op stream matches byte for byte. Each changed site adds three live blocks.

- **msc · Live WinMac prefix reaches M5 Pro** Verified all 16 pilot combinations reached strict archive hits and matched the original and transformed interpreter outputs. Larger references continue separately.

- **msc · Whole emitted graph differential and reachability-independent checks** Verified 104 further full-size interpreter comparisons and 208 one-group device comparisons. All eight graph proofs pass, including the unexercised loop sites. The all-form preserves 1,358 unrelated blocks and changes the entry, tail and exit of each selected site plus three new blocks. Scope excludes proof of resource contracts.

- **msc · WinMac prefix timing against unmodified and owner parents** Verified 416 full GPU comparisons pass, four parent bodies identical to the AIR study and all 12 transformed ones differ. Preliminary uneven 9a6e joint MSC 221.89→202.93 µs stock and 179.42→171.10 µs with ownership, direct 212.22→198.40 and 175.12→167.69. Count five stock MSC +5.77% needs checking. No general speed claim.

- **msc · Rust guard transfer and byte-identical fallback** Verified all 187 expected sites in 58 programs were transformed. No extras. 73 programs retain identical SSA and DXIL. 11 unrelated large self-loops rejected by entry or phi shape. This measures recognition on the retained inputs only.

- **msc · Independent whole-graph proof over 58 changed variants** Verified structural comparisons passed for all 187 sites including unreachable cases in the current synthetic inputs. This checks the graph relative to the original operations. The immutable-resource contract and Apple code generation require separate checks.

- **msc · WinMac coefficient panel compiles both ways** Verified all 58 modified graphs compile on both paths, including the 57 further Resolve hashes. No execution inference.

- **msc · Lowered IR footprint after verified peeling** Verified no original chain signature remains at any of the four boundaries. Aggregate MSC AIR grows by 2,618 FMAs and 1,309 saturates, direct by 2,244 and 1,122. All 58 SSA programs lose integer selections while 20 DXILs gain total selects. These are static counts, not timing predictions.

- **msc · Guard sensitivity on live Rust Module objects** Verified 85/85 predicted refusals per parent. Restored outputs match both controls byte for byte. Synthetic matcher negatives include cap, stride, equality row shape, incoming values, effect, variant count, live-out, second read, mask and alignment. These tests do not serialize invalid IR.

- **msc · Strict native transfer of the conditional specialization** Verified 116/116 strict PSOs and changed mains. Median main growth +1,043 B MSC and +1,084 B direct. Register proxy unchanged everywhere. Private frame falls/rises on 10/13 MSC and 20/11 direct, median zero. No execution or frame-cost inference for unmeasured programs.

- **msc · Trace-derived controls with the same graph proof** Verified only 498 and 1134 are reached in the training case. Sites 772, 794 and 811 also have zero visits in all 13 large test cases. Both partition builds pass symbolic checks. The site list is a diagnostic for this fixture only.

- **msc · Cohort rejection sensitivity and deterministic regeneration** Verified 2,601 predicted rejections on 187 real sites with one mutation at a time. With the additional carried-bitcast check, all 58 original control pairs and all 58 edited pairs retain the saved SSA and DXIL hashes.

- **msc · Visited-only and dormant-only CPU controls** Verified all 104 host comparisons across the four new graphs match the full three output buffers and all observed handles. Both backends compile. 21/22 Resolve programs with existing bindings intersect the 58 eligible programs.

- **msc · Placement controls, strict pilot** Verified all 208 new one-group comparisons. Pilot uses only reached or dormant edits alongside new measurements of the original and full edits. All pass the CPU comparison.

- **msc · Position control exposed a noisy timing interval** Verified 416 additional exact comparisons and identical repeated parent and joint bodies. Preliminary paired uneven stock MSC −8.80/−8.74% in the original run but +1.55/+2.33% in the placement run. Five-count +5.81/−12.41% here. Even dormant-only medians range −3.41 to +11.25% across stock MSC. Timing reproducibility matters. No established benefit from pruning.

- **msc · Adjacent ABAB controls distinguish noise from repeated trend** Verified 64 full comparisons. Preliminary uneven stock MSC −9.00% duplicate and −9.15% split, direct −7.07/−7.10%. With masks MSC −4.94/−4.81%, direct −3.56/−4.38%. Five stock MSC −2.30/−2.80%. Some five-count ratios are skewed by individual 300+ µs observations. Keep all raw trials. No consistent site pruning advantage.

- **msc · Prefix milestone and audit before sibling work** Verified all 131 recognition results, 58 graph checks, 116 paired archive identities, mutation outcomes and both complete CPU and GPU panels including split and duplicate-library controls. Timings remain preliminary and include a conflicting interval.

- **msc · First sibling path census and a trace limitation** Verified late 20/20 complete with ten active selectors. Early 16/20 complete with 16 hits. Lit 6/20 complete with six first and four last hits. The remaining 18 walks stop on unexpected traversal before device use. Preliminary cause is one per-lane trace accumulator shared across distinct mask loops. No failed walk is admitted.

- **msc · Edited sibling host bytecode** Verified all 20 additional live graphs compile into the host interpreter, including eight-record profiles. All slot file hashes are identical to each corresponding original.

- **msc · Independent traces recover two-mask sibling cases** Verified 60 stock walks complete. All 42 earlier successes match block counts and three output buffers byte for byte. For the 18 earlier exits, the two sites legitimately select the same lane positions. Lit activates two coefficient chains in ten programs, one in six, none in four. The late site has 12 probes on 16 lanes versus 24 on all lanes for the first mask when present.

- **msc · Exact visit and memory model on 60 sibling cases** Verified all 60 host pairs match all three surfaces, including the 18 formerly blocked. Per-group read differences 0, 224, 384 or 608 match original iterations − first reads − tail reads for all edited sites. No differences in other tracked slot ranges and counts. This is host work, not a device-load metric.

- **msc · Strict device checks on all 20 sibling hashes** Verified 240/240 device comparisons agree with the host in every word of all three surfaces across three complete inputs and four library choices per program. Includes four lit programs with only dormant edits.

- **msc · Full lit host panel complete** Verified all 20 edited CPU graphs agree at 8,192 invocations. Modeled hits scale to 330,752 iterations before editing and 138,240 remaining tail iterations across the two reached sites. All per-lane checks pass.

- **msc · Transfer timing on other intact programs** Verified 160 full GPU comparisons. Preliminary MSC medians across 4/6/10 programs with 0/1/2 active sites were −0.25/−3.66/−9.22%. Direct −0.29/−3.71/−8.94%. MSC improves in both orders on 16/16 active programs, direct 15/16. Even six two-site programs with unchanged host read counts show −8.79% MSC and −7.56% direct. No causal attribution to buffer load removal.

- **msc · Boundary inputs for sibling reliability** Verified 60 one-group CPU pairs, including exact 1- and 7-step bodies and disabled baseline. All three surfaces, static record counts, common block visits and predicted read deltas pass.

- **msc · Count pilots dispatch on all sibling archives** Verified another 240 exact three-surface comparisons. Every loaded main matches the earlier saved archive, including all 20 disabled controls.

- **msc · A middle switch alone is insufficient** Verified 45 unvisited middle loops in 15 additional programs. The positive-word probe completes on CPU but stops at the same b755 predecessor for all three ad87 loops. Source also requires nonzero masks from two slot-89 reads.

- **msc · Single-site large CPU controls** Verified 40 additional 8,192-invocation CPU pairs, per-lane masks and full three-surface outputs. These isolate early and late sites without simultaneous visits.

- **msc · Typed view versus ordinary texture read** Verified OP_tex sees no slot 89 traffic. Source confirms that the typed coordinate is passed through OP_buffer and a zero-based buffer view. Preserve the empty image trace.

- **msc · Two independent reads see identical zero cells** Verified 80 word accesses. v45952 and v48686 each visit elements 7440, 7960, 11536 and 15120 four times apiece with zeros. The earlier and later traversals use different cells with nonzero masks.

- **msc · Paired activation causes a resource refusal** Verified setting the bit alone still bypasses the feature. With both conditions enabled the original interpreter enters the new region then rejects an invalid descriptor in b837. No device dispatch. No checks disabled.

- **msc · All three count controls pass the large host** Verified 60 additional full-size interpreted pairs. No tail visits in these three count configurations. No sentinel, address, access, mask or bit differences beyond modeled counts.

- **msc · Reached b823, unsupported binding traced to a record** Verified 16 b823 hits in the partial walk but 48 issues. Sampling demands a depth array, finite coordinates and valid layer. Source identifies a sentinel after the coefficient result. At b834 word (record×128 + 4) from buffer 73 bits 9–17 is compared with 511. Record zero read 0x78000000.

- **msc · Synthetic sentinel reaches a formerly unexercised loop** Verified on the original CPU graph, b823 executes 16, 368 and 768 times, with no invalid handles, out-of-bounds accesses or nonfinite comparisons. All results still match the positive-only reference. This is weak as a numerical witness. b784 and b806 remain inactive.

- **msc · Short counts, prefix boundary and isolated paths** Verified 800 more full-size pipeline comparisons. Preliminary all-disabled medians −0.98% MSC / −1.07% direct. Two-site counts 2 −1.27/−1.70%, counts 8 −6.40/−5.82%. Isolated early uneven −6.91/−7.20% in 16 programs. Late uneven −3.94/−4.71% in ten. All four isolated panels improve in both orders on every active program.

- **msc · Per-program disabled normalization and numerical caveat** Verified 480 one-group and 960 timed pipeline comparisons, all 80 native main identities stable. Preliminary two-site normalized changes for count 2 / 8 / uneven are −0.44/−5.65/−8.32% MSC and −0.39/−4.43/−7.23% direct. All 20 programs have three distinct slot 292 digests, including the four that never visit a matched chain. Final hashes alone cannot prove that each edited calculation is observed.

- **msc · Row perturbation changes subsequent mask topology** Verified all 40 uniform and row-one count-eight CPU pairs. The lit-nine control with row one ×0.5 reaches all 32 lanes at the last mask in ad87, instead of 16 predicted by the uneven model. It failed the admission assertion. This program has no active matched loop here.

- **msc · Conditional test expectation confirmed by original traces** Verified the four middle-only programs independently use a full final partition for both count-nine cases. Other 16 have the original two partitions. After expressing this in the fixture, all 80 row/control host pairs pass including every gate. This is an observation on these exact cases.

- **msc · Row and fallback cases on both GPU routes** Verified 320 additional GPU comparisons on the row and tail fixtures. All 20 programs match the host on the three complete surfaces with unchanged archived products.

- **msc · Per-lane outgoing values without downstream ambiguity** Verified 16,608 outgoing i32 words match by lane, site, and visit across nine input families and 20 programs. All 26 reached sites respond to a fixed-count row perturbation. With row 1 scaled at counts 8 and 9, all eight equality sites change on every visit and the 18 UGE sites stay fixed. This verifies the different fallback rows internally. The GPU only checks final surfaces.

- **msc · Complete sibling panel audit** Verified saved host manifests, strict archive copies, raw per-trial pairings, 1,760 GPU result sets, 16,608 outgoing words, 20 edited bytecode manifests and all mask/width checks. No fresh GPU timing in the audit.

- **msc · A second middle subpath is reachable** Verified the raw word at structure index zero, slot 18 byte 52, masked to 13 bits, reaches the b784 path for 8190. b823 is bypassed. A nonmatching class in the high half of slot 73 byte 104 instead reaches b795. Three CPU traces pass access checks.

- **msc · Transfer report and checkpoint before middle-domain work** Verified repeated benefits under long synthetic counts across multiple programs, with the disabled shift, noisy reverse panel and weak short case recorded. Timing remains preliminary. All artifacts remain private.

- **msc · All three middle branches can be reached** Verified b806 executes 16 iterations in the ad87 CPU test. Both row-zero controls take b833 and pass. The otherwise identical nonzero control stops at the missing depth array as expected. Together with b784 and b823 all three middle arms are now exposed, subject to separate numerical validation.

- **msc · Middle activation transfers across sampler layouts** Verified 45/45 original host probes. Each alternate arm runs alone 16 times across 16 lanes with no access violations. Record zero is count two, so only the first step is covered.

- **msc · All remaining sibling tails execute on the original interpreter** Verified 45/45 original CPU probes reach 368 steps in the chosen chain only. The original early, late mask and texture partition checks still pass. Output 292 matches the prior lit input in all special and match cases, and in four index cases. Final values can hide the lookup.

- **msc · All 71 sibling lookups have host execution evidence** Verified 90 more host pairs. The other 45 sites now have exact 16-lane comparisons at count two and count 24 each. All 1,440 additional intermediate values match. This brings the host evidence to all 71 matching sites in the 20 additional programs.

- **msc · Strict intact middle-domain replay** Verified 360 device result sets in 90 one-group dispatch cases. All three output surfaces agree exactly with the CPU on both original and edited compiler routes. Several sites remain poorly observable at the end of the shader.

- **msc · Standalone diagnostic compiler builds** Verified the diagnostic hook compiles offline. The single-word mode needs one observed exit per selected lane. The fold mode is only a checksum. Neither has device evidence yet.

- **msc · Live SSA diagnostic emits both intact graph variants** Verified the original and edited diagnostics retain root, slot and layout digests. Every other store is identical and the selected call retains its handle, index and write mask. The altered programs are for correctness checks only.

- **msc · The diagnostic matches the independent host stream** Verified 12 complete diagnostic host passes. All 96 selected active values and all inactive seeds agree with the independent original trace. Block visits, slot counts, all mask and dimension observations, addresses and both untouched surfaces match. All four new PSOs reload from archives.

- **msc · Exact internal word readout on M5 Pro** Verified on the device all 24 checks across two counts, three middle arms, two backends and two edit choices. Every active lane produces the exact observed intermediate word. Inactive lanes retain the seed and the two remaining outputs are unchanged. These are instrumented builds, not proof of arbitrary original machine state.

- **msc · Sequence observation host pilot** Verified both CPU graphs reproduce all 32 lane checksums for each of five fixtures. The 720 underlying recorded values give five distinct output arrays. A checksum collision is possible, so this is complementary evidence.

- **msc · Expanded single-word diagnostics on host** Verified original and edited graphs for 15 programs. The single-word output matches the independent observations on the 45 sites across both counts. Full block and resource checks remain unchanged in both diagnostic host programs.

- **msc · Complete sequence control on host** Verified five one-group cases each over 20 programs. Both sets of graphs match all expected lane digests covering 10,080 recorded values. Four dormant controls retain only the initial seed. The digest cannot rule out collisions.

- **msc · Observer conversions and branch failure controls** Verified 30 single-word and 40 sequence graphs compile on each path. Rechecked 13 exploratory cases including three refusals. The index arm has an exact zero exit in all 30 short and long controls. The two other arms produce 1.0 then 0.25.

- **msc · Late multiplier alternative preserves the lookup** Verified the index arms of all 15 stock programs complete safely and execute 16 or 368 loop steps under the new controls. The later multiplier is distinct from the row value. Need verify the result bits and any early-path effects.

- **msc · M5 Pro exact diagnostic panel passes the original six branch fixtures** Verified all 60 exact-word PSOs load from archives, and all 360 complete observer dispatch comparisons pass with identical word arrays between host and GPU. Includes the 15 zero-only cases which need sensitivity controls.

- **msc · Index arm has two nonzero reference words** Verified 30 host pairs, exact counts and all typed addresses, with outgoing values 0x3f800000 and 0x3e800000 across every index arm. In contrast the earlier probes emit zero. No change to code between these inputs.

- **msc · Thirty more intact middle inputs** Verified 120 more intact result sets, now 480 middle comparisons. The three branches yield 1.0 at the short count and 0.25 at the long count when exposed by the host readout. The original index controls still report zero.

- **msc · Zero-only confound removed on the M5 Pro** Verified 480 observer comparisons across the eight fixtures. All 45 selected middle sites returned the exact internal GPU words 1.0 and 0.25 on their nonzero controls. The 15 index sites also return zero on the preceding controls. The PSOs are diagnostic variants.

- **msc · Raw observer audit and ordinal readout compiler** Verified all 1,920 independently observed middle words across 480 exact device comparisons. The two ordinal builds use the original groupId.x symbolic value and compile through the host and DXIL writers. Correctness on replicated workgroups is unverified.

- **msc · Device checksum transfer and repeated-group pilot** Verified 400/400 device checks on 80 checksum pipelines covering 10,080 host exits. New ordinal pilot on 8c99 reproduces per-lane histories in each of eight groups on original and edited graphs for five inputs. Exactly 16 lanes see three exits and 16 see six.

- **msc · Ordinal diagnostic replicated all 10080 host values** Verified all 16 programs on five fixtures. Each of eight groups has the same histories as the one-group reference on both unmodified and edited graphs. Host diagnostic outputs reconstruct every one of 10080 events. 32 graphs convert through both routes.

- **msc · Ordinal observer passes the two-site device pilot** Verified 720 payload and 560 inactive words on all four variants and all three complete surfaces on every submission. Five controls and 20 comparisons. No timing on observed kernels.

- **msc · Completed the diagnostic archive matrix** Verified 102 libraries and native digests for each compiler path across three observer types. The 64 new pipelines cover 16 repeating programs. The observer post-link code may differ from every intact pipeline.

- **msc · Exact GPU words at 71 sibling sites** Verified all 320 comparisons, 10080 exact per-lane exit words at 26 sites plus 10400 seeded positions through all four variants. Including single-exit tests this covers 12000 events across 71 sites. Restricted to the observed diagnostic builds and these synthetic values.

- **msc · Exit checks complete before returning to AGX** Verified 480 intact and 1200 diagnostic comparisons on the new fixtures. No mismatch on 12000 selected exit events. Duplicate groups require independent input equivalence. Real resource distributions and execution of unobserved arms remain open.

- **agx · Narrow private-array calibration** Verified 116 device runs, 64 results and full guards each. All ushort read and write bodies change in one window per access. Preliminary bit positions are retained from uint plus one low bit. Byte accesses have three body sizes, including a unique index zero case.

- **agx · Frozen narrow displacement predictions** Verified exact reconstruction for 56 ushort controls and both byte forms in 58 nonzero cases. Excluded two byte-zero cases with a different instruction sequence. Ushort uses k+2 at leading positions 24 for stores and 8 for reads, then previous uint fields. Byte form tests a separate base and k, with length change predicted at 256.

- **agx · Every held-out array body matched the prediction** Verified complete predicted mains and CPU results in 104 ushort and 102 uchar shader builds. Byte displacement expands at 256. In a separate inspection the 320-value ushort scalar pressure test has 71 preliminary eight-byte reads and 30 long stores. Short stores and a missing final read still need investigation.

- **agx · Isolated narrow field substitutions reach real execution** Verified 206/206 donor and host outputs with no changed guards. 196 test cases changed 64 words, ten changed 63. Narrow truncation allows coincident values. Preliminary scalar inspection suggests a compact store explains the 42 missing long-form hits in live-ushort-320.

- **agx · Short and long calibration pairs all live slots** Verified ordered offsets and 160 slot pairs with no gaps or collisions. Candidate forms include 90 long writes, 70 short writes, 151 long reads and 9 short reads. Initial single-template search missed early short prefetches, several register variants and compact writes. Operand effects need a device test.

- **agx · Half-slot paired substitution pilot completed** Verified each single exchange changes all 64 lane hashes to the host-predicted input permutation. Each two-sided exchange restores all 64 hashes. Every guard passes. Two compact and two long write contexts tested with long reads.

- **agx · Recorded four misses from the first live transfer** Verified no hits on 14 zero-frame controls, complete coverage on 10 of 14 earlier ushort misses. Counts 255, 261, 268 and 317 each lack a single recognized long read. The missed bytes end in 06 ac 02 or 03 a5 02. Both agree with the known position field and possible low-bit permutation of two other fields.

- **agx · Extended pressure series from 236 to 512 inputs** Verified all GPU outputs and guards, all frame predictions and stores. First scan misses only reads in 11/41 positives and has no excesses. For indices at least 256 the suffix gate accidentally tested address bit 49 as a register bit. Additional suffix examples follow the permutation suggested by the prior four failures.

- **agx · Fixed 16-bit contexts for independent validation** Verified exact reads and writes at 4488 slots across training cases with 63 distinct stripped contexts. This includes all 14 earlier held pressure misses, now in the calibration set. The exact-context recognizer accepts no operand bits beyond the calibrated displacement.

- **agx · High-half pressure contradicts the predicted representation** Verified all GPU outputs. Frozen 16-bit patterns and per-slot predictions match all 50 new low-half cases and 28 direct ushort loads. All 28 upper-half cases have unexpectedly large frames and fail the narrow-model prediction. The broad unguarded scan produces 4392 excess candidates on that set, the exact scan zero. At 248 upper-half values f14=512 bytes vs zero lower-half. Signature is consistent with full-width spills.

- **agx · Compact reads supply the predicted live values** Verified 6/6 predictions. Each changed 64 words as expected. Covers indices through 126. The earlier location of the short read does not change the observed operand mapping.

- **agx · Cross-width slot field sweep verified** Verified 24 paired triplets with all 64 lanes permuted as predicted for either side and restored on both. Changed 7 displacement bits across compact forms and 9 across long forms, 50 distinct contexts overall. Separate initial read of embedded AIR shows lshr at each upper-half load before the barrier, despite the larger private frame.

- **agx · Different late representations for two proven 16-bit expressions** Verified the upper-half shift occurs before the barrier for every load in all 28 cases. All frames fit the uint rule and have paired candidate uint slots. All 50 low-half masks and 28 ushort zero extensions occur after the barrier. All these cases fit the ushort rule. Source range and early location do not identify native width.

- **agx · Confirmed upper-half operand permutation at 248 and 320 values** Verified slots 19 and 61 at 248, slots 10 and 52 at 320. A single-side exchange changes all 64 high-half hashes and a paired exchange restores them. This supports uint-form traffic. Lower bits are not observable through this test.

- **agx · Upper-half width evidence across all 28 live sets** Verified 84 strict GPU executions. Every program shows the same high-half observable permutation on both sides and cancellation across the pair. Every guard intact. The full-width representation of unobserved low bits is still unverified.

- **agx · Reject single narrow hits on retained objects** Verified zero accepted slot pairs on 1905 distinct retained mains. 358 mains have single hits, including 16 zero-frame negatives. In the 262 original objects one w4 pattern occurs at related offsets in four zero-frame variants. No general narrow traffic claim. All 20 known positive controls paired. Scanner agrees with the direct test on all 186 pressure controls.

- **agx · Audit of narrow execution and failure cases passed** Verified all hashes and outputs for 206 isolated array substitutions and 174 live permutations. The latter include 90 ushort and 84 upper-half tests. Aggregate audit reproduces the negative real-program transfer.

- **agx · Checkpoint before testing equivalent upper-half expressions in AIR** Verified local triangular checks across source, AIR and native slot effects. Unfinished questions concern identical-input timing, safe transformations of resource loads, and the number of actual WinMac upper-half high-pressure cases.

- **air · Runtime Metal archive has four trailing sections** Verified negative. The MSC single-trailer guard rejects these runtime-compiled libraries. HSRP and HDYN precede RLST by 27 bytes and SLST follows it. No malformed library sent to a device.

- **air · Built the first 23 upper-half comparison libraries** Verified AST-free AIR text edits with the existing typed Apple tool and all four offsets, section contents, kernel metadata, load counts, volatile flags and barriers. The library with 16-bit loads exists only for the two immutable controls. Plain and free stock are intentionally equivalent to their repack controls.

- **air · Vector extraction matches a narrower read on immutable data** Verified all 46 runs and guards. All seven volatile expressions retain 800 private bytes. On immutable inputs stock and split have zero private bytes and f0=69. Replacing shift with bitcast to two i16 lanes, extracting lane 1 and zero-extending yields f0=37 and identical main to explicit 16-bit access, with and without the fence. The new AIR still says i32 load. No timing conclusion yet.

- **air · Extended high-half parents to smaller live sets** Verified seven GPU references, guards and archived AIR addressing. The high-half frame is zero through 124 values, then 32 at 128, 96 at 144 and 288 at 192. This tests the transition separately from the large inputs.

- **air · Timing pilot and extended library sweep** Verified 276 additional libraries. The pilot checks 288 timed outputs with guards and zero overlapping encoder intervals. Preliminary plain cast measured 16.58 to 14.25 us forward, 65.00 to 65.58 reverse. Volatile and no-fence results were within a few percent. The frequency or scheduling shift prevents a general speed claim.

- **air · 299 libraries and 131072-lane matched pilot** Verified all 598 strict archive runs and guards across 13 lengths. Every immutable set has precisely two native mains. The vector and explicit 16-bit read agree, as do shifted and split versions. Volatile frames never change. Preliminary no-fence cast gains 5.20 and 4.55 percent at 131072 lanes. With a barrier an identical-main control also improved 4.17 percent in one order.

- **air · Strong size dependence in the first timing series** Verified zero overlaps, all CPU and guard checks in 3744 large-grid encoder results. Preliminary all 24 immutable size/order/fence cases from 224 through 512 values improved, often 3–8 percent. Smaller lengths are mixed. First AIR lookup found frequent direct shift/load pairs in Resolve. This needs a single-use screen.

- **air · Second grid supports a conditional width benefit** Verified 136 panels of 48 samples, no overlaps, all 6,528 encoder results checked. Preliminary 224–512 median vector change −4.90 percent on 2048 groups and −2.70 percent on 1536, favored in 24/24 and 21/24. At 32–192 values medians +0.38 and +0.49. Identical-code controls move around one percent. Exploratory split chosen on the first grid.

- **air · Real upper-half exposure is much lower** Verified 265 functions. MSC and direct Resolve expose 1163 and 1172 device-load shifts with no other use of the original operand. Max concurrent SSA names in this group is five either route. Matching Gather max is one, HairOnly one, MatMul has no direct device-load instance. At most 17 simultaneous names across all such categories with multiple uses. This does not predict backend allocation.

- **air · Direct typed AIR fails the Apple verifier** Verified MSC HairOnly and Gather assembly. Apple metal-opt -passes=verify rejected the unedited direct 776d input with missing air.max_device_buffers. This is a tool compatibility limit. It says nothing about execution of those modules through the original writer.

- **air · Bounded intact panel built with native writers** Verified 32 libraries across nine shader/route combinations. Includes 9 unmodified reserialized controls. Direct reserialization can change bitcode order. Require unchanged native mains before attributing differences.

- **air · Original native matches for all nine unmodified controls** Verified all nine reserialized controls exactly reproduce the original main and allocation fields. 22 of 23 edits alter native bytes. No f0 reduction. A few frames change by ±16. Split-only HairOnly reproduces stock. Output and timing checks still required for the others.

- **air · First HairOnly transfer complete and upper audit clean** Verified all saved synthetic outputs, sample order and metadata, all native controls, and all six lighting payloads vs earlier stock. At 160 samples five changes were below one percent. Corner regressed by 10.01 percent. Reversal required.

- **air · Matched all 24 HairOnly images in both orders** Verified all 24 candidate and control outputs against earlier stock and extracted archive hashes. Full sole −0.78 then +1.26 percent, all −0.73 then +0.91. Corner outliers reverse. Both multi all comparisons regress, +1.98 and +5.46 percent. No useful consistent gain.

- **air · Intact Resolve 9a6e replays agree** Verified all 24 dispatch comparisons on three surfaces. Paired median changes were −1.16 to +0.41 percent MSC and +0.65 to +2.07 percent direct. Early signs are weak and differ by route.

- **air · Resolve transfer remains small and frontend-dependent** Verified all 264 strict GPU comparisons on three host surfaces, including the 24 pilots. Preliminary all-site median −1.04 percent MSC and +0.37 direct on 9a6e, −0.59 MSC and +0.86 direct on 2302. All 12 MSC 9a6e orders improved but the direct comparison did not. No broad recommendation.

- **air · Gather 776d profile 3 exact vs retained GPU** Verified all 80 texture comparisons vs earlier MSC bytes, all in-GPU timing copies and no overlapping samples. The known host mismatch remains in six textures with 10602 significant component differences per output set. Preliminary MSC −11.08 percent forward and +1.84 reverse, direct +0.95 and +4.96. No stable improvement on this profile.

- **air · Four Gather profiles and 320 matched texture checks** Verified all 320 texture comparisons against earlier stock, including untouched regions. CPU known numerical differences remain. All eight direct timings regressed, +0.95 to +9.62 percent. Three of four MSC profiles reverse sign when applications change order. No scheduling claim from the tiny main-size changes.

- **air · Dynamic exposure from intact host graphs** Verified 266 source identities. On uneven 9a6e, 5 of 10 sole sites reached for 40960 lane events and 71 of 91 split sites for 1105920. On 2302 lit-uneven 9 of 14 sole sites. All four Gather shifts execute on all tested profiles. Six block names change in each optimized Resolve, so report original source visits separately from AIR motion. These are not measured AGX issue counts.

- **air · Small Resolve gain survives a duplicated-library pilot** Verified exact agreement for all twelve comparisons. Preliminary −1.28 and −0.81 percent on 9a6e uneven. Within-identity changes are between −0.27 and +0.46 percent. A small conditional timing effect remains plausible.

- **air · Duplicated-library Resolve validation complete** Verified 192 further strict comparisons. Preliminary 9a6e MSC pooled −1.04 percent all and −0.89 sole in four orders each. 2302 MSC sole −0.76 in all four orders. Direct all +0.65 and +0.96. Duplicate controls are often within 0.1 to 0.5 percent. The evidence supports a small MSC-specific effect, insufficient for a broad policy.

- **air · Intact upper-half audit passes** Verified saved replay payloads, input provenance, archive hits, per-trial measurements, both Resolve panel designs, all four Gather profiles and the mapped direct SSA visits. No changed compiler default.

- **air · Upper-half milestone before direct LLVM work** Verified pointwise output agreement on these controls and identified a measurable but small route dependence. No compiler or runtime default was changed. Resource-complete real inputs and physical load widths remain open.

- **direct · Nested constant heap type cycle isolated** Verified the saved failure recurses through ptrTypeIdx/addType on a release build with assertions off. Corrects the earlier assertion label. Source shows an AS2 field incorrectly serving as its own implicit pointee. Private O0/O2 builds now emit identical MTLB and Apple reads the i64 AS2 pointer inside the struct. Working around an SDK change from 27.2 to 27.3 required skipping the old PCH. Stock binary unchanged.

- **direct · Two nested-heap layouts execute on M5 Pro** Verified 98/98 full checks of 1,048,576 uint→float words across seven strict archive hits. Main identical at 84 B. One and two AS2 heap pointers move work to distinct 128-byte prefixes vs 64 B on the flat cases. Reflection still says float for the inner element. Manual GPU addresses used. Preliminary 16.54–17.01 µs, no speed claim.

- **direct · Nominal texture repair uncovers separate pointer-load mismatch** Verified stock LLVM 23 serializes the buffer texture as i32*. Apple rejects it while the opaque Homebrew reader accepts it. The nominal variant gets past the declaration and fails the typed load/store constraint. No dispatch attempted.

- **direct · LLVM 23 writer passes Apple verification on whole MSC MatMul** Verified Apple metal-opt reads and verifies the complete reserialized AIR. Kernel arguments changed from opaque MSC struct pointers to byte pointers, still AS2. Resource arguments preserved in the emitted metadata. Device equivalence pending.

- **direct · Whole converter MatMul survives a second writer and PR58** Verified 10/10 byte-identical MatMul pairs, 360512 elements, stable outputs with all guards intact including exceptional inputs. Overall PR reports fail on 6 cases with additional arms or independent oracle disagreement. Main 78554→81168 B, mixed times. LLVM adds fast_math_enable and denorms_disable on this input. Four additional lighting and RT inputs correctly stopped on unresolved slot types.

- **direct · Fast-math metadata ablation and handle-table boundaries** Verified all ten MatMul pairs still equal and the 81168-byte native main is identical with or without the three added compile options. This rejects that cause of the size change here only. Source and diagnostics show AS2-to-AS2 sampler chains and texture-to-depth casts. Limiting untyped intermediates to cast-only or nested load users moved three tests to a GEP mismatch.

- **direct · GEP repair verified on MSC lighting and directly emitted RT** Verified four of five modules parse and verify with metal-opt. HairOnly MSC needs 26 explicit GEP views. Both direct RT modules pass. Gather already passed without this change. Direct HairOnly advanced to an invalid record. MatMul library identical to preserve. No new GPU claims.

- **direct · PR68 and PR71 verify reserialized HairOnly** Verified byte equality and passing PR reports on all six lighting cases. Preliminary candidate slower in all six in this order, full 1274→1351 µs. Main 151514→151814 bytes. Both MSC RT anchors also pass metal-opt. The LLVM 14 typed reader independently rejects direct HairOnly with Invalid record.

- **direct · Integer atomic operand types unblock direct HairOnly** Verified three explicit i32 address views at direct atomic calls change the invalid record into readable verified AIR. The other six libraries are unchanged. Reversed MSC HairOnly matches all six again, full 877→937 µs. High timing variability, no gain seen.

- **direct · Direct lighting also executes through LLVM 23** Verified six additional full-graph pairs byte equal with passing PR reports, including the two-light case. AGX main 149176→149580 B. Preliminary full 658.27→660.25 µs, no gain.

- **direct · Typed writer pilot expands to sixteen libraries** Verified all 16 libraries passed LLVM 23 serialization, Homebrew opaque readback and both Apple parsing and verification, including seven further shader IDs. Device capture is a separate test.

- **direct · Strict archive pilot on the first eight shader pairs** Verified 16 strict hits, zero unchanged mains, four unchanged prefixes. Main sizes vary −5690 to +1290 bytes and f14 varies −16 to +32. No assumption on performance or numerical fidelity.

- **direct · 258 of 262 full RT libraries survive both readers** Verified all but 0ae69044bfd15035 and a73284b60aa303ed in both routes. Four guard refusals for distinct Metal resources sharing an opaque LLVM function signature. This safety check prevented serialization with a potentially wrong type. No claims about execution of the 258.

- **direct · Four-way intact anchor pilots on Resolve and Gather** Verified Gather profile 2 has all ten output planes byte equal across four libraries and matches the saved MSC GPU reference. Six planes still differ from the CPU calculation as before. Resolve uneven matches CPU with identical writes across all four libraries. Preliminary uneven changes −0.21/−0.21% MSC vs +1.81/+0.91% direct. No broad benefit.

- **direct · Distinct declaration keys repair the four overloaded modules** Verified Apple readback and verification on all four. The guard exposed 2D and 3D mip-count, null and dimension queries with the same opaque signature. Direct and MSC differ in enumeration order. Full numerical coverage still limited to replayable anchors.

- **direct · Direct text bypasses both MSC and the old LLVM bitcode writer** Verified all four are accepted as textual input by the LLVM 23 llc target, then by the Apple reader and verifier. No MSC or earlier AIR library is used for these compilations. Execution pending.

- **direct · Final prototype verifies 262 of 262 RT libraries** Verified 131 MSC and 131 direct inputs pass both readers and Apple verification. The 258 previously working outputs are byte identical, making the corresponding ongoing native capture reusable. Only the four repaired outputs require additional archive capture.

- **direct · Regenerated before serialization with the legacy writer disabled** Verified five fresh source builds from h0 both, lighting zero, 9a6e, 776d and 2302. Identical SSA and IR hashes to the previous exports. Relative input names changed the binary bytes, but all five Apple readbacks agree except ModuleID and source_filename. Manifests from-ssa.json and legacy.json retain the precise file hashes.

- **direct · Strict capture complete for the first successful writer configuration** Verified 258 strict device hits, zero unchanged archived mains, 76 identical prefixes. All six Resolve and four Gather profiles in both orders passed GPU checks. Gather has known CPU deltas, unchanged between routes. Timings mixed.

- **direct · All 262 verified prototype libraries reach strict device pipelines** Verified 262/262 strict pipelines, all main hashes change. Same prefix 73/124 MSC Resolve and 3/7 MSC Gather vs zero on direct. The f0 field is unchanged everywhere. f14 dropped on 28 modules and rose on 48. Ten additional libraries from five direct source pairs load with matching SIMD widths and shared bytes. These are archive results only.

- **direct · Full from-graph RT replay passes both architectures** Verified 320 Gather surface checks relative to previous GPU output and 132 Resolve library runs across eleven cases with full CPU checks. Preliminary 9a6e once 4.6–4.7% ahead of MSC but within 0.4% of the identical-text legacy path. Re-reading the earlier PR reports independently verifies 38 equal pairs including the known extra comparator failures.

- **direct · Direct source replay shows a repeatable matrix regression** Verified all 34 pairs equal and all numeric MatMul and lighting reports pass. Exceptional overall reports still disagree with the separate expected values. Preliminary K1536 143.75→157.75 and 144.31→160.10 µs, slower despite fewer IR instructions. Verified +16 workgroup barriers in MatMul and +55 in HairOnly after LLVM 23, no other change to call counts.

- **direct · Controlled omission of the fork’s barrier insertion stage** Source shows the pass examines memory ops and branches and can insert barriers at store blocks. Verified MatMul jumps 2→18 AIR calls and has 16 more matching TG windows in the archive. HairOnly 463→518, with 53 more matching windows. The explicit control retains exactly 2 and 463 AIR barriers. Scope is limited to kernels with existing synchronization.

- **direct · Barrier insertion explains the matrix regression, not a general speedup** Verified 34/34 pairs byte equal. MatMul removes exactly 16 additional group windows with both rendezvous windows intact. Preliminary K1536 156.13→140.21 µs and 157.63→141.21, a 10.2–10.4% reduction. HairOnly 516→463 tracked windows but full 621.60→617.63 and 615.65→617.15, inconsistent. Do not disable barrier inference for unknown kernels.

- **direct · First explicit synchronization contract declined a valid matrix input** Verified the first h0 FWFW request fell back. The initial rule rejects any other name containing .fence, including air.fence_texture_buffer_1d generated by the typed texture lowering. No invalid dispatch.

- **direct · Guarded opt-in retains the original barrier sequences** Verified 12 builds. All three positive tags retained exactly the input barriers. All six malformed tags produce byte-identical libraries to the respective default. Missing-tag builds emit 16 extra barriers in all three programs. The contract validates transfer only, not a synchronization proof for arbitrary programs.

- **direct · Preserve execute permissions on the isolated harness copy** Verified failed launch had no timing samples. No shader or GPU failure, and no changes to the original replay executable.

- **direct · Synchronization contract passes the chained matrix diagnostic** Verified 108 diagnostic arrays and guards equal including modes 0, 1, 5 and one or three dispatches on all three layouts. The CPU/stock NaN bit differences affect both paths. Native tracked TG windows fall 16→0 on h0 and 24→9 on h1 and h2. No timing claim from the pilot.

- **direct · 68 shapes and two orders confirm inference overhead in aggregate** Verified 816 additional numerical arrays equal, zero guard errors across both orders. Preliminary weighted sums over 2592 dispatches 37.131→33.945 and 32.491→30.363 ms (−8.58%, −6.55%). 39/68 and 46/68 shape wins, 29 in both. Earlier source-optimized MSC measured 35.921 and 30.704 in the same runs. This recovers a fork-specific translation loss.

- **direct · Cross-test finds a regression when combining pointer repairs** Verified flat inputs pass. Both nested inputs now recurse through addType/ptrTypeIdx again, this time traversing a struct element. The earlier nested-only binary remains good. Source indicates the newly inserted descriptor cast changes argument inference from the member pointer to its enclosing structure.

- **direct · Combined pointer rule uses declared shape and per-load type** Verified all four previously isolated inputs now pass Apple parsing and verification under one build. The previous abi variant remains an explicit negative control. No compiler warnings on the combined build.

- **direct · One combined compiler now passes both heap contracts** Verified 70/70 CPU comparisons of 1048576 uint inputs, strict PSOs and the original 84-byte main on all five inputs. Combined writer addresses both prior failures.

- **direct · One writer reproduces all 282 retained successes and fallback controls** Verified 282/282 byte-identical libraries from unified/llc, covering 262 previously captured RT pipelines, five raw graphs, 12 positive or fallback tagged assemblies and the MatMul and lighting baselines. The 70 additional automatic and explicit heap checks passed with this build.

- **direct · Standalone nominal overloads execute without retained inputs** Verified 32/32 strict reload dispatches, four combinations of 2D and 3D declaration order and ABI with eight texture shapes. All 73728 query words correct and all 1024 guard words intact. This exercises actual overloads and the nested path with no game file.

- **direct · Synthetic query order control and unsupported mixed-AS2 rejection** Verified query order has no effect on either 242-byte main within a layout. Nested vs flat differ. A mixed-AS2 attempt stopped in the isolated compiler with its uniform-scalar error (SIGABRT). This is a PoC refusal, not a graceful in-process fallback.

- **direct · All retained LLVM writer checks pass offline** Verified the full audit exits successfully. Snapshot upstream.tsv still reports d817b702. Strict capture and output proofs are stored separately. The audit regenerates derived summaries only.

- **direct · Public source refresh and writer interpretation** Source review confirms unchanged heads for PR 56/58/59/68/71. PR183 concerns prewarm archive persistence. PR189 changes indirect encoder reuse on M2. PR194 and PR195 optimize authored ambient Metal code. PR196 tracks bridge toolchains. None performs the LLVM writer or explicit source contract work.

- **direct · LLVM writer milestone ready for local preservation** Verified combined build, strict pipeline, raw input and device panels recorded in LLVM-WRITER.md. The synchronization opt-in is narrowly scoped. Attribute retention and nontrivial control-flow differences remain open.

- **direct · Same-call AIR attribute census with explicit synchronization** Verified equal call multisets for eight pairs. All ordinary AIR declaration groups disappear. The few remaining groups are on llvm.* intrinsics. The fork loses 831–5,013 instances each of five arithmetic flags outside MatMul and removes exact/nsw/nuw in the three MSC cases. No added volatile loads, alias scopes or invariant metadata in these graphs. Source analysis locates the declaration filter in BitcodeEmitter.cpp.

- **direct · Build independent paired controls for declarations and arithmetic** Verified 82 typed library checks in LLVM 14. The call FMF transfer is guarded by per-callee uniformity and exact counts. MatMul contains no flagged calls. Two MSC Resolve programs also have 24 flagged arithmetic/select instructions each, so right-permit there restores calls only. No hardware conclusion from this step.

- **direct · Strict PSOs separate declaration effects from arithmetic flags** Verified 82 strict PSOs. All 16 unchanged round trips reproduce main. In both directions the FP-only changes leave all seven tested pairs byte-identical on their respective sides, and source-only integer flags leave all three MSC bodies identical. Declarations affect all three direct RT pairs and the MSC 9a6e Resolve, none change the two metadata proxies. Sixteen original and rewritten bodies differ across the eight pairs. No speedup inferred.

- **direct · Isolate LLVM loop strength reduction and compare the resulting AIR** Verified 24 Apple verifier passes and eight more strict archives. All eight -O2 typed controls equal the right-side views. In all eight the no-LSR bitcode equals -O0 byte for byte. O2 reports 1–81 LSR modifications. HairOnly returns to 320 for field 14, MatMul to 84 for field 0 and both direct Resolve graphs still differ in field behavior.

- **direct · Factor the late integer fold out of the LSR effect** Verified both control bitcodes match with and without LSR for all eight. With LSR held fixed, disabling sparse conditional constant propagation (SCCP) leaves every non-matrix main and prefix identical, despite up to 755 fewer icmp with folding. MatMul without both passes reproduces the LLVM14 main. Its other three cases have distinct native bodies. No barrier difference.

- **direct · Separate readnone from memory and convergence** Verified 24 strict PSOs. Dropping readnone alone reproduces the full declaration removal main in all four. Removing the three memory access tokens changes none. Dropping convergence alone changes three, including two Resolve bodies by hundreds of bytes. This is a compile-only control because weakening convergence can be incorrect. Restoring all attributes plus disabling both passes still fails to reproduce original mains in all four.

- **direct · PR58 and PR68/71 tests of the two prologue switches** Verified 88 exact MatMul pairs, intact guards, 48/48 normal overall passes, 40 exceptional overall failures as already seen against the separate numeric and MSL controls. All 12 HairOnly pairs equal and match the prior reference. Preliminary K1536 fold savings 0.46–1.91%; enabling LSR changes sign. On full HairOnly LSR costs 5.58/4.41%, multi-light 1.67/2.74%. Short runs require another control.

- **direct · Check basic-block order and symbol sensitivity** Verified all five direct sources were already in reverse postorder with the same successor layout as the no-LSR/no-SCCP fork. HairOnly cannot be explained by that permutation. The two switched MSC CFGs differ by five blocks each after LLVM14 vs LLVM23 lowering. Renaming numeric locals alone changes 9a6e from 288446 to 288528 bytes and 2302 from 261184 to 261256. Permutations without this renaming control would overstate the effect.

- **direct · Alpha conversion is a surprisingly strong AIR control** Verified 16 controls. Deterministic replacement names change the native main on 8/8. Removing local names changes 4/5 direct programs and none of three MSC programs. Unnamed HairOnly matches the no-LSR/no-fold fork. Unnamed Gather and sibling Resolve match it with declarations restored. Neutral names change byte counts on six RT controls. These effects do not establish a speedup or a particular cause in the driver.

- **direct · Independent argument, result and block name controls** Verified 32 additional typed renaming controls. Keeping only argument or only instruction result names reproduces the completely unnamed main for all eight. Only block names reproduces the all-named result for all eight, as does a different equal-length prefix. Opaque functions of all five direct graphs match exactly after normalizing names, no-op pointer casts, FMF and predecessor comments with both passes off (opaque.csv). This excludes the function body as a source of other opcode changes in the five controls.

- **direct · Finish transparent cast controls** Verified 11 additional strict native captures. Metadata does not change any of the five primary hashes. Four of five stripped graphs with matching declaration attributes reproduce the no-LSR/no-fold main including MatMul, HairOnly, Gather and sibling Resolve. The focus 9a6e still differs, including field 14 at 1664 versus 1648, despite equal normalized opaque functions. No causality attributed to casts until directly isolated.

- **direct · Apple pass manager controls on seven MSC libraries** Verified 49 library build checks. The Apple trace runs loop simplification and LCSSA before loop reduction. It adds 7 branches and 78 phi nodes ahead of five LSR visits in each HairOnly case. The full chain adds one further phi. The same distinction is important on both Resolve controls, with 81 visits each.

- **direct · Strict Apple loop-pass controls on MSC** Verified original and pass-through bodies match in seven. Anonymization on these MSC pass outputs does not change any of the 21 mains. Simplifying and closing alone changes the unoptimized MatMul main. Enabling reduction changes all seven. Current MatMul field 0 rises 92 to 96 to 124. Two-slot HairOnly drops 1,102 bytes and field 14 rises 352 to 384. Timing not implied.

- **direct · LSR transfer is negative in the paired MSC lighting variant** Verified first 66 MatMul and 24 lighting pairs agree bitwise. Preliminary MSC HairOnly default full +0.60/+0.71%; two-slot full +5.23/+3.96% and multi-light +3.73/+4.31% despite the smaller native body. The optimized MatMul K1536 result changes sign across orders. Original MatMul +16.1% appeared in one order only.

- **direct · Second order check and fixed-name dispatch** Verified 114 paired replay cases (66 matrix and 48 HairOnly). All output pairs agree exactly. All 84 ordinary overall checks passed, the 30 exceptional matrix comparisons retain earlier external mismatches. Preliminary direct HairOnly effect replicated with smaller full cost 1.30–2.34% and multi-light 2.68–3.57%. Labels full −0.05 to +0.27%. One multi-light pair ran about twice as long for both arms.

- **direct · Full RT loop-pass crossover with group votes intact** Verified 132 exact CPU Resolve comparisons and 320 output surface checks against prior GPU Gather, retaining the known CPU disagreement. Preliminary Resolve reductions 22/22 each route, median paired changes −1.27% MSC and −0.69% direct; wins 215/242 and 207/242. Gather wins 5/8 and 4/8 with large swings. No whole-family inference yet.

- **direct · Controlled pointer retagging recovers the last no-pass main** Verified 24 strict controls. 9a6e retagging 109 loads plus 1,252 casts reproduces the no-pass fork main and prefix exactly. Duplicating 784 additional word casts alone does not. Same normalized opaque function in all four graphs. 2302 changes prefix only. Metadata and repacking do not explain the main difference. The field 14 delta is 16 bytes, performance unknown.

- **direct · Matched CPU and same-code tests for four pointer representations** Verified an additional 132 exact CPU comparisons. Preliminary 9a6e direct word view +0.754% median paired change across 24 comparisons, slower in 22. Duplicate casts alone +0.026%. Sibling 2302 +0.059% and −0.055%. The lower field 14 in 9a6e did not yield a speedup. No change proposed.

- **direct · AIR writer isolation milestone before the wider transfer test** Verified 275 strict archive variants, 154 matched MatMul pairs including 70 wider exceptional disagreements, 60 exact HairOnly pairs, two panels of 132 exact Resolve comparisons and 320 Gather surfaces against prior GPU. Labels affect native identity. Typed AS1 loads close the 9a6e gap. Preliminary loop effects oppose each other on Resolve and HairOnly.

- **air · Broaden the Resolve loop test with matched prefix graphs** Verified first build subsets preserve symbol use counts, the typed parameter list, named AIR metadata roots and the expected Apple pass stages. First strict 8c99 comparison matches both original mains and prefixes after the two prerequisite passes. LSR reduces body size on both routes there while f14 rises 16 bytes.

- **air · First three intact Resolve inputs under four Apple pass configurations** Verified 12/12 PSOs and CPU checks across 8c99, 6c86 and 0926. The four libraries each preserve the exact CPU predictions for both written outputs, their guards and the untouched surface. In 0926 the optimized image grows by 192 bytes under LSR while the stock one shrinks by 900.

- **air · Build all 40 Resolve inputs and bracket Apple pass indices** Verified 120 typed views, matching calls and entry information, 19×2 programs visiting 81 loops and 1×2 visiting 79. Apple opt-bisect 2 reproduces the closed pass output and −1 exactly reproduces full LSR on 8c99. Thirty new named induction variables occur on the latter, including clusters of five using increment 4.

- **air · Identify changed loop visits using Apple print-changed** Verified only 27 of the 81 loop visits emitted a changed-IR dump. Five introduce clusters of five induction variables (passes 3, 9, 14, 16 and 28). These replace a shared left shift by four, five constant offsets and five exact right shifts by two with five +4 word recurrences. No inference on their cost yet.

- **air · All 80 archive controls and selected loop cuts built** Verified the 40 prerequisite-only mains and prefixes equal originals. LSR changed every main with every prefix preserved. Stock main size changes −2436 to +828, median −177 B; prefix-optimized −2508 to +904, median −641 B. f14 increases in 6/20 stock and 7/20 prefix, decreases in 5/20 prefix. Five induction clusters each remove one shift left and five logical shifts right from the AIR.

- **air · Five exact single-visit comparisons available** Verified all 12 selected cut points produce distinct archived mains with f0 126 and an 8,896-byte prefix. Each studied cluster adds four net phis and removes six shifts. The five individual native-size deltas are −474, +546, +890, −1464 and +700 bytes. Only pass 28 in those pairs changes f14. No inference about elapsed time.

- **air · Full 20-program interaction test on divergent counts** Verified 240 dispatch results on 1 or 256 groups with exact output, intact guards and zero command-time overlaps. Preliminary LSR effect on stock −0.19% (23/40 paired medians faster, 9/20 both orders) and with prefix −0.09% (22/40 and 9/20). The guarded prefix alone remains larger at −7.45%, 39/40. Several early programs have large intra-run variation. The two-program result does not generalize to this fixture.

- **air · Late-path transfer and single-visit effects** Verified 108 exact output checks at selected cuts on three schedules plus 240 on the later 20-program panel. Late stock −0.19% with 10/20 both orders faster, prefix + LSR versus prefix −0.50%, 11/20. The fifth isolated cluster costs +2.62/+2.26% in divergent 8c99 yet −0.65/−0.27% on the late path. Dynamic reachability of the changed sites has to be established before assigning cost.

- **air · Original 8c99 resources miss all five induction clusters** Verified CPU only. Slot 65 word 460 controls the count. Set word 397 of each four-word record to 2.0 except for a 0.25 final record and clear scalar terms at 420 onward. Four records force three iterations on each active lane. The mixed case reaches all five, with visits 96,96,48,48,48. Early reaches the first two only, late the last three. Previous timings on this input do not time those loads directly.

- **air · Zero reach in 480 prior host traces and first real slot-65 closure** Verified zero visits across 480 earlier traces on six prior inputs, two sizes and both versions of 20 programs. New 1-group input reaches every target in both versions. First 256-group pair visits 24,576 + 24,576 + 3×12,288 sites. Outputs match the earlier fixture in the inspected cases, so external hashes cannot prove the inner values.

- **air · Activate the five-address loops across all 20 programs** Verified 240 additional family and 36 single-visit GPU output comparisons against the CPU. Final outputs for all 20 CPU programs and both group counts exactly equal their previous empty-loop references, motivating internal value checks. Preliminary LSR −0.26% stock and −0.38% prefix. Prefix alone −5.75%, faster in all 40. The fifth cluster alone costs +2.23/+2.39% on this newly active input.

- **air · Isolated row observer builds, translates and preserves store layout** Verified offline for 8c99. Both diagnostic variants select five values at each of five blocks, replace only the payload of the expected R32Uint store and retain identical resource manifests. MSC accepted both with distinct library hashes. Execution of the probes is pending.

- **air · Independent per-lane row oracle matches 2,640 events** Verified on CPU. Ten configurations give ten distinct 32-lane buffers, including a zero-event path. 2,640 rows × 5 words checked at exact offsets. Lane 4 on lit.tag.4 visits 555, 551, 1363, 1361, 1187 in that order with three visits per block. Limited to 8c99, one group. See reach/observer/cpu.csv and */sequence.csv.

- **air · LSR diagnostic executes with exact per-lane row digests** Verified on M5 Pro. 40/40 strict replays matched, with all ten distinct digest buffers and the unaffected output checked. Diagnostic LSR main size fell 1,174 and 1,184 bytes, with opposite f14 changes. No speed inference from these edits. The digest checks diagnostic behavior at 32 lanes and has a theoretical collision risk.

- **air · Reconcile counted slot 65 traffic and selector movement** Verified over 20 programs. Five have 10 static scalar count reads, five revisited. Fifteen have four, two revisited. Added CPU reads of the count word are 336 or 144. Five times row visits explains the rest of the net increase, including 0d0e. Another 1,024 existing reads per program (768 on 0d0e) move by 48 bytes. This invalidates a model where the input change only activates the loop. Static reads persist in AIR, native survival unknown.

- **air · Loop panel and observer milestone audited** Verified 904 GPU output comparisons on retained synthetic resources, including diagnostic and selected cut controls. Preliminary whole-family LSR gains below 0.5% do not justify enabling the pass.

- **air · Apple text round-trip control for conditional count and load grouping** Verified. The intact bitcode changes from 454,764 to 456,096 bytes with only predecessor order in printed comments changing on readback. Both control archives reproduce the previous corresponding main and prefix byte-for-byte on the M5 Pro.

- **air · Only two native results among five controlled AIR forms** Verified on both intact and diagnostic 8c99. Grouping removes 15 static loads yet reproduces the original main. Motion changes the intact main by −276 bytes and diagnostic by −146. Simplifying the branch or additionally grouping produces the identical moved main. All ten uniform prefixes match. Native op interpretation, post-link equality and timing remain unproven.

- **air · All four dominated-load diagnostics match independent row digests** Verified 40/40 strict device outputs on one group. The four interventions all pass internal-value checks, including 560 backedge visits in one control and a zero-visit case. The permission to read the count on all paths is fixture-specific.

- **air · Timing pairs constrain the value of bound motion** Verified 72 exact intact output checks. Preliminary median change −0.277% across 12 panels with 11 faster, using the two time averages per trial. Within-group median absolute differences were 0.159% and 0.222% for equal native bodies. A small directionally consistent effect is insufficient to justify introducing speculative reads.

- **air · Two byte-span changes line up with absent dominating reads** Verified. Hoisting only site 0 reduces main by 166 bytes and the first repeated span by 148. Site 2 reduces main by 110 bytes and span 11 by 134 with smaller changes elsewhere. Sites 1, 3 and 4 each change four bytes with no length or backward distance change. Only those three headers have an earlier read of the same word on every path. This suggests, without proving, backend reuse.

- **air · Eliminating dominated reads reproduces exactly three four-byte differences** Verified. Removing three or six reads yields identical mains in both intact and diagnostic cases. For intact, the 12 changed bytes are the disjoint union of the three four-byte changes with no other changes to native text or relocations. Hoisting the two remaining undominated reads with full sharing matches moving all five. Consistent with Apple handling dominated reads, without proving the opcode.

- **air · Row movement milestone verified before native memory study** Verified 52 more GPU comparisons for the reuse cases and prior oracle. The assembly checks, interval differences and measurement manifests all pass. Defer the count rewrite. There is no demonstrated need for a generic change.

- **agx · Separate per-thread accesses from the constant program** Verified 38 sources and 76 complete outputs. Word 0, 397 and 460 constant reads have the same 32-byte archived main for scalar loads. Three bytes of the separate 64-byte prefix vary. Dependence on lane ID produces different templates. Four adjacent scalar reads at stride four differ at biases 0 and 397. Field hypotheses require controlled changes.

- **agx · Find 13 varying word bits in the uniform program** Verified 28 complete GPU buffers, identical 32-byte mains across all 14. Preliminary mapping for these forms is bit 7 at prefix +18, five low bits at +19 and seven low bits at +25. Word 8192 changes two other bits and needs a separate hypothesis.

- **agx · Device and constant qualification put the same offset in different places** Verified 162 complete outputs. All 30 new device reads below 8192 fit the 13-bit word prediction, including widths 1 to 4. All 27 larger offsets keep the main but use a different prefix shape. The 24 constant reads retain a trivial prefix. Reads at words 4, 64, 460 and 16380 have identical full text per width and differ in GPU metadata at a word-valued field plus statistics.

- **agx · Recover a constant input descriptor in the object metadata** Verified on 108 constant-index probes. Descriptor type 5 field 4 equals the even word base on all 28 constant-pointer forms. Field 2 covers the leading word when the request starts odd. The narrow device pattern covers 52 and refuses 28 others. Device controls do not use that type here.

- **agx · Metadata-only selection and constant-program substitution execute on G17S** Verified 15 metadata-only and 30 prefix-only changes. All 90 outputs changed and exactly matched the target. No relocation, main or statistics edits. For the constant-pointer controls source archive text is byte-identical before and after, establishing a binding dependency outside the archived shader code. No claim about final linked byte identity.

- **agx · High displacement form predicts and executes through word 16379** Verified 28 original encodings and 24/24 held-out offsets across four widths and three scale choices. All 48 original and 48 replaced outputs match exactly on M5 Pro. The largest new base was 16379, with four words, inside 64 KiB. No extrapolation beyond these bounds.

- **agx · Uniform move spacing equals the input packing** Verified 116 archives on two buffers. The consecutive 32-bit source bytes step by two. Spaced constant accesses often step by four or alternating quantities. The 24 close permutations produce 24 mains with one prefix and one metadata blob per path. This contradicts applying a fixed four-unit selector step to every word.

- **agx · Reconstruct three distinct permutation routes** Verified offline. All 116 prefixes and mains reproduced, and metadata stays fixed within each ordering family. For these constant records, the selector is twice the sum of field 3 and the within-record word displacement. Spaced device permutations instead move the displacements into the constant program.

- **agx · Uniform selection confirmed across three permutation routes** Verified 80 strict substitutions and 160 changed, exact outputs. 54 destination changes, 13 source selector changes and 13 constant program reorderings. Register names and unit extrapolation to other formats remain unverified.

- **agx · Controlled Metal binding indices align with 84 RT records** Verified 35 cases on two inputs. Field 1 tracks the Metal binding. Nonzero slots compiled to the same main in the initial probe. Preliminary comparison finds 84 type 5 entries at slot 2 length 2 start word 8 in 262 original RT archives.

- **agx · A single metadata byte selects independently bound Metal input** Verified 25 metadata edits and 50 changed, exact outputs. This checks an actual buffer selection field without assuming the meaning of neighboring records. Slot zero has a compact representation, tested by direct execution only.

- **agx · All 262 inputs read the root pointer, only 84 carry the descriptor** Verified IR and objects. Exactly one matching pointer read in every input. Type 5 with binding 2, count 2 and offset 8 occurs in both routes for 22 Resolve, direct only for 33 Resolve and seven Gather, neither for 69 Resolve. All 262 selected metadata record lists match both offline targets. Source analysis maps this read to the slot-999 buffer address. Absence does not identify the alternative hardware mechanism or any cost.

- **agx · Uniform program and metadata milestone audited** Verified 307 unique synthetic kernels and 174 substitutions, with two complete buffer oracles each. Entry ds1-0-8192 is shared by two source panels. The audit rechecks this evidence and 786 archive records. Observations do not establish arbitrary post-link identity.

- **agx · A 249-to-250 uniform-input transition** Verified 40 source variants on both inputs. At 249 words a type-5 record covers 248 words and f1 = 256. At 250 it disappears, f1 = 12 and f0 jumps from 3 to 70. Mains shrink 6,010 to 5,782 bytes. The two fixed root words are already absent from type 5 even on short controls, so capacity alone is not a sufficient explanation. No timing inference.

- **agx · Hold 250 physical input words fixed, change the lowering** Verified all 32 cases. At 250 the last-eight constant split preserves coverage for 242 words with f0 = 8. Device qualification on the main argument gives f0 = 11 and a 2,752-byte prefix. The unchanged control has f0 = 70. The alternatives have different setup and no timing conclusion yet.

- **agx · Reject overlapping constant-input measurements** Verified negative. The consecutive encoder check rejected the first 250-word timing group with 12 overlaps among 47 neighboring intervals. All 48 outputs verified. Do not use the first timing set for performance conclusions.

- **agx · First ordered panel shows a 250-word effect** Verified all 384 ordered outputs and zero adjacent counter overlaps. At 250 words the two orders give preliminary −46%/−24% for device input and −28%/−22% for the constant tail split versus the monolithic constant. At 249 the split costs about 6%. The forward 250 baseline is unstable. Treat the magnitude as provisional.

- **agx · Large panel bounds the apparent speed gap** Verified 384 additional outputs. Preliminary device-qualified versus constant at 250 words −6.27/−2.92%, 256 −7.17/−9.30%, 288 −4.91/−6.73%. At 249 the same change costs 5.47/2.44%. Tail split is inconsistent. Much of the earlier magnitude did not persist.

- **agx · Narrow compiler differences before controlled AIR isolation** Verified for this pair. Besides the changed pointer address space and metadata, the constant case carries a function-level writeonly attribute. The output parameter also has writeonly, which must be preserved. These attributes confound a pure resource-class comparison.

- **agx · Address-space transformation reproduces exact donor bitcode** Verified on four pairs. Retagging one input and its GEP/load users, the entry type and buffer metadata, plus removing function-level writeonly, reproduces the reserialized device MSL bitcode byte-for-byte. The retained constant and device containers differ in RLST and SLST. Compare both before interpreting timing.

- **agx · The buffer class reproduces the native change, writeonly alone is neutral** Verified 32 complete output buffers. Removing only the function memory effect reproduces constant main, prefix, GPU metadata and relocations. Retagging also reproduces device main, prefix, metadata and relocations, with either reflection trailer set. Same inputs, identical buffer slots and same mathematical work. No guarantee for tools relying on reflection.

- **agx · Ordered AIR ablation confirms about 7% at identical work** Verified all 384 dispatch outputs with complete 262,144-lane comparisons and no timestamp overlap. Preliminary matched pairs at 249: −0.08/−0.59%, 250: −7.17/−7.16%, 256: −7.54/−6.88%, 288: −7.46/−7.77%. All within-pair median differences under 0.6% in absolute value. A clear synthetic effect, with no direct WinMac timing inference.

- **agx · Additional counts argue against an unconditional threshold rule** Verified the same native relationships, 64 imported readbacks and 768 ordered output snapshots. At 251 and 264 device is faster in both orders, while 64, 224 and 384 change signs. One 320-word within-pair control reaches 22.1%, so magnitudes in this extension are unreliable. At 320 and larger f0 can be identical while the two prefixes still differ. The first matched study motivates transfer testing only.

- **agx · The 250-word break is sensitive to layout and input schedule** Verified 63 additional strict programs. uint4 grouping reproduces the main and prefix at all seven sizes, even when load count falls from 258 to 66 at 256. Preliminary threshold depends on layout. Odd starts already lose coverage by 248, moving definitions earlier in reverse order loses it at 249, and using two root words early changes the break to 251 in this sample. The latter changes the arithmetic, so it is only a pressure diagnostic.

- **agx · Indirect table reproduces the placement change** Verified both 4104-byte table layouts use air.indirect_buffer, differ in outer AS and keep nested AS1. All 40 readbacks pass. 249 to 250 inline reads sends F0 from 2 to 72 in AS2, while AS1 goes from 3 to 8. No F14 signal.

- **agx · The indirect layout changes the grouping result** Verified 36 readbacks, different main and prefix in all 18 comparisons. In AS2 the F0 jump moves to 251. This is an interaction experiment, so keep scalar and vector timings separate.

- **agx · Indirect class result depends on scalar versus packed layout** Preliminary at n=250 on the same table scalar AS1 saves 5.80/6.17%, packed AS1 costs 1.30/2.53%. Packing AS2 alone saves 5.43/5.90%. Both layouts favor AS1 above 250 through 512 on this set. All outputs exact.

- **agx · Disjoint allocation control keeps the flat crossover** Verified 768 outputs and guards. Preliminary relative paired times at n=249 change by under 1%, then −7.21/−7.10% at 250. Individual absolute medians for 256 and 288 can even reverse the result amid large clock swings. Use matched ratios only.

- **agx · Placement study closed before intact transfer** Verified primary F0 is 11 for flat AS1 at 250 and 8 for the scalar indirect and separate tail cases. Restrict interpretations to measured layouts.

- **air · Retag only outer table pointers in intact RT programs** Verified IR for 32 cases across four workloads and both frontends. Apple verification requires flags absent on stock direct AIR. Direct GVN introduces same-table pointer PHIs, which a linear use walker missed before verification. Limit handling to PHIs with known common input provenance. In 8c99, MSC vs direct has 211 vs 163 heap loads, 111 vs 35 root loads.

- **air · Strict device archive controls separate two placement regimes** Verified all 32 strict captures. Eight reassembled controls match main, prefix, metadata and relocations. On 8c99 root alone leaves the MSC program unchanged. On Gather 776d MSC the same change contracts the prefix 5056 to 64 bytes and takes F14 from 512 to 864. F14 also rises on d513 and d846 without dispatching those two.

- **air · 776d profile 5 placement pilot survives output validation** Verified 240 GPU surfaces bit exact to prior MSC. CPU absolute error up to 1.19e−7 here. Preliminary MSC heap −17.39/−16.27% with F14 increasing. Direct heap −7.33/−4.02%. Both is weaker in reverse order. Treat this as a lead only.

- **air · Gather class timing changes with the active input** Verified a further 720 images matching prior MSC. CPU discrepancies on modes 2–4 remain as in EXP.md. Preliminary MSC root on mode 2 saves 14.51/10.21%, on 3 costs 2.87/1.41%, on 4 saves 1.25/1.41%. Heap loses in mode 4. No global change follows.

- **air · Seven Gather programs share a placement pattern** Verified 14/14 reassembled Gather controls match originals for all four sections. F1 is 168–184 originally, 116–124 for heap, 48 for root and both. Root alone takes every prefix to 64 bytes, every F14 from 400–512 to 688–912. All 42 changed cases differ across all four sections.

- **air · Little movement on the 8c99 Resolve pilot** Verified exact CPU results in 72 program runs with no timing overlap. Preliminary all lit-uneven changes within 0.69% on both backends, root address-space change on MSC within 0.31% even with identical archived sections. Early heap costs about 1%. No generalization to other Resolve programs.

- **air · One-grid 776d short profile removes the initial advantage** Verified 160 comparisons for 776d. Preliminary root costs 15.82/4.58% MSC and 17.54/2.72% direct at one grid on the short profile. Heap on MSC changes sign. The input, storage and dispatch policy also changed from stress replay.

- **air · Fresh grid separates winners from regressions within Gather** Verified exact comparisons. Preliminary median MSC root change across masks and orders ranges from +10.2% (776d) to −18.9% (8a7b). Direct 8a7b −23.9%, 8bbc +19.0%. Counting static root AIR loads fails to separate 87df from 8a7b or bc6c.

- **air · Holding all inputs fixed changes the class result with command size** Verified all final copies identical within command and 1,600 saved surface comparisons exact. Preliminary MSC heap wins 20/20 recipe-order comparisons at eight copies, median −7.9%, vs 15/20 at one, median −6.7%. MSC root wins 18/20 at eight vs 16/20 at one. Do not assume this transfers to the original frame.

- **air · Repeated-dispatch heap effect exceeds typical control differences** Verified all 800 saved surfaces and each of eight copies. Preliminary MSC heap median −8.49% in 20 comparisons, 19 wins. Median absolute same-code differences 2.75% and 2.56%. Individual control shifts can exceed 12%, and 87df mask zero reverses sign.

- **air · One-grid duplicates reject a universal heap win** Verified all 800 images. Preliminary median −1.60% and 11/20 wins against typical absolute 4.51/3.63% control shifts. 8a7b and bc6c improve for both masks and orders, while 776d and 87df regress. A one-grid default is unjustified.

- **air · Hold the two-pass interval producer ABI fixed** Verified all 56 producer libraries and strict PSOs. All reflect mask 15, width 32, shared 0, slot 3 used read-write for ranges. The read-only heap or root never replaces the new scratch parameter.

- **air · Placement benefit reverses after the volume write transform in 8a7b** Verified all 32 interval records and 320 saved image comparisons for both masks in both orders with the same post kernel. Preliminary MSC heap now costs 21.91/21.22% (mask 0) or 35.21/27.84% (mask 1). The first phase alone regresses. Do not stack the two changes on this input.

- **air · Universal regression in the separate producer under tested conditions** Verified all outputs and every active scratch binding. Preliminary 120/120 slower. For MSC heap the median end-to-end change is +21.8%, producer +26.6% and unchanged writer +0.5%. Direct heap +23.0%, +27.7% and +0.9%. This is strong evidence against stacking regardless of gains on intact Gather.

- **air · Depth control varies interval count at fixed write count** Verified CPU ownership, no invalid accesses and no nonuniform first-lane input. At scale 0 / 0.5 / 0.9375 / 1 the interval counts are 3570 / 9595 / 12528 / 12535 with 242760 writes to each volume and 150436 reductions unchanged. Both programs visit more blocks at nonzero scales.

- **air · Depth controls prepared for siblings** Verified the same 3,570 columns, 242,760 writes per volume and range counts as both primary programs. 776d needs no mask reads, bc6c uses the original mask-zero recipe.

- **air · Identical interval counts do not predict the effect** Verified 800 image checks including reused short controls. Volumes agree with the CPU within 1.79e−7, only target 287 exceeds tolerance. Preliminary at scale 0.5 8a7b saves 12.61/9.76% while 87df costs 2.74/2.76%. At zero 8a7b reverses. There is no interval threshold in these controls.

- **air · Sibling controls reproduce the interaction** Verified 800 checks including reused runs and the same sole 287 projection difference. Preliminary bc6c improved across all tested points, while 776d short regressed 9.06/6.03% shared and 6.82/9.08% private. Storage class alone cannot explain the difference.

- **air · Reject unsafe pointer derivations before synthesis** Verified 64/64 negative cases and eight valid inverse edits. This restricted walker expects otherwise well-formed structured input. Source tools/macos/metal-bridge.sh lines 5663–5680, 6122–6125 and 6227–6230 show pooled root data and sampler buffers, while the original host uses setBytes.

- **air · WinMac pooled root and sampler bindings preserve the one-grid result** Verified 800 image checks against prior results, all root copies and native archive identities. Preliminary one-grid median −4.18%, 15/20 wins, typical identical-code deltas 3.35/2.62%. This is a test of two host changes together, without direct performance attribution to a particular binding.

- **air · The pooled binding helper reproduces the repeated-dispatch gain** Verified outputs. Preliminary MSC heap saves 8.70% across the 20 pooled comparisons, winning both orders on ten recipes. Same-code controls vary by 3.65/3.44% median absolute. Root contents are equivalent across copies and the command pattern is synthetic.

- **air · Placement matrix audited before indirect execution study** Verified all reassembly, CPU and archive controls. The conditional repeated-dispatch effect has no demonstrated frame-level meaning. No runtime changes.

- **rt · Indirect placement reuses ordinal and payload proofs** Verified the seven ordinal mappings cover ten mask/storage recipes, all returning exactly 1,024 tile IDs. Ten more distributions select 2–560 entries. No game binding identities are inferred.

- **rt · Atomic order interaction pilot** Verified 72 GPU streams and all 80 8a7b surfaces. Preliminary +0.31% fresh order and +2.69% column order, smaller than differences between controls. Earlier sorted row result is insufficient.

- **rt · Dynamic tile order changes the family conclusion** Verified 1,440 fresh classified lists with all 1,024 payloads plus 1,600 exact image checks. Preliminary MSC heap median +0.80% on atomic and −0.09% on column with 9 and 10 wins. On 776d both atomic orders improve but both column orders regress. For bc6c mask 0 the sign is reversed.

- **rt · Hold the generated tile order constant within each panel** Verified 800 surfaces. Preliminary baseline row/column sorting including helper saves a median 49.1/51.4% over the frozen permutation. Heap retag on the same list at 776d saves 17.95% in append order but costs 16.89% row and 19.25% column. bc6c behaves differently.

- **rt · Partial indirect grids show a cost to changing the heap** Verified 720 fresh sparse streams plus 800 saved images. Preliminary all ten atomic comparisons regress with median +4.09%. Column order regresses on 8/10.

- **rt · Reversed order confirms the sparse loss and the value of locality** Verified a further 1,600 surfaces. Preliminary MSC sparse atomic +3.23% with losses on 18/20, and column +1.45%. In the fixed full panels sorting row or column reduces baseline time by a median 48.56/51.41%, while copying costs 1.92%. 776d reversed the atomic result in the second fixed panel, which used a different GPU list.

- **rt · First direct AIR indirect control** Verified a further 720 class streams and 800 surface comparisons. Preliminary atomic +0.82% median, column −8.23% and 8/10 wins. Native duplicate controls show shifts up to several percent.

- **rt · Seven active indirect consumers on fixed program banks** Verified full mixed-class oracle, 156 commands and 240 snapshots for MSC. Preliminary stock vs heap +0.24% for intact and +1.34% for split. This is much smaller than on the isolated full-grid split. The mixed job has seven nonzero counts and one shared writer.

- **rt · The one-class queue gain reverses in a four-class sequence** Verified 1,872 queued commands with 1,024 class words per command and 2,880 image checks. Preliminary MSC/direct stock method retag saves 10.00/6.97% on the lone 1,024-tile class and costs 20.92/15.89% on four nonempty classes. On the mixed recipe changes stay under 0.33% for both. The split path loses 19.97/21.41% for the one-class case.

- **rt · Full direct AIR confirms the scheduling dependence** Verified full-grid results on 1,440 direct commands across the two orders, the same geometry and producer as MSC. Preliminary atomic +0.58% median, column −11.33% with 16/20 wins. Six different classes including empty dispatches can be isolated using the existing queued driver.

- **rt · Direct AIR sparse comparisons** Verified 1,440 more sparse command lists and 1,600 images. Preliminary retag +1.71% atomic and +1.59% column with only 3/20 wins each. The typical identical-program noise is comparable.

- **rt · Direct frozen controls and fresh payload coverage close the single-consumer sweep** Verified 5,760 fresh classifications totaling 3,408,768 selected entries, 6,400 fresh image checks and a further 3,200 frozen image checks. Preliminary frozen direct heap medians −3.61% atomic and −6.48% column, compared with −47.24% for column-rank ordering itself with no retag.

- **rt · Crossover rejects the apparent win in the combined one-class job** Verified 1,440 additional command streams and 3,200 bookend surfaces. Preliminary one-class MSC stock −11.90% with identical −16.40%, direct −0.56% with identical −0.57%. Do not claim a gain here. Four-class all changes cost 9.86/20.93% MSC/direct. Isolated classes 2 and 18 both add cost on both routes. Split regressions survive controls.

- **rt · Indirect placement audit passed and recent PRs reviewed** Verified all indirect placement checks. Preliminary losses on four active classes and sparse lists outweigh the grid-only improvements. [Tables and controls](INDIRECT-PLACEMENT.md). Source review found no overlap with the new upstream optimizations. The replay inputs are explicitly initialized.

- **agx · Grid coordinate vs index mode** Verified all 21 MSL kernels match two 64 KiB CPU outputs each. Holding the scalar and coordinates live moves byte 3 of the read window among 0, 2, 4 and 6 in step with the coordinate destination, including 0 for x in xvyz. Preliminary evidence for an operand in place of the public index-mode description. The compiler also reordered coordinate reads.

- **agx · Stable selector witnesses from preloaded coordinates** Verified all 24 new coordinate selections with two inputs. All 24 unordered axis pairs differ at one byte of the entire main with equal prefix, metadata and relocations. Candidate field is twice the position written by the 0x?c coordinate operation. The 0x1802 tail is identical between different source indexes including zero.

- **agx · A one-byte selector chooses the live address operand** Verified 48 directional substitutions on two 64 KiB inputs each. Byte 3 divided by two selects the previously populated coordinate position 0–6 for the tested programs. Zero can mean a varying index and 4 or 6 can be scalar. The public idx_mode name and following fixed 0x00 index_reg do not explain these changes. No inference about other variants or true instruction boundaries.

- **agx · Vector element width and scalar coalescing take different routes** Verified 66 new output pairs. Preliminary patterns show uint4* selects 78 even for one used component, while four adjacent uint* reads select 18/18/18/18 at stride one, 38/38 at two, 78 at four and 58/18 at four with bias 397. Seventeen vector pairs differ at one position, four others also change mode bit 2.

- **agx · Stride, split boundaries and type 6 candidates** Verified 34 more one-byte substitutions on typed operands. Initial width model fits 168/178, missing ten unsplit reads at strides 8, 16 or 32. Using lowbit(stride) without a four-word cap fits 178/178 after seeing these errors. 397→403 can alter a metadata literal with the whole main and prefix fixed. Hypothesis requires a blind test.

- **agx · Precompiled holdout predictions for stride grouping** Hypothesis. Test strides 5–256 with both small immediates and large offsets. Bounds checked in host and oracle.

- **agx · Blind scalar grouping matches 258 of 258** Verified. New uint stride and bias variants match every split prediction with 516 full-buffer comparisons. This predicts observed candidate widths for simple lanes. It does not establish transaction count, performance, or all compiler lowering.

- **agx · Relocating a read group through compute field 13** Verified exact group change on 88 donors twice and 46 strictly loaded metadata-only substitutions, widths 1–4. The other 42 change main too. A multiset of 16-bit offsets at least 256 matches 368/372, with four counterexamples containing a halved value. The field is compute table slot 13. General type 6 record semantics are unverified.

- **agx · Moving the first read earlier isolates fourteen additional literals** Verified 14/14 earlier moves reproduce the target with just its metadata literal and exact two-input outputs versus 0/14 for later moves. Includes the initial three words at 397, complementary to the shifted last word at 400. Ordering correlates with compilation. General causality unverified.

- **agx · Dependent address controls with bounded permutation buffers** Verified 64 new CPU/GPU pairs. The dependent 0x20 tail occurs with immediate chaining. A guard or device barrier yields a 0x00 tail with data still coming from memory and all 24 unordered pointer pairs differing at one 0x?f record. Unguarded scalar sources reordered too.

- **agx · Preceding read positions predict the consumer index** Verified 48 directional substitutions using previous scalar reads and 32 vector kernels. Chained data changes with the following 0x00 field fixed. Immediate chaining is a separate 0x20 test. Initial inspection of two candidate Resolve loops sees four repeated wide plus narrow pairs and empty compute field 13. These observations require independent localization.

- **agx · Dependent vector data with 0x20 fixed** Verified 60 directional substitutions through the fixed 41 20 80 suffix. Only byte 3 changes. A public 10-byte load decode at the first +4 covers six bytes of the independently varied next region starting at +8. Restrict any correction to tested forms.

- **agx · Read-window recognizer and G17g comparison audited** Verified 681 distinct kernels and 250 substitutions, 1,862 output comparisons in all. Of 1,491 template hits, 1,443 recognized, 48 intentionally excluded. Across 32 paired uint4 and dependent reads the G17g decoder extends 20 first reads into a proven consumer selector and labels 12 other first words operand_word. Six second reads also start with operand_word.

- **agx · Five candidate backward spans in intact 8c99** Preliminary. Five spans at ordinals 0, 6, 11, 13, 25 contain four repetitions of 78/18, ending in 78/00. The main has 31 backward candidates. Compute field 13 is empty. A narrow slot-zero decoder cannot be applied directly.

- **air · Separate displacement witnesses for first four and fifth read** Verified archive effects. For sites 2–4 the first edit changes four bytes and the second eight, at disjoint locations within backward spans 11/13/25. The repeated differences are 0xb4→0xc4 and 0x0480→0x0500 respectively. At sites 0 and 1 sizes change. No diagnostic output or speed claim yet.

- **air · Observer block identity from literal salts** Verified ten additional diagnostic pipelines. AIR order maps to original blocks 555, 551, 1363, 1361, 1187. Different output logic shifts binary layouts. Compiling these programs alone provides no dynamic evidence.

- **air · Diagnostic reference failure caught before GPU comparison** Negative. The observer manifest identifies bitcasts of extracted results. For block 555 the first watch is v39576 and the actual raw read is v39574. The uninstrumented path recorded 64 shifted visits versus 96 original, but the initial observer version erroneously retained 96.

- **air · Independent altered-SSA and observer references agree** Verified matching interpreter visits, read addresses, values and independent fold across 9,632 rows. All eleven digests differ on lit.tag.4, six differ on lit.fade.6. Original failure retained as a negative test.

- **air · Forty-four exact diagnostic outputs and unique site localization** Verified all 44 GPU results including every payload and untouched word. All eleven tagged observer digests occur, while intact 290 outputs hide the changes. Within each site, the two marker mains differ only in backward spans 0,6,11,13,25 respectively. Four of five intact pairs differ in exactly twelve positions.

- **air · Held-out component displacements and exact loop-only variants** Verified Apple reader round trips and exact text after removing metadata. Component intervention reaches 3,584 modeled rows over two inputs. The four observer digests differ on the tagged input. All four collapse on the untagged surface.

- **air · Four-way expansion identified independently of AIR widths** Verified 16 more diagnostic results. Main and prefix equal the default under factor four with the same metadata and relocations. Candidate row widths from byte 4 bits 5–6 reproduce 4+1 N times. Moving only the fourth component gives 3+1+1. Reusing the third gives 3+1. Reusing the fourth as scale gives 4. Other format bits differ across observer and intact programs.

- **air · The no-visit control tracks a small single-program unroll gain** Verified 40 additional observer and 72 intact output checks. Preliminary median −1.406% for disabled expansion over six cases and two orders. Faster in 12/12, including the no-visit case at −1.45 and −1.25%. Factors two and eight are within half a percent overall. No proof of reduced loop cost.

- **air · Width checks localized by paired edits instead of whole-file scanning** Verified 10 isolated pairs and 190 matched spans. All 1,580 candidate windows agree with expected widths, including one to eight repeated 4+1 sequences. This is local evidence only. The simple direct-input stride rule does not transfer to these indirect loop inputs.

- **air · Localized row-read study audited end to end** Verified byte-for-byte output and archive audit. This result explains the earlier vectorization null result on the active loop.

- **air · Equivalent metadata edits cover 198 backedges** Verified 80 AIR round trips with only hint metadata changed, including two retained 8c99 controls. Preliminary native scan finds exactly five spans with widths (4,1) repeated four times in 38 mains and four in the two 0d0e builds. Byte 1 takes four distinct base values across the family.

- **air · All 198 backedge signatures respond to the same hint** Verified 40/40 explicit factor-four controls match original main, metadata, prefix and relocations. Disabling changes widths to one pair across all 198 previously selected spans with the same candidate bases. Median main change −2354 bytes. Localized spans alone shrink 3483 bytes while the remainder grows 1010 bytes in median. Base field varies even for the same resource name across shaders.

- **air · Equivalent expansion control in both orders** Verified 240 output checks. Median timing contrast −0.066% stock and −0.049% prefix. Median absolute within-code differences 0.178% and 0.210%. The same programs still show a 5.6–6.7% prefix signal versus stock.

- **air · Active row transfer with disabled expansion** Verified 240 output checks. Preliminary changes −1.095% stock, winning 33/40, and −0.349% prefix, winning 26/40. Program 503c improves by 2.3% before the prefix but regresses 1.93% after it, with field 14 down 32 on both. No field-only rule.

- **air · No blanket loop hint after the two zero-visit controls** Verified all 960 outputs across four panels. On inactive inputs stock changes are −0.71 and +0.28%, prefix +0.026 and +0.029%. Only eight of twenty stock and seven guarded inputs improve on average in all three scenarios. A workload-independent win is unproven.

- **air · Expansion audit completed** Verified all checks in order including the retained original archive controls. Keep the default loop policy for this family.

- **agx · Sparse direct index and three live sources** Verified 58 kernels twice. Slots 2, 3, 5, 12, 21, 29 all use 04 as the scalar read base. Slot zero uses 00. The slot numbers differ in a byte in the compute table field 4 vector. Among three active sources, byte 1 of the late read changes with the selected binding.

- **agx · Separate metadata remapping from selecting a live base** Verified on two inputs each. Twenty one-byte metadata substitutions preserve text while moving a single binding, and sixty one-byte main substitutions change only the late read with metadata fixed. The byte equals twice entry field 2, four times the rank here. The 8c99 input table contains additional hidden bindings and no direct record for its nested slot 65.

- **agx · Predict sparse active bases before observing new kernels** Hypothesis for direct uint buffers. Base byte is four times binding rank among live input and output slots. Predictions cover 61 cases at one to seven active inputs.

- **agx · Live-rank rule passes the 61-layout holdout** Verified all 61 precompiled rank predictions, including untouched outputs and declarations not used. Fifty-nine single-byte follow-up substitutions select the next live buffer on both input patterns. The rule is conditional on these plain direct uint resources.

- **agx · Constant table preload, device prefix and device main differ** Verified 42 new pairs. With no added inputs the outer constant and device versions share all main bytes but only device uses a constant-program pointer fetch. With the device-memory barrier present the device table instead has a first main read followed by a 0x98 data region. Constant cases have type 5 at word 1024 and the type 3 direct resource block shifted by two.

- **agx · Any tested intervening barrier displaces a device-table prefix read** Verified 34 new programs and 30 direct/indirect selections twice. Without a barrier, device and constant share mains, and the device prefix reader reports two words at 1024. All tested intervening barriers move the device pointer path into two main regions. Even mem_none does so. Constant cases retain their preload throughout.

- **agx · Device table dereference duplicated before native compilation** Verified in the minimal source. Original device AIR contains two loads of the same %ref around barriers including air.wg.barrier(0,1). Constant has one. The second load already exists before final GPU compilation. This does not establish redundancy without a stable resource guarantee.

- **agx · Explicit pointer reuse removes a load without restoring prefix placement** Verified 16 new explicitly cached sources twice. Device AIR has one pointer read instead of two and the middle 14-byte descriptor window disappears in the minimal case. Both data reads still use 0x98 in all sixteen, with no constant-program fetch. No-barrier cases retain their prefix load.

- **air · An invariant enables ordinary GVN across a barrier** Verified all 48 unannotated GVN and early-CSE variants keep both pointer loads. Marking the later or both loads invariant yields one load in all 96 optimized cases. The controls with only verification retain both. The explicit fold matches the local-pointer MSL body after normalizing local names. This guarantee is valid for our privately initialized, unchanging pointer field only.

- **air · Invariant alone changes the final compiler output** Verified 160 complete output images. The annotation alone leaves two pointer loads in AIR yet on all 16 layouts yields the same main, metadata and prefix as explicit pointer reuse. Unannotated GVN matches the unedited device build. With no extra inputs the main shrinks 110→96 bytes. A speed claim requires timing.

- **air · Repeated descriptor reads do not reproduce identical mains** Verified distinct native mains for cached and flag on all 12 new workloads despite equal sizes in the 24-read cases. A narrow exact 14-byte pattern counts 9 pointer candidates on the 24-read device case. Format and high operand bits vary. The narrow count is unreliable.

- **air · Repeated immutable-table loads have real GPU cost** Verified 2,304 output comparisons. Preliminary flag changes at 4,096 groups −0.63%, −23.25%, −30.39% for 2/8/24 reads across four scopes and two orders. At 512 groups −2.32%, −14.23%, −17.95%. Constant addressing usually wins. This is an intentionally repeated synthetic access.

- **air · Broader width check works on repeated table kernels** Verified 752 matching windows including output stores. Pointer candidate count changes from N to one in all 12 flagged cases. The exact 14-byte match was incomplete. All 12 long-form flagged mains differ from explicit caching despite matching metadata and counts. At 4,096 groups all eight panel medians improve for N=8 and N=24 for both controls.

- **agx · Sparse slot model stops at real nested reads** Verified zero direct formula matches in the measured regions. Masked candidate values 140,132,160,136 occur in 88,60,30,20 spans. No mapping from this alone to the actual heap indices. Field 4 plus the type 3 offset works in the controlled cohort.

- **air · Reproduction scripts and bounded conclusions saved** Verified the short pointer controls, negative transfer to nested slots and exact scope of the preliminary synthetic latency improvement. No runtime edits.

- **air · Full reference DXIL cohort rebuilt** Verified 770 local inputs including the 744 touched, 764 distinct wrapped DXIL streams. Reuse 216 previous outputs and four repeated DXIL inputs. HairOnly, NoHair and MatMul exactly match the replay references. Two hot RT inputs differ from the earlier study profile. Converting 550 with PR58.

- **air · MSC conversion and direct pointer census** Verified 770 libraries, 764 distinct bitcode hashes. All 124 known device pointer reloads were detected. Among 131 direct RT kernels all 21847 pointer loads use constant storage, no barriers. 61 same-block structural repeats in 18 modules have no intervening barrier.

- **air · Census rejects AS1 table reload as a broad WinMac target** Verified zero AS1 pointer loads. All 63490 pointer loads are from AS2. No repeated exact SSA operand on eligible AS1/2 loads within a block or separated in print order by a barrier. Structural matches give 6 same-block AS2 pointer and 49 AS2 scalar repetitions across a barrier, zero same-block AS1 crossings. 9529 AS1 pairs across blocks are not dominance proofs. The two differing Gather programs use mode 127 in hot.rs.

- **air · EarlyCSE recovers the same AIR load counts with or without a promise** Verified 3646 safe-to-identify fields and 101 skipped in 44 selected libraries. EarlyCSE MemSSA gets 175→89 and 33→15 constant loads in the two targeted inputs, and 101→58 in HairOnly. Extra invariance saves zero loads over plain CSE or GVN in all seven. No live heap assumption.

- **air · Two large programs gain a further three AIR pointer CSEs** Verified two exceptions 20b78ee12ecdb57d and f133e35efed2a48a fall from 66 to 63 constant loads each. All other pairs have equal counts. A changed AIR count has no speed interpretation.

- **air · Apple MemorySSA budget explains the six extra handles** Verified both large cases reproduce default behavior at 500 and annotated bodies at 65536. The removed handles are 2D texture pointer reads with exactly one barrier and four consumers added to the earlier 15. All six can be eliminated without requiring any new alias contract.

- **air · Cap sensitivity disappears on Gather and both Resolve paths** Verified all caps produce identical library SHA256 for 8c99 stock and prefix as well as 776d reference mode 0. HairOnly default and raised match. Two large programs remain distinct at all three caps. Only baseline vs one CSE treatment is relevant to Resolve replay.

- **air · 197 strict Metal pipelines reject the proposed table edit** Verified 44/44 annotations alone have identical sections. 44/44 flagged EarlyCSE results match ordinary EarlyCSE, even the six extra handle folds. Plain EarlyCSE removed 2332 AIR loads, 1749 in 40 cases with all four sections unchanged. Four mains changed, including 8c99. GVN changed six of seven.

- **air · Native cap controls and four-library Resolve replay** Verified cap-only arms are unchanged on 20b7, f133, HairOnly and 776d. Resolve changes both arms, all 36 reference entries exact. Preliminary median changes stock −2.02/−2.20/−1.56% and prefix +0.24/+0.58/+0.41%. No hint of additive gains.

- **air · Matched structural reduction across 19 more Resolve pairs** Verified 5101 loads removed in each of the two additional 19-program panels. Each loses 1997 AS1 and 3104 AS2 loads. All static effect and barrier comparisons passed.

- **air · Zero unchanged mains among 38 additional Resolve controls** Verified 38 larger mains, from +914 to +3256 bytes in stock and +608 to +4370 bytes in prefix. Median F14 change zero in both, prefix lengths unchanged. These counts cannot predict performance.

- **air · Resolve transfer does not support ordinary MemorySSA cleanup** Verified 720 result entries at 1 and 256 groups. Totals per arm 5405 fewer AIR loads and all 20 mains larger. Preliminary active input +0.11% stock and +0.14% prefix median, only 8/20 improve both orders per arm. The uneven cases have high order variance. Single 8c99 benefit fails to transfer.

- **air · Bitcode and typed text give equal IR with different files** Verified all 40 Apple-rendered texts agree within pass across the two input routes. All 40 files nevertheless differ. Simple EarlyCSE retains the original main in 20/20. MemorySSA removes another 1920 device and 865 constant reads across the same programs.

- **air · Text use order changes bitcode size but no tested native text** Verified all 40 crossovers match main, prefix, metadata, relocations and complete text. Whole object differs in all 40. Only use-order and metadata-kind block sizes differ, with text route median +21642 and +21540 bytes for simple and MemorySSA. Explicitly disabling order removes block 18 without affecting printed IR.

- **air · Matched compute study saved and converter research refreshed** Source review. [PR 209](https://github.com/sahib453/WinMac/pull/209) changes post effects by choice. [PR 91](https://github.com/sahib453/WinMac/pull/91) prewarms translations. [PR 210](https://github.com/sahib453/WinMac/pull/210) feeds a serialized archive to the library loader for FSR Lite. No overlap with the constant table tests. No upstream action.

- **air · Complete descriptor and pass audit verified** Verified saved outputs, hashes, 770 typed modules, 44-program controls, 720 replay entries, 40 crossovers and the order toggle. No deployment recommendation.

- **agx · Runtime archive contains two MTLB variants for this function** Verified the runtime archive contains one 4924-byte library and a separate 4876-byte MTLB with the same 3552-byte AIR wrapper. The initial assumption of byte-identical containers was wrong. Packaged has one, thin has none. Sum, min and max controls change only byte 46 in main.

- **agx · Opening the runtime archive as a library runs the sum** Verified all 18 device-container and six standalone library tests ran sum with exact guard holes. All eight new archive mains are sum. Packaged and thin inputs failed as libraries in 36/36 attempts. Strict option with no attached archive also succeeds for the flat library. This alone proves no explicit native hit.

- **agx · Archive matching beats the embedded library body** Verified 108 singleton selections, all six explicit strict mismatches fail and all six permissive mismatches fall back to sum. The first matching archive wins all 72 pairs, including 24 reserializations with a verified selected native body. All output holes checked. A successful strict option alone without a list was not evidence of a native hit.

- **agx · Reserialization carries the matching compute object unchanged** Verified 24/24 object matches including existing text and metadata, eight distinct archive digests, all with two copies of sum AIR. Sixteen library-only reloads yielded sum while 32 explicit reloads, including attaching the same file used for library creation, produced min or max as selected. This is not a readback of driver-linked GPU memory.

- **agx · Short MSL constant samplers have no text relocations** Verified 80 output comparisons. Eight single and 12 double programs have distinct outputs within group, one main and prefix and one __GPU_METADATA per group. No text relocations. Loader and stats sections differ.

- **agx · Loader metadata controls constant sampling with fixed native text** Verified all 92 loader swaps yield donor CPU values. All 19 stats swaps give source. Each program checks two distinct textures and all guards. No analogous effect claimed for arbitrary PSOs.

- **agx · Address and filter do not explain the sampler relocation gap** Verified 40 programs, 160 CPU output comparisons. No text relocations. Source inspection found current MSL read calls use an air.get_read_sampler operand absent in the old MSC AIR function prototype.

- **agx · An offline target switch reproduces the old texture intrinsic** Verified 36 compiled controls. Metal 3.2 at 15 uses AIR 2.7 without the explicit sampler on read. At 26 the same source language and Metal 4.0 use AIR 2.8 with the get_read_sampler call. This isolates source-language choice from deployment target.

- **agx · AIR read signature change alone leaves native code unchanged** Verified 144 full comparisons, zero text relocations. In all 12 triples, main, prefix, root metadata, loader metadata and outputs are identical despite different object files. Preliminary pattern suggests coexistence with runtime-supplied samplers, since the smallest relocated programs also sample textures.

- **agx · A heap sampler reproduces the WinMac text relocation** Verified 36 MSL programs and 144 CPU comparisons. No direct-slot program has a relocation. All 24 indirect cases have one, including the identical external name ending 807bff0000002000_0000000000000000 on all six implicit reads. Same-layout en vs rl have identical full text and differ in loader metadata and relocation symbol.

- **agx · Two live sampler constants yield exactly two external references** Verified all 48 controls, 192 CPU comparisons. Every two- and three-use test has exactly two external references. All 12 order reversals preserve full text and root metadata, change loader metadata and reverse the referenced symbols.

- **agx · Sampler selection follows external relocation indices** Verified experimentally on M5 Pro. For 24 ordered two-constant kernels swapping both indices yields donor pixels 24/24. Loader alone retains source pixels 24/24. Both yield donor pixels 24/24. Shader code untouched. This establishes selection via the records without exposing linked instruction bytes.

- **agx · Single-symbol substitutions verify sampler reuse** Verified experimentally. 96/96 strict loads match both predicted CPU images byte for byte. 72 affect one constant read group and 24 affect two. Runtime sampler group intact in every case. Symbol mapping verified for six normalized sampler states. Site PCs anchor the relocation, not a full instruction decoder.

- **agx · Freeze mixed sampler prediction on 770 MSC inputs** Verified 505/770 programs load runtime sampler pointers, exactly the 505 with sample, compare or gather calls. Preliminary prediction 423 positives and 347 negatives. Reuse 249 distinct archived libraries covering 252 inputs. 515 new distinct shapes and libraries to compile without dispatch.

- **agx · One mixed sampler counterexample suggests texture atomics** Verified 251/252 baseline classifications and 1,637 matching external records in the reused set. Preliminary revised fit 252/252. Three new entries flip prediction. Some sites start 0c 80, which the local public heuristic can frame as a small immediate.

- **agx · 515 additional strict archives reveal 18 texture-buffer exceptions** Verified. Fixed original rule 497/518 on the new inputs. Including texture atomics gives 500/518, including all three flipped cases. Remaining 18/18 include buffer texture reads. Retrospective mixed rule with those included fits 770/770, across 764 distinct libraries. 4,016 relocations in 445 entries, all to the same read-sampler symbol. No timing inference.

- **agx · Standalone texture atomics reproduce the sampler symbol** Verified all 54 programs and 216 complete comparisons. All 28 indirect sampler cases with a read or any of six atomic forms have one matching external. All 18 direct-slot controls and eight indirect plain-write or empty controls have zero. Even atomic store matches, unlike plain write.

- **agx · Wide constants share the relocation prefix pattern** Verified 24 programs, 48 strict process comparisons. Two large literals change six scattered bytes within one 8-byte window on three store patterns. The large values do not occur as ordinary consecutive little-endian uints. XOR, add and select controls instead have identical full text across large literals. Preliminary candidate mov encoding resembles relocation sites.

- **agx · All 32 immediate bits map independently** Verified experimentally 32/32 input bits change exactly one distinct bit. Input 0..6 → 8..14, 7..10 → 33..36, 11..12 → 42..43, 13..24 → 48..59, 25..31 → 25..31 relative to main+16, little endian. No general field semantics inferred yet.

- **agx · Buffer texture reads account for all remaining exceptions** Verified all 24 kernels and 96 output comparisons. Only four buffer texture reads paired with a fixed or indexed indirect sampler have one target symbol. Other 20 including direct samplers, raw device access, and writes have none. This independently tests the retrospective extension.

- **agx · Held-out G17S wide constant predictions and execution** Verified 36/36 predictions match entire main bytes. All 72 original process comparisons and 36 strict substitution runs match CPU data including every guard word. The 8-byte templates beginning 0c xx or 1c xx extend beyond the public two-byte heuristic. No inference from byte consumption alone.

- **agx · The apparent immediates enumerate live constant samplers** Verified 48 additional programs and 192 CPU comparisons. The 288 new windows contain each value from zero through N minus one exactly once per program, in reverse call order. With 96 existing pair windows, 15 exact fixed encodings offer at least two different compiler-emitted values. This does not prove what is linked.

- **agx · External symbols override provisional constants in 342 crossed tests** Verified all 114 number-only substitutions retain the source. All 114 symbol-only and 114 paired changes select the other live state at exactly the expected reads. Each test matched both independent CPU patterns including guard bytes. This shows which data controls execution but does not expose the linked bytes.

- **agx · Pinned decoder undercounts every tested large literal** Verified experimentally 74/74 true large literals decode under our field map. isadb dd0b8520 returns 70 two-byte mov_imm and four four-byte get_sr. On 4,016 relocation sites it returns 4,016 two-byte moves. Our extension sees 4,012 provisional zeros and four ones. The association of those four with texture atomics alone is preliminary. No proof that all such windows are one full instruction on other targets.

- **agx · MSL rejects a scalar bitcast of a sampler** Verified negative. Both slot and table variants reject the sampler to ulong cast. The compiler diagnostics are saved in agx/raw/library/sampler/value-*.build. Neither test was dispatched.

- **agx · Typed sampler output is expressible in Metal** Verified offline both compile. The runtime table and constant states feed real AIR stores of sampler objects in the heap variant. No inference about the linked representation before execution.

- **agx · The same archived shader emits different sampler identifiers** Verified all 12 controls and both input patterns. Dynamic ID equals gpuResourceID throughout. At strict reload N=0,1,5,17,65 the constant, runtime, constant triples are N+[3,4,2], in both slot and heap versions. Original archive creation yields [2,4,1]. CPU-created matching filter/address descriptors return different IDs for constants. Both objects now have two relocations, including the slot variant. This is linked value evidence, not executable readback.

- **agx · Strict reload assigns observed IDs at PSO creation** Verified all 28 trials. Allocating through the point just before newComputePipelineState moves the constants to N+3 and N+2. Moving the allocation immediately after keeps those IDs at 3 and 2. The runtime value equals its documented ID in every trial. Texture samples and output guards always exact. This brackets the observed allocation, not the physical timing of a driver text write.

- **agx · Predicted IDs and pixels across a split literal boundary** Verified 96/96 triple predictions and 192 full texture checks. High boundary cases change IDs from 127 to 128 and beyond. Symbol changes control both identity and pixels. Changes to provisional fields alone do not. The 192 predicted windows in field-model.csv are unverified byte hypotheses derived from observations.

- **agx · Independent ordinary uint stores reach both fixed forms** Verified CPU outputs and guards in 24 independent checks. 66 matching candidates over eight fixed patterns, including both 0x2800c and 0x2805c needed for the typed sampler value model. These positions need a functional component check.

- **agx · All 24 modeled small words execute in a plain store** Verified 90 independent strict substitutions. Exact component change in all lanes at all 66 sites and all 24 small values, with other outputs untouched. This verifies the predicted words have the required meaning in an ordinary store. Their presence in driver-linked memory remains unknown.

- **agx · Strict capture after pipeline creation succeeds** Verified both 64-lane images and typed IDs [3,4,2]. All 12,920 store bytes are partitioned into 32 complete zlib chunks. The exact 6,160-byte input metallib is present. No whole native body is present in those chunks. This differs from starting capture before PSO creation in the previous study.

- **agx · Strict GPU traces record known symbol-swapped executions** Verified normal IDs [3,4,2] to [129,130,128] and symbol-swapped IDs [2,4,3] to [128,130,129], correct sampled values in both input patterns. The four traces each have ten files. Reusing the source library does not establish the executed object.

- **agx · No native 16-byte fragment found despite complete trace store coverage** Verified negative. Exact original library, both byte-complete test images and the live sampler table found in every trace. No archive, native main, modeled main or even aligned 16-byte fragment of either. 26/32 and 152/158 expanded chunk digests match across the paired traces. Other encodings or tools remain untested. Runtime-linked values established independently.

- **agx · Archive and relocation evidence audit passed** Verified all steps complete. LIBRARY.md and SAMPLERS.md document provenance, sampler selection and model fitting limits. No speed estimate follows from this audit.

- **agx · Selection, sampler references, wide literals and trace boundary checkpoint** Verified experimental results and limits are linked in INDEX.md. Direct slots eliminated the external reference in our mixed controls. Their effect on actual MSC performance remains unknown.

- **air · Verified fixed bindings for 73 and 95 sampler uses** Verified three MSC variants have four fixed loads, used 1/18/48/6 times in stock and two-slot HairOnly and 1/34/48/12 in NoHair. All nine preserved the checked AIR call multisets, stores and barrier counts. The slot versions remove eight loads. The earlier independently generated lighting AIR lacks an Apple verifier module flag and needs its original writer. No timing claim.

- **air · The mixed sampler rule transfers to three MSC lighting objects** Verified all nine strict hits. Matched DCE copies retain native main, prefix, both metadata sections and relocation list. Direct samplers remove all 13/13/1 relocations for HairOnly, two-slot votes and NoHair. Main length deltas +568, −1258, −126 bytes. f14 368→368, 352→368, 288→272. SIMD width and static shared storage unchanged. Performance unmeasured.

- **air · Private slot runner built from the retained PR71 tool** Verified all 32 copied inputs, one source delta and a successful build. The runner has the existing strict archive and full output checks. No dispatch yet.

- **air · Direct sampler slots pass single and multi-light replay** Verified bitwise canonical planes and upstream allocation, shadow, disabled, second-word and bounded checks, including packed and patterned multi-light. Preliminary medians center 119→154.188 µs and multi 164.021→165.979. Large cold outlier. These eight samples establish correctness, not direction.

- **air · Thirteen forward slot comparisons preserve reference planes** Verified all 13 forward pairs across seven fixture types agree with independent retained replay bytes. Preliminary forward medians in µs, full 634.396→644.479 and 584.417→590.354, multi 137.625→138.542 and 127.583→128.979. NoHair 159.208→160.958. Mixed signs on smaller masks.

- **air · Removing all lighting sampler relocations gives no useful gain** Verified all 26 comparisons and retained original matches. Preliminary negative. Relative full-mask direct overhead stock +1.59% and +2.36%, two-slot +1.02% and +1.40%. Multi differs by order. Median paired ratios imply no stable win on any large case. Some reversed absolute times were highly variable. No runtime promotion.

- **air · Fixture-constant sampler AIR passes verification** Verified the four specific host filter, mip, normalized address and comparison settings have distinct AIR constants. All three modified libraries reparse, leave zero sampler loads, and preserve 73/73/95 typed use counts and all checked AIR calls and stores. Requires known binding invariance, not assumed for other commands.

- **air · Static and direct-slot PSOs differ at one byte per sample call** Verified all six strict hits. Static vs slot has identical main length, prefix, GPU_METADATA and zero relocations in all three. Loader metadata grows by 304 bytes. Exactly 73, 73 and 95 main bytes differ, always consistent with the observed operand counts on initial inspection. Preliminary hypothesis of a four-bit sampler selector. No performance inference.

- **air · All static sampler forward fixtures pass** Verified 13 forward cases match reference output and PR71 checks. On all 241 main differences the changed byte is odd-aligned, XOR 3. Five bytes earlier the low nibble is 15, next byte 0x0c on regular samples and 0x0d on comparisons. The occurrence counts agree 1/18/48/6 and 1/34/48/12. This suggests a location operand, not yet an independent decode.

- **air · Lighting sampler constants provide no convincing benefit** Verified all 18 paired replays, including saved original planes and multi-light checks. Preliminary full stock 634.854→645.208 and 689.250→699.167 µs. Two-slot reverse 651.646→651.208. Several medians are elevated in both variants. Constant specialization has no useful consistent advantage. No broad transform proposed.

- **air · AIR sampler list order controls 241 apparent native operands** Verified declaration reversal alone preserves all three static mains. Reversing only !air.sampler_states makes all three main and prefix pairs exactly match the dynamic four-slot bindings. Loader metadata differs. All 241 changed positions have XOR 3 and agree with the per-slot use count. This is specific to the tested cases.

- **air · Identical direct and static native bodies retain lighting output** Verified 18/18 pairs and all original hashes. Absolute timings are highly variable even between byte-identical mains and cannot separate the loader paths. Evidence of correctness only. The retained Resolve inputs also use fixed byte addresses in the nominally dynamic sampler heap, distinct from the root table.

- **air · Replay archives retain code but differ in non-code sections** Verified 12/12 final mains, prefixes, relocation lists and GPU_METADATA are identical to the separately compiled controls. Six loader and 12 stats sections differ. This is a final-sidecar check, not per-dispatch executable inspection. See air/raw/slots/lighting-last.csv.

- **air · Private lighting binding study audited and linked** Verified 64/64 comparisons. Direct and fixture-constant samplers provide native attribution but no useful speed signal. All original code and baseline artifacts preserved.

- **agx · Initial direct sampler calibration exposed two fixture limits** Verified seven sample controls including identical dense and sparse main bodies, four changed bytes on reversed uses. Direct texture variants have 0x04 in byte one where lighting had 0x0c. The initial gather of a one-row image with clamp to zero gave all zeros at y=0.5. Depth CPU tuples distinguish only 9–12 of 16 slots due to corner depths. No decoder claim from these.

- **agx · Distinct sixteen-way sampler pilots pass** Verified 42 unique corrected cases, 168 full comparisons. Each output position has 16 distinct paired patterns. One live sampler at slot 15 encodes like slot 0, four sparse like four dense. Both texture forms have 04 sample, 05 compare, 06 gather candidates. The fixed table alone does not explain the 0c and 0d seen in lighting.

- **agx · Index variation preserves selector family** Verified 42/42 GPU images and sentinels. Lane-varying indexing alone does not reproduce the lighting byte 0x0c/0x0d, all sample/gather/compare forms stay 04/06/05. All 16 tested live slots still appear in candidate low nibbles.

- **agx · Sampler predictions frozen** Hypothesis byte +5 low four bits are the rank of the live binding. Predict full texts using four XOR permutations, a shuffled permutation, reversed and unused declarations, sparse and repeated slots.

- **agx · Ninety full main and prefix forecasts match** Verified 90/90 exact predictions, all 180 GPU images. Reuse, holes, declarations in reverse order, unused slots and shuffling all work. The candidate +5 nibble matches sorted live rank, even when one slot is repeated. Distinct 04/05/06 layouts only.

- **agx · Mask model on 153 archives** Verified all 153 masks equal OR of one-hot live sampler slots in these 232/240-byte sections. This association alone does not prove the loader consumes it.

- **agx · Each of four selector bits and loader mask changes actual sampling** Verified 576/576 complete expected outputs including all untouched positions and guards. All 36 mask swaps choose donor resources, all 36 stats-only swaps keep source. Synthetic direct sampler selection and loader remapping independently established.

- **agx · Early exits and a rejected thread attribute** Verified three sample controls with partial masks still use byte 04. The MSL function attribute belongs before kernel, placing it after the arguments fails compilation.

- **agx · 57 execution context controls and PR215** Verified all 114 output checks. 51 float programs retain 04/05/06. Six half-returning programs require another recognizer. The larger 416-byte lighting loader has a possible mask at +168, not +152. Source review of PR215 found a separate opt-in single-record command budget clamp, no replay-tool change.

- **agx · Loader structure candidate** Preliminary. The table field is absent in Lighting MSC heap and static variants and is 0xf in all three direct slot examples. Field 9 appears specific to direct textures. The table path could avoid brittle fixed offsets.

- **agx · Check structural mask path in 225 compute objects** Verified 225/225. The mask moves from +152 to +168 on 12 cases including all three slot lighting variants. Twelve lighting controls omit the field entirely. The loader path works without searching for mask values.

- **agx · Half leaders and contextual controls** Verified 28 × 2 GPU outputs. All 224 single-byte differences are XOR 15, in order. Half results begin with low nibble 7 here vs f for float. Fast math, barriers and these register-lifetime controls leave byte 1 unchanged.

- **agx · Execution at narrow sites and a second loader offset** Verified 32/32 isolated half-result substitutions and 18/18 dense/sparse loader mask swaps via field 13 at +168. Nine new donor PSOs passed original write and load checks.

- **agx · Two texture fields and a split rank candidate** Verified 34 PSOs and 68 GPU checks. The first and second groups of 64 direct images appear as masks at fields 9 and 10. Slots 0, 63, 64 and 127 alone share main. Reversing 16 slots suggests +6 bit 3 and +5 bits 4…6 encode their rank independently of sampler bits.

- **agx · Combined texture and sampler forecasts saved** Hypothesis this predicts the entire main and prefix under 20 new cases with independent, joint, reused and sparse choices for sample and gather. Texture rank here limited to 16 live images.

- **agx · Combined ranks predict 16 of 20 whole programs** Verified all 40 output checks, 16/20 complete mains and 18/20 prefixes. Repeated textures break complete code prediction in both operations. In two reuse cases, call order also changes. The predicted multiset of 16 rank pairs still matches all cases.

- **agx · Split texture rank and two masks route actual samples** Verified 128 isolated one-bit texture interventions across 16 positions, 20 donor-mask or directory-only switches between equal-text siblings. Reading the field 9 mask as field 10 moves active slots up 64 with same numeric mask. All 20 joint pair multisets matched, including 18 ordered.

- **agx · All 128 direct images in one compute function** Verified all 22 strict GPU images, including 128 active Metal textures. Prior class filter only retains 16 in each. Differential evidence identifies candidate upper rank at +8 bits 3…5. The final 16 calls have +2 bit4, earlier repeated-coordinate cases do not.

- **agx · Out-of-order sensitivity and 128-way forecasts** Verified all rank sets recoverable despite interleaving. Byte 2 bit 4 correlates with final coordinate uses when sorted by source output in this fixture. It is not a safe general length discriminator.

- **agx · All nine large-texture predictions pass** Verified 9/9 complete predicted mains and prefixes for held-out XOR and affine permutations up to 128 inputs. All 18 writes/loads have exact outputs and guards.

- **agx · All seven direct texture rank bits have execution evidence** Verified 384/384 trials. The 7-bit formula for the long sample form is ((b[6] >> 3) & 1) | ((b[5] >> 3) & 14) | ((b[8] << 1) & 112). It cannot be used with the observed 8-byte comparisons.

- **agx · Square-group host correction** Invalid depth upload control discarded. Metal 3.2 with fixed limits already produces unchanged mains on the three valid linear cases. Do not rerun the failed upload.

- **agx · Corrected square cases pass, indirect command buffer option rejected** Verified fixed limits and Metal 3.2 variants. The corrected 8×8 depth result agrees. AGXMetalG17X Code 3 rejects one direct sampler ICB function. This is separate from ordinary indirect dispatch.

- **agx · Fifteen PSO comparisons retained** Verified 30/30 outputs. All 60 known windows retain 04/05/06. Only the square grid flattening changes mains. Source analysis finds dispatchThreadgroupsWithIndirectBuffer in tools/macos/metal-bridge.sh but no supportIndirectCommandBuffers request there.

- **agx · ICB option isolates direct sampler limitation** Verified all nine baseline pipelines, six constant/table ICB-enabled pipelines and their full images. All three explicit sampler argument cases fail ICB-enabled archive creation with AGXMetalG17X Code 3. These tests do not issue an ICB or implicate ordinary indirect dispatch.

- **agx · 86 target pairs retain full texture text** Verified 86/86 complete __TEXT including prefixes match local runtime, offline G17g and offline G17S. Platform-level difference unsupported for this set. No G17g hardware execution claim.

- **agx · The lighting byte difference follows a metadata position** Source and preliminary matched archive evidence. For direct samplers slot 48 occupies positions 2,4,6. For table samplers inspect 47. Twice position plus low opcode predicts 04/08/0c sample. Hair slots are at 6. Contrary to initial hypothesis bit 3 need not reflect a different operation.

- **agx · Synthetic lighting pattern reached in 45 position controls** Verified 90/90 checks. All 720 candidate windows use twice the metadata position plus 0,1,2. Setting texture-buffer write produces exactly the 42,43,46,48 resource layout of the lighting slot shaders, samples at 0c and compares at 0d. Two binding reversals per direct layout differ at precisely the 16 candidate +5 fields.

- **agx · Isolated G17S selector effects at lighting positions** Verified 192/192 complete GPU checks including side read, write and guards. Same field at every tested position. A preliminary metadata scan finds resource 47 for all 505 sampling entries of the 770 MSC compute programs.

- **agx · Reader checks 528 isolated locations and 241 lighting sites** Verified all 528 unique synthetic intervention sites. All 241 prior static-vs-direct lighting sites fit the narrow field model. The pinned public gate marks none m5_tex in these mostly multi-input groups. No claim that it never works, or that successful placement decodes a frame.

- **agx · Full synthetic field audit and mixed transfer** Verified 372/372 synthetic programs match all operation and rank multisets across 4,588 sites. The pinned public decoder reports m5_tex at 49 of those sites (45 singletons). Binding 47 exactly partitions 505 sampling entries / 500 distinct libs vs 265. Only 205/505 broad table scans match static AIR call totals and 103 match the strict three-class split. Never use these inferred counts as instruction totals.

- **agx · Distinguish internal sampler resources from explicit sampler slots** Verified all 770 masks zero. 505 sample-related entries use 47, 227 remaining texture users use 48 (182 with reads and 45 write-only), 38 use neither. An internal resource 48 is not evidence of a user argument or sampled operation by itself.

- **agx · Selector study audited before returning to direct AIR** Verified field evidence and failed transfers documented. G17g/G17S offline outputs match on the 86 paired tests. This is a diagnostic aid and has no timing result.

- **direct · Direct lighting argument ABI renders without MSC** Verified exact reproduction of three previously executed direct metallibs with the original backend. The new variants remove the sampler table loads and add four explicit slots. LLVM verifies all six. No device claim yet.

- **direct · Six strict PSOs from original and edited lighting graphs** Verified strict PSO creation. Threadgroup memory remains 1520/1520/16 bytes. Explicit sampler slots remove 13/13/1 relocations. Main bytes move by +274/-308/-112. No inference about cost.

- **direct · Sampler argument cost fails to transfer to direct AIR** Verified 18/18 pairs and original output planes. Preliminary full-mask medians table→slots 608.292→610.750 and 616.708→620.208 µs for HairOnly, 569.896→570.000 and 578.646→578.896 for two-slot. Empty companion 312.437→307.750 and 305.000→301.021. Multi timings drift strongly. No broad improvement.

- **direct · Blind transfer shows false positives in NoHair** Preliminary. Counts and ranks match for both HairOnly versions in both routes. NoHair got 96 and 97 vs 95 expected, including one impossible rank 15. All three surplus windows have byte 6 equal to 0x22. Keep the field reader restricted to known sites.

- **direct · Nine AIR permutations identify all 241 direct lighting sites** Verified 723/723 changes exactly XOR 1,2,3 at 241 offsets +5. Two extra NoHair candidates never change, including rank 15. Six replay archives agree on main, prefix, relocations and GPU metadata. Three differ in loader bytes while retaining the expected masks. Do not count the raw scan.

- **direct · Direct sender and binding controls audited** Verified masks 0 in the table variants and 15 at +168 with explicit bindings. Negative main-workload timing holds on both lowering routes. No runtime edit.

- **air · View-format branch pilot favors Resolve** Source evidence. Bit 31 selects integer handling in WinMac. Bits 22–29 describe the gap, 30 signedness. 8c99 and 9a6e each have 44 paired reads and 2 paired stores. Lighting has only two read pairs and its host uses R32Float. The retained typed Resolve host creates R32Uint views and sets bit 31. Restrict to per-access evidence and preserve gaps and all other bits.

- **air · Resolve sign proof matches 43 of 46 choices** Verified IR evidence. 43 paired Resolve choices have constant-root descriptor indices on each route with the same distribution. Three dynamically selected sites are excluded. Both MSC HairOnly cases match. Direct HairOnly and MSC Gather require alternate address forms, retain them for now.

- **air · Actual Resolve constructor confirms integer tags** Verified host evidence. The nested and siblings typed_inputs.hpp are identical. All 14 typed views report 0x80000000 with root bases 16 and 272. The 13 statically derived positions including 290 and 292 occur in that set. Runtime views are R32Uint. The 14th is 302, which is dynamically formed.

- **air · 8c99 guard across all six covered dispatches** Verified 14 identical integer-view contracts across six inputs. 41 read branches and two writes with the same 13 slots on both backends. Direct has 39 distinct SSA conditions, including two feeding three admitted branches each. Identify the entire branch edge tuple before any edit.

- **air · 43 guarded edges removed after matching controls** Verified four IR/MTLB builds and checks. Both edited variants retain 3 float and 44 integer read sites, 0 float and 2 integer write sites. Control→trial conditional branches 455→412 MSC and 464→421 direct. Original MSC was 504. Keep the pass-only control distinct.

- **air · 43-site Resolve variants reach strict M5 Pro pipelines** Verified all four PSOs. Cleanup preserves direct text but changes MSC main by +36 bytes vs original. Trial reduces native body by 6380/6062 bytes relative to MSC/direct controls. Private frame indicator f14 moves 1584→1600 MSC, 1648→1616 direct. No performance inference.

- **air · 8c99 guarded integer choices improve all twelve matched comparisons** Verified 36 complete outputs against three CPU surfaces, no overlap or guard mismatch. Preliminary paired GPU changes all negative, MSC -1.87…-2.79%, direct -2.62…-3.52%. These are synthetic complete-program inputs and the baseline has matched cleanup.

- **air · 8c99 benefit also holds against the untouched originals** Verified 36 further outputs × three surfaces. Preliminary all 12 original-to-trial ratios negative. Paired changes -1.47…-2.49% MSC, -2.64…-3.59% direct. External references in MSC clean vs edited drop 67→1, direct stays at 1, so fewer relocations cannot by themselves explain gains.

- **air · Transfer admission covers 20 intact Resolve programs** Verified 14 typed views on every input. Both stage graphs agree on 43 fixed choices for 19 programs and 39 for 0d0e, 856 per route. All 13 fixed slots agree. Six unique configuration payloads. Do not count these as 120 independent workloads.

- **air · All 80 format-panel libraries built** Verified 80 IR and container builds. All trials retain three float reads, 40 or 44 integer reads, and two integer writes. Per-route edits remove 816 duplicate read alternatives and 40 write alternatives, retaining original matched modes. 0d0e has four fewer resolved read pairs per route than each sibling.

- **air · Negative checks reject 26 incorrect records** Verified all 26 mismatches rejected, the three excluded branches remain intact and individually editing one branch sharing a predicate leaves the others untouched. The evidence applies only to the observed IR shapes.

- **air · Separate 41 read and two write alternatives** Verified only the intended 41 duplicate float reads or two float writes disappear. Direct control branches 464→423 and 462, MSC control 455→414 and 453. The masks are independent at IR level.

- **air · 80/80 strict native captures across 20 programs** Verified MSC cleanup changes every main in this panel, direct cleanup preserves all 20. Specialization changes all 40 mains. Relative to cleaned controls native bytes shrink in 16 MSC and 20 direct cases (median -4309 and -4776). Candidate private frames can grow, shrink or stay constant on both.

- **air · Read-only and write-only native effects are non-additive** Verified unique strict archives. MSC changes by -10084 bytes with reads, -5442 with writes, -6380 with both. Direct -10434, -412 and -6062 respectively. Combining the optimizations yields larger code than reads alone.

- **air · Guarded format edges transfer across Resolve** Verified 720/720 exact full output checks on the guarded synthetic fixtures. Preliminary paired median −1.62% MSC, −2.08% direct, 103/120 and 116/120 faster, both orders 49/60 and 57/60. Route after specialization +0.13% direct vs MSC overall. Some noisy cells reverse direction.

- **air · Split pilot is too noisy for write attribution** Verified 72 exact arm checks. Preliminary clean→read median −2.63/−4.86%, clean→write +2.39/−1.62% (MSC/direct). Both edits win 3/6 and 5/6. Direct both spans −13.56 to +3.88%, downweight causal timing. Ratio and paired directions disagree on direct writes.

- **air · Full matched controls rechecked before compacting synthetic storage** Verified 2160/2160 saved planes identical by SHA-256. 17/20 program medians improved with MSC, 20/20 with direct AIR on the cleanup comparison. Low disk space makes the local synthetic output copies worth sharing with APFS copy-on-write.

- **air · Original-library comparison limits confidence in a small format win** Verified 4536/4536 exact output planes across 1512 arm checks. Preliminary vs original −1.52% MSC, −1.78% direct, 86 and 95 wins in 120 ordered comparisons. Both orders 34/60 and 41/60. 18/60 and 13/60 order reversals, unstable during the second experiment. Use as a conditional candidate.

- **air · Format study audit complete, moving to combination controls** Verified on retained outputs. First prefixed direct and MSC libraries retain all 43 admitted choices and three unresolved ones. No variants dispatched on prefixed libraries yet.

- **rt · Physical duplication in private synthetic outputs measured** Verified checksums of 16650 synthetic output planes in two completed Gather studies. 16216 repeated plane files account for 20583457280 bytes. Private raw plane-sha256.csv in each study saves all original digests before physical sharing.

- **rt · All 16650 synthetic Gather planes reverified after APFS sharing** Verified 9600+7050 byte-identical plane digests, separate inodes with COW. No changes to library, archive, measured times, user input, runtime or replay utility. Local free space recovered from 26 to 46 GiB during this operation.

- **air · Prefixed libraries preserve all admitted view choices** Verified 856 decisions in each backend with exact agreement after the WinMac prefix transformation. Three dynamic choices per program and route remain unresolved.

- **air · 80 prefixed format AIR builds verified** Verified all 80 libraries serialized with expected integer and remaining float counts. These are IR results pending hardware.

- **air · Resolve typed read opportunity narrowed to observed components** Source plus preliminary host evidence. 37 of 41 admitted reads consume x only, four use xyz in inactive slot 51. Slots 67/95 collectively read 221184 times and only the first 32 bytes per host trace. Both address and view exist in each 24-byte descriptor and both are resident. Actual device transactions unknown.

- **air · Strict prefix variants and factorial pilot passed** Verified 80 strict archive reloads and 144/144 exact pilot planes. Preliminary on one program, added format choice saved 1.76% MSC and 1.54% direct on prefixed code. Both beat clean stock by 9.24% and 8.57%. Positive multiplicative interaction suggests partial overlap.

- **air · A handwritten buffer read uses another intrinsic signature** Verified MSL texture_buffer<uint,read> emits u.v4i32 with final integer 1. Both WinMac routes use s.v4i32 with final integer 0 on the studied input reads. No behavior assigned to that integer yet.

- **air · Format benefit largely survives prefix specialization** Verified 960 arm checks and 2880 exact output planes. Preliminary median marginal −1.64% MSC (68/80) and −2.25% direct (80/80), multiplicative interaction +0.13% and −0.05%. Both edits beat clean stock by 4.61% and 6.26% in this mix.

- **air · Five isolated read controls built** Verified single-function libraries for original MSL and four repacks using u1 u0 s1 s0, differing only in sign spelling and final mode. No result assumed before GPU.

- **air · R32Uint spelling and mode controls produce identical native reads here** Verified 5×102844 full rows against the CPU, including 90 out of range per arm. X matched a bounded word or zero. Y/Z are 0, W is 1. Five strict pipeline hits and identical 158-byte archive mains. No general inference about modes, coherence or runtime binding.

- **air · 736 scalar read candidates per compiler path** Verified before transformation, 736/816 choices per route have one aggregate result use and one extract of X. 80 read multiple components from 51 and stay untouched. 356 scalar sites use 67/95 in the fixture.

- **air · Unmodified library control confirms two-site combination** Verified 960 additional arm checks, 2880 exact planes. Preliminary additional format −1.65% MSC and −2.18% direct. Both transformations vs original −10.85% and −11.14% on two-site cases, 20/20 orders per backend. Same-main direct cleanup +0.06%, MSC cleanup +0.01% despite changed bytes.

- **air · Six guarded word-read pilot libraries verified** Verified static reductions 44→26, 25, 7 integer texture reads. Both programs gain 101 AIR loads for the 37-site edit. Three dynamic float reads, two stores, fence count and branch counts preserved. Device effect untested.

- **air · Independent combination audit complete** Verified previously retained CPU fixtures, proof chains, native identities, per-call timing tables, two contrasts over 1920 checks and all 5760 saved planes. No changes to the runtime.

- **air · Six scalar variants reached strict Metal PSOs** Verified strict reload. MSC repeated +1716 B, other +436 B, both −2136 B. Direct −3960, −5140 and −3950 B. Private f14 changes in opposite directions, no timing inference.

- **air · Bounded R32Uint pilot has a backend-dependent gain** Verified 72 arms, 216 exact planes. Preliminary vs format-only control, repeated/other/both +1.31/+0.53/−0.50% MSC, −0.67/−1.15/−3.22% direct. Direct both won 66/66 trials. MSC partials lose all six order medians. This does not establish transfer.

- **air · Sixteen scalar and binding controls reject** Verified six bad width/tag records and five perturbed uses in each route rejected. Rechecked 45 per-width comparisons and identical numeric/native hashes of five synthetic libraries. Binding proof limited to retained, recorded host layout.

- **air · All 120 word and split AIR variants verified** Verified seven integer texture reads remain per fully edited program. Both backends add 101 loads in 19 programs and 89 in one. The first 32 bytes of slots 67/95 account for 221184 host reads on 19 lit inputs and 278528 on 19 late inputs, fewer on 0d0e.

- **air · Scalar pilot and combination sources ready for reuse** Verified all pilot checks regenerate including 16 rejections, all five synthetic mains, 72 replay arms and paired trial statistics.

- **air · 120 strict word pipelines show nonrepresentative pilot sizes** Verified all 120 strict reloads. For both edits the median main grows 3648 B MSC and 434 B direct. Only 5 and 6 mains shrink, respectively. Pilot shrank in both routes and cannot stand in for this panel.

- **air · Before preparing the isolated SSA prototype** Source inspection shows heap_handle preserves view_index and annotateHandle, the predicate reads bit 31, and a constant branch can be folded by the existing Module::plan before both serializations.

- **air · Negative transfer on bounded word loading** Verified 2880 planes across 960 arm checks. Preliminary full edit +1.33% MSC and −0.53% direct. Repeated pair alone +1.37 and +0.21%. Direct wins both orders in 23/40 cases, including 13 with larger mains. MSC loses both orders 30/40, including four smaller mains. Do not propagate the raw rewrite as a generic optimization.

- **replay · Upstream recheck at 21:20 UTC** Source review. #194 is the ambient estimate SIMD helper, #221 host BVH allocation reuse, #226 a packed position-copy kernel, #227 a vectorized clear helper. No newer replacement for the selected replay harness or overlap with guarded view branches identified.

- **msc · Move the verified format decision before both serializers** Source. A constant CondBr or direct Br is folded before export and DXIL. The view word is component 0 of rawBufferLoad from t255 space 1, byte position four times the clamped descriptor index. Its root is a user-data CBV extract plus byte bias. Both arms independently identify typed handles.

- **air · Scalar transfer audit complete before the compiler study** Verified all retained results regenerate. The unprofitable full word transform remains an experimental reference.

- **msc · Isolated WinMac matcher builds, finds 42 of 43 first-program sites** Verified baseline and inspection both reproduce the original 526172-byte rooted DXIL, SSA, root and layout exactly. The first pass finds 41 reads and one store over 12 origins. The AIR proof also finds a second store. No GPU attempted yet.

- **msc · Join proof recovers the second store** Verified all 43 decisions over 13 origins, unchanged DXIL/SSA. Both sides of the last descriptor phi calculate the same user data word 5 plus 576 before shifting right five. No recursion into further joins.

- **msc · Opt-in format decisions emitted before both serializers** Verified all 43 decisions and 13 distinct origin keys on stock and prefix variants. Every opcode/root/bias matches the separate AIR proof. Both inspection DXIL and SSA match archived baselines, all eight root and layout files unchanged. Stock DXIL 526172→521984 bytes on both edits.

- **msc · Format-key fallbacks and alternate polarity pass pilot checks** Verified 11 guard misses reproduce both original bytes and original SSA. Three valid changes preserve the exact specialized graph and DXIL, including rebasing while retaining sign bits. The inverse all-float key retains all float choices and prunes the 43 corresponding integer operations. Runtime guard acquisition and live table stability are unverified.

- **msc · All 160 pilot and transfer graphs agree with independent AIR signatures** Verified across 20 programs × two prefix states. 856/856 decisions match AIR op/root/bias counts per prefix state, all 40 inspection controls reproduce the retained DXIL and SSA digests. Root and layout identities unchanged on all 160 emissions.

- **msc · First four WinMac variants reached strict archives** Verified both routes and prefix states preserve 3 float reads, 44 integer reads and two integer writes after the source edit. Archived main lengths versus postprocessing are −36 B MSC and equal direct. All four metadata components match their paired counterpart but the code does not. Direct differs at 12 main byte positions. No speed implied.

- **msc · Eighty specialized libraries emitted without runtime edits** Verified all 80 retained libraries preserve counts across SSA, disassembled DXIL and AIR. All four initial __GPU_METADATA sections matched the corresponding late-edit version, while their code and prefix did not. The direct prefix differs at 5389 byte positions in the pilot despite just 12 differing main bytes.

- **msc · Compiler-only format pilot reproduces the gain** Verified all 48 arm checks and 144 planes. Preliminary view-only −2.27% MSC and −3.53% direct, marginal after lookup prefix −2.05% and −1.63%. Each of four order medians per backend favored combining both compiler-only edits.

- **msc · All retained RT graphs contain at least one fixed format test** Verified every DXIL and SSA digest reproduces its prior program. All 124 Resolve graphs matched 3326 reads and 493 writes with 9 to 14 origins each. The seven Gather programs share 13 matched reads with 1 or 2 origins each. Input contracts only tested on the 20 Resolve graphs to date.

- **msc · Rust view-key checks covered every sign vector per admitted graph** Verified 163840 per-program sign combinations, 8320 single-bit toggles, 260 missing descriptor checks and 40 missing root checks. Only bit 31 affects the key for a given expression. Lower 31 bits remain runtime values. Equivalent formal coverage per graph does not imply actual frame frequencies.

- **msc · Native stride entries can be published after initial pipeline lookup** Source. Actual Metal path publishes view_stride | view_kind in normal and cached slot writes, binds the table with the view heap, and computes table handles relative to heap base. dispatch_with selects the original pipeline before arguments_into, applies pending twin uses and writes fixups. A shader hash or early host-only stride probe is insufficient.

- **msc · Repeatable native differences by transformation stage** Verified 80/80 strict loads with group shape 32×1×1. All 40 early MSC mains are exactly 36 bytes shorter than the late counterpart. All 40 early direct mains have identical lengths to late ones. Zero exact main or preamble matches on either path. Metadata identical on 40 MSC and 32 direct pairs.

- **msc · Compiler-only panel reproduces conditional improvements** Verified 960 arm and 2880 full plane checks. Preliminary sign-only −1.85% MSC and −2.39% direct with both-order wins on 23 and 26 of 40. Sign after prefix −1.61% and −2.04%. Two-active subset both edits −10.11% and −11.23%, winning 19/20 and 20/20 orders. Several unstable samples, no weighting by live frequency.

- **msc · Second cleanup separates MSC main code from its preamble** Verified six cleaned early MSC programs exactly match the late intervention in archived main bytes while preserving the earlier native preamble. On six direct controls an extra cleanup preserves the entire early result on all four compared components. Main byte counts alone cannot establish job or link identity.

- **msc · Twenty-one thousand negative SSA checks passed** Verified 21440 rejections across 856 observed sites and 20 joins. Every restored control preserves the rooted DXIL and SSA. Perturbations include a recursive phi, a different independently valid origin, swapped edges, tag mask, access mode, annotation and coordinate. Inputs never executed in mutated form.

- **msc · Matched early and late format placements on device** Verified 1,440 more planes. Preliminary early vs late stock/prefix changes MSC −0.172/−0.090%, direct +0.207/−0.093% with frequent order reversals. No clear advantage. The pilot metadata comparison describes four local sections, not universal metadata identity.

- **msc · Format selection study archived and audited** Verified complete local audit of the 131-graph screen, negative controls, 80 strict variants and all 4,320 recorded plane checks. No shipping change. Source review of the retained Gather grid host found matching R32Uint class views and optional RGBA32Uint views, at 8 × 4 × 1.

- **msc · Actual class-list and mask view snapshots for Gather** Verified all ten 1,024-group fixture walks. Integer views correspond to class slot 273 and optional RGBA slot 21. Three mask=1 fixtures exercise 150,436 extra reads each in the host model. All seven rewrites preserve the rooted ABI and 8 × 4 shape while dropping 13 float arms in SSA.

- **msc · Fourteen strict Gather variants from one compiler pass** Verified 13 integer reads and no float arm in each seven-library set. All PSOs report SIMD 32, zero static threadgroup memory at 8 × 4. The main of 84ea MSC grew 170 bytes. Thirteen others shrank 142–402 bytes. Metadata field f1 fell by four in every case.

- **msc · A null control weakens the case for general Gather format selection** Verified 1,200 texture checks against retained MSC images. Preliminary median vs geometric mean of same-trial duplicates −1.56% MSC and +0.36% direct. Null median absolute changes 3.78% and 2.05%. Four of ten cases improve both orders per route. Direct on active bc6c improved in both, 87df regressed.

- **msc · Specialize only selected view origins** Verified 30 checks for three programs. All-key matches prior result exactly. Changing a selected sign falls back to stock. Unselected changes reproduce the partial graph and DXIL. Unknown, duplicate and empty requests fail closed. Mutants were never submitted.

- **msc · Separating the optional view decision leaves f1 unchanged** Verified all 12 new variants. One or two float loads remain in the intended forms. All partial keys preserve field f1, whereas taking both reduces it by four. 87df direct list grows eight bytes and its f14 rises 496 to 512. Field labels are descriptive, not causal.

- **msc · Longer Gather trials confirm a specific direct regression** Verified 1,200 additional image files with all eight sets compared by host. Preliminary full changes on 12 orders −6.09% MSC and +1.16% direct. Nulls reach about 20%. Direct 87df slows in all four additional orders and all four original orders. Direct bc6c active has one reversal. No broad recommendation.

- **msc · Root view pointer and metadata tracked across forty Gather libraries** Verified pointer at root byte 32 present in each original and partial AIR and absent for full keys. Direct type 5 records correspond exactly to the pointer (binding 2, word 8, count 2). No MSC type 5 here. In all 40 cases f1 equals type 6 start plus count, consistent with a placement shift. Causality for speed remains unknown.

- **msc · Gather format study and offline recheck complete** Verified end-to-end audit of two compiler builds and both timing series, 2,400 image comparisons in total. No general promotion.

- **msc · Mixed format fixture exercised every polarity in the independent model** Verified 87df, mask one, 1,024 groups, all four R32 and RGBA32 Uint/Float pairs. Each complete walk checked bounds and ownership with the same events and class positions. Exactly 32,768 class and 150,436 auxiliary reads on the intended branches. No GPU submission yet.

- **msc · Mixed input choices survive both routes into compiled archives** Verified all ten ordinary pipelines have matching expected typed choices and separate diagnostic versions. 87df full keys have identical lengths per route. Preliminary byte probe sees two distinct main bodies and two preambles per route. Instrumentation creates four distinct mains.

- **msc · Standalone host links the exact compiler key checker** Verified both host builds. Source checks root bytes, table contents, actual bound texture IDs and formats at encoder creation, and refuses truncated roots and word tables. This isolated host has immutable CPU-visible inputs. Device behavior pending.

- **msc · Both float branches observed on device with checked fallback** Verified both requested float variants executed, all six stale requests used the corresponding original, plus two original controls. All 100 surface comparisons matched the prior integer fixture. Ten files with 65,536 four-word records each match the CPU exactly.

- **msc · All four type layouts passed direct and MSC with live selection** Verified 800 surface checks and 2,621,440 four-word diagnostic records in 40 files. In the 80 measured requests (including stock), 16 hits, 48 stale requests routed to stock and 16 original controls. Repeat picks on warmups. Immutable synthetic bindings only.

- **msc · Checksum inventory before sharing duplicate synthetic planes** Verified 9,280 and 2,400 private planes with only 28 and 16 unique contents plus metadata. Over 14 GB potential physical reduction. All generated by completed studies with synthetic inputs.

- **msc · Only the list choice changes the 87df preamble** Verified in 87df on both routes. The class decision alone changes prefix bytes and the RGBA decision alone changes 12 main positions in ordinary pipelines. Metadata and relocation tuples match within each four-key set. Combining the two observed changes reconstructs the fourth component exactly, including both diagnostic mains.

- **msc · APFS sharing verified before the shared-output transfer** Verified all 11,680 synthetic planes against their pre-clone SHA-256 ledgers. Preserved every path. Available space rose from 17 to 31 GiB. CPU bounds, trace and ABI checks for 8a7b also passed all signs.

- **msc · 8a7b falsifies the ordinary main prediction** Verified both preambles follow class key and all metadata match within each set. The ordinary main is constant across all four choices on both compilers. Diagnostic mains distinguish all four, with disjoint independent byte changes. MSC preamble length and relocation records vary. No instruction inference.

- **msc · Mixed guard holds on shared outputs and relocations normalize** Verified across both programs 1,600 surface checks and 5,242,880 four-word records. 32 checked hits and 96 fallbacks across 128 candidate requests after warmup. All 72 relocation locations match relative to main, with identical flags and symbols. Absolute position 5,172 to 5,236 in 8a7b MSC corresponds to byte 52 in both mains.

- **msc · Mixed-format study audited before AIR specialization work** Verified audit of two programs and storage modes, four formats, two compilers, 40 regular and instrumented libraries and automatic fallback. No timing claim or change to the runtime.

- **air · Apple optional function constant donor at the retained language level** Verified compiler emits CNST public metadata, an addrspace(2) initializer, static constructor, air.is_function_constant_defined and air.function_constants for optional uint 42. AIR object differs from final library. No behavior inferred from presence.

- **air · Optional initializer works without an AIR constructor** Verified 15 strict reloads and 960 output words plus guards. The direct initializer gives the donor’s identical 48/26/30-byte main for missing/zero/one, including higher unused-bit aliases. Removing externally_initialized failed Apple verification. With CNST removed, the function reflected zero constants, so the probe stopped before pipeline creation.

- **air · Eight translated libraries with optional uint layouts built** Verified MSC via metal-opt. Direct AIR lacks air.max_device_buffers. metal-as accepts it. Use the direct backend LLVM14 verifier for both text and serialized bitcode. The first repack rejected the Darwin wrapper, now explicitly unwrapped. All four pairs preserve the original calls and fall back to the dynamic predicate in IR.

- **air · One-library requests pass 40 strict pipeline checks** Verified all reflect one optional uint at 42. All 40 load strictly at 8 × 4 with zero static group bytes. None matches the corresponding prior main. Preliminary medians of initial function creation for ordinary programs range 70.78–129.90 ms. Archive construction includes disk serialization. No cold-cache assertion.

- **air · A single library serves four live layouts and the general fallback** Verified all 160 measured requests, 1,600 surfaces and 5,242,880 diagnostic records. 32 hits use the requested PSO, 96 mismatches choose the empty-key fallback and 32 explicit dynamic controls exercise that fallback. All 40 matching strict native components reproduced at dispatch.

- **air · Checkpoint before worktree-only space reclamation** Verified original SHA of the 87df MSC library is unchanged. Reassembly differs at two bytes in the string 32023.922.4 versus 32023.928.1. Both produce the same typed IR. No reuse GPU tests yet.

- **audit · Local Cargo intermediate cleanup completed** Verified 55,119 intermediate files removed in 191 subdirectories. df free rose from 26.5 to 49.7 GiB. Regenerate through the original Cargo builds. A ditto HFS compression test on an independent copy had an empty data fork, so no original was changed that way.

- **audit · Generated-file recovery pilot verified** Verified 10 synthetic queue textures restored exactly from 811,008 bytes of indexed storage, including SHA-256, permissions and mtime checks. 12,714,496 source bytes. No measurements or original game files in this batch.

- **audit · Repeated replay outputs stored and verified** Verified 10,586 distinct SHA-256 payloads for 140,294 paths in a 648,929,280-byte worktree-only store. About 74 GB of loose synthetic output and replay copies, including already shared planes.

- **audit · Complete compressed set verified before release** Verified all six classes are recoverable. Single-writer only from here. Protect the top-level listings in active use.

- **audit · Cargo example intermediates and supplemental inventory** Verified the object file removal ledger. Example executables retained. Excluded active compiler listings from the additional inventory.

- **audit · 227,504 generated paths compacted** Verified 136,182,350,674 logical bytes consolidated in this stage. APFS free space reached 120,291,140 KiB. Avoid inferring physical savings from logical file sizes.

- **audit · Additional generated outputs verified** Verified an additional 11,627,618,176 bytes of regenerable files fit in 660,340,736 incremental bytes.

- **audit · Worktree cleanup complete with verified recovery** Verified the study shrank from 193.7 to 37.3 GiB. APFS free space increased from 26.5 to 124.9 GiB during cleanup. No edits to other worktrees, runtime, captures or originals.

- **air · Pinned AIR assembly reproduces the specialization set** Verified the retained Apple LLVM 32023.922.4 reproduces all eight libraries and 40 recorded native components. Default tool resolution now differs. This test did not rerun the GPU.

- **air · Key identity and function requests measured on four Gather libraries** Verified 160/160 paired fixed and keyed strict lookups. Across 100 cross tests only the 20 diagonal entries hit. All 16 semantically redundant high-bit keys missed. Preliminary first keyed requests take tens of milliseconds, repeated requests tens of microseconds even on reopen. Avoid redundant keys.

- **air · Full saved Gather audit in bounded space** Verified all 16 runs, 1,600 surfaces, CPU traces and selected archives after recovery. All 18 restoration windows closed with zero changed or missing files.

- **air · Metal 4 opens the older archives but misses synthetic specialization** Verified five matching and four mismatching lookups opened files but failed Code 5 specialized function not found. A readable container does not guarantee a compatible lookup path.

- **air · Metal 4 script captured, subsequent binary flush returned false** Verified an omitted-key Compute PSO was created and the shader descriptor was written. serializeAsArchiveAndFlushToURL returned NO with no error. Whether prior script capture drained the data is unresolved.

- **air · Split serializers enable cross-process Metal 4 hits** Verified 15 successful synthetic PSOs with zero bad words or canary errors. Binary-only archive lookup succeeded for 5/5 matching, failed 4/4 mismatched including key 2 vs 0 (same low bit). Script-only set is cumulative.

- **air · Cumulative script builds a single five-state Metal 4 archive** Verified script descriptors include integer constant index 42 and omitted value. Generated 53,312 bytes. Runtime acceptance outstanding.

- **air · Offline Metal 4 descriptor archive executes all included synthetic keys** Verified five present hits and two absent-key misses. Combined flag configuration failed even without requesting script export, so prior script serialization is unnecessary for the failure.

- **air · Binary-only success reproduced with the dual-flag test executable** Verified all 5 device exports and synthetic guard checks with binary flag alone. No explanation of the combined flag failure inferred.

- **air · All 20 standalone Metal 4 Gather captures succeeded** Verified 5/5 creations on each ordinary MSC and direct program. Preliminary median non-first driver calls 140–199 ms. Serializer flush is excluded from these call times.

- **air · Matching Metal 4 archives load without a separate function request** Verified 20/20 matching and 0/80 mismatched. The first matching call in four fresh processes measured 616 to 992 microseconds, excluding archive open and library start. Script capture lists exact shape, omitted value and UInt key 42.

- **air · Offline packs for 20 translated functions hit exactly the intended keys** Verified 20/20 included lookups, 0/8 excluded. All 20 single-state device main, prefix, metadata and relocation sets match v3. All texts occur in offline packs, with duplicates. Preliminary first call 668–739 microseconds excluding file open. No assertion of actual GPU results for these four packs yet.

- **air · Full and sparse specialization packs prepared for replay** Verified all 16 archive texts contain the expected counts of complete device __TEXT sections, including repeated bodies for distinct keys. Partial packs contain only the omitted case and keys 0,1. The standalone four-host set hashes outputs in memory.

- **air · Guarded diagnostic replay exposes cold specialization costs** Verified 1,600 surfaces and 10,485,760 CPU records in these 160 measured cases. Preliminary first trace archive lookups include ~120 ms calls despite a hit. Earlier sub-ms results followed Metal 4 device compilation, making driver cache state a confounder.

- **air · Ordinary and diagnostic full-grid launches agree on both paths** Verified another 1,600 output hashes. Across ordinary and trace, 320 measured launches include 48 keyed hits, 64 fallback controls and 208 dynamic selections. This includes 16 eligible-but-omitted keyed requests that safely chose the dynamic state.

- **air · Separate key economics and replay decisions audited** Verified 64 dynamic controls, 192 format mismatches, 48 specialized hits and 16 eligible archive misses. Four one-library cases take 20–21% of their respective five libraries. Full offline archives cost more than all five unarchived libraries. Some native texts repeat 2 or 4 times in the packs.

- **air · Unseen key panel compiled before device access** Verified eight packs with preserved complete __TEXT counts and high keys 30144–30151. The first process will probe two absent keys before the next uses them correctly alongside two untouched keys. No Metal access for this preparation.

- **air · A Metal 4 archive hit does not remove first specialization cost** Verified 108 lookup outcomes. Preliminary first exposure medians 103.23 ms hit and 96.79 ms miss. Prior hit to hit median 102.4 microseconds. Even prior misses cut subsequent hit costs. Exact cache implementation and persistence remain unverified.

- **air · Two verify-only writers isolate a two-byte version change** Verified two differing bitcode bytes per module. Both readers emit exactly the same text for each pair. In the four MSC cases replacing only the 32023.922.4 writer string by 32023.928.1 explains the entire change. Synthetic inputs also retain the original producer ID.

- **air · A two-byte AIR writer change breaks old archive reuse** Verified 0/25 previously present states and 0/10 omitted states hit. All files opened. The wrapper HASH and UUID where present are regenerated, so this does not prove which exact field determines lookup.

- **air · All twenty old and new MSC GPU components agree** Verified identical archived main, preamble, GPU metadata and symbolic relocation records in all 20 comparisons with the original MSC writer. None of the enclosing objects was byte-identical. Same installed runtime compiler for both.

- **air · Only opaque statistics bytes distinguish corresponding objects** Verified all 20 complete Mach-O objects become identical by exchanging only the 96-byte __GPU_STATS_MD section. Differences confined to positions 24–26 and 72–74. No timing or counter interpretation assumed.

- **air · Combined specialization audit passed** Verified all recorded specialization results. Audit rechecks local files and raw reports and triggers no new GPU or game work. See SPECIALIZATION.md.

- **air · Specialization report and handoff before upstream check** Verified and documented the different CPU-side lookup histories. No GPU throughput conclusion from these tests.

- **replay · Upstream refresh at 22:40 UTC** Source — main now has frame-generation changes. The affected replay option is unrelated. Matrix, ballot and exchange files match our existing PR 71 descendant. Keep its mask-lighting support. No newly published equivalent of the AIR layout tests found.

- **air · Ten-arm paired timing host built** Verified both private and shared builds. Reused previous guard and timestamp instrumentation. Hypothesis — late keys may avoid the earlier 87df direct regression. Same controls establish order noise.

- **air · Eight-copy timing pilot passed after correcting one expected setting** Verified all ten sampled commands per arm, every resource-key stamp, and 800 final surface comparisons. 87df float/float late was +8.25% MSC, −5.00% direct. Direct duplicate drift −5.46%. Single order inconclusive.

- **air · Full optional-state timing panel does not show a generic gain** Preliminary MSC early −2.45% versus two stocks, late +2.20%, direct early +0.93%, late +2.09%. Median absolute stock-to-stock spread 4.39%/4.70%. No early or late win over the stocks beat duplicate differences in both orders. Direct late versus same-library dynamic improved in all eight 87df orders, regressed in all eight 8a7b orders.

- **air · Balancing all ordered pairs leaves different outcomes on adjacent programs** Verified all 6,400 further surface comparisons. Preliminary direct late vs empty −5.19% on 87df and +9.67% on 8a7b, four of four each sign. Against stock duplicate spread remains material. No justification for broad specialization.

- **air · Timing evidence audited before returning to the FP16 path** Verified 24 timing schedules and gates. Correctness supports a specialization mechanism. CPU and GPU evidence does not support a general rollout.

- **msc · Residual FP16 trace pilot locates a raw path through sign extension** Verified rooted DXIL identical to replay/artifacts/demand.dxil. All 16 retained repairs reach arithmetic shift right and raw integer alternatives. AIR shows output fadd of two half widenings. PR 45 narrowing and tests match previous blobs, module options and GPU glue differ.

- **msc · Trace census of all remaining FP16 repairs** Verified 1,345 retained repairs across 126 programs, 1,317 active. First rejecting uses include 735 stores, 215 ORs, 81 left shifts, 44 arithmetic shifts. Call IDs are module-local, not intrinsic identities. This does not prove every retained fixup is necessary.

- **air · Producer isolation libraries built on the retained synthetic MSC ABI** Verified fifteen repacked libraries and CPU oracle host build. Oracle converts half values with integer normalization, evaluates binary32 and computes signed quiet payload and RNE with integers. CPU oracle canonicalizes input and invalid-operation NaNs before explicit sign changes.

- **air · Signed dependency separates arithmetic from two negative controls** Verified no arithmetic errors for add/subtract/multiply. Explicit fneg of the sum broke 4,587,136 native half words. Arbitrary raw f32 broke 4,194,304. All original repairs, FP32 observations and padding matched the independent oracle. Sign changes after arithmetic must stay guarded.

- **air · Complete ordered half-add pair sweep passes on M5 Pro** Verified all 4,294,967,296 ordered pairs for plain f32 addition of two measured widenings. 263,987,198 canonical positive FP32 NaNs. No guarded, native, FP32 or padding mismatches. These are standalone expression results.

- **air · All three producer sweeps complete with sign counterexamples retained** Verified 12,884,901,888 arithmetic inputs. Equal CPU and both raw half outputs and FP32 intermediate bits for every pair. FP32 NaNs 263,987,198 add and subtract, 263,987,204 multiply. Explicit fneg and arbitrary f32 remain negative controls. Scope is this AIR shape and device only.

- **air · Four real MatMul inputs each have sixteen matching producer chains** Verified exactly 16 sites per case. Direct typed source loses a context suffix on a texture type. Disassemble the embedded LLVM 14 bitcode with residual_dump.py to reproduce it exactly. Outer packages may differ.

- **air · Kept first replay path refusal** Verified the existing offline runner requires a fresh output path outside the checkout. No kernel results for this attempt.

- **air · Whole matrix smoke and archive controls pass** Verified 39/39 full arrays and guards match stock. All four no-edit reassemblies preserve main, prefix, metadata and relocations. Edits reduce mains by 1,198 to 1,248 bytes, one also changes the prefix. No speed inference.

- **air · All 15 adversarial matrix fixtures pass** Verified 195/195 stable arrays incl guards match stock. Eight fixtures cover every initial half pattern with zero multiplicands. Another seven exercise mixed words, long chain, signed zero, tiny, finite, infinity and NaN inputs. Stock is the exceptional reference.

- **air · Forward run suggests a small effect on long matrices** Verified all 78 arrays match stock, the ordinary CPU oracle and guards. Preliminary at K=1536 only 0.60–1.21% lower than the no-edit control, comparable to its own variation.

- **air · K32 shows the largest marginal improvement, both orders** Verified 78 more exact CPU and stock arrays. Preliminary 78 within-rotation pairs per shape. Compared to no-edit, demand/source/directgraph/typed save 4.22/8.02/7.88/8.71% at 8x32x8 and 2.60/2.64/5.36/4.02% at 64x128x128. Only 0.41–1.14% at K1536. Tests here are synthetic sizes on the largest shader.

- **air · Producer match transfers across all three recorded layouts** Verified 16 sites in each of twelve programs. LLVM 14 reprinting optimized viewthrp changes its bitcode. Require an IR and native body comparison before attributing timing.

- **air · Twelve matched libraries and no-edit controls prepared** Verified 192 sites in 12 libraries. All six direct writer no-edit IR round trips reproduce LLVM text. Three of twelve no-edit controls reproduce embedded bytes exactly.

- **air · All twelve identity controls preserve native sections** Verified 252 arrays, 2,306,220 half words, zero stock or guard errors. All 577,080 CPU bit disagreements were NaN vs NaN. All 12 no-edit bodies, prefixes, metadata and relocations identical.

- **air · Shape-weighted producer result on the original tagged compiler** Verified 952 arrays and 1,370,950 words agree with CPU and stock. Preliminary tagged weighted serial sum fell 4.10% vs identity across 2,592 recorded counts. 68/68 paired shape medians improved. Combined passes saved 1.51%. Absolute times drifted relative to earlier research.

- **air · All four paths retain small benefits under reversed order** Verified 952 arrays and no identity changes. Preliminary reverse savings 2.03/2.69/2.51/1.84% on tag/source/graph/view. Corresponding identity shifts −0.04/−0.26/+0.38/+0.16%.

- **air · Single commands amplify both the change and noise** Verified all 952 arrays. Preliminary improvements of 3.77, 4.37, 5.44 and 6.25% over reassembly with duplicate variation up to 1.77%. Absolute single-command times are much higher here than earlier runs.

- **air · Unbatched reverse confirms transfer within the cohort** Verified 952 additional arrays, all no-edit archive comparisons and guards. Preliminary single-command reverse savings of 5.52%, 5.08%, 4.65%, 3.87%, all 68/68 paired directions. Duplicate shifts up to 1.86%.

- **air · Residual study audited before the WinMac prototype** Verified the 12.88 billion ordered arithmetic inputs, both counterexamples, all four paired timing cohorts, unchanged native controls and 4,450 replay arrays.

- **replay · Reprioritized for recorded matrix and tensor coverage** Source and earlier evidence — the SIMD and MPP trials used different epilogues. Earlier 200x128x128 fractional trials changed 20,913 and 19,375 raw half words. The frequency CSV has 24 distinct sampled frame IDs despite a prose count of ten. A new test must target an optimized baseline and an exact recurrence.

- **replay · Name-independent packed tile scan found six candidates** Verified six programs with ≥8 packed half multiplies, ≥8 packed half FMAs, LDS read and write and d16 output stores. None active in the stationary outdoor profile. Two scalar-format variants and e457 use 80 scalar adds rather than 64 plus eight packed adds. A simple suffix search missed 153 names.

- **replay · Eight independent capture tables joined to the entire 2,734 CS inventory** Verified zero unmatched recorded compute keys. Across three opening profiles, the exterior, three dockside resolutions and the RT sample, exactly three of six tile and three of four vector forms occur. 81 + 89 calls per dockside sample. Exterior 0 + 50. RT split-encoder cost 0.609 + 0.236 ms/frame or 1.708% + 0.662% of attributed compute time on that older configuration. The operation-count selectors agree with names and cannot establish a legal rewrite.

- **replay · Only one family dominates useful matrix products** Verified f842 accounts for 1,169,817,600 of 1,245,081,600 dense MACs in 24 samples. Useful fraction for padded 32-square tiles on N=3 is only 7.79%, vs 35.65% even for 8-square. Independent live-check counts total 2,128 across 48 of these sizes. This model measures tiling, not actual hardware utilization.

- **replay · Recovered live SSA for all ten named MatMul programs** Verified six candidate tile graphs each have 208 narrowing sites, 64 multiplies, 64 tertiary FP32 calls and 80 adds. Counts alone cannot license substitution. Four out-of-family candidates with atomic writes are explicitly refused. All four vector graphs were readable.

- **replay · Verified register coordinates for SIMD-group tails** Verified all 64 output elements after direct half and float stores and both mixed-type identity multiplication orientations agree exactly. Row = ((lane>>1)&3)+((lane>>2)&4), column = 2*(lane&1)+((lane>>1)&4) plus component. Measured on this compiler/GPU only.

- **replay · Six cooperative variants compile, including dynamic K=1** Verified Metal 4 no-fast-math compilation only. Each uses the original group geometry and heap slots. sg16/sg32 and mp16/mp32 compute full dots then add C. sgstep and mpstep attempt odd-round, even-FMA, horizontal sum and accumulator rounding. No staging dispatch.

- **replay · First exact cooperative trajectories on three real layouts** Verified 60 arrays with zero guard errors. sgstep and mpstep preserve all 14,270 output words per mode, as do the retained fp16, six and exact Metal controls. Ordinary sg16 changed 5,688, sg32 4,667, mp16 and mp32 each 4,668. Timing of first loads excluded.

- **replay · All recorded matrix dimensions executed on both hardware APIs** Verified 195,850 outputs per arm. Ordinary half SIMD differs on 70,159/97,925 fractional words. Float SIMD differs on 55,845. MPP differs on 55,849 at both precisions. Both step schedules and controls agree with FP16 bitwise. All ordinary integer results agree.

- **replay · Original test runner rejects long-K midpoint plans** Verified no new GPU results in this attempt. Both local 4×4 midpoint arrays are indexed by t % 4, consistent with the earlier verified.m fix. The old mode remains protected.

- **replay · Both K=1 schedules match all 456,240 stress words per path** Verified no FP16, six-switch, MSL, sgstep or mpstep difference from stock. Full-dot alternatives changed 127,717–130,291 values. No guard corruption. No proof for every possible bit pattern or compiler version.

- **replay · Shifted split-source layout matches the matched input case** Verified the same mismatch counts as normal fractional inputs on all 68 dimensions. Each step schedule matched stock on 97,925 more outputs when the A view began at byte 256 of a distinct allocation. All guard checks passed.

- **replay · Exact SIMD schedule wins only the narrow dockside shape in the first trial** Verified both step paths and controls agree with FP16 for every sequence. Preliminary GPU µs for f842/e457/0709 are 272.7/565.4/323.0 FP16 vs 1259.3/223.9/717.2 exact SIMD and 2547.8/762.6/1406.1 exact MPP. Ordinary MPP is fast and wrong. Investigate whether the e457 difference relies on a raw ABI instead of matrix operations.

- **replay · Complemented timing agrees on all three integer-view sequences** Verified repeatable mismatch counts and bitwise step equivalence. Preliminary e457 FP16 556.7 µs vs 217.3 SIMD step, 760.4 MPP step and 260.0 exact MSL. The duplicate was 554.2. f842 and 0709 remain slower under both exact cooperative schedules.

- **replay · Integer vs float layout does not erase the narrow exception** Verified unchanged comparison results. Preliminary e457 FP16 559.6, exact SIMD 218.0 and exact MPP 759.8 µs. The address-based experiments assume raw physical binary16 layout, including the relationships between descriptor addresses and texture views.

- **replay · Weighted serial estimates across 68 recorded sizes** Verified ordinary raw differences for each shape. Preliminary serial sums over 2,592 counts in ms, 32.83 FP16, 29.01 six, 17.97 exact reference MSL, 63.72 exact SIMD, 141.50 exact MPP. Approximate MPP 7.42–7.46. Exact SIMD wins 32/32 narrow shapes and none of the 36 others. At 200×128×128 ordinary MPP measured 4.56 vs 16.26 µs FP16 but changed 17,295/25,600 words.

- **replay · Eight-capture and six-kernel comparison verified** Verified all capture joins, matched graphs, calibration, compiled files, device arrays, native body hashes, balanced sequence orders and weights. Correctness is relative to the existing translated shader on synthetic resources.

- **replay · Matched controls pass pilot** Verified on M5 Pro. Ten paths agreed on 14,270 words each over three sizes and two value families. Requires valid aligned device pointers. Pair packing only changes N=3.

- **replay · Lane and pair controls preserve captured arithmetic** Verified. Each control matched 750,015 stock GPU words across 276 arrays including shifted A, chains and exceptional values. Synthetic values at recorded dimensions. Guarded pair packing costs one SIMD vote per quartet.

- **replay · Direct arithmetic beats matrix instructions on narrow dispatches** Verified equal outputs. Preliminary µs for 33 narrow calls, FP16 557.3, shuffled 232.9, SIMD step 218.2, guarded dual-pair SIMD 204.8, same tile direct ALU 146.8 and direct four-column ALU 115.1. Reversed and float cohorts agree. Over 68 dimensions the four-column serial sum was 17.64 ms vs 33.14 FP16 and 63.75 SIMD. This rules out attributing the full N=3 gain to matrix arithmetic.

- **replay · Barrier controls leave the ranking intact** Verified all 81 modeled results stable. Preliminary N=3 medians with no added barriers vs a barrier between every dispatch were FP16 556.6 vs 557.2, SIMD step 217.8 vs 219.0, MPP step 761.4 vs 762.4 and direct vector 115.0 vs 115.3 µs. Independent resources on a serial encoder cannot bound true dependencies or authorize barrier removal in game.

- **replay · MPP cooperative inputs restrict tile shape** Verified with metal 32023.922.4 targeting macOS 26. One of M,N,K must be 32 for two MPP cooperative tensor inputs. All recorded K are multiples of 32. b2 compiles and AIR verification passes, runtime behavior pending.

- **replay · Tensor reuse fails first correctness gate** Verified all three SIMD tile controls matched 14,270 words. MPP float and half differed on 13,578 and 14,115, including small integers. This is a functional failure distinct from precision loss. No timing claims for those kernels.

- **replay · Deployment version fixes cooperative input arithmetic** Verified. Changing minimum target 26.0 to 26.2 switched the AIR helper from destination-only coordinates to an operand-indexed call. Both cooperative input kernels then matched all 14,270 words. This is separate from the ordinary MPP full-dot mismatches.

- **replay · F16 matrix destinations expose midpoint rounding** Verified. Reused SIMD float and MPP float and half matched all 750,015 stock words. Reused SIMD half changed 4,824, all in midpoint mode 6 (e.g. first output 0x5021 vs 0x5020). It passed both ordinary distributions including every size. Keep that path as a negative control.

- **replay · Reusing operands helps SIMD and hurts this MPP mapping** Preliminary. The reused strict SIMD serial sum fell from 65.08 to 29.98 ms vs 33.57 FP16, 28.06 shuffled and 18.02 direct. It won 32 narrow, 11 smaller 32-column and no large sizes. For 200×128×128 FP16 16.31 µs, SIMD 36.96, matching shuffle 34.60 and static MPP float 502.2. MPP half passed stress but costing 297.48 ms weighted. Real frame benefit unproven.

- **replay · Input coordinates truncated at old MPP deployment target** Verified on macOS 26.6.2 with metalfe 32023.922.4. Each 26.0 input exposed just 256 unique slots of 512 for both half and float destinations. The 26.2 variant exposed 512/512. Destinations covered all 256 at both targets. Header and AIR select operand-aware accessors at 26.2. Device tensor input versions do not use the affected accessors.

- **replay · Audit complete before semantic recognition** Verified audit exit 0. Source and hardware constraints documented. Reused exact SIMD is sensitive to shape and loses to direct arithmetic in aggregate. Unknowns include stage eligibility, binding proof, real numeric distributions and actual accelerator issue.

- **direct · Pre-DXIL pairing survives half packing** Verified. Each of six tiled exports and three retained FP16 graphs gives 64 one-use Mul-to-FMad inputs, 32 horizontal adds and 32 accumulator updates. Eight left and eight right quartets each occur four times. Four vector exports instead have one left quartet shared by four right quartets. Three other graphs fail rounding completeness. These are structural leads.

- **direct · Tile recurrence matcher traces both backedges** Verified all six tiled graphs and three retained graphs pass with 16 chains each. Two wave vectors and two threadgroup-reduced vectors have a 1×4 local pattern. Other control graphs reject. Address, barrier and general FP32 shape coverage still open.

- **direct · Arithmetic match is necessary but insufficient** Verified. All 81 arithmetic and feedback corruptions rejected. All nine consistent operand swaps kept the pattern. All 27 wrong read index, zero LDS store and disabled barrier examples also pass the local recurrence filter, a deliberate counterexample to authorizing replacement on that basis.

- **direct · E457 needs path-sensitive address checks** Verified. f842 and 0709 have no intersection. e457 has an ambiguous phi after a conditional typed load. The same predicate reappears on the outgoing edge, so a path-insensitive test cannot settle the real dependency. These are source-level dependencies, not evidence of dynamic indexing.

- **direct · Scalar workload triggers a logical B extent failure** Verified in the CPU model. f842 passed 2,457,600 pair checks at the 50×128×128 pilot. e457 failed the conservative B extent at thread 56 in phase 9. The graph issues four scalar reads at once despite N=3. This may be an inactive output read within the allocation.

- **direct · A padding tag isolates one extra B half** Verified in the bounded address model. The 21×32×3 case reads exactly one half past B per group. The tag reaches no committed result, 2,016 active terms each. All selected taint, order, shared-memory phase and C ownership checks passed on each pilot.

- **direct · Address model covers 68 recorded sizes** Verified in the model. 20,920,800 ordered pairs and 293,775 committed words across 435 threadgroups pass. E457 issues one extra read of exactly the half following B per group, 195 in total. No extra A terms, none from 0709 or f842. All executed ambiguous e457 controls use untainted values. Only the tested graph settings, slice zero and physical ranges.

- **direct · Full pre-serialization census finished with refusals** Verified. 2,252 exports include only the same six 4×4 and four 1×4 FP16 matches. 1,016 IDs were observed across captures, with three tiled, three vector and 191 unexported. Total refused 482, including 202 with atomics. Five active graphs have at least one 2×8 product rectangle, insufficient evidence of a full matrix.

- **replay · GPU poison test agrees with the predicted dead read** Verified. Altering padding changed zero of 476,640 outputs. Changing the last valid word instead changed 19,860 of 59,580, with a visible change in every array. CPU, GPU, stock and guard checks passed. Does not establish safety outside an actual backing allocation.

- **direct · Routing checks reject all nine retained storage and sync mutants** Verified all nine failed in their first group at K/input checks or missing synchronization. All pass arithmetic recognition alone. The two-layer test checks the selected programs, dimensions and view model. No automatic general rewrite authorized by these examples.

- **direct · Coverage reaches 1,015 of 1,016 observed compute IDs** Verified. 468 of 482 prior refusals recovered with zero new matches. Of 2,734 programs, 13 unobserved RT shadow graphs have unsupported mask joins and observed CS_MinTimestepReduce lacks a supported descriptor form. The separate RDNA2 census has zero fused operations for that one. Thirty-nine observed candidates still show a broad 2×8 FP32 reuse signal.

- **direct · Broader screen narrows active FP32 candidates** Verified within the screen. Of 858 observed graphs with at least four potential products, none has a direct same-block 4×4 grid of nonconstant SSA operands. One has a 4×4 arrangement of vectors using eight-term windows, CompressBC7Mip0. Four other programs have three-way eight-term sharing. The 39 broad 2×8 hits lack that deeper reuse. PHIs, reordered reductions and fresh conversions can hide patterns.

- **direct · BC7 exposes a small symmetric FP32 matrix** Preliminary source evidence. Ten 15-FMad paths start with a guarded multiply, consistent with contracting two 4×16 panels of the same data to a symmetric result. Only 16 B and 122 C opening calls were recorded. Graphics pilot recovered all six observed packed-multiply pixels, none with a matrix pattern.

- **direct · Observed graphics programs screened** Verified 821 pixel, 466 mesh and 197 vertex stage exports. No direct 4×4 SSA product grid and no FP16 recurrence hit. All six active pixel shaders with packed half multiplies are Octa variants. Seventeen mesh programs share at least one eight-term vector among multiple products. PSO binds measure presence, not vertex counts or GPU time.

- **direct · Recognition, routing and cross-stage inventory audited** Verified audit exit 0. No runtime edits. Stage inventory build uses an isolated source copy and discards its build cache. Evidence labels and exclusions are in MATRIX-MATCH.md.

- **direct · Cross-lane data dependencies limit skinning and lighting** Verified dependency paths in all 17 active mesh shaders with repeated eight-term sequences. The representative 0e21 case uses eight weights against 20 vectors at lane-dependent addresses. Common skeleton data cannot be assumed. Four compute and 110 pixel matches instead share one possibly uniform vector against three distinct varying vectors each. Geometrically this is N=1 when stacked, not three independent reusable coefficient columns.

- **direct · Recovered a ten-output Gram contraction and five nine-term channel products** Verified. CompressBC7Mip0 uses exactly the 10 unordered pairs of four 16-component FP32 vectors, all 64 factors reach lane-indexed reads. First multiply selects +0 if either exponent is zero. The other five use a shared 9-vector against three distinct 9-vectors, counting a duplicated constant bitcast once. The input indexing excludes assuming common data between threads.

- **replay · Strict MSL still permits multiply-add contraction** Verified in AIR. Under -fno-fast-math the source expression a*b+c still lowered to llvm.fmuladd.f32. The forced intermediate produces distinct fmul and fadd, while the explicit fused control calls air.fma.f32. Both hardware APIs accept float operands and a transposed second view.

- **replay · FP32 matrix contraction preserves finite fused cases in the witness** Verified in a standalone arithmetic witness. Both hardware APIs matched all 1,280 finite fused and 320 small integer words. Separately rounded products differed on 610 finite words. Both ordinary matrix paths changed 24/320 gate-stress words including zero times infinity. Exponent-zero handling is a separate semantic condition. No representative BC7 resource or frame-time data.

- **msc · BC7 and vector routes reach MSC with the expected fused operations** Verified. BC7 rooted DXIL is byte-identical to the recorded dump. It has 410 FMad calls, 410 AIR fma sites and no half truncation. Each active vector has eight such sites on both paths and its tagged DXIL agrees with the prior compiler-study lengths. FMA flags include reassociation and contract. This does not establish actual native rounding.

- **msc · Ten guarded FP32 chains survive into MSC AIR** Verified. The complete unordered 4×16 structure is retained in 10 AIR outputs with 15 air.fma.f32 each after the guarded seed. Reassociation and signed-zero flags are present. The numerical witness checks fused implementation behavior only.

- **replay · Measure the cost of sharing BC7 contraction inputs** Verified separate FP32 calculation at 14.15 µs vs matched staged scalar 56.90, SG 21.52, MPP 21.82 with 18,944 B static scratch on all three staged kernels. Bitwise equal in both 163,840-word normal and guarded stress checks. Preliminary contraction-only proxy using generated data. No BC7 frame claim.

- **replay · Checkpoint the FP32 screen and move to the active vector family** Verified all six audit stages on the retained data. The symmetric contraction was sparse in the profiles. Graphics skinning and channel filters have no established second shared operand dimension.

- **replay · Bound adjacent eight-row vector batches using observed dispatch order** Verified 89 calls with 2,237 groups per dockside sample in 12 samples. Among 462 runs only the 33-call width-two cluster fills panels of eight. Full eight-row panels with identical adjacent program and grid can cover 32 calls but just 64 groups per sample (2.86%). The seven-call width-121 run needs padding. No transpose run reaches two calls. Preliminary, groups only, before dependency and layout checks.

- **replay · Replay real vector DXIL and isolate the first 128 positions** Verified current and optimized match in 672 outputs. 7de0 and 3d65 match the ordered six-stage CPU tree. In b22a K=256, unit pulses at 127 survive and at 128 and 255 disappear. The lower-only wave model still differs at 11 of 32 fractional outputs. Static wave and actual SIMD width 32. No claim that game K exceeds 128.

- **replay · Validate descriptor orders, typed views and segmented vector writes** Verified all 4,032 outputs agree between current and FP16, including exceptional values. The two LDS shaders match the CPU tree in all 2,304 finite words. The sequential first-128 FP32 transpose model fails 176 of 384 fractional words. The CPU also differs on nonfinite encodings and is not the reference for those.

- **replay · Reject simple reduction-order explanations for b22a** Verified all 120 all-FP32 trees reproduce the serial difference count of 187/416, and adding intermediate half rounding to the tree makes agreement worse. This rules out those five-stage ordering explanations on the finite test set. It does not isolate the arithmetic inside a lane.

- **replay · Locate all 187 ordinary b22a disagreements at a legacy conversion** Verified first-128 active terms with FP32 accumulation and AIR-style trim reproduce 1,376/1,376 finite results. RNE differs on 187, full 256 terms with trim on 1,118. No nonzero subnormal sums in this set. Masking 13 bits agrees with RTZ here, but does not implement general subnormal RTZ. Lowering sources emit/lower.rs shape and emit/lower/halves.rs same_half distinguish approximation from exact wave semantics.

- **replay · Trace original Wave64 half reductions through WinMac’s simulator** Verified the active b22a and unobserved a26a each have four whole-wave sections and four Half(AddH) reductions. The two active LDS cases have none. All three active containers request Wave64. Preliminary inspection finds six paired levels and a 64-lane combine on the live low half. The source emulator counts dependencies and does not prove device rounding.

- **replay · Compare captured rooted vector shaders with both recompilations** Verified all 10,240 words agree across the three paths with guards intact. 7de0 and 3d65 also match the bounded tree. WinMac host lowering, independently of the FP16 optimization, reproduces the low-half behavior.

- **replay · Quantify the difference between original wave dependencies and host arithmetic** Verified host model reproduces 7,680 finite outputs including 129 nonzero tiny sums. Source-based RNE Wave64 model differs on 2,985, including 498/896 fractional words at effective K≤128, peak 0.0078125. At >128, 619/640 fractional words differ and 97 signs change. No console GPU data or actual K counts. Agreement with FP16 is insufficient for a console-equivalence claim.

- **replay · Checkpoint the vector ABI, Wave64 trace and reference data** Verified all vector checks pass and the two reference definitions are recorded. No runtime changes. The key unresolved deployment question is the vector K/segment and resource relationship in captured gameplay.

- **replay · Direct one-row MPP vector descriptor fails on the target** Verified M=1 fails a multiple-of-eight requirement in the selected MPP implementation, for both transpose modes. M=8 with a one-row logical tensor and restricted store compiles. No speed claim from compilation.

- **replay · First actual vector GPU alternatives at both references** Verified ordinary SG and MPP variants load successfully but each misses 22, 32 and 26 fractional words out of 32 against the host for the three shaders. Against the source model transpose misses 21/32. Direct mxwave and mxsource match their respective fractional references. No performance conclusion from cold pilot.

- **replay · Single-call vector tradeoffs with all measured group counts** Verified mxwave matches the host and mxsource matches the finite model in 87,136 words per path, with identical host outputs also on the separate special-value arm for mxwave. Ordinary MPP and SG miss 3,572/10,240 host and 1,960 model words in the sweep. Preliminary at 7de0 1,936×256, FP16 8.03 µs, mxwave 4.14, split MPP 3.73 (incorrect) and split SG 5.39 (incorrect). The direct result includes raw-address specialization.

- **replay · Recover exact per-product rounding with diagonal scaling** Verified both paths match at their respective reference for all 672 pilot words. One threadgroup barrier and 16,384 bytes of scratch for full segments, 8,192 for the host transpose. One useful term per row of the diagonal. The native full dot failed these same tests.

- **replay · Measure single-vector diagonal scaling and shared-memory costs** Verified all host-preserving paths and all source-model paths matched their respective 87,136 finite words. Preliminary 7de0 K=256 N=1,936 µs, FP16 8.08, mxwave 4.15, mxpaid 6.91, sgdiag 6.83, mpdiag 13.09. Preserving the tree permits matrix execution but no advantage over direct. Dense nonfinite stimuli may hide off-diagonal zero times infinity contamination.

- **replay · Recheck the typed ABI and find a sparse nonfinite failure** Verified correcting the synthetic lower stride bits from byte lengths to element widths and moving the backing addresses changes 0/3,204 result blocks. Source confirms raw address and texture ID coexist in 24-byte entries. A single infinity in B changes 18 of 1,728 outputs for each diagonal variant via masked 0×infinity, missed by dense NaN stress. No such failures for mxwave.

- **replay · Guard matrix scaling and disentangle raw addresses from arithmetic** Verified sgsafe and mpsafe close all 18 sparse mismatches. Typed mxtex and raw mxquad both match all tested host words. Preliminary at 1,936 outputs, K=256 on 7de0, FP16 8.02 µs, guarded SIMD 8.02, guarded MPP 14.88, direct raw four-output 3.60, same mapping with typed views 4.36. The improvement survives typed access.

- **replay · Pilot short K on the LDS variants** Verified 192 outputs agree between both original PSOs, CPU model and 10 other paths with intact guards on this device. This is an empirical result and does not imply portability of early exits around barriers.

- **replay · Short-K sensitivity and legal whole-subgroup controls** Verified zero errors per path over 493,920 validation outputs and 13,344 timed outputs. At 1,936 outputs for K=32/128/256 the typed arithmetic control takes 2.56/3.23/4.38 µs vs FP16 5.57/6.21/8.01, guarded SG 6.69/7.23/8.00 and MPP 7.71/10.38/14.88. These are preliminary length sensitivities, not an observed K distribution.

- **replay · Replay recorded vector order at one conditional length** Verified readback matches selected host or source reference and is stable. Preliminary total µs, FP16 540.13, duplicate 540.31, raw direct 192.88, typed direct 279.85, guarded SG 387.65, guarded MPP 495.92. All generated K, binding and buffer contents, no frame claim.

- **replay · Vary assumed K and scheduling on the captured grid order** Verified 35,792 words per variant and sequence against the two chosen device references. Preliminary K=32 to K=256 total µs, FP16 526–592, guarded SG 373–452, guarded MPP 448–668, typed direct 273–333, raw direct 185–233. Reversed variant ordering on a second schedule and explicit inter-call barriers at K=128 preserve ranking. No measured frame speedup.

- **replay · Check both CPU references over all five measured schedules** Verified zero differences from the appropriate model across 2,147,520 outputs. This includes duplicate and shuffled trials at related lengths. A real console or captured tensor comparison remains unavailable.

- **replay · Find a signed-zero corner surviving the nonfinite guard** Verified current, FP16 and arithmetic controls agree over all 8,064 words. Each diagonal method changes 288 negative zeros to positive zeros for an all-negative-zero vector with B=1 and negative-zero C on the second segment. The separate source target also diverges at clamp and cross-wave cancellation.

- **replay · Correct later-segment negative zeros on the device** Verified both corrected versions pass the 8,064-word extremes, 1,728 sparse words and 4,608 other view words. Both reproduce all 35,792 CPU outputs at K=128. Preliminary first-segment FP16 534.33 µs, corrected SG 381.92, MPP 490.17, typed/direct 267.56/193.40. The correction predicate is skipped for segment zero.

- **replay · Price the explicit negative-zero correction on nonzero segments** Verified laterPlain matches FP16 and laterNegative returns 35,792 negative zeros per path. Preliminary ordinary later-segment total µs FP16 637.25, SG with sign correction 460.25 vs 459.81 without, MPP 680.44 vs 681.94, typed direct 361.38, raw direct 253.75. All-pair recomputation SG 511.50, MPP 726.88. Different data across the two schedules.

- **replay · Vector device checkpoint and separate native code question** Verified both wrapper audits. All three vector programs now have single dispatch and recorded-order comparisons at multiple assumed lengths. True K, contents and cross-call dependencies remain unavailable. The direct shader maintains the host path and outperforms both matrix variants.

- **agx · Compare the archived native matrix bodies and public patterns** Verified 222 archives yield 77 distinct bodies. No otool -r entries here, no proof of post-link identity. MPP16 and MPP32 text is identical for all three ordinary tiled inputs. SG16 vs SG32 differs. The matrix signatures miss known programs. The SG rule hits 27 positions across repetitions, some with byte 1 equal to 02 for known half inputs. No CF hits. See agx/raw/matrix/bodies1.

- **agx · First controlled SG and MPP native ladder** Verified 1,920 pilot words with no changes outside output. FP16 vs BF16 input with FP32 destination has equal length and only two changed bytes at +8/+10 from offset 142. Both have byte +1 zero. Eight dependent SG operations appear 14 bytes apart, seven missed by the public rule. Preliminary MPP 32³ has a cluster of 10-byte units differing from the G17g labeling. No acceleration-unit claim.

- **agx · Complete 132 integer matrix controls and isolate donor pairs** Verified 30,976 outputs on 132 kernels. One-operand-order change in an 8×8 half-to-float SG product changes only offset 145, input type changes 150/152. At 16×16×16 MPP transpose changes only 178 and BF16 input changes 176/177. FP32 MPP has a separate 14-byte pattern. These correlations alone do not identify fields.

- **agx · Exchange native SG and MPP regions on synthetic archives** Verified 140/140 strict substituted GPU hits equal the real donor on identical bytes. Total 264 executions. 35/38 paired programs qualified. Three transpose pairs skipped. Negative result, 14 differing CPU bytes all on FP16 SG with C, including unmodified donors. Neither round(dot+C) nor round(round(dot)+C) explains them all.

- **agx · Identify SG rounding on unseen finite fractions** Verified SG matched ordered FP16 or FP32 FMA on 2,048 outputs per destination type. All 2,048 FP16 cases also fit FP32 intermediate with per-step narrowing, so midpoint discrimination remains open here. MPP FP16 matched round-wide on 8,192, FP32 disagreed with wide on 4,152 of 8,192. No inference of a full MPP arithmetic model. Only 825/2,048 SG half and 3,469/8,192 MPP half matched the modeled WinMac quartet.

- **agx · Separate source FMA and translated rounding on two-term probes** Verified 0/6,144 random and 0/128 midpoint changes from single-rounded model for SG. Half SG diverges from WinMac on 48 tie outputs, and changes 24 signs on 128 zero probes. MPP misses both models on 3,466/24,576 random outputs despite matching translated ties. Source v_pk_fma_f16 is fused, while WinMac lower.rs takes FP32 FMad then narrow16. No source-device claim.

- **agx · Produce real mixed BF16/half controls** Verified both paths compiled mixed operands. 32/32 original GPU programs matched the dyadic oracle with and without transpose and C. Preliminary 14-byte source patterns at +8 and +10, 10-byte source patterns at +6 and +7.

- **agx · Validate four 16-bit matrix operand selectors** Verified 128/128 swaps plus 64 controls, zero incorrect bytes. Exactly one bit differs per pair. In these FP32 results SG half versus bfloat A uses byte 10 bit 2 and B byte 8 bit 3. MPP A uses byte 6 bit 2 and B byte 7 bit 6. Field interpretations are conditioned on these variants.

- **agx · Execution map for 26 individual 10-byte MPP regions** Verified 26/26 unique positions identified and 78/78 held-out exchanges, including accumulation into C and transposed B, plus 16 original strict loads. Each changes one output block for one K block. Order varies with C. Evidence of 16³ work in these archives, no post-link identity or physical counter claim.

- **agx · Bound the matrix scan on retained shaders** Verified 624/624 expected ladder candidates, all 32 mixed controls, correct presence on 105 positive and 117 negative replay entries. Raw mask alone falsely marks the direct h1 vector at 700. Filter rejects 8,812 loose hits in 6,660 background bodies (2,867 unique), zero tight hits. These templates remain limited to the examined encodings.

- **agx · Matrix decoder checkpoint before returning to replay** Verified the read-only audit including 6,660 frozen background entries. Close this part with the 16-bit selectors and MPP block behavior measured. Exact runtime bytes, accelerator counters and unrelated opcodes remain open.

- **replay · Classify the prior 4,824 SG half differences** Verified bitwise regeneration of stored CPU reference, 21,279,648 finite single-round checks and 135,922 intermediate differences. Earlier sghalf matches all 456,240 source-model results apart from 108,909 pairs of NaNs with different bits. FP16 matches WinMac bitwise and additionally differs from the single-round model in 4,824 non-NaNs. No original console execution.

- **replay · Test both CPU contracts against all 68 recorded sizes** Verified exact regeneration. No rounding witness in the ordinary fractional grid with denominator 4096 or the small integers. Ordinary SG half changed 70,159, SG float 55,845 and MPP 55,849 outputs against both contracts. All step controls agree here.

- **replay · Reverse adjacent K positions inside one SG operation** Verified forward order failed on 3,835/14,270 outputs. All three reversed paths match both contracts in this pilot, ordinary MPP misses 4,668. See replay/raw/matrix-hardware/fused1/pilotOrder-sum.csv.

- **replay · One SG pair recovers the modeled fused operation through the entire tile** Verified sgrev, sgxor, sgfinite and scalar mxrdna have no differences from the source model except pairs of NaNs. All four differ from WinMac on 4,824 midpoints only. Matched translated mxwin and MPP step agree with WinMac bitwise. Ordinary MPP has 132,525 additional differences and 22 zero-sign errors versus the source model.

- **replay · Time fused pairs on all recorded dimensions** Preliminary 200×128×128 µs 16.27 FP16, 22.84 reversed via address, 22.78 shuffle, 14.54 direct WinMac, 14.48 direct fused, 4.55 incorrect MPP. Reversed SG wins 66/68 vs FP16, yet loses 26% on weighted f842. Matched direct arithmetic wins all 68 in this trial. Whole serial sums 32.85, 20.37 and 15.88 ms FP16, SG and direct WinMac respectively.

- **replay · Put reversed pairs in a modeled 81-dispatch sequence** Preliminary µs per 15/33/33 calls, FP16 273/555/313, flipped SG 352/126/251, direct translated 230/130/243. Reversal has little incremental overhead. A single quartet still needs two sparse matrix operations plus explicit horizontal/accumulator steps. Prior direct N=3 path is faster than SG.

- **replay · Check all 68 paired dimensions with fractional and integer controls** Verified 195,850 raw output words match both models for each reversed treatment and arithmetic control. Same geometry in forward order changes 45,823 words. No changes to guards.

- **replay · Separate the tiled A and C allocations** Verified 97,925 split words agree with both finite references for the reversed paths. Forward and MPP ordinary fail with the same counts as allOrder. No new binding is required in this fixture.

- **replay · Complement the paired sequence with float views** Verified same differences. Preliminary FP16 273/554/315 µs and SG 352/126/253. The earlier live C checks concern a typed scalar implementation and an earlier FP16 translation. They cannot constrain new rounding errors.

- **replay · Weight trials by two historical distributions and recheck attributed GPU spans** Verified historical data. Earlier B tiled 5.98% and vector 1.09% of attributed compute. Tiled 15.71–16.87% in the separate split dockside studies. Preliminary reversed SG beats FP16 on 2,208/2,592 parameter-weighted calls but loses all 384 wide f842 entries. Same direction on 509/509 wide live-check entries. Direct WinMac arithmetic cheaper in both weighted totals.

- **replay · Checkpoint the two-contract replay** Verified audit succeeded. The 4,824 ties must be kept separate from failed reduction order. K reversal in one SG dot improves performance but changes one of the two contracts.

- **replay · Prove output ownership for a grid subdivision model** Verified 952 enumerated shape/variant schedules and 1,370,950 output owners. Every word written once by the model. See g1/grids.csv including surplus groups. Apple Metal verified generated AIR.

- **replay · Verify the subdivided GPU launch against the pilot** Verified 14,270 pilot words per treatment. Subdivision preserved exact and reversed pair outputs. Both ordinary MPP launches disagreed with 4,668 words. Original/expanded schedules used the same binding data.

- **replay · Strong grid sensitivity on the modeled 81 calls** Preliminary SG float preserves WinMac, 114/115/120 µs vs 273/555/314 FP16. Reversed half 96/104/110, MPP 16 full fast and incorrect, MPP steps 1,601/792/964. The 4×4 register control wastes lanes on the 8×8 grid. Strong potential from exposing independent work.

- **replay · Expanded SG scheduling beats FP16 on 68 recorded extents** Preliminary 200×128×128 µs FP16 16.25, exact SG 12.93, reversed 7.11, direct original 14.57, ordinary MPP 3.36 wrong on 17,295 outputs, exact MPP 90.43. Exact SG wins 68/68 with raw addresses. Weighted FP16 32.66 vs SG 10.97 ms in the synthetic sequence.

- **replay · Stress 8×8 execution against both references** Verified WinMac SG with 8×8 or 16×16 output regions and MPP steps remain bit-identical to the baseline on 456,240 words. Reversed and scalar fused agree with the source model except NaN payloads, changing 4,824 words versus WinMac.

- **replay · Tail and split allocation on the subdivided grid** Verified all 97,925 fractional words across 68 sizes for the separated exact and reversed implementations. Full MPP disagrees on 55,849 outputs again. See fused1/splitGrid-sum.csv.

- **replay · Bind 32-lane controls to actual texture slots** Verified sgt08 typed replay, reversed sgb08, two-output direct and shuffles pass 14,270 ordinary pilot outputs per arm. No common ABI or utility changes. See eq2/pixels.csv and fused1/pilotEq-sum.csv.

- **replay · Control for layout and lane reuse with 32 lanes** Preliminary f842 µs FP16 272.9, raw SG WinMac 114.0, raw shuffle 106.3, typed SG WinMac 169.5 and typed shuffle 164.9. All pass the ordinary checks. Reversed raw SG 96.1 and typed 155.0. Exact schedule and operand sharing explain most of the win. Repeated typed direct reads cost 634.4.

- **replay · Cross-check typed controls with float views** Preliminary 272.7 µs f842 FP16, 169.1 typed SG WinMac, 164.9 typed shuffle. Same 55,692 ordinary MPP differences in that sequence. Typed SG is close to shuffle on both small workloads as well.

- **replay · Equal-work timing on 68 shapes** Preliminary exact typed SG and typed shuffles win all 68 vs optimized FP16 and are effectively tied at 15.20 vs 15.19 ms weighted across the recorded sample. At 200×128×128 raw SG 12.91, direct raw 10.23, typed SG 14.80, typed shuffle 15.04, reversed typed 9.70 and raw 7.10 µs. Reversed still uses different rounding.

- **replay · Compare stress through actual texture access** Verified all typed and raw WinMac controls matched 456,240 results bitwise. Reversed paths disagree only on the 4,824 directed midpoint outputs and match the modeled fused result except NaN payloads. No guard changes.

- **replay · Verify typed split and cooperative lane groupings** Verified split 97,925 typed outputs. All 2,560 coordinate records in the existing 26.2 probe align in groups of four values on a single row for each role. This is a measured constraint of these cooperative configurations.

- **replay · Load cooperative MPP tiles from existing texture slots** Verified direct pointer, raw cooperative, typed cooperative and helper-driven full dots have 4,668 errors each on 14,270 ordinary outputs. Masked typed MPP passed every pilot value. See tt1/proven.csv and fused1/pilotTT-sum.csv.

- **replay · Keep typed MPP data in cooperative registers** Preliminary typed masked MPP 264/291/249 µs vs FP16 274/557/316. Fifteen dense ordinary MPP full-dot calls cost 59 µs raw cooperative or 141 typed and fail on the same 55,692 words. Masks in registers substantially outperform prior K=1 slices. SG and shuffles still faster.

- **replay · Check typed MPP register masks against special values** Verified all 456,240 words from masked MPP match actual WinMac and optimized FP16. The same 4,824 differences against single rounding remain. All four full MPP routes disagree with WinMac on 127,723 words.

- **replay · Bound MPP overhead from actual resource views** Preliminary 200×128×128 raw masked MPP 14.39 µs, typed masked 19.04 and helper 19.17 vs FP16 about 16.25. Correct raw wins all 68 and correct typed loses all four f842 shapes. Weighted costs 15.19 / 23.35 vs 32.70 ms. Ordinary raw and typed full dots 3.4 and 8.37 µs fail 17,295 words.

- **replay · Check raw versus accessor MPP masks** Verified 456,240 words per masked MPP version, raw and typed, agree with WinMac and FP16. Directed source differences persist. Reference FP16 was 16.23 µs for 200×128×128 in timingTC.

- **replay · Cross-check split allocation for all MPP routes** Verified 97,925 split words for each masked route. All full dots fail 55,849 words. No off-range writes. Preserved per-case raw inputs, outputs and compiled archives.

- **replay · Check implementation identity across scheduling studies** Verified 144 body classifications and all 144 cross-check rows. Initial script incorrectly assigned mpr16 to FP16, producing nine expected failures in grid-checks.csv. Corrected grid-references.csv uses external controls even for the MPP and reversed representatives. Fourteen-byte candidates in typed exact SG, 10-byte ones in masked MPP, none in the shuffle control. See grid-stages.csv.

- **replay · Checkpoint the expanded schedule** Verified the complete audit of mapped schedules, typed controls and MPP experiments. Correctness is on generated values. The older ordinary launch slopes are retained to show the impact of scheduling.

- **replay · Admit a subdivided grid and indirect FP16 fallback** Verified every checked output matched FP16, including all and one-in-three forced refusals. Preliminary f842 GPU µs FP16 273.4, typed SG prevalidated 169.4, cached guard 219.9, typed shuffle guard 215.0, raw SG guard 153.4, masked typed MPP guard 314.1. Repeating host memory checks grew CPU encoding 7.8 to 93.7 versus 11.5 for cached proof. Assumes immutable views and same-base A/C proven by fixture.

- **replay · Guard float views and distinguish extra fences** Verified every checked output and route. Preliminary f842 GPU µs FP16 272.8, cached typed SG 218.9 vs one-fence 219.3 and fresh CPU checks 222.5. All refusals 333.3, mixed 259.9. Mixed 0709 327.2 loses to FP16 315.5. No justification here for removing the surrounding fences.

- **replay · Force a real data-dependent fallback after the host snapshot** Verified 39/81 genuine out-of-domain calls fell back and 42 were admitted for each guarded variant. Across 648 arrays, 312 changed against regular data and all exactly match simultaneous FP16. Checked both indirect counts and dimensions. lateK/late.csv records effective K. The common output file records nominal K. Timing includes blits and is excluded.

- **replay · Admission study checkpoint** Verified complete guarded replay audit. Admission at real runtime remains unknown. The first cached proof is excluded from encoding. No game launch or shared code changes.

- **replay · Load four-channel texture elements once and preserve odd-even order** Verified all 128 lane/pair relations, 136 grid shapes and pilot outputs. All 14,270 ordinary words per implementation matched the two reference models. Conditions include K divisible by 16.

- **replay · Share complete texture reads in the dockside model** Preliminary f842 exact shuffle 165.5→156.1 µs, typed SG 170.5→160.8, reversed 155→142.0. Wider SG 185.6 µs despite fewer repeated reads. Similar direction on small shapes. All ordinary outputs agree with optimized FP16.

- **replay · Check the four-component controls at all sizes** Preliminary 200×128×128 µs FP16 16.22, shared-read shuffle 14.77, SG WinMac 14.67, reversed SG 9.12 and wider SG WinMac 16.35. The first two optimized exact totals 14.97 and 14.99 ms weighted. Wider scheduling yields no clear benefit.

- **replay · Component-sharing correctness checkpoint** Verified each new translated variant matched all 456,240 GPU baseline words. Fused variants match single rounding except NaNs and differ in the expected 4,824 stress words from WinMac.

- **replay · Direct dispatch coverage and independent historical controls** Verified 32/32 grid records share ordered lists of 81 tiled and 89 vector calls, all direct, four interleavings. Tiled attributed share 15.71–17.83% in separate samples of this scene. Original and reassembled f842 timings bracket removal, so no causal fence conclusion. No new coverage of other scenes or backing.

- **replay · Normal-input witness at both rounding boundaries** Verified all 14,270 directed normal outputs differ between fused and translated targets for one dispatch. Fused SG matches the first and masked SG/MPP match the second. Both full-dot MPP variants disagree with both, so denormals do not explain the difference.

- **replay · Invalid signed fixture detected by oracle** Negative result. The integer generator in mode 14 multiplied a signed value by a uint32_t, converting some negatives into overflowing half values. Exact oracle reported 4,027,212 special triples. Discard this trial for normal-domain conclusions, keep inputs and measurements locally. The two directed modes in dry are unaffected.

- **replay · Finite normals and cancellation across both hardware paths** Verified all 152,080 directed words disagree between rounded models. Seven of 304,160 other words differ on these chosen seeds, up to 32 ULP after cancellation. Full SG half and full MPP differ vs FP16 on 244,921 and 194,477 of those 304,160. Exact SG, MPP and shuffles agree on all 456,240. No frequency claim on game values.

- **replay · Normal data with split A view and float resource formats** Verified float and unsigned results identical across these bounded examples, including the seven non-directed WinMac to fused differences. No output change to guard regions.

- **replay · Special values through split integer views** Verified all 456,240 words with translated-order SG and MPP agree with stock and optimized FP16. The fused model agrees with reversed pairs when ignoring NaN payload. No sentinel or split-A failure.

- **replay · Signed integer stress control** Verified matching output bytes on this fixture for signed versus unsigned. The guarded runtime experiment continues to exclude signed views. Compatibility with arbitrary descriptor metadata is unverified.

- **replay · Replay every non-directed rounding disagreement independently** Verified all seven disagreements arise from four distinct output locations, each with one differing pair. At row 83 column 7 of M151 K32 N32, a K=8 error survives into 0.156738 versus 0.157227. Adding C of −0.175171 separates the results by 32 ULP. No game data values implied.

- **replay · Descriptor contract checkpoint** Source. WinMac typed entries retain the high bit, low 32-bit byte count and 8-bit gap. adm1 uses the plain byte lengths of the panel fixture. The inherited admission predicate would refuse a conforming tagged descriptor. The offline timings remain conditional on simplified layouts.

- **replay · Reuse real Rust typed descriptor encoder** Verified 120/120 entries using aligned and folded starting positions at the Metal 16-byte alignment model, including 24 aligned entries. All three FP16 references set typed_gap false. Do not introduce gap indexing that the fallback does not implement.

- **replay · Tagged Metal views with nonzero root slot and real offsets** Verified old predicate refused every tagged case. New one accepted 81/81 aligned, rejected 648/648 unsupported. All 1,296 output arrays match earlier optimized baseline. Preliminary guarded typed shared SG 207/277/255 µs vs FP16 273/564/315. Masked MPP 315/395/338 typed, 219/256/260 raw. These fixtures have immutable descriptors.

- **replay · Complemented float descriptor cohort** Verified same 810/810 classifications and all 1,296 arrays across both replay orderings. Preliminary guarded typed SG 208/282/254 µs, typed MPP 314/397/335, raw SG 157/213/208. No new user-facing runtime assumptions.

- **replay · Stale GPU-visible view and stride metadata** Verified each guarded arm selected 27 and rejected 54 via real descriptor changes. Moving B by 64 bytes changed all 216 applicable arrays. Swapping format with consistent flags changed none. All 648 arrays matched the simultaneous FP16 runs. Do not treat the blit sequence as a runtime speed estimate.

- **replay · Admission sweep with actual competing cached snapshots** Verified 2,592 arrays identical to original FP16. Preliminary GPU-only tradeoff. For aligned SmallMatMul typed SG first beats FP16 at 26/33, and raw SG at 20/33. Typed MPP wins only for the three-column sequence. Earlier proof creation remains outside timings.

- **replay · Reverse stale call order, view type and iteration order** Verified 2,592 further exact arrays. Preliminary first faster median across both sweeps for typed SG or typed shuffles was 9/15 f842, 13/33 e457 and 26/33 0709. Typed MPP wins only e457 at 13/33, raw MPP needs 9/15, 13/33 and 26/33. No admission frequency estimated.

- **replay · Descriptor experiment checkpoint before coverage review** Both audits pass. The revised tagged checks and stale selection reduce two uncertainties. No actual game tensor contents, resource lifetimes, admission fraction or end-to-end timing are known.
