"""Matched EARLY vs LATE cleanup controls. The first path does consume MSC output."""
from light_air import *
from container_air import pack,unwrap
import struct
def clean_msc(name='hair-v2',label='light-msc-clean',passes='icgd'):
    b=(libs/(name+'.metallib')).read_bytes()
    with llvm.create_context() as ctx:
        with llvm.parse_bitcode(unwrap(b),context=ctx) as mod:
            mod.verify()
            pm=llvm.create_module_pass_manager()
            for key in passes:
                {'i':pm.add_instruction_combining_pass,'c':pm.add_cfg_simplification_pass,
                 'g':pm.add_gvn_pass,'d':pm.add_dead_code_elimination_pass}[key]()
            pm.run(mod);mod.verify()
            final=str(mod)
            bc=mod.as_bitcode()
    (d/(label+'-final.ll')).write_text(final)
    bc=bc[20:20+struct.unpack_from('<I',bc,12)[0]]
    blob=pack(b,bc)
    (libs/(label+'.metallib')).write_bytes(blob)
    print(label,len(blob),hashlib.sha256(blob).hexdigest(),final.count('call void @air.wg.barrier'))
if __name__=='__main__':
    for cmd in sys.argv[1:]:
        if cmd=='base':
            compile_air('light-hair-2','-raw',False)
            clean_msc()
        elif cmd=='msc':
            for name,method in [('id',''),('cfg','icd'),('gvn','gd')]:
                clean_msc(label='light-msc-'+name,passes=method)
        else:raise ValueError(cmd)
