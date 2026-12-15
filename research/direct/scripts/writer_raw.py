"""Legacy control without the combining, CFG, GVN and DCE steps."""
from writer_case import *
import emit, json
records=[]
task,=sys.argv[1:]
for row in json.loads((raw/'from-ssa.json').read_text()):
    name=row['key']
    ll=out/'from-ssa'/(name+'.ll')
    lib=ll.with_name(name+'-old.metallib')
    assert sha(ll)==row['rendered']
    with emit.llvm.create_context() as ctx:
        with emit.llvm.parse_assembly(ll.read_text(),context=ctx) as m:
            m.verify()
            data=emit.library(m.as_bitcode(),b'main')
    if task=='run':lib.write_bytes(data)
    assert lib.read_bytes()==data
    records.append([name,sha(ll),sha(lib)])
    print(*records[-1])
p=raw/'legacy.json'
if task=='run':p.write_text(json.dumps(records,indent=1))
assert json.loads(p.read_text())==records
