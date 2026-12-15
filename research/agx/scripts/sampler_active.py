"""What becomes of the provisional value in a relocated wide-constant-shaped word?"""
from sampler_single import *
from literal_codec import readword,encode,decode,mask
def many(layout,way,tags):
    assert 4<=len(tags)<=8
    code,ref=prog(layout,way,tags[:3])
    front=code.splitlines()[:-2]
    main,=[s for s in front if 'out[i]=' in s]
    biases=[17,-23,-11,28,35,-20,22,-40,53]
    for j,tag in enumerate(tags[3:],4):
        front.append(f'    constexpr sampler sampler{j}('+sampler(tag)+');')
        front.append(main.replace('out[i]','out[i+'+str(64*j)+']').replace('sample(sm,','sample(sampler'+str(j)+',')
                    .replace('17.75f','('+str(biases[j]+.75)+'f)'))
    t='\n'.join(front+code.splitlines()[-2:]+[''])
    return t,exact([tags[0],'rn',*tags[1:]],biases[:len(tags)+1])
def cases_many():
    for n in [4,5,7,8]:
        for layout in ['direct','const-index']:
            for way in ['heap','lane']:
                for order in [codes[:n],codes[:n][::-1],codes[:n:2]+codes[1:n:2]]:
                    yield layout,way,order,'many-'+layout+'-'+way+'-'+'-'.join(order)
def sites(key,tags):
    z=pp.info(samples/(key+'.obj'))
    symmap=tagmap(key,tags)
    for j,(pc,b,sym) in enumerate(z['relocs']):
        word=readword(z['__TEXT'],pc)
        tag=symmap[sym]
        yield [key,j,pc,hex(word&~mask),decode(word),tag,tags.index(tag),len(set(tags)),len(tags),hex(word)]
def campaign(task):
    records=[];data=[]
    for layout,way,tags,key in cases_many():
        text,ref=many(layout,way,tags)
        r=datarow(task,key,text,ref,mixed_host(layout,way))
        records.append([layout,way,','.join(tags),*r])
        z=list(sites(key,tags))
        data.extend(z)
        print(key,r[9],[(s[4],s[6]) for s in z],flush=True)
    for l,w,t,k in pairs():data.extend(sites(k,t))
    save(results/'many.csv','layout sampler constant '+heading,records,task)
    save(results/'many-sites.csv','key index offset fixed value tag source unique uses bits',data,task)
    print('offsets',Counter((r[7],r[4]) for r in data))
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    campaign(task)
