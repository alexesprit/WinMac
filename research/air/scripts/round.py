from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'direct/scripts'))
from emit import emit,library,llvm
for mode in ['guard','select','unsafe','uno']:
    rows=[]
    for i in range(4):
        def add(s): rows.append('  '+s.replace('$',str(i)))
        add('%x$ = bitcast i32 %input$ to float')
        add('%h$ = fptrunc float %x$ to half')
        add('%i$ = bitcast half %h$ to i16')
        add('%u$ = zext i16 %i$ to i32')
        add('%abs$ = and i32 %input$, 2147483647')
        add('%nan$ = fcmp uno float %x$, %x$' if mode=='uno' else '%nan$ = icmp ugt i32 %abs$, 2139095040')
        add('%p$ = lshr i32 %input$, 13')
        add('%q$ = and i32 %p$, 511')
        add('%s$ = lshr i32 %input$, 16')
        add('%sign$ = and i32 %s$, 32768')
        add('%payload$ = or i32 %q$, 32256')
        add('%full$ = or i32 %payload$, %sign$')
        add('%m$ = and i32 %u$, 32767')
        add('%r$ = or i32 %m$, %sign$')
        op={'guard':'%r$','select':'%u$','uno':'%u$','unsafe':'%u$'}[mode]
        add('%v$ = select i1 %nan$, i32 %full$, i32 '+op)
        add('store i32 '+('%u$' if mode=='unsafe' else '%v$')+', i32 addrspace(1)* %out$, align 4')
    ll=emit('\n'.join(rows)+'\n')
    m=llvm.parse_assembly(ll);m.verify()
    Path('air/artifacts/'+mode+'.metallib').write_bytes(library(m.as_bitcode()))
    Path('air/artifacts/'+mode+'.ll').write_text(ll)
