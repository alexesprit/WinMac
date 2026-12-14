from deltas import *
# Bound output and duration: older disassemblers can lose alignment.
tools=str(a/"tools")
outputs=base/"raw/decoder-copy"
outputs.mkdir(exist_ok=True)
for name in ['rsum','rsh7','steps2','ffma','hfma','rvote4','loop1']:
    code=dest/(name+'.bin')
    mesa=tools+'/m5-study-mesa/src/asahi/isa'
    for tag,cmd in [
        ('m5',[tools+'/m5-agx-decoder/agxisa.py','tokenize',raw(name).hex()]),
        ('applegpu',[tools+'/m5-study-applegpu/disassemble.py',code]),
        ('mesa',[mesa+'/test/disasm.py',code]),
        ('profiler',['-c','from metal_profiler.extract import disassemble;import sys;print(disassemble(open(sys.argv[1],"rb").read()))',code])]:
        try:
            p=sp.run([sys.executable,'-u',*cmd],env=dict(os.environ,PYTHONPATH=mesa+':'+tools+'/m5-study-profiler'),stdout=sp.PIPE,stderr=sp.STDOUT,timeout=1)
            data=p.stdout
        except sp.TimeoutExpired as e:data=b'timeout\n'+(e.stdout or b'')
        (outputs/(name+'.'+tag)).write_bytes(data[:8192])
