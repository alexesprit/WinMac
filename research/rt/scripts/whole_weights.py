"""Check whether 1 − exp2 is sensitive to the device approximation in this kernel."""
from whole_trace import *
keys=[15163,15185,15174,15211,15213,15215,15218,15233,15247,15230,15259,15269,15307,15317,15360,15381,15409,15412,15430]
def override(raw,p):
    assert all(p.at[f'v{k}']=='b201' and p.d[f'v{k}'][0]=='float' for k in keys)
    # Reuse the side-table base but change addresses to [iteration][value][lane].
    text=instrument(raw,p,set())
    idx=text.index('b201:\n')
    lines=text.splitlines();out=[];done=False
    for line in lines:
        out.append(line)
        if (m:=re.match(r'^  %v(\d+) = ',line)) and int(m[1]) in keys:
            k=int(m[1])
            if not done:
                out+=['  %wt.step = and i32 %v2105, 63',f'  %wt.offset = mul i32 %wt.step, {32*32}',
                      '  %wt.base = getelementptr i32, i32 addrspace(1)* %trace.start, i32 %wt.offset']
                done=True
            out+=[f'  %wt.bits{k} = bitcast float %v{k} to i32',
                  f'  %wt.dst{k} = getelementptr i32, i32 addrspace(1)* %wt.base, i32 {32*keys.index(k)}',
                  f'  store i32 %wt.bits{k}, i32 addrspace(1)* %wt.dst{k}, align 4']
    return '\n'.join(out)+'\n'
def cpu():
    text=(a/'probe.cpp').read_text()
    text=text.replace('static W regs','static U weights[64][32][32];\nstatic W regs')
    actions='\n'.join(f'case {k}:weights[n][{i}][lane]=U(regs[{k}][lane]);break;' for i,k in enumerate(keys))
    text=text.replace('++invocations;', '''++invocations;
                unsigned n=regs[2105][lane];assert(n<64);
                switch(ops[ip].k){'''+actions+'}')
    text=text.replace('    for(grp=0;', '    memset(weights,0xba,sizeof weights);\n    for(grp=0;')
    text=text.replace('    fclose(trace);','''    fclose(trace);
    trace=fopen((std::string(argv[5])+"/weight.bin").c_str(),"wb");assert(trace);
    assert(fwrite(weights,sizeof(weights),1,trace)==1);fclose(trace);''')
    (a/'wc.cpp').write_text(text)
    sp.run(['xcrun','clang++','-std=c++17','-O2','-ffp-contract=off','-I',root/'rt/src',a/'wc.cpp','-o',a/'wc'],check=True)
def region(blob,x,y):
    return b''.join(blob[16*(j*256+(x&~7)):16*(j*256+(x&~7)+8)] for j in range(y&~3,(y&~3)+4))
def audit_weights(tag):
    with (r/(tag+'-values.csv')).open('w') as out:
        w=csv.writer(out);w.writerow('mode step lane target key cpu gpu fcpu fgpu'.split())
        for mode,x,y in probes:
            path=r/tag/str(mode)
            h,z=(memoryview((path/f).read_bytes()).cast('I') for f in ('weight.bin','observed.bin'))
            n='active-776d-'+str(mode)
            for suffix,src in [('ref-287.bin',a/n),('gpu-0-287.bin',r/n)]:
                left=region((path/suffix).read_bytes(),x,y);right=region((src/suffix).read_bytes(),x,y)
                assert len(left)==512 and left==right,(tag,mode,suffix,'probe changes outputs')
            lane=8*(y%4)+x%8
            same=diff=high=0;hits=Counter()
            for step in range(64):
                for l in range(32):
                    j=step*1024+l
                    assert (h[j]==0xbabababa)==(z[j]==0xbabababa)
                    if h[j]==0xbabababa:continue
                    hits[l]+=1
                    for i,k in enumerate(keys):
                        idx=j+i*32
                        m,d=h[idx],z[idx]
                        w.writerow([mode,step,l,int(l==lane),k,m,d,bits(m),bits(d)])
                        if i in (3,4,5) and h[idx-96]==z[idx-96]:
                            same+=1;diff+=m!=d;high=max(high,abs(int(d)-int(m)))
            print(mode,'trips',hits[lane],max(hits.values()),'matched exp2 inputs',same,'outputs differ',diff,'max delta',high)
if __name__=='__main__':
    if 'build' in sys.argv:cpu();probe('weights',{'v'+str(k) for k in keys},override)
    if 'run' in sys.argv:run_trace('weights','wc')
    if 'audit' in sys.argv:audit_weights('weights')
