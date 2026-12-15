"""Add a GPU-uniform range check to the exact pair of MSC MatMul libraries."""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import subprocess
import llvmlite.binding as llvm


IDENTITIES = (
    "e6a79899500e5a90015a4bdadce13ea492864483cca59f9f6237d9c95cd6849a",
    "be0f0af1057fef0211a1087c71edbacd2eac4d7e3f447025c2561f1b063641a8",
)
TYPES = ("<3 x i32>", "<3 x i32>", "i16", "i32", "<3 x i32>",
         "%struct.top_level_global_ab addrspace(2)*", "%struct.res_desc_heap_ab addrspace(2)*",
         "%struct.smp_desc_heap_ab addrspace(2)*")
PARAMS = ((0, (".unpack157166", ".unpack187196", ".unpack217226", ".unpack247256")),
          (1, (".unpack6675",)), (2, (".unpack6876",)), (4, (".unpack1726",)),
          (5, (".unpack1927",)), (6, (".unpack2128",)), (7, (".unpack2329",)))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unpack(data):
    offset, size = struct.unpack_from("<QQ", data, 72)
    wrapper = data[offset:offset+size]
    check = data.index(b"HASH\x20\0", 88, offset) + 6
    if (data[:4] != b"MTLB" or len(wrapper) != size or data[88:92] != b"\1\0\0\0"
            or wrapper[:4] != bytes.fromhex("dec0170b")
            or data[check:check+32] != hashlib.sha256(wrapper).digest()):
        raise ValueError("expected one intact MSC Metal library")
    n, = struct.unpack_from("<I", wrapper, 12)
    return offset, wrapper, check, wrapper[20:20+n]


def pack(original, bc):
    offset, old, check, _ = unpack(original)
    wrapper = old[:12] + struct.pack("<I", len(bc)) + old[16:20] + bc
    wrapper += bytes(-len(wrapper) % 16)
    prefix = bytearray(original[:offset])
    tail = original[offset+len(old):]
    for at, value in ((16, offset+len(wrapper)+len(tail)), (80, len(wrapper)),
                      (prefix.index(b"MDSZ", 88)+6, len(wrapper))):
        struct.pack_into("<Q", prefix, at, value)
    if tail:
        relocation = prefix.index(b"RLST", 88)+6
        if struct.unpack_from("<QQ", prefix, relocation) != (offset+len(old), len(tail)):
            raise ValueError("unexpected MSC relocation table")
        struct.pack_into("<Q", prefix, relocation, offset+len(wrapper))
    prefix[check:check+32] = hashlib.sha256(wrapper).digest()
    if b"UUID" in prefix[88:]:
        uuid = prefix.index(b"UUID", 88)+6
        prefix[uuid:uuid+16] = hashlib.sha256(bc).digest()[:16]
    return bytes(prefix) + wrapper + tail


def bodies(text):
    match = re.search(r"^define void @main\(([^\n]*)\) local_unnamed_addr \{\n(.*?)^\}", text, re.M | re.S)
    if not match or match[1] != ", ".join(f"{ty} %{i}" for i, ty in enumerate(TYPES)):
        raise ValueError("unexpected kernel ABI")
    return match.group(), match[2]


def parameter_loads(body):
    """Recover every use of the single MSC parameter pointer."""
    pointer = "%res_heap..unpack"
    offsets = {pointer: 0}
    loads = {}
    for line in body.splitlines():
        dest, sep, value = line.strip().partition(" = ")
        operands = re.findall(r"%[-\w.]+", value if sep else line)
        uses = offsets.keys() & set(operands)
        if not uses:
            continue
        if len(uses) != 1 or not sep:
            raise ValueError(f"unexpected parameter pointer use: {line}")
        offset = offsets[uses.pop()]
        if value.startswith("bitcast "):
            offsets[dest] = offset
        elif value.startswith("getelementptr i8, "):
            offsets[dest] = offset + int(value.split(", i64 ")[1])
        elif re.fullmatch(r"load i32, i32 addrspace\(1\)\* %\d+, align 4", value):
            loads[dest] = offset
        else:
            raise ValueError(f"unmodeled parameter access: {line}")
    return loads


