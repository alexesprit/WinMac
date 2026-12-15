"""Multiple named sampler references plus one real indirect runtime input."""
from sampler_mix import *
def prog(layout,way,tags):
    assert len(tags) in (2,3)
    code,ref=mixed(layout,way,tags[0])
    lines=code.splitlines()
    tail=lines[-2:]
    front=lines[:-2]
    biases=[17,-23,-11,28]
    for j,tag in enumerate(tags[1:],2):
        front.append(f'    constexpr sampler sampler{j}('+sampler(tag)+');')
        front.append(lines[-3].replace('out[i]','out[i+'+str(64*j)+']').replace('sample(sm,','sample(sampler'+str(j)+',')
                     .replace('17.75f','('+str(biases[j]+.75)+'f)'))
    t='\n'.join(front+tail+[''])
    return t,exact([tags[0],'rn',*tags[1:]],biases[:len(tags)+1])
def pairs():
    for layout in ['direct','const-index']:
        for way in ['heap','lane']:
            for x,y in [('en','rl'),('rn','mn'),('el','zl')]:
                for tags in [[x,y],[y,x],[x,y,x],[x,y,y]]:
                    yield layout,way,tags,'references-'+layout+'-'+way+'-'+'-'.join(tags)
def build(task):
    data=[]
    for layout,way,tags,key in pairs():
        text,ref=prog(layout,way,tags)
        z=datarow(task,key,text,ref,mixed_host(layout,way))
        data.append([layout,way,','.join(tags),*z])
        print(key,z[8],z[9],z[11][:8],z[14][:8],[(v[0],v[2][30:46]) for v in json.loads(z[10])],flush=True)
    save(results/'references.csv','layout sampler constant '+heading,data,task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    host_setup('audit');build(task)
