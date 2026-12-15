"""Negative fixtures and initial host pilots. Never submit the invalid case."""
from family_cpu import *
def main(mode):
    build('audit',True);build('audit')
    for h in family:
        more=bool(layout(h)[1])
        for case in ['base','short']:
            q=observe(h,case,0,1,mode,False,True)
            assert bool(q)!=more
            if more:
                log=(rm/casekey(h,case,0,1)/'cpu.log').read_text()
                assert 'texture-bounds (0 0 197)' in log
        assert observe(h,'short',0,33,mode,False)
        for bit in range(1+int(more)):
            q=observe(h,'short',bit,1024,mode)
            assert len(q[0])==3570 and q[1]['extra']==150436*bit
        if more:
            q=observe(h,'short',1,2,mode,False)
            assert q and q[1]['extra']==284
            assert observe(h,'short',0x3f800000,2,mode,False) is None
            name='wide-'+casekey(h,'short',0x3f800000,2)
            log=(rm/name/'cpu.log').read_text()
            assert 'texture-bounds (0 0 215)' in log and 'raw-range (116 109328 1)' in log
if __name__=='__main__':main(sys.argv[1])
