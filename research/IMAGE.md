# M5 Pro texture writes and the constant program

**Verified.** Identical archived mains can write different textures. In 90 synthetic pairs a destination permutation changed only the constant program within the text section. Substituting those predicted bytes in the original archive changed GPU execution. Use the complete text and associated relocation records when triaging optimizations. The equivalence test is stronger than a main-only hash and still stops short of a final linked image.

## Scope of the evidence

The [public G17g rule](https://github.com/ADevWithAnIdea/agx-re/blob/c677ff970ca9d5ab98770100e790f8a62c60a2a0/tools/agx-isa-m5/isadb.py#L1444-L1453) identifies an 18-byte store region. Its source discusses constant-program selection. The local file has the same [Git blob](agx/raw/agx-isa.tsv) as that revision. [The first screen](agx/raw/image/screen.csv) applies only the specified signature at even offsets, independent of decoder synchronization. Do not infer instruction totals from consumed bytes.

**Method.** [Generator](agx/scripts/image.py) and [device code](agx/src/image.inc) extend the earlier strict probe. Launch one group of 64. Every lane gets a unique in-bounds coordinate for every tested permutation. Read back each destination, untouched areas and separate saved values. Two seeded inputs after the pilot. Every edit requires no text relocations, a unique source text section and an independently compiled, executed, byte-identical target text. Reload with the original source and fail on archive miss. Only synthetic controls are edited. Checks require equality against CPU and donor and inequality against source.

**Verified.** Of 120 [permutation pairs](agx/raw/image/switch.csv), 30 predicted direct-binding changes affect the main alone. Another 60 predictions affect only the constant program for four packed argument-buffer textures. The [unseen formats](agx/raw/image/unseen.csv) add 18 main and 30 constant hits. All 276 edited dispatches match their expected images. For all 42 remaining direct array and texture-buffer pairs we predicted the main and missed additional changes to the constant program. Those were skipped.

## Destination selector

**Verified under a restricted layout.** [image_view.py](agx/scripts/image_view.py) recognizes a limited family. For the 18-byte direct windows used in the test the selector is `(x[8] & 24) + 4*(x[3] & 1) + 2*(x[8] & 1) + ((x[10] >> 2) & 1)`. The encoder accepts only 0–31. This is the compiler's selector in a densely bound group. A single write to user texture 3 can encode zero. The public labels for bytes 5 and 8 alone are insufficient to follow these permutations.

**Verified.** In the [high-pressure set](agx/raw/image/pressure.csv) the public gate sees 221/336 writes. The wider mask accepts a variant with bit 3 in the leader or bit 7 in byte 7. The [next 32 permutations](agx/raw/image/index-check.csv) exercised 5–32 destinations, 480 redirected locations including 44 and 49 of these variants respectively. All 32 full text predictions and 64 dispatches passed. Changing the selector at these locations changes where data lands. The independent meanings of the two additional bits are open. The [first palette](agx/raw/image/index-pilot.csv) repeated every four destinations and failed the changed-output criterion. The corrected generator prechecks every swapped color.

## Levels and formats

**Verified.** [Twenty-four directed mip changes](agx/raw/image/mip-edits.csv) isolate bits 5–6 of byte 14 for levels 0, 1 and 2. Direct and heap controls have the same three initialized levels per texture, 32² or 32³ at level zero. The only four altered bytes in each text moved the writes to the requested level. All 48 dispatches matched all texels of all levels. An earlier filename collision was corrected and the saved-file audit repeated.

**Verified correlation.** On [472 synthetic kernels](agx/raw/image/cross-programs.csv), the public signature recognizes 2,279 of 2,634 source writes. The extended templates match 2,634, including no hits in ten read-only or buffer-only controls. Within these controls, bit 4 of byte 5 singles out 3D. A clear bit 3 of byte 11 marks 2D array in the remaining set. Ordinary 2D, 1D and texture-buffer writes overlap. Bit 4 of byte 0 separates floating-point and integer families. For floating-point, bit 2 of byte 3 separates float and half. These are source operand families. A texture's channel layout and signedness are not recovered. The remaining controls cover [1–64 uniform vectors](agx/raw/image/uniform.log), [8 vs 24-byte records, explicit mip levels and access qualifiers](agx/raw/image/layout-codes.csv). Neither set reproduced the preliminary 0x81 pattern at byte 9 from the RT screen.

**Verified.** Extracting each original library from its runtime archive and using [the feasibility cross-target driver](agx/scripts/image_cross.py) produced byte-identical complete text in all 472 triples. The two offline objects have subtypes 339 and 355. Only the M5 Pro ran these kernels.

## Rechecking older claims

**Verified.** [453 paired objects](agx/raw/image/text-pairs.csv) from [widening](WIDEN.md) and [LDS](LDS.md) were checked with [the section and relocation audit](agx/scripts/program_pairs.py). All 411 with matching mains have matching prefixes, relocations with resolved external names, GPU metadata and architecture link metadata. Six changed LDS mains also have changed prefixes. Statistics metadata differs even for identical text. The 9a6e original has a 408-byte link section versus 400 in three repackaged variants. No metric is inferred from those fields or from the file size. Nothing here reads final linked bytes from the driver.

[Commands and local paths](REPRODUCE.md#native-image-stores).
