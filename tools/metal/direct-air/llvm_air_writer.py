"""Offline alternate AIR writer using Astra's pinned LLVM 23 synchronization build."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess

from light_air import Light
from rt_air import RT
from ssa import Backend

WRITER_SHA256 = "d285fab922924d7abb453a085ed91f1eff554f02ee1cf2644ece597a308583fa"
SYNC = {"wg.barrier(i32 2, i32 1)": "T", "wg.barrier(i32 0, i32 1)": "W",
        "atomic.fence(i32 7, i32 4, i32 3)": "F"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def render(graph, route, layout):
    return {"rt": lambda: RT(graph, layout), "lighting": lambda: Light(graph, layout),
            "matrix": lambda: Backend(graph, "inline")}[route]().render()


def source_sync(graph):
    constants = {}
    modes = []
    for line in graph.splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[1:3] == ["i32", "int"]:
            constants[fields[0]] = int(fields[3])
        if fields[1:4] == ["void", "call", "dx.op.barrier"]:
            if len(fields) != 6 or constants.get(fields[4]) != 80 or constants.get(fields[5]) not in (9, 11):
                raise ValueError("unrecognized source barrier")
            modes.append({9: "T", 11: "FW"}[constants[fields[5]]])
    return "".join(modes)


def air_sync(ir):
    return "".join(SYNC[call] for call in re.findall(
        r"call void @air\.((?:wg\.barrier|atomic\.fence)\([^)]+\))", ir))


def unwrap(data):
    if len(data) < 92 or data[:4] != b"MTLB" or struct.unpack_from("<Q", data, 16)[0] != len(data):
        raise ValueError("invalid MTLB header")
    offset, size = struct.unpack_from("<2Q", data, 72)
    if data[88:92] != b"\1\0\0\0" or not 92 <= offset <= len(data) - size or size < 24:
        raise ValueError("expected one wrapped bitcode section")
    wrapper = data[offset:offset + size]
    if wrapper[:4] != bytes.fromhex("dec0170b") or wrapper[20:24] != b"BC\xc0\xde":
        raise ValueError("invalid wrapped bitcode")
    content_size = struct.unpack_from("<I", wrapper, 12)[0]
    hash_at = data.index(b"HASH\x20\0", 92, offset) + 6
    if not 4 <= content_size <= size - 20 or data[hash_at:hash_at + 32].hex() != digest(wrapper):
        raise ValueError("corrupt AIR bitcode")
    return wrapper[20:20 + content_size]


def compile_air(llc, apple, graph_file, route, out, explicit):
    if digest(llc.read_bytes()) != WRITER_SHA256:
        raise ValueError("use Astra's pinned unified/llc build")
    out.mkdir()
    graph = graph_file.read_text()
    layout_path = graph_file.with_suffix(".layout")
    layout = layout_path.read_text() if route == "rt" or layout_path.exists() else None
    ir = render(graph, route, layout)
    if "dx.op" in ir:
        raise ValueError("unlowered DXIL operation")
    expected = source_sync(graph)
    if explicit and expected:
        if air_sync(ir) != expected or ir.count(") {\n") != 1:
            raise ValueError("source and emitted synchronization do not match")
        ir = ir.replace(") {\n", f') "winmac.explicit-sync"="{expected}" {{\n', 1)
    (out / "input.ll").write_text(ir)
    local = out / "llc"
    shutil.copy2(llc, local)
    log = out / "compile.log"
    with log.open("w") as stream:
        def run(command):
            subprocess.run(command, cwd=out, stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=120)

        run([local, "-march=air", "-O2", "-filetype=obj", "input.ll", "-o", "output.metallib"])
        lib = (out / "output.metallib").read_bytes()
        (out / "output.bc").write_bytes(unwrap(lib))
        run([apple, "-S", "output.bc", "-o", "typed.ll"])
        run([apple, "-passes=verify", "-disable-output", "output.bc"])
    if explicit:
        if ((expected and "Study explicit synchronization" not in log.read_text())
                or air_sync((out / "typed.ll").read_text()) != expected):
            raise ValueError("the writer did not preserve the explicit synchronization sequence")
    report = dict(graph_sha256=digest(graph.encode()), writer_sha256=WRITER_SHA256, selector=route,
                  metallib_sha256=digest(lib), explicit_sync=explicit, source_sync=expected)
    (out / "verified.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("llc", "apple", "graph", "out"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    parser.add_argument("--route", choices=("rt", "lighting", "matrix"), required=True)
    parser.add_argument("--explicit-sync", action="store_true", help="preserve barriers for trusted, synchronized exporter input")
    args = parser.parse_args()
    print(json.dumps(compile_air(args.llc, args.apple, args.graph, args.route, args.out, args.explicit_sync)))
