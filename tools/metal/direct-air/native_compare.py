"""Compare archived M5 GPU objects, including constant code and relocation targets."""
import argparse
import hashlib
import json
import struct
from pathlib import Path


def read_object(obj, main):
    if obj[:4] != bytes.fromhex("cffaedfe"):
        raise ValueError("expected a little-endian 64-bit Mach-O object")
    cpu, subtype, kind, count, cmd_bytes = struct.unpack_from("<5I", obj, 4)
    if (cpu, subtype, kind) != (0x01000013, 355, 1) or 32 + cmd_bytes > len(obj):
        raise ValueError("expected an M5 GPU object")
    sections = {}
    targets = {}
    symtab = None
    pos = 32
    for _ in range(count):
        if pos + 8 > 32 + cmd_bytes:
            raise ValueError("missing Mach-O load command")
        typ, size = struct.unpack_from("<II", obj, pos)
        if size < 8 or pos + size > 32 + cmd_bytes:
            raise ValueError("invalid Mach-O load command")
        if typ == 25:
            if size < 72:
                raise ValueError("truncated Mach-O segment")
            n = struct.unpack_from("<I", obj, pos + 64)[0]
            if 72 + 80*n > size:
                raise ValueError("invalid Mach-O section table")
            for i in range(n):
                s = pos + 72 + 80*i
                name, seg, addr, length, offset, align, reloc, nreloc, flags = struct.unpack_from("<16s16s2Q5I", obj, s)
                key = ",".join(x.rstrip(b"\0").decode("ascii") for x in (seg, name))
                if key in sections or offset + length > len(obj) or reloc + 8*nreloc > len(obj):
                    raise ValueError("invalid or duplicate section")
                sections[key] = (obj[offset:offset+length], addr, align, flags)
                targets[key] = (reloc, nreloc)
        if typ == 2:
            if size < 24:
                raise ValueError("truncated Mach-O symbol table command")
            symtab = struct.unpack_from("<4I", obj, pos + 8)
        pos += size
    text = sections["__TEXT,__text"][0]
    if not main or not text.endswith(main):
        raise ValueError("the supplied main is not an exact text suffix")
    keys = list(sections)
    records = {}
    for key, (offset, n) in targets.items():
        section_relocs = []
        for i in range(n):
            pc, encoded = struct.unpack_from("<II", obj, offset + 8*i)
            if pc >= len(sections[key][0]):
                raise ValueError("invalid relocation address")
            index = encoded & 0xFFFFFF
            if encoded & (1 << 27):
                if symtab is None:
                    raise ValueError("external relocation has no symbol table")
                start, count, strings, string_size = symtab
                if index >= count or start + count*16 > len(obj) or strings + string_size > len(obj):
                    raise ValueError("invalid symbol table")
                stridx, ty, sect, desc, value = struct.unpack_from("<IBBHQ", obj, start + index*16)
                if stridx >= string_size or sect > len(keys):
                    raise ValueError("invalid symbol string index")
                end = obj.index(b"\0", strings + stridx, strings + string_size)
                target = (obj[strings+stridx:end].hex(), ty, keys[sect-1] if sect else None, desc, value)
            else:
                if index > len(keys):
                    raise ValueError("invalid local relocation section")
                target = keys[index-1] if index else None
            section_relocs.append((pc, encoded >> 24, target))
        if section_relocs:
            records[key] = section_relocs
    return main, text[:-len(main)], text, sections, records


def compare(left, right):
    a, b = [read_object(path.read_bytes(), path.with_suffix(".bin").read_bytes()) for path in (left, right)]
    def digest(data):
        return hashlib.sha256(data).hexdigest()
    return dict(main_equal=a[0] == b[0], prefix_equal=a[1] == b[1], text_equal=a[2] == b[2],
                prefix_bytes=[len(x[1]) for x in (a,b)], text_sha256=[digest(x[2]) for x in (a,b)],
                sections={k:a[3].get(k) == b[3].get(k) for k in sorted(a[3].keys() | b[3].keys())},
                relocations_equal=a[4] == b[4],
                relocation_counts=[sum(map(len, x[4].values())) for x in (a,b)],
                object_equal=left.read_bytes() == right.read_bytes())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("left", type=Path)
    p.add_argument("right", type=Path)
    args = p.parse_args()
    print(json.dumps(compare(args.left,args.right), indent=2))
