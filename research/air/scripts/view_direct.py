"""Private LLVM 14 round trip for post-cleanup directly emitted AIR."""
import sys,struct,re
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'direct/scripts'))
from emit import llvm,library
from container_air import unwrap
def clean(s):
    return re.sub(r'(?m)[ ]*; (?:ModuleID|preds) = .*$','',s).strip()
def main(task,original,retained,modified,result):
    # Instantiate the working direct backend's pass registrations without
    # applying InstCombine/GVN to the experiment or control.
    registry=llvm.create_module_pass_manager()
    registry.add_instruction_combining_pass()
    registry.add_cfg_simplification_pass()
    registry.add_gvn_pass()
    lib=original.read_bytes()
    with llvm.create_context() as ctx,llvm.parse_bitcode(unwrap(lib),context=ctx) as base:
        base.verify()
        assert clean(str(base))==clean(retained.read_text())
    with llvm.create_context() as ctx,llvm.parse_assembly(modified.read_text(),context=ctx) as module:
        module.verify()
        passes=llvm.create_module_pass_manager()
        passes.add_cfg_simplification_pass()
        passes.add_dead_code_elimination_pass()
        passes.run(module)
        module.verify()
        new=library(module.as_bitcode(),b'main')
        out=result.with_suffix('.ll')
        if task=='run' and not result.exists():
            out.write_text(str(module))
            result.write_bytes(new)
        assert result.read_bytes()==new and out.read_text()==str(module)
if __name__=='__main__':
    main(sys.argv[1],*map(Path,sys.argv[2:]))
