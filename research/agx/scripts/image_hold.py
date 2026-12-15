from image_swap import *
def groups():
    for rank,abi,fmt in itertools.product('123ab','tc','uhi'):
        yield [Test(rank+fmt+abi+'4','w',st,'0123','xyz',True) for st in ('0123','2031','1320')]
def pairs():
    for first,*alt in groups():
        for item in alt:yield first,item
if __name__=='__main__':
    measure('held',itertools.chain.from_iterable(groups()),sys.argv[1],2)
    run(pairs(),'unseen',sys.argv[1]=='run')
