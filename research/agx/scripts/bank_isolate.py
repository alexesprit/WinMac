"""Repeat imported controls with separate allocations for all active arguments."""
from bank_ablate import *
import bank_ablate
def source_disjoint():
    s=source_library()
    j=s.index('    std::vector<U> expected')
    a=s.index('        [e setBuffer:x offset:512')
    b=s.index('        [e setBuffer:out')
    return s[:j]+'''    auto root=[dev newBufferWithBytes:in+128 length:256 options:MTLResourceStorageModeShared];
    check(root!=nil && root!=x,@"independent root");
'''+s[j:a]+'''        [e setBuffer:root offset:0 atIndex:2];
'''+s[b:]
folder=logs/'disjoint'
folder.mkdir(exist_ok=True)
private=dict(vars(bank_time),source_clock=source_disjoint,timer=dest/'disjoint-clock',ts=folder)
for fn in (build_clock,run_panel,measure):
    private[fn.__name__]=FunctionType(fn.__code__,private,argdefs=fn.__defaults__)
isolated_report=FunctionType(report.__code__,dict(vars(bank_ablate),ls=folder))
nums=primary+[248,251,264,384]
if __name__=='__main__':
    task,*ops=sys.argv[1:]
    for op in ops:
        if op=='build':private['build_clock'](task)
        else:
            g=int(op)
            private['measure'](task,'separate',g,nums,variants(0),lib_example)
            isolated_report(task,g,nums,'separate')
