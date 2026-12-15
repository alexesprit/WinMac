"""Recreate only two legal differences in opaque-to-typed pointer reconstruction."""
from attr_pointer import *
def retag(s,word,duplicate):
    s=name(s).replace('studyN','oldN')
    assert '%studyPtr' not in s
    slot='i8 addrspace(1)* addrspace(2)*'
    ptr='i8 addrspace(1)*'
    new='i32 addrspace(1)*'
    loads=set();views={};nbyte=nword=natomic=0
    result=[]
    for line in s.splitlines():
        if line.startswith('  %'):
            dst,body=line.strip().split(' = ',1)
            if body.startswith('load '+ptr+', '+slot+' '):
                loads.add(dst)
            if word:line=line.replace(slot,new+' addrspace(2)*')
            if word and dst in loads:
                line=line.replace('load '+ptr+',','load '+new+',')
            if body.startswith('getelementptr i8, '+ptr+' '):
                val=body.split(', ')[1].split(' ')[-1]
                assert val in loads
                if word:
                    copy=f'%studyPtrB{nbyte}'
                    result.append(f'  {copy} = bitcast {new} {val} to {ptr}')
                    line=line.replace(' '+val+',',' '+copy+',')
                nbyte+=1
            if body.startswith('bitcast '+ptr+' ') and body.endswith(' to '+new):
                views[dst]=body
                if duplicate:continue
            if body.startswith('getelementptr i32, '+new+' '):
                val=body.split(', ')[1].split(' ')[-1]
                assert val in views
                if duplicate:
                    copy=f'%studyPtrW{nword}'
                    result.append(f'  {copy} = {views[val]}')
                    line=line.replace(' '+val+',',' '+copy+',')
                nword+=1
            if body.startswith('call i32 @air.atomic.global.'):
                val=re.search(r'\(i32 addrspace\(1\)\* (%\w+),',body)[1]
                assert val in views
                if duplicate:
                    copy=f'%studyPtrA{natomic}'
                    result.append(f'  {copy} = {views[val]}')
                    line=line.replace(' '+val+',',' '+copy+',')
                natomic+=1
        result.append(line)
    assert len(views)==nbyte
    return style('\n'.join(result)+'\n'),[len(loads),nbyte,nword,natomic]
def view_panel(task):
    data=[];stats=[]
    for key in ('resolve','sibling','gather','hair'):
        l=path(key,'unnamed-meta')
        r=path(key,'neither')
        s=read(l);t=read(r)
        canon=opaque(l)[0]
        assert canon==opaque(r)[0]
        for tag,w,d in [('words',1,0),('duplicate',0,1),('both',1,1)]:
            z,nums=retag(s,w,d)
            arm='view-'+tag
            record=generate(task,key,arm,l,z,attrs(s))
            generated=path(key,arm)
            chosen,n=opaque(generated)
            assert canon==chosen
            data.append(record)
            stats.append([key,arm,*nums,n,sha_bytes(chosen.encode())])
            print(*stats[-1][:-1],flush=True)
        for arm,p,src in [('reprint',r,l),('swap',l,r),('back',r,r)]:
            # Pair unaltered BC under the other container and use a printed control.
            dst=path(key,'view-'+arm)
            bc=assemble(t) if arm=='reprint' else unwrap(p.read_bytes())
            content=pack(src.read_bytes(),bc)
            if task=='run' and not dst.exists():dst.write_bytes(content)
            assert dst.read_bytes()==content and read(dst)==(s if arm=='swap' else t)
            data.append([key,dst.stem,sha(p),sha(dst),sha_bytes(bc),0,0,0,sum(calls(s).values())])
    u.save(logs/'map.csv','key variant source lib bc attrs fmf nowrap_exact calls',data,task)
    u.save(logs/'view-stats.csv','key variant pointers byte_geps word_geps atomics ptr_casts opaque',stats,task)
if __name__=='__main__':view_panel(sys.argv[1])
