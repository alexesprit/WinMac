"""Run inside air/scripts/py. The direct input is already post-optimization."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'direct/scripts'))
from emit import library,llvm
with llvm.create_context() as ctx:
    with llvm.parse_assembly(sys.stdin.read(),context=ctx) as module:
        module.verify()
        sys.stdout.buffer.write(library(module.as_bitcode(),b'main'))
