"""Compare all lanes to the selected synthetic reference. No GPU."""
from deep_search import *
def inputs(m):
    if m==0:return seed
    assert m in [1,2,3,4,5]
    ch={1:colors,2:[0,0,0,.75],3:[.125,0,0,.75],4:[.25,.5,.125,.5],5:[.25,.125,.5,1]}[m]
    return color()+image(0,ch)
def check(folder,n):
    text=(folder/'cpu.log').read_text()
    assert json.loads((folder/'cpu.json').read_text())['status']==0
    assert 'bad=0 nonuniform=0' in text
    assert re.search(r' 294/'+str(32*n)+'/'+str(32*n)+'/',text)
    data=list(struct.iter_unpack('<4f',(folder/'ref-294.bin').read_bytes()))
    assert len(data)==8192 and data[32*n:]==[(2.,3.,4.,5.)]*(8192-32*n)
    assert all(all(math.isfinite(x) for x in p) and p[3]==1 for p in data[:32*n])
    assert len(set(data[:32*n]))==1
    return data[0]
def gate(m,n):
    tag=f'test-{m}-{n}'
    with redirect_stdout(io.StringIO()):z=run(tag,2,n,0,True,inputs(m))
    if z.returncode:print(tag,z.returncode,'FAILED',z.stderr[-120:]);return
    x=check(raw/tag,n)
    print(tag,x,'nonfinite comparisons in first lane',z.stderr.count('nonfinite cmp'),flush=True)
if __name__=='__main__':
    for n in map(int,sys.argv[1:]):
        for m in range(6):gate(m,n)
