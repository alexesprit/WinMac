"""Use cancellation to distinguish fused vs two rounded operations."""
from operands import *
def value(x,h):
    fmt='<e' if h else '<f'
    return struct.unpack(fmt,struct.pack(fmt,x))[0]
def run():
    with (base/'raw/fused.csv').open('w',buffering=1) as fp:
        w=csv.writer(fp);w.writerow('kernel dataset fused_mismatches separate_mismatches different_predictions'.split())
        for name,_,f in cases():
            h=name.startswith('h')
            x,y,z,n=map(int,name[-4:])
            vals=[]
            for i in range(64):
                e=2**(-7 if h else -13)
                v=[0,0,0]
                v[x]=(1+(i%2+1)*e)*sign(i&2)
                v[y]=(1+(i%3+1)*e)*sign(i&4)
                prod=v[x]*v[y]*sign(n&1)
                v[z]=-value(prod,h)*sign(n&2)
                vals.append(tuple(v))
            key='cancel-'+name;datasets[key]=vals
            data=packed(key);(out/(key+'.input')).write_bytes(data)
            got=sp.check_output([exe,out/(name+'.metal'),'test','0',out/(name+'.archive'),'load'],input=data)
            (out/(key+'.out')).write_bytes(got)
            def separate(i,*args):
                v=f(i,*args)
                v[0]=bits(value(args[x]*args[y]*sign(n&1),h)+args[z]*sign(n&2),h)
                return v
            one,two=outputs(f,vals),outputs(separate,vals)
            dif=lambda a,b:sum(l!=r for l,r in zip(memoryview(a).cast('I'),memoryview(b).cast('I')))
            w.writerow([name,key,dif(one,got),dif(two,got),dif(one,two)])
if __name__=='__main__':run()
