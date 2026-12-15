"""Move a sampler base by adding verified live texture-buffer accesses."""
from select_icb import *
import base_parse as bp
opcode={'sample':0,'compare':1,'gather':2}
def base_of(z):
    q=bp.view(z['__GPU_METADATA'])
    return {idx:2*pos for kind,idx,pos,flag in q if kind==5 and idx>=42}
def side_driver(task,op,via,mode):
    orig=driver(op,via) if mode=='slots' else alt_driver(task,op,0,True)
    exe=lab/('side-'+orig.name)
    src=exe.with_suffix('.m')
    x=orig.with_suffix('.m').read_text()
    before='        for(int t=0;t<2;t++){'
    assert x.count(before)==1
    x=x.replace(before,(root/'agx/src/selector_side.inc').read_text()+'\n'+before+'''
            for(int k=0;k<64;k++)((uint32_t*)extra.contents)[k]=513+2*k+128*t;''')
    a='            [encoder setComputePipelineState:state];'
    x=x.replace(a,a+'\n            [encoder setTexture:extraView atIndex:1];')
    q='            fwrite(output.contents,1,output.length,stdout);'
    x=x.replace(q,'            memcpy((char*)output.contents+17*256,extra.contents,256);\n'+q)
    assert 'memcpy((char*)output' in x and '[encoder setTexture:extraView' in x
    if task=='run' and not exe.exists():
        src.write_text(x)
        sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Foundation','-framework','Metal',src,'-o',exe],check=True)
    assert src.read_text()==x
    return exe
def side_code(op,via,mode,access,order):
    x=msl(op,via,order,sorted(set(order)))
    if mode=='arg':
        assert via==1
        parms=''.join(f',sampler s{k} [[sampler({k})]]' for k in sorted(set(order)))
        assert parms in x
        x=x.replace('struct Entry','struct Filter {sampler s;};\nstruct Entry')
        x=x.replace(parms,',constant Filter *lookup [[buffer(4)]]')
        for k in sorted(set(order)):x=x.replace(f'(s{k},',f'(lookup[{k}].s,')
    y=bytearray(model(op,order))
    if access in ['read','write']:
        extra='    out[1024u+i]=float(extra.read(i).x);' if access=='read' else '    extra.write(uint4(1111u+i),i);'
        x=x.replace(') {\n',',texture_buffer<uint,access::'+access+'> extra [[texture(1)]]) {\n'+extra+'\n')
    for t in range(2):
        for k in range(64):
            init=513+2*k+128*t
            if access=='read':struct.pack_into('<f',y,(18*t+16)*256+4*k,init)
            struct.pack_into('<I',y,(18*t+17)*256+4*k,1111+k if access=='write' else init)
    return x,bytes(y)
def positions():
    for op in types0:
        for via,mode in [(0,'slots'),(1,'slots'),(1,'arg')]:
            for access in ['none','read','write']:
                for mask in ([0,15] if mode=='slots' else [0]):
                    yield op,via,mode,access,mask
def label_for(op,via,mode,access,mask):
    return f'pos-{op}-{via}-{mode}-{access}-{mask}'
def measure_position(task):
    data=[]
    for op,via,mode,access,mask in positions():
        key=label_for(op,via,mode,access,mask)
        exe=side_driver(task,op,via,mode)
        x,y=side_code(op,via,mode,access,[k^mask for k in range(16)])
        r=run_case(task,key,x,y,exe)
        z=pp.info(lab/(key+'.obj'));b=z['main']
        bases=base_of(z)
        p=bases[48 if mode=='slots' else 47]
        pred=p+opcode[op]
        hits=[(k,b[k:k+8].hex()) for k in range(0,len(b)-7,2) if b[k]&15==15 and b[k+2]&15==2 and b[k+1]==pred]
        print(key,bases,pred,len(hits),flush=True)
        data.append([op,via,mode,access,mask,sha(exe.with_suffix('.m')),sha(exe),*r,json.dumps(bases),pred,json.dumps(hits)])
    save(logs/'position.csv','op via mode access mask src exe '+heading+' bases predicted hits',data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    measure_position(task)
