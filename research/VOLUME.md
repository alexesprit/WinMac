# Gather volume writes, order and physical layout

[Reproduce](REPRODUCE.md#gather-volume-stores) · [Complete cases](rt/scripts/column_cases.txt) · [Full program results](rt/raw/flow/full.csv) · [Prior bindings](WHOLE-GATHER.md)

**Verified on synthetic inputs.** Complete 776d and 8bbc programs agree with their earlier MSC outputs, including the Gather fixture where CPU and GPU exponential rounding diverge. 20 panels, 90 build runs, ten saved textures per build, eight timed samples each after discarding trial zero. Each sample divides an eight-dispatch batch by eight. [Audit](rt/scripts/column_suite.py) checks the enclosing clocks, trial order, native controls and saved surfaces. All eight copies are checked against each other at readback. Resident series have separate snapshots after timing. In isolated series the snapshots come from the last timed batch of each build. No captured inputs or renderer involved.

## Why test this loop

**Verified host observations.** [Counting masks](rt/scripts/gather_flow.py) in the WinMac graph interpreter leaves every original lane and step total unchanged on twelve fixtures. Each dispatch has 1,024 groups of 32. [Block 221](rt/raw/flow/blocks.csv) executes 69,632 group visits, 242,760 lane visits and two volume writes per active lane. That is a mean of 3.49 active lanes out of 32. Across all six modes the block supplies 139,264 of 162,816 to 213,762 modeled texture operations when each operation counts once per visiting group. Those figures weight no memory or arithmetic latencies. They do not measure hardware utilization or prove the compiler's schedule.

**Source and fixture constraints.** The interval starts below 68. A separate loop counter returns early after 16,384 trips. On the checked inputs the final write loop starts at zero. Each output column belongs to a single lane. The [first experiment](rt/scripts/column.py) preserves the original nonzero case and specializes the zero case with one or four copies. On mode 0 original → four copies took 116→164 µs and 126→166 in reverse order. A single copied body was also slower. Reassembling without editing reproduces both native controls.

**Verified negative.** A [cooperative version](rt/scripts/column_share.py) rejoins three paths before the loop. A full ballot of 32 valid lanes admits the fast path. Each writer must start at zero. Otherwise use the original per-lane loop. For each set bit in the writer ballot, shuffle two coordinates, six colors and the threshold, then distribute depth indices 0–31, 32–63 and 64–67 over the group. This changes the order and ownership of stores. Only the checked, independent bindings are eligible. The forced failed-ballot control matched in both tested cases. In the original 86 × 43 × 72 layout, MSC mode 0 rose from 127 to 1,031 µs and mode 3 from 337 to 1,379. Direct showed comparable regressions. Improved modeled lane participation did not pay off.

## Same code, different addresses

**Verified.** [Pad the volumes](rt/scripts/column_axes.py) to 86 × 43 × 86 and reset both, then leave XYZ untouched or write ZYX. Restore the layout after timing. [Strided byte tests](rt/scripts/column_physical.py) verify all physical images including 14 guard layers. The two permutations require different consumer conventions. An additional [uniform switch](rt/scripts/column_toggle.py) in root word zero, unused by these kernels, selects coordinates inside one compiled main. Each comparison below has identical library and archived main hashes for the two layouts.

**Preliminary GPU µs.** [Separate compute commands](rt/src/column_command.inc), private volumes, wall-time bounds and rotated order. No timing of layout conversion or rendering.

| Program and synthetic mode | Ordinary XYZ | Ordinary ZYX | Cooperative XYZ | Cooperative ZYX |
|---|---:|---:|---:|---:|
| 776d MSC 0 | 138.6 | 129.9 | 1,365.1 | 227.3 |
| 776d MSC 3 | 334.0 | 180.8 | 1,360.8 | 217.9 |
| 8bbc direct 3 | 332.9 | 174.6 | 1,344.1 | 217.7 |

[A fixed-layout pair](rt/raw/flow/axis-iso0-m3/scores.csv) gave 323→179 µs on ordinary writes with shared storage and [328→179 with private storage](rt/raw/flow/axis-iso1-m3/scores.csv). The large effect survives changing storage mode and remains present at identical native code. The experiment cannot distinguish caches, compression and memory scheduling. Timing ratios are specific to these textures and settings.

## Original shader, original texture shape

**Verified.** [Only the input list changes](rt/scripts/column_order.py). The graph uses group X only to select a tile. The full shader was compiled once for each path with identical original bytes. Positions below refer to the 32 × 32 tile grid. The block order walks 4 × 8 tiles at a time, Morton interleaves Y then X bits, and scattered uses (677g + 19) mod 1024. All five permutations contain every original entry once. The test keeps all 32 lanes together.

| 776d mode and volume storage | Row | Morton | Column | Block | Scattered |
|---|---:|---:|---:|---:|---:|
| 0 shared | 136.6 | 237.4 | 304.6 | 206.6 | 1,208.1 |
| 0 private reversed | 156.2 | 218.1 | 297.8 | 240.8 | 1,205.6 |
| 3 shared | 331.5 | 260.3 | 328.6 | 318.3 | 1,285.3 |
| 3 private reversed | 321.8 | 268.4 | 323.2 | 347.0 | 1,282.3 |

**Preliminary.** Preserving spatial proximity matters more here than a preference for any one tiling. Sorting or producing a new tile list is not timed. The real classification order is unknown. The current data do not justify reordering arbitrary dispatches, changing shader interfaces or adding an unconditional compiler pass.
