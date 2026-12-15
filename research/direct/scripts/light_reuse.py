"""Replay-only control for repeated lockstep predicates. See VOTES.md.
A second ballot with identical SSA input and caller mask has the same two words.
Only remove stores to a separate, non-escaping two-dword shared allocation.
"""
from collections import Counter
from dataclasses import dataclass
import csv,sys
from module_build import d,r

@dataclass
class Site:
    at:int
    pred:str
    flat:str
    array:str
    low:str
    high:str
    private:bool
    tail:bool

class Pattern:
    def __init__(self,text):
        self.rows=[s.split() for s in text.splitlines()]
        assert self.rows[0][:4]==['compute','8','8','1']
        self.const={k:int(a[0]) for k,*q in self.rows if q[:2]==['i32','int'] for a in [q[2:]]}
        self.defs={row[0]:row[1:] for row in self.rows if row[0][1:].isdigit()}
        self.uses=Counter(t for row in self.rows for t in row[1:])
        self.decisions=[]
    def barrier(self,row):
        return row[1:4]==['void','call','dx.op.barrier'] and [self.const.get(q) for q in row[4:]]==[80,9]
    def match(self,i):
        rows=self.rows[i:i+15]
        if len(rows)<14 or rows[0][1:4]!=['dx.types.fouri32','call','dx.op.waveActiveBallot']:return
        q=[l[0] for l in rows]
        def same(j,*pattern):
            return len(rows[j])==len(pattern)+1 and all(
                (self.const.get(t)==p if type(p)==int else t==p)
                for t,p in zip(rows[j][1:],pattern))
        if len(rows[0])!=6 or self.const.get(rows[0][4])!=116 or len(rows[2])!=6 or len(rows[5])!=7:return
        pred=rows[0][-1];flat=rows[2][-2];mem=rows[5][4]
        if self.defs.get(mem)!=['p3_a2_i32','global','a2_i32'] or self.defs[pred][0]!='i1':return
        def gep(j,index):return same(j,'p3_i32','gep','a2_i32',mem,0,index)
        if not (same(1,'i32','extract',q[0],'0') and same(2,'i32','bin','LShr',flat,5)
                and same(3,'i1','cmp','36',q[2],2) and same(4,'i32','select',q[3],q[2],0)
                and gep(5,q[4]) and same(6,'void','store',q[5],q[1]) and self.barrier(rows[7])):return
        if (gep(8,0) and same(9,'i32','load',q[8]) and gep(10,1) and same(11,'i32','load',q[10])
                and same(12,'i32','bin','Or',q[9],q[11])):
            return Site(i,pred,flat,mem,q[9],q[11],False,self.barrier(rows[13]))
        if not (same(8,'i32','bin','And',q[4],-2) and same(9,'i32','bin','Or',q[4],1)
                and gep(10,q[8]) and same(11,'i32','load',q[10])
                and gep(12,q[9]) and same(13,'i32','load',q[12])):return
        # Fail closed on address escapes, or uses of intermediate values outside the match.
        uses=Counter(t for row in rows[:14] for t in row[1:])
        erasable=self.uses[mem]==3 and all(self.uses[q[j]]==uses[q[j]] for j in range(14) if j not in (11,13))
        return Site(i,pred,flat,mem,q[11],q[13],erasable,len(rows)>14 and self.barrier(rows[14]))
    def rewrite(self,mode):
        assert mode in ('safe','reuse')
        marked={}
        out=[]
        ordered=False
        skip=0
        for i,row in enumerate(self.rows):
            if i<skip:continue
            if row[0]=='block':
                block=row[1];marked.clear();ordered=False
            site=self.match(i) if row[3:4]==['dx.op.waveActiveBallot'] else None
            if site:
                source=marked.setdefault((site.pred,site.flat),site)
                if site.private and source.at!=i:
                    keep=not ordered or mode=='reuse'
                    tail=site.tail and mode=='reuse'
                    self.decisions.append([block,site.pred,source.at,i,source.private,site.array,
                        1+int(site.tail),int(keep)+int(tail)])
                    if keep:out.append(self.rows[i+7])
                    zero=self.rows[i+4][-1]
                    for a,b in [(site.low,source.low),(site.high,source.high)]:
                        out.append([a,'i32','bin','Or',b,zero])
                    if tail:out.append(self.rows[i+14])
                    skip=i+14+int(site.tail)
                    ordered=True
                    continue
            out.append(row)
            if self.barrier(row):ordered=True
            elif row[2:3] in (['store'],['load']) or row[1:2]==['void'] or row[3:4]==['dx.op.atomicBinOp.i32']:
                ordered=False
        return '\n'.join(' '.join(q) for q in out)+'\n'
def build(votes,mode):
    from light_air import Light,compile_air
    tag=f'light-hair-{votes}'
    p=Pattern((d/(tag+'.ssa')).read_text())
    new=p.rewrite(mode)
    label=tag+'-'+mode
    with (r/(label+'-sites.csv')).open('w') as f:
        w=csv.writer(f)
        w.writerow('block predicate source erased source_private scratch before after'.split())
        w.writerows(p.decisions)
    print(votes,mode,len(p.decisions),'removed',sum(x[-2]-x[-1] for x in p.decisions),flush=True)
    assert len(p.decisions)==15
    compile_air(tag,'-'+mode,True,lambda _:Light(new))

if __name__=='__main__':
    for opt in sys.argv[1:]:
        if opt=='build':
            for v,mode in [(2,'reuse'),(2,'safe'),(0,'safe')]:build(v,mode)
        else:raise ValueError(opt)

def guard_tests():
    text=(d/'light-hair-2.ssa').read_text()
    p=Pattern(text)
    p.rewrite('safe')
    assert len(p.decisions)==15
    def edits(f):
        q=Pattern(text.replace(*f,1));q.rewrite('reuse');return len(q.decisions)
    for edit in [
        ('v125 dx.types.fouri32 call dx.op.waveActiveBallot c38 v58','v125 dx.types.fouri32 call dx.op.waveActiveBallot c38 v73'),
        ('v127 i32 bin LShr v11','v127 i32 bin LShr v7'),
        ('v133 i32 bin And v129 c44','v133 i32 bin And v129 c2'),
        ('v132 void call dx.op.barrier c40 c39','v132 void call dx.op.barrier c40 c0'),
        ('v138 i32 load v137','v138 i32 load v137\nv99999 i32 load v137'),
        ('v138 i32 load v137','v138 i32 load v137\nv99999 p3_i32 gep a2_i32 g2 c0 c0'),
        ('v138 i32 load v137','v138 i32 load v137\nv99999 i32 bin Or v126 c0')
    ]:
        assert edits(edit)==14,edit
    print('seven local perturbations rejected, 14 other sites retained in each')
