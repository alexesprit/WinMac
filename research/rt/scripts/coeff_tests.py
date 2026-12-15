"""Control-only differential test and fail-closed structural mutations."""
from coeff_pass import *
from coeff_screen import write
focus='9a6eb0b35e956927'
def trace(compare,limit,exits,sticky):
    # Check even unreachable entry counts 0 and 1. Compare selected row
    # *sequences* after accounting for dropped inactive state updates.
    done=False;rows=[]
    for i in range(1,16385):
        should_exit=(i+1==limit if compare else i+1>=limit) or i>=16384
        if not done:rows.append(i if i<=7 else int(compare))
        done=should_exit or (sticky and done)
        if (i in exits or i>=7) and done:return rows
    raise AssertionError
def schedule():
    data=[]
    for eq in (False,True):
        for k,exits in [('one',{1}),('pred',set()),('middle',{3}),('peel',set(range(1,7)))]:
            failures=[]
            for count in range(256):
                orig=trace(eq,count,set(range(1,7)),False)
                assert trace(eq,count,exits,eq)==orig
                if trace(eq,count,exits,False)!=orig:failures.append(count)
            data.append(['eq' if eq else 'uge',k,256,0,len(failures),'/'.join(map(str,failures))])
    return data
def mutate(stage):
    text=paths(focus)[stage].read_text()
    g=graph(text)
    for site in [list(candidates(stage,text))[j] for j in (0,-1)]:
        p=Plan(g,site,True)
        trip,index,acc=p.phis
        def check(k,s,name):
            old=g.s[k]
            assert s!=old
            try:
                g.s[k]=s
                try:Plan(g,site,True)
                except Refusal as e:return [stage,p.b,name,str(e)]
                raise AssertionError((name,k))
            finally:g.s[k]=old
        yield check(index,g.s[index].replace('[ 1,','[ 2,'),'start')
        yield check(p.carried[index],g.s[p.carried[index]][:-1]+'2','stride')
        x,guard=names.findall(g.s[p.cond])
        yield check(guard,g.s[guard].replace('16383','16382'),'cap')
        yield check(x,g.s[x].replace('icmp eq','icmp ne').replace('icmp uge','icmp ult'),'predicate')
        limit=names.findall(g.s[x])[1]
        yield check(limit,'lshr i32 '+acc+', 24','count depends on state')
        call=next(k for k in p.ops if g.s[k].startswith('call '))
        yield check(call,'call i32 @air.simd_or.u.i32(i32 0)','collective')
        yield check(call,'call void @air.wg.barrier(i32 1)','barrier')
        if p.addr:
            yield check(p.count,g.s[p.count].replace('load ','load volatile '),'volatile')
            ptr,=names.findall(g.s[p.count])
            yield check(ptr,'bitcast i32 '+index+' to i32 addrspace(1)*','moving address')
        old=g.users[index].copy()
        try:
            g.users[index].add(p.out)
            try:Plan(g,site,True)
            except Refusal as e:yield [stage,p.b,'extra liveout',str(e)]
            else:raise AssertionError('accepted liveout')
        finally:g.users[index]=old
def main(mode):
    a=schedule()
    b=[q for k in ['msc','direct'] for q in mutate(k)]
    write(mode,'exits.csv','predicate policy counts wrong lost_without_sticky cases',a)
    write(mode,'refused.csv','stage site mutation reason',b)
    print('schedules',len(a)*256,'refusals',len(b),'sticky counterexamples',a[-4:])
if __name__=='__main__':main(sys.argv[1])
