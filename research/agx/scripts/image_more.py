from image_bits import *
import image_cross as cross
def catalog():
    ts=[*tests(),*itertools.chain.from_iterable(series()),*itertools.chain.from_iterable(testcases()),
        *itertools.chain.from_iterable(pairs()),*itertools.chain.from_iterable(arms(t) for t in samples())]
    assert len(set(t.key() for t in ts))==len(ts)==88
    return ts
if __name__=='__main__':
    ts=catalog()
    if sys.argv[1]=='run':cross.run(ts,'more')
    cross.audit(ts,'more')
