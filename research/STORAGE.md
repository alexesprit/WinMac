# Recovering compacted experiments

The local database [air/raw/storage/derived.sqlite](air/raw/storage/) holds exact bytes of derived replay files and compiler outputs in this worktree. Keep it private. It contains material derived from local shaders. Input caches, original captures, authored fixtures, CSV results, numeric checks, logs and source files remain in their original locations. Regenerable Cargo cache subdirectories and intermediate example object files were discarded. Rebuild a missing Rust dependency with the original experiment build command.

## Recover one run

Run from `research/` with the local Python 3.15 interpreter, or a Python with `compression.zstd`. Use small prefixes to avoid expanding many gigabytes of repeated image planes. The path column from `list` can also be passed back as a single argument.

```sh
python3 scripts/derived.py stats
python3 scripts/derived.py verify
python3 scripts/derived.py list air/artifacts/constant/grid/mix-87df-ii-plain
python3 scripts/derived.py restore air/artifacts/constant/grid/mix-87df-ii-plain/gpu-0-281.bin
```

Restore checks SHA-256, refuses to replace different files and writes only below the study directories. A prior report's link to an absent generated file or an audit missing an input may point into this store. Restore the specific file or experiment directory first. To limit extra space during a read-only audit, a Python driver can use the context manager below. It removes only unchanged copies it just restored. Pre-existing files are left in place.

```python
from scripts.derived import window
from pathlib import Path

with window(['air/artifacts/constant/grid/mix-87df-ii-plain']):
    print(Path('air/artifacts/constant/grid/mix-87df-ii-plain/gpu-0-281.bin').stat().st_size)
```

The store, ledgers and one-time collection scripts are ignored under [air/raw/storage/](air/raw/storage/). A new checkout can regenerate the outputs via the [reproduction guide](REPRODUCE.md) with the required local inputs. Timing samples are retained separately since a rerun would yield new timings.

## 2026-12-15 cleanup measurements

| Observation | Before | After |
|---|---:|---:|
| Study directories, `du -xsk` in KiB | 203,140,552 | 39,079,168 |
| Available filesystem space, `df -k` in KiB | 27,766,632 | 131,008,788 |

The entire worktree then measured 39,139,616 KiB (37.3 GiB). Available space increased by **98.5 GiB** during cleanup. APFS clones share blocks, so the reduction reported by `du` is larger. Other processes can also affect `df`.

Verified 28,495 distinct payloads over 235,352 paths in 6,045,048,832 bytes. The two release ledgers account for 235,321 compacted paths. Ten pilot outputs and 21 active listings remained loose. The [round-trip test](air/raw/storage/recovery-test.log) checked SHA-256 after extracting one file of each of the nine types, repeated the request without replacing the existing files and confirmed the original filesystem state afterward. The earlier interrupted pass stopped on a SQLite read lock. [Final reconciliation](air/raw/storage/combined-ledger.log) accounted for every entry after a sequential restart. See [verification](air/raw/storage/combined-verify.log), [class totals](air/raw/storage/combined-stats.log) and `{before,final}-{du.tsv,df.txt}` in the same directory.

No cleanup of any other worktree, system cache, original game or capture directory was performed.
