"""Vary the retained early exits. Reuse exact prior inputs and two baseline lowerings."""
from rows_tail import *
schedules={'one':(1,),'two':(1,4),'middle':(3,)}
def build_windows(mode):
    for k,info in model('audit').items():
        for variant,steps in schedules.items():
            key=name(k,variant)
            data,text=optimize((dest/(k+'.metallib')).read_bytes(),'dce,verify',prefix_select(info,steps))
            lib=dest/(key+'.metallib');ir=dest/(key+'.ll')
            if mode=='run':
                lib.write_bytes(data);ir.write_text(text)
            else:assert data==lib.read_bytes() and text==ir.read_text()
            print(key,len(data),text.count(' = select '),text.count(' = load '))
def task_windows(mode,pattern):
    label='windows-'+pattern
    files=[label+'-'+k for k in ['fwd','rev']]
    programs=[name(k,v) for k in ['union','lane'] for v in ['','pred',*schedules]]
    if mode=='gpu':
        for f in files:
            print(f,flush=True)
            sr.run(f,f.endswith('-rev'),4096,12,table_text(pattern),modes=programs)
            host(log/f)
    first=log/files[0];ref=log/('tail-'+pattern+'-fwd')
    for file in ['table.bin']+[f'{x}-{c}.bin' for c in range(12) for x in ['input','cpu']]:
        assert (first/file).read_bytes()==(ref/file).read_bytes()
    group('run' if mode=='gpu' else mode,label,files,12)
if __name__=='__main__':
    if sys.argv[1]=='build':build_windows(sys.argv[2])
    else:
        for pattern in sys.argv[2:]:task_windows(sys.argv[1],pattern)
