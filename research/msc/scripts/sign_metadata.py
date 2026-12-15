"""Track the exact view-table pointer in fixed SSA and matched G17S records."""
from sign_choose import *
import json
def inspect_ir(p,stage):
    ir=p.with_name(p.stem+('-typed.original.ll' if stage=='msc' else '-final.ll'))
    lines=ir.read_text().splitlines()
    body=next(r for r in lines if r.startswith('define void @main('))
    forms={'%root'}
    if stage=='msc':
        (rootid,)=re.findall(r'%struct\.top_level_global_ab addrspace\(2\)\* (%\d+)',body)
        forms={r.split()[0] for r in lines if f'bitcast %struct.top_level_global_ab addrspace(2)* {rootid} to i8 addrspace(2)*' in r}
    else:assert 'i8 addrspace(2)* %root,' in body
    assert forms
    ids=[]
    for i,line in enumerate(lines):
        match=re.fullmatch(r'  (%[\w.]+) = getelementptr (?:inbounds )?i8, i8 addrspace\(2\)\* (%[\w.]+), i64 32',line)
        if not match or match[2] not in forms:continue
        x,y=lines[i+1:i+3]
        ty=x.split(' to ')[-1]
        assert ty in ('i8 addrspace(1)* addrspace(2)*','float addrspace(1)* addrspace(2)*')
        assert x.endswith(' = bitcast i8 addrspace(2)* '+match[1]+' to '+ty)
        assert ' = load '+ty.split(' addrspace(2)')[0]+', '+ty+' '+x.split()[0]+', align 8' in y
        ids.append(i+1)
    return len(ids),';'.join(map(str,ids)),sha(ir)
def check_all(task):
    data=[]
    for h in cohort:
        for stage in compilers:
            for kind in (['base','list','rgba','key'] if h in full else ['base','key']):
                p=asset(h,stage+'-'+kind)
                count,lines,digest=inspect_ir(p,stage)
                info=pg.sections(p)
                b=info['__GPU_METADATA'];f=pg.mf
                entries=[f.entry(b,r)for r in f.records(b)]
                f1=f.meta.decode(b)[1]
                six,=[q for q in entries if q[0]==6]
                rec=[q for q in entries if q[0]==5]
                assert f1==six[2]+six[3]
                assert count==int(kind!='key'),(h,stage,kind,count)
                assert len(rec)==int(stage=='direct' and count!=0)
                if rec:assert rec[0][1:3]==(2,2) and rec[0][-1]==8
                if kind=='base':initial=f1
                assert initial-f1==4*int(kind=='key')
                data.append([h,stage,kind,sha(p),digest,count,lines,len(rec),f1,six[2],six[3],json.dumps(entries)])
                print(h[:4],stage,kind,count,len(rec),f1,flush=True)
    write(gr/'metadata.csv','hash stage selection lib air pointers line type5 f1 count6 start6 records',data,task)
if __name__=='__main__':check_all(sys.argv[1])
