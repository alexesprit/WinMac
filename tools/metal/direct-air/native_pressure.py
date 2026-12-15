"""Astra's bounded G17S metadata view and conservative eight-byte uint candidates."""
import argparse
import functools
import json
import re
import struct
from pathlib import Path

from native_compare import read_object


def table(blob, root=0):
    def read(fmt, offset):
        if offset < 0 or offset + struct.calcsize(fmt) > len(blob):
            raise ValueError("metadata reference outside section")
        return struct.unpack_from("<" + fmt, blob, offset)[0]

    start = root + read("I", root)
    vtable = start - read("i", start)
    end = vtable + read("H", vtable)
    size = read("H", vtable + 2)
    if not (0 <= vtable and vtable + 4 <= end <= len(blob) and end % 2 == 0
            and start + size <= len(blob)):
        raise ValueError("invalid metadata table")
    fields = {}
    for index, offset in enumerate(range(vtable + 4, end, 2)):
        offset = read("H", offset)
        if offset:
            if not 4 <= offset < size or start + offset in fields.values():
                raise ValueError("invalid metadata field")
            fields[index] = start + offset
    return fields


def metadata(blob):
    root = table(blob)
    main, side = table(blob, root[0]), table(blob, root[3])

    def number(fields, key):
        if key not in fields:
            return 0
        pos = fields[key]
        if pos + 4 > len(blob) or any(pos < value < pos + 4 for value in fields.values()):
            raise ValueError("invalid metadata number")
        return struct.unpack_from("<I", blob, pos)[0]

    return dict(inferred_registers=number(main, 0), inferred_private_bytes=number(main, 14),
                metadata_threadgroup_bytes=number(main, 28), private_bytes_mirror=number(main, 41),
                threadgroup_dwords_mirror=number(side, 2))


# Astra's frozen calibration from spill_view.py and private_fields.py.
SLOT_BITS = {"write": (4,59,60,7,61,23,19,20,62,35,36), "read": (9,27,28,25,30,31,29,49,62,36,39)}
PATTERNS = {"write": ("230007002680a402", "087a40f800700180", ("2b0207082680a402", "2b0207102680a402")),
            "read": ("248021002207ad02", "107c400004000098", ("248021002607ad02", "248021002207ad02"))}


def word(text):
    return int.from_bytes(bytes.fromhex(text), "little")


@functools.lru_cache(None)
def matcher(kind):
    minimum, wild, exact = PATTERNS[kind]
    base, variable = word(minimum), word(wild)
    mask = sum(1 << bit for bit in SLOT_BITS[kind])
    chars = []
    for byte in range(8):
        shift = byte*8
        fixed = (~(mask | variable) >> shift) & 255
        chars.append(b"[" + b"".join(re.escape(bytes([i])) for i in range(256)
                                      if i & fixed == (base >> shift) & 255) + b"]")
    return re.compile(b"(?=" + b"".join(chars) + b")"), mask, {word(x) & ~mask for x in exact}


def spill_candidates(main, frame):
    results = []
    for kind, bits in SLOT_BITS.items():
        rx, mask, exact = matcher(kind)
        for hit in rx.finditer(main):
            pc = hit.start()
            if pc % 2:
                continue
            value = int.from_bytes(main[pc:pc+8], "little")
            slot = sum(((value >> bit) & 1) << i for i, bit in enumerate(bits))
            results.append(dict(offset=pc, kind=kind, slot=slot, within_frame=slot*4 < frame,
                                exact_context=value & ~mask in exact,
                                last_use_candidate=kind == "read" and bool(value & (1 << 34))))
    return sorted(results, key=lambda x: (x["offset"], x["kind"]))


def inspect(path):
    main, prefix, text, sections, relocations = read_object(path.read_bytes(), path.with_suffix(".bin").read_bytes())
    fields = metadata(sections["__GPU_METADATA,__compute"][0])
    candidates = spill_candidates(main, fields["inferred_private_bytes"])
    count = lambda kind: sum(x["kind"] == kind and x["within_frame"] for x in candidates)
    return dict(fields, main_bytes=len(main), constant_prefix_bytes=len(prefix), text_bytes=len(text),
                text_relocations=len(relocations.get("__TEXT,__text", [])),
                candidate_spill_reads=count("read"), candidate_spill_writes=count("write"),
                out_of_frame=sum(not x["within_frame"] for x in candidates),
                overlaps=sum(b["offset"] < a["offset"]+8 for a,b in zip(candidates, candidates[1:])),
                sites=candidates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("object", type=Path)
    print(json.dumps(inspect(parser.parse_args().object), indent=2))
