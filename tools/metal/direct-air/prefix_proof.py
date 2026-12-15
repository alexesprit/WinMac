"""Run Astra's independent graph proof without importing its write-on-import drivers."""
import argparse
import ast
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

REVISION = "14c8e924a2b241b069607d1868a27c3bd182af76"


class GraphInput:
    # The independent comparison uses literal row indices and does not use slot discovery.
    def lit(self, key):
        kind, op, value = self.d[key]
        if kind != "i32" or op != "int":
            raise ValueError("expected a literal row index")
        return int(value)

    def slots(self):
        return {}


def load_functions(tree, path, names, namespace):
    source = subprocess.check_output(["git", "-C", tree, "show", f"{REVISION}:{path}"], text=True)
    parsed = ast.parse(source, path)
    selected = [node for node in parsed.body if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names]
    if {node.name for node in selected} != set(names):
        raise ValueError(f"unexpected definitions in {path}")
    exec(compile(ast.Module(body=selected, type_ignores=[]), path, "exec"), namespace)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research", type=Path)
    parser.add_argument("study", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Astra's proof requires Python assertions")
    ns = dict(Resolve=GraphInput, Counter=Counter, defaultdict=defaultdict, re=re, hashlib=hashlib)
    load_functions(args.research, "research/rt/scripts/ssa_masks.py", ["GraphSSA"], ns)
    load_functions(args.research, "research/rt/scripts/coeff_scan.py", ["signature", "candidates"], ns)
    load_functions(args.research, "research/msc/scripts/prefix_proof.py",
                   ["key", "literal", "denotation", "prove", "compare"], ns)
    rows = json.loads((args.study/"results.json").read_text())
    results = []
    for row in rows:
        if not row.get("sites") or "direct_air" not in row:
            continue
        directory = args.study/row["shader"]
        a, b = (ns["GraphSSA"](code=(directory/(name+".ssa")).read_text()) for name in ("parent", "prefix"))
        sites = list(ns["candidates"]("ssa", a.code))
        if len(sites) != row["sites"] or list(ns["candidates"]("ssa", b.code)):
            raise ValueError(f"independent site scan disagrees for {row['shader']}")
        unchanged = ns["compare"](a, b, sites)
        results.append(dict(shader=row["shader"], sites=len(sites), unchanged_blocks=unchanged))
    (args.study/"proof.json").write_text(json.dumps(results, indent=2)+"\n")
    print(len(results), "graphs and", sum(r["sites"] for r in results), "prefix sites proved")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
