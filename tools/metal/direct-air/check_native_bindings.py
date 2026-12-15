"""Audit the native comparison fields against Astra's retained donor objects."""
import argparse
import csv
import json
from pathlib import Path

from device_window import scan
from native_bindings import compare_bindings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("objects", type=Path)
    parser.add_argument("ledgers", type=Path)
    args = parser.parse_args()
    for name, field in (("patched-bindings", "slot"), ("patched-metadata", "base_word")):
        with (args.ledgers / f"{name}.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            paths = [args.objects / f"{row[key]}.obj" for key in ("src", "dst")]
            result = compare_bindings(*paths)
            left, = result["left"]["type5_bindings"]
            right, = result["right"]["type5_bindings"]
            if (not result["text_equal"] or {k for k in left if left[k] != right[k]} != {field}
                    or int(row["changed0"]) == 0 or int(row["changed1"]) == 0):
                raise ValueError(f"binding-only control changed: {row['src']} → {row['dst']}")
        print(f"{len(rows)} retained {field} translations at unchanged native text")
    with (args.ledgers / "grid-decoded.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        main = (args.objects / f"{row['name']}.bin").read_bytes()
        if [list(hit) for hit in scan(main)] != json.loads(row["details"]):
            raise ValueError(f"indexed-read candidate mismatch: {row['name']}")
    print(f"{len(rows)} retained indexed-read candidate sets matched")


if __name__ == "__main__":
    main()
