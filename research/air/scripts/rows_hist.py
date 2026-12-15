"""Instrument the original independent host traversal to check exact executed counts."""
from rows_check import *
import subprocess as sp
def compile_host():
    path=dest/'visits.ll';cc=dest/'visits.cpp'
    src=(sm.slice_dir/'one.ll').read_text()
    def insert(key,line):
        nonlocal src
        assert src.count(key)==1
        i=src.index('  '+key)
        src=src[:i]+'  '+line+'\n'+src[i:]
    insert('%slice53688 =','call void @count(i32 %.unpack1102911038)')
    insert('%slice53833 =','call void @step(i32 %slice53832, i32 %slice53751)')
    path.write_text(src+'\ndeclare void @count(i32)\ndeclare void @step(i32,i32)\n')
    src=(top/'rt/src/slice_cpu.cpp').read_text()
    src=src.replace('void hit(unsigned',r'''uint64_t entries[256],steps[256],tail[256];
void count(Word raw) { ++entries[raw>>24]; }
void step(Word n,Word idx) {
    assert(n<256 && idx>0 && idx<n);
    ++steps[n];
    if(idx>=8) ++tail[n];
}
void hit(unsigned''')
    src=src[:src.index('        FILE* out=')]+r'''        auto saved=load(path+"cpu-"+id+".bin");
        assert(outputs==saved);
        uint64_t total=0;
        for(unsigned n=0;n<256;++n){
            total+=steps[n];
            assert(steps[n]==entries[n]*(n>1?n-1:0));
            assert(tail[n]==entries[n]*(n>8?n-8:0));
            if(entries[n]) std::printf("%u,%u,%llu,%llu,%llu\n",c,n,
                (unsigned long long)entries[n],(unsigned long long)steps[n],(unsigned long long)tail[n]);
            entries[n]=steps[n]=tail[n]=0;
        }
        assert(total==hits[5]);
    }
}
'''
    cc.write_text(src)
    sp.run(['xcrun','clang++','-std=c++17','-O2','-ffp-contract=off',cc,path,'-o',dest/'visits'],check=True)
def histogram(mode,tag):
    path=log/(tag+'-counts.csv')
    if mode=='run':
        with path.open('w') as f:
            f.write('case,count,entries,steps,tail\n');f.flush()
            sp.run([dest/'visits',log/tag],check=True,stdout=f)
    elif mode=='recheck':
        assert path.read_text().split('\n',1)[1]==sp.check_output([dest/'visits',log/tag],text=True)
    data=rows(path)
    def total(field,c=None):return sum(int(q[field]) for q in data if c is None or int(q['case'])==c)
    for q in rows(log/tag/'cpu-calls.csv'):assert int(q['nested'])==total('steps',int(q['case']))
    counts=sorted(set(int(q['count']) for q in data))
    print(tag,counts if len(counts)<20 else [counts[0],counts[-1]],len(counts),total('entries'),total('steps'),total('tail'))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode in ['run','recheck']:compile_host()
    for tag in sys.argv[2:] or ['probe16-probe','tail-edge-probe']+[s+'-fwd' for s in ['sweep4','sweep16','sweep64','tail-single','tail-all8','tail-r9','tail-r64']]:
        histogram(mode,tag)
