"""Audit one compacted Gather scene at a time with a bounded workspace."""
from fc_grid import *
sys.path.insert(0,str(root/'scripts'))
import derived
from contextlib import nullcontext
if __name__=='__main__':
    assert __debug__
    for h in mx.subset(sys.argv[1:]):
        private=mx.fd.family.index(h)%2
        baseline=pg.identity(h,'short',1,private)
        modelref=f'rt/artifacts/family/model/wide-{h[:4]}-short-1-1024'
        with derived.window([modelref]) if derived.PATH.exists() else nullcontext():
            for label in ('trace','plain'):
                records=[]
                build('audit',h)
                archive('audit',h)
                mx.ready('audit',h)
                for b in range(4):
                    name=f'mix-{h[:4]}-{mx.line(b)}-{label}'
                    selected=[data/name,mx.fd.fa/baseline]
                    if derived.PATH.exists():
                        with derived.window([v.relative_to(root) for v in selected]):
                            records+=runner()('audit',h,label,b)
                    else:records+=runner()('audit',h,label,b)
                assert len(records)==40
                save(log/(h+'-'+label+'-verify.csv'),md.format_fields,records,'audit')
