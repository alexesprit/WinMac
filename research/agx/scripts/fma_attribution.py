"""Check the localized FMA map against all saved compiler outputs and basis replays."""
from fma_replay import *
from collections import Counter
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def offsets():
    b=path('same').read_bytes()
    pos=[]
    for i in range(64):
        n=path(f'add{i:02}').read_bytes()
        j,=diffs(b,n)
        assert len(n)==len(b) and b[j]^n[j]==16
        m=path(f'mul{i:02}').read_bytes()
        assert b[j] in (129,193,131)
        assert m[j+4:j+6]==b'\x02\x00'
        if b[j]==131:
            assert len(m)==len(b) and diffs(b,m)==[j+4] and (m[j+4]^b[j+4])==2
        else:
            assert (len(m)-len(b),m[j]-b[j])==(2,1)
            assert b[j-4:j]==m[j-4:j] and b[j+1:j+4]==m[j+1:j+4]
        pos.append(j)
    assert len(set(pos))==64
    for tag,_,sites in [('addall','add',range(64)),*groups()]:
        changed=bytearray(b)
        for i in sites:changed[pos[i]]^=16
        saved=trial/(tag+'.metallib.archive.bin')
        assert saved.read_bytes()==changed,tag
    return pos
def site(pair,row,col):
    return (pair&1)+2*(col&3)+8*(row&3)+32*((pair>>1)&1)
def members(tag):
    if tag.endswith('all'):return set(range(64))
    for n,_,k in groups():
        if tag==n:return set(k)
    return {int(tag[-2:])}
def value(k):return 3076. if k=='ties' else 1.
def predicted(template,mode,chosen,pair):
    data=bytearray(template['expected'])
    start,_,_,_,m,k,n,_=struct.unpack_from('<8I',template['constants'])
    changed=Counter()
    for row in range(m):
        for col in range(n):
            index=site(pair,row,col)
            if index in chosen:
                at=2*(start*8+row*n+col)
                assert struct.unpack_from('<e',data,at)[0]==value(mode)
                struct.pack_into('<e',data,at,3074. if mode=='ties' else -1.)
                changed[index]+=1
    return data,changed
def validate(directory,matrices,items,pairset,log):
    count=0
    with log.open('w',buffering=1) as f:
        w=csv.writer(f);w.writerow('label kind pair elements expected_changes match archive'.split())
        for label,mode in items:
            manifest=json.loads((directory/label/'manifest.json').read_text())
            assert manifest['tool']==digest(replay/'tool/target/frame-replay')
            assert manifest['direct']==digest(root/'direct/artifacts/gemm.metallib')
            for tag in ['same',label]:
                assert manifest['libs'][tag]==digest(work/(tag+'.metallib'))
            for pair in pairset:
                stem=f'layout-{mode}-{pair}'
                frame=plistlib.loads((matrices/(stem+'.wmf2')).read_bytes())
                folder=directory/label/stem
                expect,hits=predicted(frame,mode,members(label),pair)
                for other in ['dxil','reference','direct']:
                    assert (folder/(other+'.bin')).read_bytes()==frame['expected'],(label,pair,other)
                got=(folder/'candidate.bin').read_bytes()
                assert expect==got,(label,pair,sum(x!=y for x,y in zip(expect,got)))
                report=json.loads((folder/'report.json').read_text())
                assert report['match']==(not hits)
                assert all(row['diff']['guards_intact'] for row in report['runs'].values())
                assert report['runs']['candidate']['diff']['changed']==sum(hits.values())
                assert {row['diff']['nonfinite'] for row in report['runs'].values()}=={0}
                w.writerow([label,mode,pair,report['M']*report['N'],sum(hits.values()),report['match'],digest(trial/(label+'.metallib.archive.bin'))])
                count+=1
    print('whole replay checks',count)
def recover():
    tally=Counter()
    for pair in range(4):
        probes=[memoryview((dest/f'code{j}'/f'layout-odd-{pair}'/'candidate.bin').read_bytes()).cast('H')[56:-8] for j in range(6)]
        for ix,v in enumerate(zip(*probes)):
            assert set(v)<={0x3c00,0xbc00}
            i=sum((u>>15)<<j for j,u in enumerate(v))
            assert i==site(pair,ix//64,ix%64)
            tally[i]+=1
    assert len(tally)==64 and set(tally.values())=={256}
    return tally
def main():
    counts=recover()
    pos=offsets()
    b=path('same').read_bytes()
    ir=list(identify(original()))
    with (raw/'fma-site-map.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow('site air_result air_cast k_pair row_mod4 col_mod4 anchor addend_sign_offset byte population'.split())
        for i,j in enumerate(pos):
            v=ir[i][0].splitlines()
            pair=(i&1)+2*(i>>5)
            row=(i>>3)&3;col=(i>>1)&3
            assert site(pair,row,col)==i
            w.writerow([i,v[0].split()[0],v[1].split()[0],pair,row,col,j-4,j,f'{b[j]:02x}',counts[i]])
    validate(dest,trial,targets(),range(4),raw/'fma-site-replay.csv')
    print('64 distinct sites and 8 exact full-body reconstructions')
if __name__=='__main__':main()
