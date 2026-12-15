"""Use Apple's command-line diagnostics on the earlier standalone synthetic kernels."""
from cohort import *
from corpus import extract
opts={'isel':['-print-after-isel'],'pm':['-translator-plugin-debug-pass-managers=all'],
      'passes':['-debug-pass=Arguments'],'stats':['-stats'],'ir':['-print-after-all']}
def compiler(src,script,target,flags,log,*,minimum='26.6',sdk='27.0',arch='g17s',timeout=120):
    cmd=['metal-nt','-platform_version','macos',minimum,sdk,'-arch','applegpu_'+arch,'-j','1',*flags,'-N',script,src,'-o',target]
    with log.open('w') as stream:
        job=sp.run(cmd,stdout=stream,stderr=stream,timeout=timeout)
    with log.with_suffix('.json').open('w') as f:
        json.dump(dict(cmd=list(map(str,cmd)),input=sha(src),script=sha(script),status=job.returncode),f,indent=2)
    return job.returncode
def diagnostic(mode):
    data=[]
    for name,values in opts.items():
        out=d/(name+'.gpu');log=w/(name+'.log')
        if mode=='run' and not log.with_suffix('.json').exists():
            result=compiler(a/'cross/rsum.metallib',a/'cross/rsum.mtlp-json',out,[f for v in values for f in ['-mllvm',v]],log)
            if not result:extract(out)
        meta=json.loads(log.with_suffix('.json').read_text())
        eq=not meta['status'] and sha(out.with_suffix('.bin'))==sha(a/'cross/rsum-g17s.bin')
        bits=log.read_bytes()
        print(name,meta['status'],eq,len(bits),bits[:100])
        data.append([name,meta['status'],int(eq),len(bits),bits.count(b'IR Dump'),bits.count(b'Machine code'),sha(log)])
    save(w/'diagnostics.csv','setting return_code unchanged_main bytes dumps machine sha',data,mode)
if __name__=='__main__':diagnostic(sys.argv[1])
