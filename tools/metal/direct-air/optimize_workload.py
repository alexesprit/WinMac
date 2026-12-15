"""Recompile exact capture matches with the shared WinMac compiler profile."""
import argparse
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from emit import library, llvm
from gather_evidence import digest, sha
from light_air import Light
from rt_air import RT

# The runtime uses these environment switches in shader_cache::runtime_options.
# Both mask passes also require the live binding contract and stay off here.
OPTIONS = {
    "texture_width_waterfall": "WINMAC_TEXTURE_WIDTH_WATERFALL",
    "guarded_texture_waterfall": "WINMAC_GUARDED_TEXTURE_WATERFALL",
    "reuse_wave64_ballots": "WINMAC_WAVE64_BALLOT_REUSE",
    "color_wave64_scratch": "WINMAC_WAVE64_SCRATCH_COLORING",
    "elide_lds_bounds": "WINMAC_LDS_BOUNDS_ELISION",
    "elide_f16_nan_repair": "WINMAC_F16_NAN_REPAIR_ELISION",
    "native_f16_rne": "WINMAC_NATIVE_F16_RNE",
    "local_mask_traversal": "WINMAC_LOCAL_MASK_TRAVERSAL",
    "nested_first_lane_traversal": "WINMAC_NESTED_FIRST_LANE_TRAVERSAL",
}

def options_for_capture(text, changes):
    if not text.startswith("Options { ") or not text.endswith(" }"):
        raise ValueError("invalid captured options")
    fields = dict(field.split(": ", 1) for field in text[10:-2].split(", "))
    fields.update({key: str(value).lower() for key, value in changes.items()})
    return "Options { " + ", ".join(f"{key}: {value}" for key, value in fields.items()) + " }\n"


def export(exporter, source, options, stem):
    config = stem.with_suffix(".options")
    config.write_text(options)
    result = subprocess.run([exporter, source, config], capture_output=True, text=True, timeout=120,
                            env={**os.environ, "STUDY_SSA": str(stem)})
    stem.with_suffix(".log").write_text(result.stdout + result.stderr)
    return result.returncode == 0


def emit_air(graph, binding, family):
    emitter = Light(graph, binding) if family == "Lighting" else RT(graph, binding)
    ir = emitter.render()
    if "dx.op" in ir:
        raise ValueError("unlowered DXIL operation")
    # Match the pass sequence used for the stock RT and Lighting AIR products.
    with llvm.create_context() as ctx, llvm.parse_assembly(ir, context=ctx) as module:
        module.verify()
        passes = llvm.create_module_pass_manager()
        passes.add_instruction_combining_pass()
        passes.add_cfg_simplification_pass()
        passes.add_gvn_pass()
        passes.add_dead_code_elimination_pass()
        passes.run(module)
        module.verify()
        return library(module.as_bitcode(), b"main"), str(module)


def compile_pair(row, stock, changes, exporter, out):
    shader = row["shader"]
    case = out / f"{shader}-{row['rooted_dxil'][:12]}"
    case.mkdir()
    source = Path(row["source"])
    a, c = case / "stock.ssa", case / "optimized.ssa"
    record = dict(shader=shader, family=stock["family"], original_blake3=row["original_blake3"],
                  stock_dxil=row["rooted_dxil"], dispatch_slots=row["dispatch"]+row["indirect_slots"],
                  gpu_ms=row["gpu_ms"], source=str(source), case=str(case))
    reference = subprocess.check_output([exporter, "--hash", source], text=True).strip()
    if reference != row["original_blake3"]:
        raise ValueError(f"{shader}: original changed")
    for text in row["options"]:
        export(exporter, source, options_for_capture(text, dict.fromkeys(OPTIONS, False)), a)
        if a.with_suffix(".dxil").exists() and digest(a.with_suffix(".dxil")) == row["rooted_dxil"]:
            break
    else:
        return dict(record, status="stock DXIL did not match capture")
    if not export(exporter, source, options_for_capture(text, changes), c):
        detail = c.with_suffix(".log").read_text()[-600:]
        return dict(record, status="optimized graph export failed", detail=detail)
    dxil = c.with_suffix(".dxil")
    optimized_key = digest(dxil)
    record.update(optimized_dxil=optimized_key, optimized_graph=digest(c),
                  dxil_changed=row["rooted_dxil"] != optimized_key, optimized_reference=str(dxil))
    layout = c.with_suffix(".layout")
    graph = c.read_text()
    if c.with_suffix(".root").read_bytes() != a.with_suffix(".root").read_bytes() or layout.read_bytes() != a.with_suffix(".layout").read_bytes():
        return dict(record, status="root binding ABI changed")
    if list(map(int, graph.splitlines()[0].split()[1:4])) != stock["threads"]:
        return dict(record, status="dispatch geometry changed")
    try:
        blob, ir = emit_air(graph, layout.read_text(), stock["family"])
    except (AssertionError, IndexError, KeyError, RuntimeError, ValueError) as error:
        return dict(record, status="AIR emission failed", detail=str(error))
    digest_air = sha(blob)
    if record["dxil_changed"] and digest_air == stock["metallib"]:
        # Equal generated code is possible. Still keep it separate under the
        # optimized key and record it as an independent emission.
        record["same_air_after_optimization"] = True
    artifact = case / f"{digest_air}.metallib"
    artifact.write_bytes(blob)
    c.with_suffix(".ll").write_text(ir)
    return dict(record, status="offline compiled", artifact=str(artifact),
                row=dict(stock, metallib=digest_air, validated=not record["dxil_changed"]
                         and stock["validated"] and digest_air == stock["metallib"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("eligibility", type=Path)
    p.add_argument("stock_manifest", type=Path)
    p.add_argument("exporter", type=lambda path: Path(path).resolve())
    p.add_argument("out", type=lambda path: Path(path).resolve())
    p.add_argument("--shader", action="append", help="limit the compiler check to one or more shader IDs")
    p.add_argument("--jobs", type=int, default=2)
    args = p.parse_args()
    changes = {key: os.environ.get(switch) == "1" for key, switch in OPTIONS.items()}
    off = {"native_f16_rne", "local_mask_traversal", "nested_first_lane_traversal"}
    expected = {key: key not in off for key in OPTIONS}
    if changes != expected:
        p.error("run with tools/macos/compiler-profile.sh direct-air")
    args.out.mkdir(parents=True, exist_ok=False)
    stock = json.loads(args.stock_manifest.read_text())["pipelines"]
    report = json.loads(args.eligibility.read_text())
    cases = {}
    for row in report["pipelines"]:
        if row["eligibility"] in ("validated", "experimental") and (not args.shader or row["shader"] in args.shader):
            cases.setdefault(f"{row['original_blake3']}:{row['rooted_dxil']}", row)
    def compile_item(item):
        key, row = item
        result = compile_pair(row, stock[key], changes, args.exporter, args.out)
        print(row["shader"], result["status"], "changed" if result.get("dxil_changed") else "", flush=True)
        return result

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(compile_item, cases.items()))
    (args.out / "optimized.json").write_text(json.dumps(dict(options=changes, results=results), indent=2) + "\n")


if __name__ == "__main__":
    main()
