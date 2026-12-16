"""Find complete 10 × (guarded first product + 15 FMads) structure in MSC AIR."""
from matrix_fixtures import *
from itertools import combinations_with_replacement
def verify(task):
    base=data/'cases1'
    for ext in ('.dxil','.ll','.metallib'):
        assert sha(base/(gram+'-capture'+ext))==sha(base/(gram+'-current'+ext))
    t=(base/(gram+'-capture.ll')).read_text()
    values=dict(re.findall(r'^  (%\d+) = (.*)$',t,re.M))
    def read(k,expr):return re.fullmatch(expr,values[k]).groups()
    mad={k:m.groups()for k,line in values.items()if (m:=re.fullmatch(
        r'call ([^@]*)float @air\.fma\.f32\(float ([^,]+), float ([^,]+), float ([^)]+)\).*',line))}
    assert len(mad)==410
    observed=[];ids={}
    def column(v):return ids.setdefault(v,len(ids))
    for k in mad:
        end=k;operands=[];flags=[]
        while end in mad:
            f,x,y,end=mad[end];operands.append((x,y));flags.append(f.strip())
        if len(operands)!=15:continue
        pred,mul=read(end,r'select i1 (%\d+), float 0.000000e\+00, float (%\d+)')
        a,b=read(mul,r'fmul float (%\d+), (%\d+)')
        zero=[]
        for c in read(pred,r'or i1 (%\d+), (%\d+)'):
            masked,=read(c,r'icmp eq i32 (%\d+), 0')
            value,=read(masked,r'and i32 (%\d+), 2139095040')
            src,=read(value,r'bitcast float (%\d+) to i32')
            zero.append(src)
        assert sorted(zero)==sorted([a,b])and len(set(flags))==1
        left,right=zip(*[(a,b),*reversed(operands)])
        observed.append([k,end,column(left),column(right),flags[0],' '.join(left),' '.join(right)])
    assert len(ids)==4 and len({s for col in ids for s in col})==64
    assert Counter(tuple(sorted(row[2:4]))for row in observed)==Counter(combinations_with_replacement(range(4),2))
    save(raw/'cases1/symmetric.csv','result initial i j flags a b',observed,task)
    print(len(observed),'chains',len(ids),'vectors',observed[0][4])
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);verify(task)
