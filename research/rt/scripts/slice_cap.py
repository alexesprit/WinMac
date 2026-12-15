"""Post-hoc threshold. Compare on the same sparse and mixed cases as the earlier study."""
from slice_partial import *
def build_cap():
    before=(slice_dir/'union.ll').read_text()
    new,witness=choose(before,'three4')
    assert len(witness)==1
    write(str(slice_dir/'union'),str(slice_dir/'three4'),'verify',new)
if __name__=='__main__':
    if 'build' in sys.argv:build_cap()
    if 'run' in sys.argv:
        run(sys.argv[2],'reverse' in sys.argv,8192,12,counts(4) if 'short' in sys.argv else mixed,
            modes=['union','broadcast','lane','two','three4','four'])
    if 'check' in sys.argv:
        for p in sys.argv[2:]:audit([p+'-fwd',p+'-rev'],'slice-'+p+'.csv')
