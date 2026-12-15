"""Run one CPU-admitted Resolve fixture through the four compiler configurations."""
import argparse
import json
import os
import shutil
import struct
import subprocess
from pathlib import Path

from gather_evidence import digest

FIXTURES = {
    "width": ("8c9910d177e922b6", "u32", "water/device.mm",
              "646795b5bb52a8315980008b2ac70d9beab8e20e41d7bebe19d57dd84cdc65d0"),
    "fp16-width": ("230256e20bfd61ab", "dual-u32", "siblings/device8.mm",
                   "b90e3d5d0a4528a9712577b9987b6beaae58f94aa5e2a9f3653f5457f1fb4594"),
}


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"fixture source differs at {old}")
    return text.replace(old, new)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("research", type=Path)
    p.add_argument("pairs", type=Path)
    p.add_argument("validation", type=Path)
    p.add_argument("out", type=lambda path: Path(path).resolve())
    p.add_argument("--fixture", choices=FIXTURES, default="width")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    rt = args.research / "rt"
    shader, key, host_path, host_hash = FIXTURES[args.fixture]
    fixture = rt / "raw/siblings" / f"run-{shader[:4]}-{key}-1-probe"
    cpu = rt / "raw/siblings" / f"{shader[:4]}-{key}-1-stock"
    proof = json.loads((fixture / "run.json").read_text())
    host = rt / "artifacts" / host_path
    if proof["key"] != key or proof["n"] != 1 or digest(host) != host_hash:
        raise ValueError("unexpected saved Resolve fixture")
    names = (fixture/"msc-stock.metallib", fixture/"direct-stock.metallib", cpu/"input.cfg",
             *(cpu/f"ref-{slot}.bin" for slot in (290, 292, 294)),
             rt/"artifacts/siblings"/f"{shader}.slots", host.parent/"typed_inputs.hpp")
    input_hashes = {Path(path).name: sha for path, sha in proof["inputs"].items()}
    for file in names:
        if digest(file) != input_hashes[file.name]:
            raise ValueError(f"saved fixture identity differs: {file}")
        shutil.copyfile(file, args.out/file.name)
    types = rt / "artifacts/resolve/resolve_types.hpp"
    if digest(types) != "43d1f8b714d3bd4b4e3f24a04031ddaf2045a1d15408005897eae80e66b7c48d":
        raise ValueError("saved Resolve types differ")
    shutil.copyfile(types, args.out/types.name)

    results = json.loads(args.pairs.read_text())["results"]
    row, = (r for r in results if r["shader"] == shader)
    label = Path(row["case"]).name
    log = (args.validation/f"{label}.direct.log").read_text()
    if f"direct-air selected shader={shader} handle=" not in log or not row["dxil_changed"]:
        raise ValueError("the optimized fixture did not pass the live bridge pipeline gate")
    files = list((args.validation/"msc-ir"/label).glob("*/ir/*.ir"))
    (air,) = files
    cache = air.read_bytes()
    magic, entry_bytes, json_bytes, lib_bytes = struct.unpack_from("<4I", cache)
    begin = 16+entry_bytes+json_bytes
    if magic != 0x564D4952 or begin+lib_bytes != len(cache) or cache[begin:begin+4] != b"MTLB":
        raise ValueError("unexpected runtime converter cache record")
    (args.out/"msc-optimized.metallib").write_bytes(cache[begin:])
    if digest(Path(row["artifact"])) != row["row"]["metallib"]:
        raise ValueError("optimized Direct AIR artifact digest differs")
    shutil.copyfile(row["artifact"], args.out/"direct-optimized.metallib")

    text = host.read_text()
    text = replace(text, '#include "../../replay/src/archive.h"\n', '')
    text = replace(text, "        studyArchive(dev,d,path);\n", "")
    text = replace(text, "MTLPipelineOptionFailOnBinaryArchiveMiss", "MTLPipelineOptionNone")
    text = replace(text, '    printf("trial,position,index,us\\n");fflush(stdout);\n', '')
    text = replace(text, '        printf("%u,%u,%u,%.6f\\n",trial,j,i,1e6*(cmd.GPUEndTime-cmd.GPUStartTime));fflush(stdout);\n', '')
    code = args.out / "device.mm"
    code.write_text(text)
    exe = args.out / "check-resolve"
    subprocess.run(["xcrun", "clang++", "-std=c++17", "-O2", "-fobjc-arc", "-framework", "Foundation",
                    "-framework", "Metal", code, "-o", exe], check=True)
    products = ("msc-stock", "direct-stock", "msc-optimized", "direct-optimized")
    # The retained CPU admission is for one group. With zero repeats the
    # fixture dispatches each backend once and writes the outputs for checking.
    with (args.out/"compare.log").open("w") as trace:
        subprocess.run([exe, args.out, args.out/f"{shader}.slots", "7", "1", "0",
                        *(args.out/f"{name}.metallib" for name in products)],
                       env=dict(os.environ, DEEP_CFG=str(args.out/"input.cfg")),
                       check=True, stdout=trace, stderr=trace, timeout=60)
    for index, name in enumerate(products):
        for slot in (290, 292, 294):
            if (args.out/f"gpu-{index}-{slot}.bin").read_bytes() != (args.out/f"ref-{slot}.bin").read_bytes():
                raise ValueError(f"{name}: slot {slot} differs from CPU reference bytes")
    print("A/B/C/D matched all 393,216 CPU reference bytes per configuration on the Resolve fixture")


if __name__ == "__main__":
    main()
