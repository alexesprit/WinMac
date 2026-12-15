"""Order adjacent compute encoders by snapshotting a shared working result."""
import meta_clock as c
from meta_clock import *
def ordered():
    source=timing_src()
    source=source.replace('        auto desc=', '''        auto clear=[cmd blitCommandEncoder];
        [clear fillBuffer:out[runs] range:NSMakeRange(0,out[runs].length) value:0xcc];
        [clear endEncoding];
        auto desc=''')
    source=source.replace('out[step<0?runs:step]','out[runs]')
    source=source.replace('        [e endEncoding];','''        [e endEncoding];
        if(step>=0){
            auto blit=[cmd blitCommandEncoder];
            [blit copyFromBuffer:out[runs] sourceOffset:0 toBuffer:out[step] destinationOffset:0 size:out[runs].length];
            [blit endEncoding];
        }''')
    assert source.count('copyFromBuffer:')==1 and source.count('fillBuffer:')==1
    return source
def install():
    c.timer=c.m/'ordered'
    c.raw=c.n/'ordered';c.raw.mkdir(exist_ok=True)
    c.timing_src=ordered
def run(argv):
    install()
    if argv[0]=='build':c.build()
    elif argv[0]=='compile':c.compile_trials('run',argv[1])
    else:
        mode,kind,g=argv
        c.compile_trials('audit',kind)
        c.measure(mode,kind,int(g))
if __name__=='__main__':run(sys.argv[1:])
