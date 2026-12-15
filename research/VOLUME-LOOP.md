# Apple loop unrolling in Gather

[Commands](REPRODUCE.md#gather-loop-metadata) · [Image field evidence](IMAGE.md) · [Branch evidence](BRANCHES.md) · [Two-pass comparison](FAMILY.md)

**Verified.** The two loops each contain two 3D image writes in MSC AIR and in direct AIR. [Annotate the backedges](air/scripts/volume.py) with `llvm.loop.unroll.disable` independently. Preserve both exits, the 16,384 safety bound, all arguments, resource accesses and all preceding work. Other controls request a late count of two or eight. Repack and reload the original ABI. The [first attempt](air/raw/volume/pilot.log) tripped a host assertion on a new name. The private host copy admits the new names and requires identical lists.

| Hint | Early 3D sites | Late 3D sites | Early span in bytes | Late span in bytes |
|---|---:|---:|---:|---:|
| Original or reprint | 8 | 8 | 682 | 812 |
| Early off | 2 | 8 | 184 | 812 |
| Late off | 8 | 2 | 682 | 200 |
| Both off | 2 | 2 | 184 | 200 |
| Late ×2 | 8 | 4 | 682 | 404 |
| Late ×8 | 8 | 16 | 682 | 1,628 |

**Verified archive observations.** [215 one-pass bodies from 49 panels](air/raw/volume/loops.csv) fit this relation. Each repeated program, route and hint gave the same main hash, including the reprint control. A span is the distance in bytes from the inner backward branch candidate to its target. It excludes the branch. This supports four copies in the default Apple output after AIR, including on the route that bypasses MSC. The site counts are static. The [field tests](IMAGE.md) provide evidence for locating stores. Arbitrary post-link code remains unobserved.

**Verified outputs, preliminary timing.** The [factor sweep](air/raw/volume/panels.csv) covered 776d and 8bbc in normal and reversed orders. Eight copies of 1,024 workgroups per timed command, one warmup, eight rotated trials. All 500 summarized image comparisons passed including controls. In private storage on fixture 0 the late-only hint improved all eight paired medians by 20–45% within route. Factor two was mixed, eight slower in all eight. Shared storage on fixture 3 showed just 4–12% late-only improvement, with early-only within 2.2%. Those inputs use only the late loop. Storage and fixture both differ between experiments.

**Preliminary.** [20 short-depth comparisons](air/raw/volume/grid.csv) exercise both loops across all seven programs through both routes, including three additional typed inputs. Ten timed commands per build after warmup. Compare within route, one grid per command. All 1,100 surface pairs matched, including the original and writer controls. The median of panel-level paired differences was +2.95% early only, −7.56% late only, −8.28% both and −32.34% [split](INTERVALS.md). The last three improved 15, 15 and 20 of the 20 panels respectively. Individual changes are noisy.

## Controlled counterexample

**Verified.** On 776d keep the shader, private storage, mode 3, total voxel pairs, geometry and input bindings fixed. Vary only three depth controls in buffer 24. All [four distributions](air/raw/volume/depth-events.csv) produce 242,760 voxel pairs. Repeat the same experiment with permuted tiles. Rotate ten times, eight grids per command. [All 800 surface checks](air/raw/volume/depth.csv) passed including controls. Volumes and eight other surfaces are checked on the last batch against the original GPU outputs. The model checks ownership, bounds and interval positions. [The script](air/scripts/volume_family.py) checks stage and wall timestamps and requires strict pipeline archive hits.

**Preliminary paired changes in percent**, ascending tile order. Each cell gives forward / reversed build order. The split includes the scratch clear, both dispatches and their transition.

| Profile | Early voxels | Late off | Both off | Split |
|---|---:|---:|---:|---:|
| base | 0 | −3.9 / −5.5 | −6.4 / −10.6 | −40.9 / −41.1 |
| short | 47,843 | +2.4 / +3.1 | +3.8 / +2.7 | −25.9 / −27.9 |
| mid2 | 108,716 | −8.0 / +5.3 | −4.3 / +5.1 | −27.6 / −23.5 |
| full | 207,624 | +5.2 / +3.3 | +10.1 / +2.6 | −21.6 / −17.5 |

**Preliminary.** [With the fixed permutation](air/raw/volume/depth-delta.csv) all hint effects were within 5.7%. The split saved 82.8–85.3% in that stress case. Row-order results for short prefixes reverse the direction of some of the single-grid comparisons. The private fixture-0 result is insufficient to justify a generic switch. Favor a guarded scheduling experiment on real inputs when available. These synthetic timings give no estimate of a game's frame rate.
