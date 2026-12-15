# How Metal selects a compute object

**Verified experimentally on this OS and M5 Pro.** The same device archive gave two different answers depending on which API received it. Loading it as an MTLLibrary gave the result in the embedded AIR. Attaching it as an MTLBinaryArchive to a matching compute descriptor selected the stored native result. Explicitly supply the archive and test a known miss when using execution to validate native changes.

**Source motivation.** [WinMac #210](https://github.com/sahib453/WinMac/pull/210) at `d6d57ba6` serializes a device archive and reopens it as a library for FSR 4 Lite. The [local patch](replay/raw/pr-210-shim.json) checks that functions reload. We tested provenance separately, using our existing one-function reduction controls. No FSR workload or game execution. See [Apple's binary archive overview](https://developer.apple.com/documentation/metal/metal-binary-archives) for the supported pipeline workflow.

## Controls

Reuse the [prior experiment](OFFLINE-ARCHIVES.md) where the compiler's 74-byte sum, min and max main bodies differ at offset 46. All three variants now keep the sum archive key and its original AIR. Use an independently compiled min with its own key for misses. Each row uses a **fresh process** to avoid the earlier first-body cache effect. Check the two SIMD groups and all unwritten guard words.

| Source | Bytes | Embedded sum AIR wrappers | URL/data as library alone |
|---|---:|---:|---|
| Flat metallib | 4,924 | 1 | 6/6 sum |
| Runtime device archive | 13,808 | 2 | 18/18 sum |
| Packaged via metal-tt | 8,496 | 1 | 18/18 invalid library |
| Thin native | 3,568 | 0 | 18/18 invalid library |

[Inputs](agx/raw/library/inputs.csv) · [Library-only matrix](agx/raw/library/first.csv). The device file includes two different MTLBs of 4,924 and 4,876 bytes sharing the same 3,552-byte wrapper. The eight successful fresh serializations all recovered the sum main. Setting `MTLPipelineOptionFailOnBinaryArchiveMiss` with an empty list also succeeded for the flat library. This option alone cannot establish provenance.

| Explicit archive list | Observed |
|---|---|
| One matching entry, any format | 108/108 selected that entry |
| Only wrong key | 6/6 strict misses, 6/6 permissive sum |
| Two matching entries with different results | 48/48 selected the first |
| One matching entry among two | 24/24 selected the match in either order |

[Singletons](agx/raw/library/controls.csv) · [Pairs](agx/raw/library/pairs.csv). Pair tests include plain, strict and fresh serialization. Selection order is empirical for these controls. Retain an explicit singleton per experiment.

**Reserialization.** All [24 new files](agx/raw/library/resaved.csv) preserve the first matching compute object byte for byte, including metadata and native text. Eight distinct archive hashes still contain two sum AIR wrappers. [Independent reloads](agx/raw/library/reopen.csv) from URL or data give 16/16 sum as library only, 16/16 selected min or max when attached to the original flat library and 16/16 min or max when used for both roles. This rules out inferring execution from library names, file hits or wrapper contents. It leaves the linked device bytes unresolved. The [sampler experiments](SAMPLERS.md) show why the archived text by itself can also be insufficient.

## Reproduce

From `research/` after the [TT controls](REPRODUCE.md#offline-native-cohort-and-strict-hits), run `bash agx/scripts/library_audit.sh audit selection` on retained files. Substitute `run` on a clean device tree. The drivers [create the library](agx/scripts/library_path.py), [choose archives](agx/scripts/library_priority.py) and [verify reopened objects](agx/scripts/library_reopen.py). Their [output area](agx/raw/library/) includes the full command, status, stdout, error logs and hashes, with [device files](agx/artifacts/library/) kept local.
