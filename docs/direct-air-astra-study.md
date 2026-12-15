# Astra follow-up implementation

The work covers the six items in the [Astra findings](direct-air-astra-findings.md).
The Lighting fix is available to the normal offline exporter. The other
compiler variants, native diagnostics, and guarded MatMul replay have
separate study tools and outputs. The game manifests and benchmark launchers
are independent of these outputs.

| Item | Implementation | Local verification |
|---|---|---|
| Lighting thread ID | Derive X and Y from the linear group-local ID and return Z=0 for the two supported shapes. Use the serialized root layout to distinguish the static sampler table at byte 32 or 40. | 69 original shaders and 46 packed variants now pass LLVM, Metal pipeline creation, bridge reflection, and root argument checks. All 12 earlier two-buffer artifacts reproduced byte for byte. |
| LLVM 23 AIR writer | `llvm_air_writer.py` invokes the pinned Astra `dc44908` `unified/llc` out of process. The explicit mode checks source and AIR synchronization and independently verifies the emitted bitcode with Apple’s tools. | MatMul, Lighting, Resolve, and Gather readback and verification passed. MatMul retained its two fence/rendezvous pairs. |
| Native binding comparisons | `native_bindings.py` adds type-5 slot and word-base records, plus Astra’s bounded G17S indexed-read recognizer. | Reproduced 25 slot and 15 word-base comparisons at identical native text, and matched 681 indexed-read candidate sets. |
| Typed read-only SRV | Astra `158a099` resource analysis in the isolated exporter, with selection in a dedicated-buffer replay fixture. | Generated distinct rooted DXIL and AIR for MatMul. DXC and the strict offline MSC/Direct AIR pipeline pair passed. |
| Per-site barrier scope | Astra `4d68256` effect and CFG proof in the same exporter. Only selected source barriers narrow to shared memory. | Both retained scope-analysis unit tests and the MatMul DXC and pipeline checks passed. |
| Two-way loop hint | Astra `ea63b85` selector and the same conditional-backedge metadata in DXIL and AIR. | The MatMul pair changed at the qualified loop. DXC and both offline pipelines passed. |

The replay guard checks dedicated allocations, descriptor entries, view
formats, offsets and the root table before choosing the optimized pipeline.
Its binding-only mode verified nine optimized and nine fallback decisions
over three layouts and three descriptor slots. It also rejected 99 corrupt
check records without committing a command buffer. The replay guard’s
ownership assumptions apply to the fixture. General in-game admission for
the readers and scope variants still needs a proof of view validity,
immutability, and non-aliasing at the runtime binding boundary. Execution
equivalence for the newly generated libraries remains unmeasured.

## Reproduce

The following commands use the retained shader census, installed converter,
and the Astra snapshot’s artifacts. Keep the output private. The completed
run is under `/private/tmp/winmac-astra-import.421JcJ`.

```sh
cd /Users/alexey/orca/workspaces/WinMac/direct-air-poc
work=$(mktemp -d /private/tmp/winmac-astra-study.XXXXXX)
astra="$PWD/../research/research"
tools="$PWD/tools/metal/direct-air"
probe=/private/tmp/winmac-air-coverage.n7vVL1/probe/smoke
bridge="$PWD/target/metal-direct-air-471/x86_64-unix/winmac_metal.so"
converter="$HOME/WinMac/runtime/wine-cx/lib/external/D3DMetal.framework/Versions/A/Resources/libmetalirconverter.dylib"
export PYTHONPATH="$PWD/target/direct-air-offline/py:$tools"

/usr/bin/python3 -B "$tools/check_lighting.py" \
  target/direct-air-pack-census/coverage.jsonl "$probe" "$bridge" "$converter" "$work/lighting"
python3 -B "$tools/check_native_bindings.py" "$astra/agx/artifacts/memory" "$astra/agx/raw/memory"

/usr/bin/python3 -B "$tools/llvm_air_writer.py" \
  target/direct-air-llvm23/llc "$(xcrun -f metal-opt)" \
  "$astra/direct/artifacts/module/h0-both.ssa" "$work/llvm" --route matrix --explicit-sync

sh "$tools/build-exporter.sh" "$work/compiler" --shared-study
/usr/bin/python3 -B - "$work/matrix.options" <<'PY'
import json, sys
from pathlib import Path
from optimize_workload import options_for_capture
path = Path('/private/tmp/winmac-air-coverage.n7vVL1/validation/results.json')
row = next(r for r in json.loads(path.read_text())['results'] if r['shader'] == 'f8425d3c03df62a0')
Path(sys.argv[1]).write_text(options_for_capture(row['options'][0], {
    'elide_f16_nan_repair': True, 'elide_lds_bounds': True,
}))
PY
/usr/bin/python3 -B "$tools/check_shared_study.py" \
  "$work/compiler/target/release/examples/direct_air_export" \
  "$HOME/WinMac/reports/compiler-next/containers/f8425d3c03df62a0.cdxil" \
  "$work/matrix.options" "$probe" "$bridge" "$converter" "$work/shared" \
  --mode readers --mode scope --mode unroll

python3 -B "$tools/shared-study/build_guard.py" \
  "$astra/replay/artifacts/shapes/bench-study.m" "$work/guard"
printf '%s\n' '2 guarded 0 53 32 32 0 0 -1 1' | \
  WINMAC_STUDY_BINDINGS_ONLY=1 "$work/guard/bench-guard" "$work/fallback.bin"
printf '%s\n' '2 guarded 0 53 32 32 0 0 -1 1' | \
  WINMAC_STUDY_BINDINGS_ONLY=1 SPLIT=1 "$work/guard/bench-guard" "$work/guarded.bin"
```

To restore the pinned writer executable, copy Astra’s completed
`direct/artifacts/llvmstudy/unified/llc` into `target/direct-air-llvm23/llc`.
The front end checks its SHA-256 against the recorded build. The shared
study writes DXIL, SSA, AIR and per-variant reports under its output directory.
It passes each candidate through a temporary single-entry probe manifest,
which is removed after the check.
