"""Use the retained direct writer and LLVM 14 verifier for its own typed ABI."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'direct/scripts'))
from emit import llvm
with llvm.create_context() as c,llvm.parse_assembly(Path(sys.argv[1]).read_text(),context=c)as m:
    m.verify()
    bc=m.as_bitcode()
with llvm.create_context() as c,llvm.parse_bitcode(bc,context=c) as m:
    m.verify()
    sys.stdout.buffer.write(bc)
    sys.stderr.write(str(m))
