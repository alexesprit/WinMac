"""Disambiguate matching vs discarded modules. Use the earlier RECORD_MODULES writer."""
from loop_census import *
from recover import extract
import struct
def check(mode):
    out=[]
    for row in csv.DictReader(table.open()):
        if row['hits']=='0':continue
        h=row['hash']
        originals=[]
        for on,key in enumerate(('before','after')):
            path=d/(h+f'-{on}.dxil');record=path.with_suffix('.modules')
            if mode=='run' and not path.exists():
                os.environ['RECORD_MODULES']=str(record)
                log=emit(h,path,bool(on))
                del os.environ['RECORD_MODULES']
                (r/(path.stem+'.log')).write_text(log)
            assert sha(path)==row[key]
            live=extract(path.read_bytes())
            j=0
            with record.open('rb') as stream:
                while header:=stream.read(64):
                    n,*stats=struct.unpack('<8Q',header)
                    bits=stream.read(n)
                    assert len(bits)==n
                    m=d/f'{h}-{on}-{j}.bc'
                    if mode=='run':m.write_bytes(bits)
                    assert m.read_bytes()==bits
                    if not on:originals.append(bits)
                    out.append([h,on,j,n,stats[4],int(bits==live),int(bits!=originals[j]),sha(m)])
                    j+=1
            assert j==int(row['called']) and any(q[5] for q in out[-j:])
            if on:assert sum(q[6] for q in out[-j:])==int(row['hits'])
    path=r/'modules.csv'
    allrows=['hash on id bytes barriers final changed sha'.split()]+[list(map(str,q)) for q in out]
    if mode=='run':
        with path.open('w') as stream:csv.writer(stream).writerows(allrows)
    assert list(csv.reader(path.open()))==allrows
    for q in out:print(q[0][:4],*q[1:-1])
if __name__=='__main__':check(sys.argv[1])
