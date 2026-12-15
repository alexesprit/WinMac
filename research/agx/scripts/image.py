"""Isolate write, read, address and color in 64-lane synthetic programs."""
from image_scan import *
from corpus import extract,a
import struct,itertools,subprocess as sp,random
from typing import NamedTuple
def build():
    code=(a/'study/probe.m').read_text()
    code=code[:code.index('static void validate')]+code[code.index('int main('):code.index('        id<MTLBuffer> input')]
    code=code.replace('        options.preprocessorMacros','        options.mathMode=MTLMathModeSafe;\n        options.preprocessorMacros')
    code=code.replace('unsigned variant = atoi(argv[3]);','unsigned variant = 0;')
    (d/'runner.m').write_text(code+(base/'src/image.inc').read_text())
    sp.run(['xcrun','clang','-fobjc-arc','-O2','-framework','Metal','-framework','Foundation',d/'runner.m','-o',d/'runner'],check=True)
class Test(NamedTuple):
    shape:str
    kind:str='w'
    textures:str='0'
    colors:str='0'
    order:str='xyz'
    hold:bool=False
    def key(self):
        return '-'.join([self.shape,self.kind,self.textures,self.colors,self.order,str(int(self.hold))])
    def stem(self,suffix):
        return d/(self.key()+'.'+suffix)
    def body(self):
        return self.stem('bin').read_bytes()
    def slots(self):
        return int(self.shape[4:].split('@')[0] or '4')
    def source(self):
        dim,fmt,abi,_=self.shape[:4]
        desc={'2':'2d','3':'3d','a':'2d_array','b':'_buffer','1':'1d'}[dim]
        scalar={'f':'float','h':'half','u':'uint','i':'int'}[fmt]
        access='read' if self.kind=='r' else 'write'
        img=f'texture{desc}<{scalar},access::{access}>'
        lines=['#include <metal_stdlib>','using namespace metal;',f'using T={scalar}4;']
        params='device const uint4 *pos [[buffer(0)]],device const T *src [[buffer(1)]],device T *sink [[buffer(2)]],'
        if abi=='t':
            params+=','.join(f'{img} t{k} [[texture({k})]]' for k in range(self.slots()))
        else:
            lines+=['struct Heap {']+[f'    {img} t{k} [[id({k})]];' for k in range(self.slots())]+['};']
            params+=('constant' if abi=='c' else 'device const')+' Heap &heap [[buffer(3)]]'
        lines+=['kernel void test('+params+',uint i [[thread_position_in_grid]]) {',
                '    uint4 p=pos[i];']
        if self.hold:
            lines+=['    for (uint j=0;j<4;j++) sink[i*4+j]=src[4*i+j];']
        t='p.'+self.order
        coord={'2':t[:4],'3':t,'a':t[:4]+', '+t[:2]+t[-1],'1':'p.w','b':'p.w'}[dim]
        for slot,col in zip(self.textures,self.colors,strict=True):
            name=('' if abi=='t' else 'heap.')+'t'+str(int(slot,36))
            val='src[i*4+'+col+']'
            lines+=['    '+({'w':f'{name}.write({val},{coord});','r':f'sink[i*4+{col}]={name}.read({coord});','n':f'sink[i*4+{col}]={val};'}[self.kind])]
        return '\n'.join(lines+['}',''])
    def inputs(self,seed):
        dim,fmt,abi,count=self.shape[:4]
        rng=random.Random(671+seed)
        unit=2 if fmt=='h' else 4
        colors=[]
        for i in range(64*4*4):
            if fmt in 'fh':
                colors.append(struct.pack('<'+('e' if fmt=='h' else 'f'),rng.randint(-2000,2000)/128))
            else: colors.append(struct.pack('<I',rng.getrandbits(32)))
        data=b''.join(colors)
        saved=bytearray(data if self.hold else b'\xcc'*len(data))
        stride=int(count)*unit
        pages=64*(8 if dim in '3a' else 1)
        images=[bytearray(pages*stride) for i in range(self.slots())]
        used=set()
        pos=bytearray()
        for i in range(64):
            x=(i+seed)%8;y=i//8;z=(3*x+5*y+seed+1)%8
            j=i*13%64
            pos+=struct.pack('<4I',x,y,z,j)
            x,y,z=({'x':x,'y':y,'z':z}[k] for k in self.order)
            p=j if dim in 'b1' else x+8*y+(64*z if dim in '3a' else 0)
            assert 0<=p<pages and p not in used
            used.add(p)
            for slot,col in zip(self.textures,self.colors,strict=True):
                first=(4*i+int(col))*4*unit
                if self.kind=='w': images[int(slot,36)][p*stride:(p+1)*stride]=data[first:first+stride]
                elif self.kind=='r':
                    assert count=='4'
                    saved[first:first+4*unit]=bytes(4*unit)
                else:saved[first:first+4*unit]=data[first:first+4*unit]
        return bytes(pos)+data,bytes(saved)+b''.join(images)
    def command(self,seed,mode='write',archive=None,out=None,ref=None):
        src=self.stem('metal')
        if mode=='write':src.write_text(self.source())
        assert src.read_text()==self.source()
        inp,expected=(ref or self).inputs(seed)
        if ref:assert self.inputs(seed)[0]==inp
        archive=archive or self.stem('archive')
        out=out or self.stem(str(seed)+'.out')
        got=sp.run([d/'runner',src,'test',self.shape,archive,mode],input=inp,stdout=sp.PIPE,check=True).stdout
        out.write_bytes(got)
        if got!=expected:
            raise ValueError((self,ref,seed,len(got),len(expected),[(i,x,y) for i,(x,y) in enumerate(zip(got,expected)) if x!=y][:8]))
        return sha(got)

def pilot():
    for dim in '23ab1':
        for fmt,abi in [('f','t'),('f','c'),('u','t'),('h','t')]:
            yield Test(dim+fmt+abi+'4')
    for op in ('r','n'):
        for dim in '23ab1':yield Test(dim+'ft4',op)
    for dim in '23':
        for abi in 'tcd':yield Test(dim+'f'+abi+'4','w','0123','0000')

def measure(label,tests,mode='run',seeds=1):
    with (r/(label+'.csv')).open('w',buffering=1) as fp:
        w=csv.writer(fp)
        w.writerow('name length writes candidates strict extra hash outputs'.split())
        for test in tests:
            outputs=[]
            for seed in range(seeds):
                use='write' if not seed else 'load'
                dst=test.stem(str(seed)+'.out')
                if mode=='run' and not dst.exists():
                    test.command(seed,use)
                assert test.stem('metal').read_text()==test.source() and test.inputs(seed)[1]==dst.read_bytes(),test
                outputs.append(sha(dst.read_bytes()))
            b=extract(test.stem('archive')) if mode=='run' else test.body()
            hits=list(matches(b))
            w.writerow([test.key(),len(b),len(test.textures) if test.kind=='w' else 0,len(hits),sum(public(x) for p,x in hits),
                        sum(x[9]==129 for p,x in hits),sha(b),' '.join(outputs)])
            if label=='pilot':print(test.key(),len(b),b.hex(' ') if len(b)<=42 else [x.hex() for p,x in hits],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:measure('pilot',pilot(),sys.argv[1])
