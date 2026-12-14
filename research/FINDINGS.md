# Findings by evidence level

- **inventory · Local resources found** Verified on disk. Compatibility and feasibility bundle location pending.

- **inventory · Prior evidence and PR revisions pinned** Source review. PR 56 cc4615f and 58 33bdbb2 merged. Local 8d32b8d includes exact 68 13609fb and 71 5164453 plus alternate library support. Prior unsigned site sweeps and guarded FP16 tests mean those alone are insufficient novelty. xcrun metal reports missing component.

- **air · MSC typed round trip executed** Verified. Strict archive hits, 14 rotated trials × 1,048,576 exact CPU comparisons per variant. UINT_MAX changed 4f800000 → 4f000080 as predicted. Modern rewrite failed at archive creation with XPC interruption, cause unisolated. Only timestamp counter set enumerated.

- **air · Identity preserves native body** Verified. Same 186-byte main for A and typed reserialization. Four bytes differ at zero-based 151/157/163/169 after scaling, allowing localization without assuming operand layout.

- **direct · GFX10 SSA to executable AIR without MSC** Verified by execution. Hand-specified heap I/O and full EXEC. No DXIL, MSC, Apple offline compiler or template required by C. This backend covers just a straight-line fragment. Handwritten reference attribute moved before kernel after compile diagnostic.

- **msc · Four paths match, streaming timings noisy** Verified CPU equality. A/B/C/D medians 35.79/35.17/33.41/44.06 µs, native main lengths 186/122/84/166. Overlap precludes a speed claim. WinMac lower.rs:7508 introduces decomposition for WARP. MSC retains it. C bypasses dynamic descriptor selection.

- **replay · MatMul ABI identified, exact VSH2 absent** Verified local rooted DXIL 90564 bytes 428010019af0ee3a vs PR58 e78e489732c0cf68. Same 16² B,C,A,params layout by inspection. Explicitly label alternate input. Apple 32023.922 available via sibling of xcrun -f metal-as. metal-objdump lacks agx3 instruction printer.
