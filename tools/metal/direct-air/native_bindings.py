"""Compare observed G17S binding records and bounded indexed-read candidates."""
import argparse
import json
from pathlib import Path
import struct

from device_window import scan
from native_compare import compare, read_object
from native_pressure import table


def u32(data, position):
    if not 0 <= position <= len(data) - 4:
        raise ValueError("metadata value outside section")
    return struct.unpack_from("<I", data, position)[0]


def constant_bindings(data):
    """Read observed type-5 records from the kernel metadata's binding vector."""
    kernel = table(data, table(data)[0])
    field = kernel.get(2)
    if field is None:
        return []
    vector = field + u32(data, field)
    count = u32(data, vector)
    if count > (len(data) - vector - 4) // 4:
        raise ValueError("metadata binding vector outside section")
    records = []
    for index in range(count):
        item = table(data, vector + 4 + 4 * index)
        if item.get(0) is None or data[item[0]] != 5:
            continue
        values = []
        for key in range(1, 5):
            pos = item.get(key)
            if pos is not None and any(pos < other < pos + 4 for other in item.values()):
                raise ValueError("overlapping type-5 metadata fields")
            values.append(0 if pos is None else u32(data, pos))
        slot, words, destination, base_word = values
        records.append(dict(slot=slot, words=words, destination=destination, base_word=base_word))
    return records


def inspect(path):
    main, prefix, _, sections, _ = read_object(path.read_bytes(), path.with_suffix(".bin").read_bytes())
    metadata = sections.get("__GPU_METADATA,__compute")
    if metadata is None:
        raise ValueError("object has no compute metadata")
    return dict(type5_bindings=constant_bindings(metadata[0]),
                indexed_read_candidates={name: [record._asdict() for record in scan(data)]
                                         for name, data in (("main", main), ("prefix", prefix))})


def compare_bindings(left, right):
    a, b = inspect(left), inspect(right)
    result = compare(left, right)
    result.update(type5_bindings_equal=a["type5_bindings"] == b["type5_bindings"], left=a, right=b)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("object", type=Path)
    parser.add_argument("against", type=Path, nargs="?")
    args = parser.parse_args()
    result = compare_bindings(args.object, args.against) if args.against else inspect(args.object)
    print(json.dumps(result, indent=2))
