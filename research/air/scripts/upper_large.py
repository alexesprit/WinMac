"""Use the same archives with four times the lanes and enough independent input."""
import upper_time as small
from upper_time import *
def expanded():
    s=timed_source()
    assert s.count('65536')==3
    return s.replace('65536','262144')
def join(mode,groups,panels,sizes):
    assert 512<groups<=3072
    env=dict(vars(small),timer=out/'larger',timed_source=expanded)
    for fn in (small.driver,small.measure):env[fn.__name__]=FunctionType(fn.__code__,env)
    env['driver'](mode)
    for c in sizes:
        for g in panels:
            assert c<=512 and 64*(c+groups)<=262144
            env['measure'](mode,c,g,groups)
if __name__=='__main__':join(sys.argv[1],int(sys.argv[2]),sys.argv[3].split(','),list(map(int,sys.argv[4:])))
