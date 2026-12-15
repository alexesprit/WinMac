"""Separate two distinct mask traces in the existing walk. Keep all checks."""
from prefix_transfer import *
import nested_admit as nad
from collections import Counter
def revised(name):
    src=(cpu.home/(name+'.cpp')).read_text()
    sub=sibling.subst
    src=sub(src,'taken[256][32],probes[256][32];','taken[256][32][2],probes[256][32][2];')
    src=sub(src,'probes[grp][lane]++;','probes[grp][lane][t]++;')
    src=sub(src,'U &prior=taken[grp][lane];','U &prior=taken[grp][lane][t];')
    start=src.index('        fprintf(stderr,"cell ')
    end=src.index('\n',start)
    return src[:start]+r'''        for(U t=0;t<nmask;t++)
            fprintf(stderr,"site %u %u %u %u %u %u\n",i,l,t,selected[i][l],taken[i][l][t],probes[i][l][t]);'''+src[end:]
def build(mode):
    data=[]
    for name in ('walk','walk8'):
        f=base/(name+'-split.cpp');out=f.with_suffix('')
        if mode=='run':
            f.write_text(revised(name))
            sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',cpu.home,'-I',cpu.dest,f,'-o',out],check=True)
        assert f.read_text()==revised(name)
        data.append([name,sha(cpu.home/(name+'.cpp')),sha(f),sha(out),sha(base/'typed_inputs.hpp'),sha(cpu.home/'ops.h')])
    summary(mode,'split-walk','name previous modified program typed ops',data)
class View:
    def __init__(self,folder):self.folder=folder
    def __truediv__(self,k):
        if k in ('walk','walk8'):return base/(k+'-split')
        return self.folder/k
def split(mode,h,label,n,version):
    d,rc=source(mode,h,label,n,version,View)
    assert not rc,(h,label,n,version,rc)
    return d
def mask_hist(d):
    sig=defaultdict(Counter)
    for g,l,site,visited,taken,probes in nad.lines(d,'site'):
        expected=7<<(8+3*(l%8))
        assert taken in (0,expected),(g,l,site,visited,taken,expected)
        assert bool(probes)==bool(visited>>site&1)
        sig[site][(bool(taken),probes)]+=1
    return repr([sorted(v.items()) for k,v in sorted(sig.items())])
def survey(mode,label):
    data=[];counts=Counter();old=0
    for h in hashes():
        prior,rc=source('audit',h,label,1,'stock')
        try:d=split(mode,h,label,1,'stock')
        except AssertionError as e:
            print('problem',e,flush=True);continue
        if rc==0:
            old+=1
            for k in ('cpu.csv','ref-290.bin','ref-292.bin','ref-294.bin'):
                assert sha(prior/k)==sha(d/k)
        text=(d/'cpu.log').read_text()
        assert 'bad=0 nonuniform=0' in text and 'nonfinite_comparisons=0' in text
        hist=mask_hist(d)
        hits={k:v for k,v in visits(d).items() if k in sites(h) and v}
        counts[hist]+=1
        data.append([h,label,rc,hist,len(hits),json.dumps(hits),sha(d/'ref-292.bin')])
        print(h[:4],label,rc,hits,hist,flush=True)
    print(label,len(data),'prior',old,counts)
    summary(mode,'split-'+label,'hash case previous masks reached visits sha292',data)
    assert len(data)==20
if __name__=='__main__':
    for action in sys.argv[2:]:
        if action=='build':build(sys.argv[1])
        else:survey(sys.argv[1],action)
