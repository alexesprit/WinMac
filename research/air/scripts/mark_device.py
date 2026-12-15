"""Use the existing strict Metal host. Each diagnostic has its own uninstrumented or observed reference."""
from mark_trace import *
import row_test as rt
def execute(task,stage):
    reference=rows(logmark/f'{stage}-events.csv')
    records=[]
    for r in reference:
        label,tag=r['label'],r['tag']
        for which in ('probe','intact'):
            p=cpu_path(which,tag,label)
            proof=[p.name,1,int(r['rows']),r['digest' if which=='probe' else 'final'],r['aux'],r['cfg']]
            assert proof[-3:]==[sha(p/f) for f in ('ref-290.bin','ref-292.bin','input.cfg')]
            label_key=f'{which}-{tag}-{label}'
            base=rootmark/('strict-'+which)
            if task=='run':base.mkdir(exist_ok=True)
            runs=rt.submit(task,label_key,1,'check',proof,which,{tag:path(which,tag)},logmark,base)
            result,=runs
            assert result[1]==tag
            records.append([which,label,*result])
            print(which,label,tag,result[5],result[8],result[7][:10],flush=True)
    save(logmark/f'{stage}-gpu.csv','which source '+' '.join(pd.replay.typed_device.fields[:14]),records,task)
if __name__=='__main__':execute(sys.argv[1],sys.argv[2])
