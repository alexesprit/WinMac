"""Textual precondition tests on copies. Never assemble or dispatch negative cases."""
from place_ir import *
folder=Path(__file__).resolve().parents[2]
def check():
    count={}
    def reject(text,slots,name):
        try:adapt(text,slots)
        except (ValueError,AssertionError):count[name]=count.get(name,0)+1
        else:raise AssertionError(name)
    for k in ('msc','direct'):
        for h in ['8c9910d177e922b6','776d835da5ffa646']:
            p=folder/(('rt/artifacts/'+('series/' if h.startswith('8c99') else '')+h+'.metallib') if k=='msc' else ('direct/artifacts/rt/'+h+'-rt.metallib'))
            t=(direct if k=='direct' else apple)(unwrap(p.read_bytes()),False)
            sig=next(l for l in t.splitlines() if l.startswith('define void @main('))
            par=sig.split('main(')[1].split(') ')[0].split(', ')
            for slot in (0,2):
                line,=[l for l in t.splitlines() if f'!"air.indirect_buffer", !"air.location_index", i32 {slot},' in l]
                num=int(line.split('!{i32 ')[1].split(',')[0])
                arg=par[num]
                for text,name in [(line.replace('air.read','air.read_write'),'write'),
                                  (line.replace('air.indirect_buffer','air.buffer'),'flat'),
                                  (line.replace('address_space", i32 2','address_space", i32 1'),'as1'),
                                  (line.replace('location_index", i32 '+str(slot),'location_index", i32 6'),'slot')]:
                    reject(t.replace(line,text),[slot],name)
                for op,name in [(f'call void @capture({arg})','call'),
                                (f'%test = ptrtoint {arg} to i64','escape'),
                                (f'store i8 0, {arg}','store'),
                                (f'%test = phi i8 addrspace(2)* [ {arg.split()[-1]}, %a ], [ %untracked, %b ]','mixed')]:
                    reject(t.replace(sig,sig+'\n  '+op),[slot],name)
                x,_=adapt(t,[slot])
                assert adapt(x,[slot],1,2)[0]==t
                assert [l for l in x.splitlines() if ' call ' in l]==[l for l in t.splitlines() if ' call ' in l]
                assert [l.split(', ',1)[0] for l in x.splitlines() if ' = load ' in l]==[l.split(', ',1)[0] for l in t.splitlines() if ' = load ' in l]
    assert len(count)==8 and sum(count.values())==64
    return count
if __name__=='__main__':
    p=folder/'air/raw/placement/negative.json'
    counts=check()
    if sys.argv[1]=='run':p.write_text(json.dumps(counts,indent=2))
    assert json.loads(p.read_text())==counts
    print('rejected',sum(counts.values()),'malformed or unsupported uses')
