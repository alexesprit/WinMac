"""Only sampled values, typed argument buffer contents and documented resource IDs."""
from sampler_output import *
def machine(way):return samples/('report-'+('slot' if way=='slot' else 'indirect'))
def build_host(task):
    records=[]
    for way in ['slot','heap']:
        code=mixed_host('direct',way,True).with_suffix('.m').read_text()
        pos='        unsigned variant = atoi(argv[3]);\n'
        assert code.count(pos)==1
        code=code.replace(pos,pos+(root/'agx/src/report_sampler.inc').read_text())
        pos='        for(int t=0;t<2;t++){'
        src='''        fprintf(stderr,"dynamic %llu\\n",(unsigned long long)sm.gpuResourceID._impl);
        int modes[]={MTLSamplerAddressModeClampToEdge,MTLSamplerAddressModeRepeat,
                     MTLSamplerAddressModeMirrorRepeat,MTLSamplerAddressModeClampToZero};
        for(int k=0;k<8;k++){
            sd.sAddressMode=sd.tAddressMode=sd.rAddressMode=modes[k/2];
            sd.minFilter=sd.magFilter=(k&1)?MTLSamplerMinMagFilterLinear:MTLSamplerMinMagFilterNearest;
            id<MTLSamplerState> same=[device newSamplerStateWithDescriptor:sd];
            check(same!=nil,@"matched",nil);
            [states addObject:same];
            fprintf(stderr,"id %d %llu\\n",k,(unsigned long long)same.gpuResourceID._impl);
        }
'''
        code=code.replace(pos,src+pos+'\n            memset(report.contents,0xcc,report.length);')
        pos='            [encoder setBuffer:output offset:0 atIndex:1];'
        code=code.replace(pos,pos+'\n            [encoder setBuffer:report offset:0 atIndex:5];')
        pos='            fwrite(output.contents,1,output.length,stdout);'
        code=code.replace(pos,pos+'\n            fwrite(report.contents,1,report.length,stdout);')
        exe=machine(way);src=exe.with_suffix('.m')
        if task=='run' and not exe.exists():
            src.write_text(code)
            sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
        assert code==src.read_text()
        records.append([way,sha(src),sha(exe)])
    save(results/'report-host.csv','way source exe',records,task)
def observe(task,key,way,n,mode,lib,arc,tags,ref):
    status,out,log=execute(task,key,[lib,'test',n,arc,mode],results,machine(way))
    assert not status,log[:560]
    assert len(out)==6656
    check(out[:3072]+out[3328:6400],ref,key)
    count=len(tags)+1
    assert out[3072:3328]==out[6400:] and out[6400+count*8:]==b'\xcc'*(256-count*8)
    measured=struct.unpack_from('<'+'Q'*count,out,3072)
    dyn=int(re.search(r'^dynamic (\d+)',log,re.M)[1])
    refs={codes[int(i)]:int(v) for i,v in re.findall(r'^id (\d+) (\d+)',log,re.M)}
    pad=[int(v) for v in re.findall(r'^pad \d+ (\d+)',log,re.M)]
    assert len(pad)==n and len(refs)==8
    expected=[refs[tags[0]],dyn]+[refs[x] for x in tags[1:]]
    return [key,way,n,mode,sha(lib),sha(arc),digest(out),json.dumps(measured),json.dumps(expected),
            int(list(measured)==expected),int(measured[1]==dyn),len(set(pad)),digest(ref)]
columns='key way n mode lib archive output measured host equal dynamic padding pixels'
def survey(task):
    tags=['en','rl'];data=[]
    for way in ['heap','slot']:
        key=case(way,tags)
        lib=samples/(key+'.metallib');arc=lib.with_suffix('.archive')
        _,ref=shader_values(way,tags)
        for mode,n in [('write',0),('load',0),('load',1),('load',5),('load',17),('load',65)]:
            r=observe(task,f'{key}-{mode}-{n}',way,n,mode,lib,arc,tags,ref)
            if task=='run' and not arc.with_suffix('.obj').exists():extract(arc)
            z=pp.info(arc.with_suffix('.obj'))
            data.append([*r,len(z['relocs']),digest(z['main'])])
            print(r[0],*r[7:12],len(z['relocs']),flush=True)
    save(results/'report.csv',columns+' count main',data,task)
if __name__=='__main__':
    task,*steps=sys.argv[1:];assert task in ('run','audit')
    for action in steps:{'build':build_host,'test':survey}[action](task)
