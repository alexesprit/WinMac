"""Disassemble the actual retained direct writer bytes including LLVM type suffixes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'direct/scripts'))
from emit import llvm
from container_air import unwrap
with llvm.create_context()as c, llvm.parse_bitcode(unwrap(Path(sys.argv[1]).read_bytes()),context=c) as m:
    m.verify()
    sys.stdout.write(str(m))
