"""Poison the single excess input read inferred for the narrow family."""
from matrix_device import *
keys=['current','fp16','six','mxvec','sgblock','mpstep']
def poison():
    s=fixture_host()
    s=once(s,'    NSData *savedB =', '''    check(h==1 && n==3 && k==32 && mode>=60 && mode<=78,@"narrow");
    const uint16_t poison[]={0,0x8000,1,0x7bff,0x7c00,0xfc00,0x7e55,0x7c01,0x4800};
    unsigned stimulus=mode%10;
    check(stimulus<=8,@"stimulus");
    memcpy(B+96+k*n-(stimulus==8),poison+stimulus,2);
    BOOL integer=mode>=70;
    uint32_t *flags=dummy.contents;
    for(int i=0;i<3;i++)flags[slot+i]=(integer?0x80000000u:0u)|2u;
    flags[slot+3]=4;
    NSData *savedB =''')
    return once(s,'h == 1 ? MTLPixelFormatR16Float : MTLPixelFormatRGBA16Float',
        'integer ? MTLPixelFormatR16Uint : MTLPixelFormatR16Float')
def run(task,tag):
    f,exe=host(task,tag,poison())
    out=exe.parent;label=tag+'Check'
    dest=raw/label
    if task=='run'and not (out/'bench-study').exists():shutil.copy2(exe,out/'bench-study')
    assert sha(out/'bench-study')==sha(exe)
    assign(task,out/'bench-study.m',f.read_bytes())
    for k in keys:
        assign(task,out/f'h1-{k}.metallib',lib(1,k,'b3').read_bytes())
    dims=sorted(q for q in workload(task)[0]if q[0]==1)
    probes=[r+s for r in (60,70) for s in range(9)]
    if task=='run'and not (dest/'archive-hashes.json').exists():
        held=view_combo.lock()
        sb.work=out;sb.raw=raw
        sb.run(label,keys,dims,modes=probes)
    meta=json.loads((dest/'manifest.json').read_text())
    assert meta['executable']==sha(exe)and meta['variants']==keys and meta['modes']==probes
    hashes=json.loads((dest/'archive-hashes.json').read_text())
    for k,v in meta['libs'].items():assert sha(out/k)==v and sha(out/(k+'.archive.bin'))==hashes[k]
    values={};table=[]
    with (dest/'outputs.bin').open('rb')as fp:
        for row in rows(dest/'measure.csv'):
            m,k,n,mode=map(int,[row[x]for x in ('m','k','n','mode')])
            assert row['trial']=='-1' and row['reps']=='1' and (1,m,k,n,0)in dims
            assert row['guard']==row['vs_capture']==row['diff']=='0',row
            a,b=fp.read(m*n*2),fp.read(m*n*2)
            assert a==b and len(a)==m*n*2
            key=m,mode%10
            assert values.setdefault(key,a)==a
            diff=error_metrics(a,values[m,0])[0]
            assert (diff>0)==(key[1]==8)
            table.append([row['kernel'],m,int(mode>=70),key[1],diff,m*n,hashlib.sha256(a).hexdigest()])
        assert not fp.read(1)
    assert len(table)==len(dims)*len(keys)*len(probes) and len(values)==len(dims)*9
    save(dest/'sensitivity.csv','path m uint stimulus changes words digest',table,task)
    save(dest/'files.csv','file sha',[[p.name,sha(p)]for p in sorted(dest.iterdir())if p.name!='files.csv'],task)
    for s in (False,True):
        v=[r for r in table if (r[3]==8)==s]
        print(s,len(v),sum(r[4]for r in v),'of',sum(r[5]for r in v))
if __name__=='__main__':
    task,tag=sys.argv[1:];locations(task);run(task,tag)
