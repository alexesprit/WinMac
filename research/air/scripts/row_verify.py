"""Oracle-only check for dominated sharing and new combined edits. No repeat timings."""
from row_dom import *
from row_test import submit,prepare
def test(task):
    rec=[]
    for which in sources:
        ledger=notes/(which+'-forward');base=out/(which+'-forward')
        if task=='run':
            for p in (ledger,base):p.mkdir(exist_ok=True)
        tags=['control',*cases]
        pool={tag:destination(which,tag) for tag in tags}
        for label in (labels if which=='probe' else ['lit.tag.4','lit.fade.1','lit.fade.6']):
            proof=prepare(task,label,1,which,ledger)
            data=submit(task,label,1,'check',proof,which,pool,ledger,base)
            rec.extend([[which,*r] for r in data])
            print(which,label,proof[-3][:8],flush=True)
    save(notes/'forward-gpu.csv','which '+' '.join(pd.replay.typed_device.fields[:14]),rec,task)
if __name__=='__main__':test(sys.argv[1])