def insert_guard(parent, optimized):
    p_function, p_body = bodies(parent)
    _, o_body = bodies(optimized)
    expected = {f"%{name}": number*4 for number, names in PARAMS for name in names}
    if parameter_loads(o_body) != expected:
        raise ValueError("optimized parameter loads changed")
    for number, names in PARAMS:
        for name in names:
            # Keep the numeric SSA numbering stable. The four exit loads
            # share word 0, and the other six words each have one definition.
            pat = rf"^  %{re.escape(name)} = load i32, i32 addrspace\(1\)\* %\d+, align 4$"
            o_body, count = re.subn(pat, f"  %{name} = add i32 %p{number}, 0", o_body, flags=re.M)
            if count != 1:
                raise ValueError(f"parameter {number}: missing load {name}")
    parent_decls = {line.split("@", 1)[1].split("(", 1)[0]: line for line in parent.splitlines()
                    if line.startswith("declare ")}
    variant_decls = {line.split("@", 1)[1].split("(", 1)[0]: line for line in optimized.splitlines()
                     if line.startswith("declare ")}
    for name, decl in variant_decls.items():
        if parent_decls.get(name) != decl:
            raise ValueError(f"incompatible declaration {name}")
    p_args = ", ".join(f"{ty} %{i}" for i, ty in enumerate(TYPES))
    args = ", ".join(f"{ty} %arg{i}" for i, ty in enumerate(TYPES))
    params = ", ".join(f"i32 %p{number}" for number, _ in PARAMS)
    # Numeric AIR values keep their original numbering in the two bodies.
    o_function = f"define internal void @optimized({p_args}, {params}) alwaysinline {{\n{o_body}}}"
    p_function_new = f"define internal void @parent({p_args}) alwaysinline {{\n{p_body}}}"
    guarded = f"""define void @main({args}) {{
entry:
  %root_bytes = bitcast {TYPES[5]} %arg5 to i8 addrspace(2)*
  %status_ptr = bitcast {TYPES[5]} %arg5 to i32 addrspace(1)* addrspace(2)*
  %status_slot = load i32 addrspace(1)*, i32 addrspace(1)* addrspace(2)* %status_ptr, align 8
  %heap_bytes = bitcast {TYPES[6]} %arg6 to i8 addrspace(2)*
  %cfg_slot8 = getelementptr i8, i8 addrspace(2)* %heap_bytes, i64 72
  %cfg_slot = bitcast i8 addrspace(2)* %cfg_slot8 to i32 addrspace(1)* addrspace(2)*
  %cfg = load i32 addrspace(1)*, i32 addrspace(1)* addrspace(2)* %cfg_slot, align 8
"""
    for number, _ in PARAMS:
        guarded += f"  %cfg{number} = getelementptr i32, i32 addrspace(1)* %cfg, i64 {number}\n"
        guarded += f"  %p{number} = load i32, i32 addrspace(1)* %cfg{number}, align 4\n"
    guarded += f"""  %m50 = icmp eq i32 %p4, 50
  %m200 = icmp eq i32 %p4, 200
  %m_ok = or i1 %m50, %m200
  %k_ok = icmp eq i32 %p5, 128
  %n32 = icmp eq i32 %p6, 32
  %n128 = icmp eq i32 %p6, 128
  %n_ok = or i1 %n32, %n128
  %segment_ok = icmp eq i32 %p7, 0
  %mk = and i1 %m_ok, %k_ok
  %ns = and i1 %n_ok, %segment_ok
  %dimensions = and i1 %mk, %ns
  %root_words = bitcast i8 addrspace(2)* %root_bytes to i32 addrspace(2)*
  %gxptr = getelementptr i32, i32 addrspace(2)* %root_words, i64 2
  %gyptr = getelementptr i32, i32 addrspace(2)* %root_words, i64 3
  %gx = load i32, i32 addrspace(2)* %gxptr, align 4
  %gy = load i32, i32 addrspace(2)* %gyptr, align 4
  %expected_x = select i1 %m50, i32 1, i32 4
  %expected_y = select i1 %n32, i32 1, i32 2
  %x_ok = icmp eq i32 %gx, %expected_x
  %y_ok = icmp eq i32 %gy, %expected_y
  %grid_ok = and i1 %x_ok, %y_ok
  %eligible = and i1 %dimensions, %grid_ok
  br i1 %eligible, label %ranges, label %use_parent

ranges:
  %a = zext i32 %p1 to i64
  %b = zext i32 %p2 to i64
  %c = zext i32 %p0 to i64
  %m = zext i32 %p4 to i64
  %n = zext i32 %p6 to i64
  %astart = shl i64 %a, 4
  %bstart = shl i64 %b, 4
  %cstart = shl i64 %c, 4
  %abytes = shl i64 %m, 8
  %bbytes = shl i64 %n, 8
  %acs = mul i64 %m, %n
  %cbytes = shl i64 %acs, 1
  %aend = add i64 %astart, %abytes
  %bend = add i64 %bstart, %bbytes
  %cend = add i64 %cstart, %cbytes
  %a_first = icmp ule i64 %aend, %cstart
  %c_first = icmp ule i64 %cend, %astart
  %disjoint = or i1 %a_first, %c_first
  %alenp8 = getelementptr i8, i8 addrspace(2)* %heap_bytes, i64 64
  %blenp8 = getelementptr i8, i8 addrspace(2)* %heap_bytes, i64 16
  %alenp = bitcast i8 addrspace(2)* %alenp8 to i64 addrspace(2)*
  %blenp = bitcast i8 addrspace(2)* %blenp8 to i64 addrspace(2)*
  %alen = load i64, i64 addrspace(2)* %alenp, align 8
  %blen = load i64, i64 addrspace(2)* %blenp, align 8
  %a_bound = icmp ule i64 %aend, %alen
  %b_bound = icmp ule i64 %bend, %blen
  %c_bound = icmp ule i64 %cend, %alen
  %ab_bound = and i1 %a_bound, %b_bound
  %ac_bound = and i1 %ab_bound, %c_bound
  %safe = and i1 %ac_bound, %disjoint
  br i1 %safe, label %use_optimized, label %use_parent

use_optimized:
  call void @optimized({args}, {params})
  %lane = extractelement <3 x i32> %arg0, i32 0
  %row = extractelement <3 x i32> %arg0, i32 1
  %group_x = extractelement <3 x i32> %arg1, i32 0
  %group_y = extractelement <3 x i32> %arg1, i32 1
  %coord1 = or i32 %lane, %row
  %coord2 = or i32 %group_x, %group_y
  %coord = or i32 %coord1, %coord2
  %first = icmp eq i32 %coord, 0
  br i1 %first, label %count, label %return

count:
  store i32 1, i32 addrspace(1)* %status_slot, align 4
  br label %return

use_parent:
  call void @parent({args})
  br label %return

return:
  ret void
}}"""
    # Only the optimized input carries the unroll hint.
    loop = re.search(r"^!(\d+) = distinct !\{!\1, !(\d+)\}\n!\2 = !\{!\"llvm.loop.unroll.count\", i32 2\}$",
                     optimized, re.M)
    if not loop or re.findall(r"!llvm.loop !(\d+)", o_function) != [loop[1]]:
        raise ValueError("expected exactly one two-way loop hint")
    highest = max(map(int, re.findall(r"^!(\d+) =", parent, re.M))) + 1
    o_function = o_function.replace(f"!llvm.loop !{loop[1]}", f"!llvm.loop !{highest}")
    metadata = f'!{highest} = distinct !{{!{highest}, !{highest + 1}}}\n!{highest + 1} = !{{!"llvm.loop.unroll.count", i32 2}}\n'
    return parent.replace(p_function, f"{p_function_new}\n\n{o_function}\n\n{guarded}") + metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("parent", "optimized", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    blobs = [p.read_bytes() for p in (args.parent, args.optimized)]
    if tuple(map(digest, blobs)) != IDENTITIES:
        raise ValueError("unrecognized MSC conversion")
    text = []
    for name, blob in zip(("parent", "optimized"), blobs):
        bitcode = args.out / f"{name}.bc"
        ir = args.out / f"{name}.ll"
        bitcode.write_bytes(unpack(blob)[3])
        subprocess.run(["xcrun", "metal-opt", "-S", bitcode, "-o", ir], check=True)
        text.append(ir.read_text())
    ir = args.out / "guard.ll"
    ir.write_text(insert_guard(*text))
    module = llvm.parse_assembly(ir.read_text())
    module.verify()
    passes = llvm.create_module_pass_manager()
    passes.add_always_inliner_pass()
    passes.run(module)
    module.verify()
    bitcode = args.out / "guard.bc"
    generated = module.as_bitcode()
    if generated[:4] == bytes.fromhex("dec0170b"):
        n, = struct.unpack_from("<I", generated, 12)
        generated = generated[20:20+n]
    bitcode.write_bytes(generated)
    subprocess.run(["xcrun", "metal-opt", "-passes=verify", "-disable-output", bitcode], check=True)
    artifact = args.out / "guard.metallib"
    artifact.write_bytes(pack(blobs[0], bitcode.read_bytes()))
    print(digest(artifact.read_bytes()), artifact)


if __name__ == "__main__":
    main()
