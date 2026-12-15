# Sparse Gather, clear cost and order

[Full family](FAMILY.md) · [Reproduction](REPRODUCE.md#sparse-gather-tests) · [Measurements](rt/raw/family/sparse/)

## Where the dense writer loses

**Verified.** [Dispatch a prefix](rt/scripts/sparse_grid.py) of the original 1,024-entry classification buffer. Test packed rows and the earlier permutation `(677i + 19) mod 1024` on 776d MSC with shared textures, 87df MSC with private textures and a one-bit mask, and 84ea MSC with private textures. The permutation stresses locality and is deterministic. All three use the short depth distribution and one grid per command with 12 measured rotations. The raw table's `random` label always means that permutation.

Check the sole use of group ID to index the class list. Predict every surface by selecting from the already verified full-grid MSC result for the chosen tiles and preserving the initial nonzero pattern elsewhere. Verify the selected XY owners and every layer, including empty and padded columns. In a third build, clear only the 59,392 header bytes and leave the unused data planes at 0xb7. The full clear covers 772,096 bytes. All 900 surface checks passed, including the stock control. Written ranges and poison bytes matched. The median paired change of the smaller clear relative to the larger across 30 panels was −0.66%.

**Preliminary.** Paired change in GPU time for the dense split with full clear relative to the original single dispatch. The range spans [776d](rt/raw/family/sparse/776d-0-0.csv), [87df](rt/raw/family/sparse/87df-1-1.csv) and [84ea](rt/raw/family/sparse/84ea-0-1.csv).

| Dispatched groups | Row prefix | Permuted prefix |
|---:|---:|---:|
| 16 | +9 to +14% | +16 to +22% |
| 64 | +7 to +18% | +12 to +24% |
| 256 | +7 to +16% | −28 to −17% |
| 512 | +3 to +6% | −59 to −53% |
| 1024 | −36 to +2% | −82 to −72% |

A threshold based on group count alone cannot pick the winner at 256 groups. The two prefixes contain different tiles except at 1,024, so they test both spatial density and order. Only the full lists isolate order. Ignore small differences when the system's clock or activity changes.

## What happens if the writer follows the list

**Verified.** [Pack records per source group](rt/scripts/sparse_tiles.py) with the same explicit binding 3. For all 1,024 possible 8 × 4 tiles, integer division by three leaves at most four distinct X and two Y coordinates. Thus X modulo 4 and Y modulo 2 give unique positions among distinct columns in a tile. This does not remove the single-writer requirement. Pack 13 bits per coordinate into bits 4–29 of the count word, retaining the closed bit and all overflow masks. Allocate a fixed header plus 6,144 bytes per four dispatched groups. Clear 32 headers per active four-group block and schedule only that block of 32 lanes for each layer. The consumer now visits the columns in classification order.

[Replay and reconstruct](rt/scripts/sparse_dispatch.py) the entire buffer from the dense reference and original group-to-column mapping. All 920 surface checks across 28 panels passed, including lists of size one and non-multiples of four. No poisoned padding or unwritten range changed. The full-grid temporary grows to 1,703,936 bytes.

**Preliminary negative result.** The list-sized writer reduced some small-grid overhead without establishing a win against stock. On full permuted grids the writer's GPU interval grew sharply. These are stage medians in µs. Use the full command in the linked tables for comparisons, including scratch clear and transition.

| Program | Dense producer | Packed producer | Dense writer | Packed writer | Packed writer on rows |
|---|---:|---:|---:|---:|---:|
| [776d MSC](rt/raw/family/sparse/tile-776d-0-0-msc.csv) | 160.1 | 164.3 | 31.8 | 621.5 | 30.6 |
| [87df direct](rt/raw/family/sparse/tile-87df-1-1-direct.csv) | 171.9 | 177.3 | 30.4 | 580.4 | 25.7 |
| [84ea MSC](rt/raw/family/sparse/tile-84ea-0-1-msc.csv) | 104.8 | 106.6 | 33.5 | 561.4 | 31.2 |

**Interpretation.** The packed writer visits the same number of slots in either full-grid permutation, using the same code, on the same output volumes. Its timing still depends strongly on the order of destination coordinates. The [earlier axis and handwritten controls](VOLUME.md) support a locality explanation. The device counters do not identify a specific cache or memory-transaction mechanism.

## Reorder the input while keeping the original shader

**Verified.** [Three GPU controls](rt/src/list_order.metal) use a separate R32Uint texture view over a 4,096-byte list, with 256-byte guards. A 256-thread group copies keys, runs a 1,024-key bitonic network with sentinel padding, or ranks unique keys using 32 row occupancy words and a SIMD prefix sum. Bind the resulting view to the existing heap. Strictly reloaded main hashes match the corresponding unchanged shader. The original list, both guards, every key, the tail after the prefix and all ten output images are checked. A separate CPU-prepared row order serves as the control without a timed prepass. The dense split is a comparator in the same rotation.

**Required scope.** This test assumes group X is only used to index a contiguous classification prefix, unique 8 × 4 tiles, independent group effects, no intermediate synchronization, and matching format, bounds, offset and count. Only sort the selected keys. Rank needs unique tile codes on the bounded 32 × 32 synthetic domain. A production pass must derive or validate these conditions, including the list range when the dispatch is indirect. It must preserve the original buffer for other consumers. [Ordering driver](rt/scripts/list_order.py).

**Preliminary.** Full permuted grid medians in µs include the prepass and dependency, except in the CPU-prepared and unchanged controls. The bitset stage by itself measured 3.7–3.9 µs here.

| Route | Original | Copy | Ready | Rank | Bitonic | Dense split |
|---|---:|---:|---:|---:|---:|---:|
| [776d MSC](rt/raw/family/order/776d-0-0-msc.csv) | 786.8 | 778.5 | 226.3 | 232.6 | 240.3 | 190.0 |
| [87df direct](rt/raw/family/order/87df-1-1-direct.csv) | 828.0 | 852.0 | 294.1 | 304.8 | 336.4 | 250.0 |
| [84ea MSC](rt/raw/family/order/84ea-0-1-msc.csv) | 810.9 | 796.6 | 222.1 | 246.4 | 264.1 | 151.2 |

The rank prepass saved 14–27% on the 256-key scattered prefixes. Morton source order gave mixed results from −20% to +27%. Some panels were noisy. For instance, a copy-only pass on an already ordered 64-key input appeared 26% faster once. The smaller effects need confirmation on representative distributions.

**Verified fixed-membership control.** [With seed 20261215](rt/scripts/list_targets.py), select 256 or 1,024 tiles, then shuffle individual keys, shuffle chunks of 16 keys, or leave the selected entries in row order. Each subset is identical across those three tests. Check the original and four rank destinations against independent reference lists and all surfaces against the same expected bytes for each subset. The initial and fixed-set experiments together validate 2,470 surface comparisons across 39 panels.

**Preliminary.** For the three full shuffles, ranking into column order reduced GPU time by 66–70% within each panel. Sorting an already ordered 256-key input again cost 3–6% for rows or 9–20% for columns. On the 256-key fully shuffled inputs, ranking to rows saved 19–20%. [776d results](rt/raw/family/order/layouts/776d-0-0-msc.csv) · [87df results](rt/raw/family/order/layouts/87df-1-1-direct.csv) · [84ea results](rt/raw/family/order/layouts/84ea-0-1-msc.csv). No captured classification list establishes that these gains transfer to normal execution.
