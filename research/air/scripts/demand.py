"""Narrowing uses under a measured M5 Pro widening contract. Private AIR experiment."""
from collections import defaultdict,Counter
from pathlib import Path
import re,sys,json
from passes import write

V=r'%[-.$_a-zA-Z0-9]+'
class Graph:
    def __init__(self,s):
        assert len(re.findall(r'^define ',s,re.M))==1
        self.lines=s.splitlines()
        self.node={}
        self.loc={}
        self.uses=defaultdict(list)
        for i,line in enumerate(self.lines):
            # Unsupported uses (including calls, stores, metadata) are retained by default.
            m=re.fullmatch('  ('+V+') = (.+)',line)
            out,rhs=m.groups() if m else (None,line.strip())
            if out:
                assert out not in self.node
                self.node[out]=rhs
                self.loc[out]=i
            for x in re.findall(V,rhs):self.uses[x].append((out,rhs))
    def match(self,x,p):
        m=re.fullmatch(p.replace('$V','('+V+')'),self.node.get(x,''))
        if not m:raise ValueError
        return m.groups()
    def candidates(self):
        # Match the *whole* signed repair graph, including the same FP32 input.
        for v in self.node:
            try:
                test,nan,native=self.match(v,'select i1 $V, i32 $V, i32 $V')
                (m,)=self.match(test,'icmp ugt i32 $V, 2139095040')
                (b,)=self.match(m,'and i32 $V, 2147483647')
                (f,)=self.match(b,'bitcast float $V to i32')
                (a,)=self.match(nan,'or i32 $V, 32256')
                q,t=self.match(a,'or i32 $V, $V')
                (p,)=self.match(q,'and i32 $V, 511')
                (s,)=self.match(t,'and i32 $V, 32768')
                (i,)=self.match(native,'zext i16 $V to i32')
                (h,)=self.match(i,'bitcast half $V to i16')
                if self.node.get(p)!=f'lshr i32 {b}, 13' or self.node.get(s)!=f'lshr i32 {b}, 16':continue
                if self.node.get(h)==f'fptrunc float {f} to half':yield v,native,f
            except ValueError:continue
    def immediate(self,name):
        pending=[name]
        ends=[]
        while pending:
            x=pending.pop()
            for dst,op in self.uses[x]:
                if dst and op in (f'trunc i32 {x} to i16',f'bitcast i16 {x} to half'):
                    pending.append(dst)
                elif dst and self.widens(x,op):ends.append(dst)
                else:return False,op,ends
        return True,'only widens' if ends else 'dead',ends
    def zero(self,x,half,depth=4):
        # Proof of an all-zero half for the OTHER operand of a disjoint OR.
        if re.fullmatch(r'-?\d+',x):return ((int(x)>>(16*half))&65535)==0
        op=self.node.get(x,'')
        if half==1 and (x in self.narrow or re.fullmatch(r'zext i16 .* to i32',op)):return True
        if half==0 and re.fullmatch(r'shl (?:nuw )?i32 '+V+r', 16',op):return True
        if half==1 and re.fullmatch(r'lshr i32 '+V+r', 16',op):return True
        m=re.fullmatch(r'and i32 '+V+r', (-?\d+)',op)
        if m:return self.zero(m[1],half)
        m=re.fullmatch('or i32 ('+V+'), ('+V+')',op)
        return bool(m and depth and all(self.zero(v,half,depth-1) for v in m.groups()))
    def packed(self,name):
        # At each value an entire 16-bit NaN can change to a different NaN.
        # Never propagate a partial overlap or an operation with unknown semantics.
        pending=[(name,0)]
        seen=set()
        ends=[]
        while pending:
            x,half=pending.pop()
            if (x,half) in seen:continue
            seen.add((x,half))
            for dst,op in self.uses[x]:
                if not dst:return False,op,ends
                if self.widens(x,op):
                    ends.append(dst)
                    continue
                if op==f'trunc i32 {x} to i16':
                    if not half:pending.append((dst,0))
                    continue
                if op in (f'bitcast i16 {x} to half',f'bitcast half {x} to i16',f'zext i16 {x} to i32') or op.startswith(('phi i32 ','select i1 ')):
                    pending.append((dst,half))
                    continue
                if op in (f'shl i32 {x}, 16',f'shl nuw i32 {x}, 16') and (not half or 'nuw' not in op):
                    if not half:pending.append((dst,1))
                    continue
                if op==f'lshr i32 {x}, 16':
                    if half:pending.append((dst,0))
                    continue
                m=re.fullmatch(r'and i32 '+re.escape(x)+r', (-?\d+)',op)
                if m:
                    mask=(int(m[1])>>(half*16))&65535
                    if mask==0:continue
                    if mask==65535:
                        pending.append((dst,half))
                        continue
                a='('+V+r'|-?\d+)'
                m=re.fullmatch('or i32 '+a+', '+a,op)
                if m and self.zero(m[2] if m[1]==x else m[1],half):
                    pending.append((dst,half))
                    continue
                return False,op,ends
        return True,'widens or overwritten',ends
    @staticmethod
    def widens(x,op):
        return op in ['call '+flags+'float @air.convert.f.f32.f.f16(half '+x+')' for flags in ('','reassoc nsz arcp contract afn ')]
    def transform(self,mode):
        changes=[]
        log=[]
        self.narrow={v for v,n,f in self.candidates()}
        for v,n,f in self.candidates():
            ok,reason,ends=getattr(self,mode)(v)
            producer=self.node.get(f,'argument').split()[0]
            log.append(dict(value=v,source=f,producer=producer,replace=ok,reason=reason,ends=ends))
            if ok:changes.append((v,n))
        assert log,'no signed narrow candidates'
        lines=self.lines[:]
        for v,n in changes:lines[self.loc[v]]=f'  {v} = or i32 {n}, 0'
        print(mode,len(log),len(changes),Counter(x['producer'] for x in log if x['replace']),Counter(x['reason'].split()[0] for x in log if not x['replace']))
        return '\n'.join(lines)+'\n',log
if __name__=='__main__':
    src,dst,mode=sys.argv[1:]
    s=Path(src+'-typed.original.ll').read_text()
    result,log=Graph(s).transform(mode)
    Path(dst+'.decisions.json').write_text(json.dumps(log,indent=1))
    Path(dst+'.input.ll').write_text(result)
    write(src,dst,'function(dce)',result)
