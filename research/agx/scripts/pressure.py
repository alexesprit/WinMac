"""Vary live work near a group exchange. No random branches around a barrier."""
from sync import *
from sync_view import windows
def cases():
    for refs,layout,steps in itertools.product([1,3,6,12,18,24,32,48],['direct','shift','single'],[1,4,10]):
        name=f'pr_{refs}_{layout}_{steps}'
        body='uint z=as_type<uint>(a);\n'
        for j in range(refs):
            body+=f'uint p{j}=as_type<uint>(x[(3*((i+{j+1})&63)+1)]);\n'
        for j in range(steps):
            if layout=='direct':store=f'tmp[i]=z+{j}u;';read='i^32'
            else:
                mask='if (!lane)' if layout=='single' else ''
                store=f'{mask} tmp[i/32]=z+{j}u;' if mask else f'tmp[i]=z+{j}u;'
                read='1-i/32' if mask else f'ushort((i+{j}+1)&63)'
            if j:body+='threadgroup_barrier(mem_flags::mem_threadgroup);\n'
            body+=store+f'threadgroup_barrier(mem_flags::mem_threadgroup); z=tmp[{read}];\n'
        for j in range(refs):body+=f'z=(z*0x41c64e6du) ^ p{j};\n'
        body+='out[8*i]=z;'
        def model(i,a,b,c,refs=refs,layout=layout,steps=steps):
            lane=i
            for j in reversed(range(steps)):
                lane={'direct':lane^32,'single':32-(lane&32),'shift':(lane+j+1)&63}[layout]
            z=bits(datasets['whole'][lane][0])+sum(range(steps))
            for j in range(refs):z=((z*0x41c64e6d)&0xffffffff)^bits(datasets['whole'][(i+j+1)&63][1])
            return [z]
        yield name,body,model
if __name__=='__main__':
    if 'run' in sys.argv:generate(cases(),('whole',),label='pressure')
    count=collections.Counter()
    with (base/'raw/pressure-check.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow('case bytes requested observed suffixes'.split())
        for n,_,_ in cases():
            b=raw(n)
            c=collections.Counter(s for i,k,s in windows(b) if k=='tg')
            count.update(c)
            w.writerow([n,len(b),2*int(n.split('_')[-1])-1,sum(c.values()),' '.join(f'{k}={v}' for k,v in sorted(c.items()))])
    print(count)
