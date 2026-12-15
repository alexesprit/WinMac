"""From untouched MSC bitcode to signed half repairs and observable-use pruning.

Only accepts one exact semantic DAG for WinMac software RNE. No instruction
positions, numeric IDs, shader IDs or assumptions about adjacency. A different
flag, source, bound or rounding graph declines the rewrite.
"""
from demand import Graph,V
from container_air import unwrap
from passes import write
from pathlib import Path
import re,sys,json,hashlib,collections
# Backward equations for the integer half magnitude, including subnormals.
template='''result = select i1 @nan, i32 @quiet, i32 @finite
nan = icmp ugt i32 @abs, 2139095040
quiet = or i32 @payload, 32256
payload = and i32 @payloadshift, 511
payloadshift = lshr i32 @raw, 13
finite = select i1 @tiny, i32 @subnormal, i32 @regular
tiny = icmp ult i32 @abs, 947912704
regular = select i1 @overflow, i32 31744, i32 @rounded
overflow = select i1 @inf, i1 true, i1 @above
inf = icmp eq i32 @abs, 2139095040
above = icmp ugt i32 @plus, 260046847
rounded = lshr i32 @plus, 13
plus = add nsw i32 @bias, @lsb
bias = add nsw i32 @abs, -939520001
lsb = and i32 @shift, 1
shift = lshr i32 @raw, 13
subnormal = add i32 @q, @inc
inc = and i32 @guard, @way
way = or i32 @odd, @sticky
odd = and i32 @q, 1
sticky = zext i1 @nz to i32
nz = icmp ne i32 @lost, 0
lost = and i32 @mant, @mask
mask = xor i32 @left, -1
left = shl nsw i32 -1, @prior
guard = lshr i32 @mant, @prior
prior = add nsw i32 @amount, -1
q = lshr i32 @mant, @amount
amount = call i32 @llvm.umin.i32(i32 @delta, i32 31)
delta = sub nsw i32 126, @exp
exp = lshr i32 @abs, 23
mant = select i1 @zero, i32 0, i32 @hidden
zero = icmp ult i32 @abs, 8388608
hidden = or i32 @frac, 8388608
frac = and i32 @raw, 8388607
abs = and i32 @raw, 2147483647
raw = bitcast float @source to i32'''
def equations():
    for line in template.splitlines():
        lhs,rhs=line.split(' = ')
        parts=re.split(r'@([a-z]+)(?![a-z.])',rhs)
        yield lhs,re.compile(('('+V+')').join(map(re.escape,parts[::2]))),parts[1::2]
rules=list(equations())
def prove(g,mag,integer=False):
    bound={'result':mag}
    for name,pattern,args in rules:
        m=pattern.fullmatch(g.node.get(bound[name],''))
        if not m:
            if integer and name=='raw':
                # This leaf is constrained to i32 by each verified consumer.
                return bound
            return
        for arg,value in zip(args,m.groups()):
            if bound.setdefault(arg,value)!=value:return
    return bound
def prepare(text,integer=False):
    g=Graph(text);lines=g.lines[:]
    assert '%rne.' not in text
    tally=collections.Counter()
    for v,op in g.node.items():
        if not op.startswith('or i32 '):continue
        try:
            x,y=g.match(v,'or i32 $V, $V')
            high=g.node.get(y,'').startswith('shl i32 ')
            if high:
                mag,=g.match(y,'shl i32 $V, 16')
                raw,=g.match(x,'and i32 $V, -2147483648')
            else:
                sign,=g.match(y,'and i32 $V, 32768')
                raw,=g.match(sign,'lshr i32 $V, 16')
                mag,=g.match(x,'and i32 $V, 65535') if g.node.get(x,'').startswith('and i32 ') else (x,)
        except ValueError:continue
        bound=prove(g,mag,integer)
        if not bound or bound['raw']!=raw:continue
        a='%rne.'+str(sum(tally.values()))+'.'
        tally['high' if high else 'low']+=1
        low=a+'low' if high else v
        setup=''
        if 'source' not in bound:
            setup=f"""  {a}src = bitcast i32 {raw} to float
  {a}raw = bitcast float {a}src to i32
  {a}mag = and i32 {a}raw, 2147483647
  {a}test = icmp ugt i32 {a}mag, 2139095040
  {a}shr = lshr i32 {a}raw, 13
  {a}pay = and i32 {a}shr, 511
"""
            raw=a+'raw'
            bound.update(source=a+'src',nan=a+'test',payload=a+'pay')
        s=setup+f"""  {a}h = fptrunc float {bound['source']} to half
  {a}i = bitcast half {a}h to i16
  {a}native = zext i16 {a}i to i32
  {a}sg = lshr i32 {raw}, 16
  {a}sign = and i32 {a}sg, 32768
  {a}bits = or i32 {bound['payload']}, {a}sign
  {a}quiet = or i32 {a}bits, 32256
  {low} = select i1 {bound['nan']}, i32 {a}quiet, i32 {a}native"""
        if high:s+=f'\n  {v} = shl i32 {low}, 16'
        lines[g.loc[v]]=s
    return '\n'.join(lines)+'\n',tally
class StockGraph(Graph):
    def __init__(self,text):
        super().__init__(text)
        self.exact=0
        # exact discards no nonzero bits here. Check the defining shift
        # structurally. Only normalize the use edge for the dataflow proof.
        # Leave the LLVM exact flag on the emitted expression.
        for v,op in self.node.items():
            if not re.fullmatch('shl i32 '+V+', 16',op):continue
            for i,(dest,use) in enumerate(self.uses[v]):
                if use==f'lshr exact i32 {v}, 16':
                    self.uses[v][i]=(dest,f'lshr i32 {v}, 16')
                    self.exact+=1
def run(src,dst,mode='packed'):
    import llvmlite.binding as llvm
    b=Path(src+'.metallib').read_bytes()
    ll=str(llvm.parse_bitcode(unwrap(b)))
    Path(dst+'.original.ll').write_text(ll)
    canonical,tally=prepare(ll,integer=mode=='integer')
    if mode=='integer':mode='packed'
    print('digest',hashlib.sha256(b).hexdigest(),'matches',dict(tally))
    if not tally:raise ValueError('unrecognized RNE lowering')
    Path(dst+'.canonical.ll').write_text(canonical)
    graph=StockGraph(canonical) if mode!='strict' else Graph(canonical)
    if mode=='strict':mode='packed'
    print('proven exact shifts',getattr(graph,'exact',0))
    assert len(list(graph.candidates()))==sum(tally.values())
    result,log=graph.transform(mode)
    Path(dst+'.decisions.json').write_text(json.dumps(log,indent=1))
    Path(dst+'.input.ll').write_text(result)
    write(src,dst,'function(dce)',result)
    assert Path(src+'.metallib').read_bytes()==b
if __name__=='__main__':run(*sys.argv[1:])
