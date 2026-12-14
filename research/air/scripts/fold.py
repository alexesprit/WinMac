import re
def fold(ll):
    # Exact scalar split + fma. Never drop arbitrary operands with different sources.
    defs=dict(re.findall(r'^  (%[\w.]+) = (.*)$',ll,re.M))
    count=0
    def replace(m):
        nonlocal count
        high,low=m.groups()[1:]
        try:
            def src(v,pattern):return re.fullmatch(pattern,defs[v]).group(1)
            hi=src(high,r'sitofp i32 (%.+) to float')
            lo=src(low,r'sitofp i32 (%.+) to float')
            x=src(hi,r'lshr i32 (%[\w.]+), 16')
            if src(lo,r'and i32 (%[\w.]+), 65535')!=x:return m[0]
        except (AttributeError,KeyError):return m[0]
        count+=1
        return m[1]+'uitofp i32 '+x+' to float'
    ll=re.sub(r'^(  %[\w.]+ = )call [a-z ]*float @air.fma.f32\(float (%[\w.]+), float 6.553600e\+04, float (%[\w.]+)\)$',replace,ll,flags=re.M)
    print('folds',count)
    assert count>0
    return ll
