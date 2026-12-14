# M5 Pro compiler study
[Chronology](PROGRESS.md) · [Evidence](FINDINGS.md) · [Handoff](RESUME.md)

Each directory contains src and scripts plus local-only raw measurements and artifacts. All runs are offline. No runtime edits.
- agx — native framing and controlled differentials
- air — MSC container round trips and transformations
- direct — alternative emission and WinMac frontend analysis
- msc — attribution against equivalent implementations
- replay — offline correctness and GPU comparisons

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
