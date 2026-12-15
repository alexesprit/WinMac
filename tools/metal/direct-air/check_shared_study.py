"""Compare isolated shared compiler passes with matched offline MSC and AIR probes."""
import argparse
from pathlib import Path
import re
import subprocess

from gather_evidence import digest
from pack_census import lower, probe, write_json
from study_environment import offline_environment

MODES = {"control": {}, "readers": {"STUDY_READERS": "disjoint"},
         "scope": {"STUDY_SCOPE": "disjoint"}, "unroll": {"STUDY_TILE": "2"},
         "combined": {"STUDY_READERS": "disjoint", "STUDY_SCOPE": "disjoint", "STUDY_TILE": "2"}}
GUARDED = ("readers", "scope", "combined")


def export(args, case, mode, env):
    case.mkdir()
    graph = case / "shader.ssa"
    options = dict(STUDY_READERS="off", STUDY_SCOPE="off", STUDY_TILE="off")
    options.update(MODES[mode])
    result = subprocess.run([args.exporter, args.source, args.options], capture_output=True, text=True, timeout=120,
                            env=dict(env, **options, STUDY_SSA=str(graph)))
    (case / "export.log").write_text(result.stdout + result.stderr)
    result.check_returncode()
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("exporter", "source", "options", "probe", "bridge", "converter", "out"):
        parser.add_argument(arg, type=lambda path: Path(path).resolve())
    parser.add_argument("--selector", choices=("rt", "lighting", "matrix"), default="matrix")
    parser.add_argument("--mode", choices=tuple(MODES)[1:], action="append", required=True)
    args = parser.parse_args()
    if len(args.mode) != len(set(args.mode)):
        parser.error("repeatable --mode values must be distinct")
    args.out.mkdir()
    env = offline_environment(args.converter)
    original = subprocess.check_output([args.exporter, "--hash", args.source], env=env, text=True, timeout=30).strip()
    if not re.fullmatch(r"[\da-f]{64}", original):
        raise ValueError("invalid source identity")
    results = []
    for mode in ["control", *args.mode]:
        case = args.out / mode
        graph = export(args, case, mode, env)
        ref = graph.with_suffix(".dxil")
        layout = graph.with_suffix(".layout").read_text()
        root = graph.with_suffix(".root").read_bytes()
        text = graph.read_text()
        threads = list(map(int, text.splitlines()[0].split()[1:4]))
        row = dict(id=original, family="SharedStudy", threads=threads, rooted_dxil=digest(ref))
        if mode == "control":
            control = (row["rooted_dxil"], layout, root, threads)
        if (layout, root, threads) != control[1:]:
            raise ValueError(f"{mode} changed root ABI or dispatch geometry")
        attempt, artifact = lower(text, layout, args.selector, case)
        if artifact:
            attempt["metal_pipeline"], attempt["bridge_abi"] = probe(args, env, row, ref, artifact,
                                                                      args.selector, case)
        if mode in ("unroll", "combined"):
            changed = row["rooted_dxil"] != control[0]
            if changed != bool(re.search(r"^loop-unroll b\d+ 2$", text, re.M)):
                raise ValueError("DXIL and AIR disagree on the selected loop")
        results.append(dict(row, mode=mode, changed=row["rooted_dxil"] != control[0],
                            fixture_binding_guard_required=mode in GUARDED, **attempt))
        write_json(args.out / "results.json", results)
        print(mode, results[-1]["changed"], attempt.get("bridge_abi", attempt.get("llvm")), flush=True)
    return int(any(row.get("bridge_abi", {}).get("status") != "passed" for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
