"""Only the typed view ABI. Two depth/sampler profiles, two placements of slot 179."""
from sibling_cpu import *
def resources(h):
    g=resolve_code.Resolve(h);table=g.slots();ns=layout(h)
    cmp_slot={1:109} if ns==6 else {3:109,0:172}
    assert ns in (6,8)
    seen=Counter()
    for k,(origin,i,kind,prop,x) in table.items():
        if origin=='sampler':assert i is not None and 0<=i<128 and kind==14
        if origin=='fixed' and kind in (14,32782):
            assert 0<=i<ns and (kind==32782)==(i in cmp_slot)
    for k,line in g.d.items():
        if line[2:3]!=['dx.op.sampleCmpLevelZero.f32']:continue
        target=table[line[4]][1];kind,i,ty,_,_=table[line[5]]
        assert kind=='fixed' and ty==32782 and i in cmp_slot and target in (None,cmp_slot[i])
        seen[i,target]+=1
    assert all(seen[i,t] for i,t in cmp_slot.items())
    return [h,ns,len(table),sum(seen.values()),str(dict(seen))]
def review():
    with (logs/'resources.csv').open('w') as f:
        wri=csv.writer(f);wri.writerow('hash static handles comparisons registers'.split())
        for h in targets():wri.writerow(resources(h))
def build8():
    s=(home/'walk.cpp').read_text()
    s=subst(s,'((ins.op==OP_compare)!=(slot==109))','((ins.op==OP_compare)!=(slot==109 || slot==172))')
    s=subst(s,'(d[7] || d[6]!=1)','(d[7] || d[6]!=(slot==109?3u:0u))')
    s=subst(s,'assert(nstat<=8','assert(nstat==8')
    (home/'walk8.cpp').write_text(s)
    sp.run(['xcrun','clang++','-std=c++17','-O3','-ffp-contract=off','-I',dest,home/'walk8.cpp','-o',home/'walk8'],check=True)
def host():
    # Bind all eight static records, even for the six-used profile.
    host=type(device.buildhost)(device.buildhost.__code__,dict(vars(device),space=home),argdefs=device.buildhost.__defaults__)
    for k in ('device','timer'):
        src=(b/(k+'.mm')).read_text()
        src=subst(src,'bool depth=slot==109;','bool depth=slot==109 || slot==172;')
        src=subst(src,'if(j==1)d.compareFunction','if(j==3 || j==0)d.compareFunction')
        src=subst(src,'sampler:dynamic)sampler=s[0]','sampler:dynamic)sampler=s[1]')
        host(src,k+'8')
def cohort(h):
    if layout(h)==8:return 'dual-'
    return '' if check(h,'u32',1,'stock')==0 else 'next-'
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k=='review':review()
        if k in ('build8','host'):globals()[k]()
        if k=='dual':pilot([h for h in targets() if layout(h)==8],'dual-u32')
