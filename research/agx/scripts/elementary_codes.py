"""Tag exp/log sites via one binary word per site across multiple compile-only PSOs.
Require a clean matched baseline, selector-only differences and independent parity.
"""
from elementary_sites import *
import collections
def edits(raw,choices,bit):
    out=[];pos=0
    for j,m in enumerate(choices,1):
        op=m[2]
        if bit(j):
            out.extend([raw[pos:m.start(2)],'exp2' if op=='log2' else 'log2'])
            pos=m.end(2)
    text=''.join(out)+raw[pos:]
    # A module with just one of these intrinsics needs the peer declaration.
    for dst,src in [('exp2','log2'),('log2','exp2')]:
        name='@air.fast_'+dst+'.f32'
        if name in text and 'declare float '+name not in text:
            old,=[l for l in text.splitlines() if l.startswith('declare float @air.fast_'+src+'.f32(')]
            text=text.replace(old,old+'\n'+old.replace(src,dst))
    return text
def rounds(n):
    yield 'all',lambda i:True
    for b in range(n.bit_length()):yield 'bit'+str(b),lambda i,b=b:i>>b&1
    for z in [1,2]:
        yield 'hash'+str(z),lambda i,z=z:hashlib.sha256(struct.pack('<2I',z,i)).digest()[0]&1
def attempt(h,path,stage,stop):
    raw,original,native=load(h,path)
    folder=work/(h+'-'+path);folder.mkdir(exist_ok=True)
    total=math.prod(map(int,meta[h]['layout'].split('x')))
    choices=[m for m in matcher.finditer(raw) if m[2]!='rsqrt']
    def build(label,body):
        if stage=='audit':return (folder/(label+'.bin')).read_bytes()
        return compile_one(folder,original,body,total,label)
    if build('baseline',raw)!=native:return 'baseline',len(choices),0
    log=[];body={};names_idx={i:m for i,m in enumerate(choices,1)}
    for label,bit in rounds(len(choices)):
        target=build('code-'+label,edits(raw,choices,bit))
        diff=changes(native,target)
        selected=[i for i in names_idx if bit(i)]
        ok=len(target)==len(native) and all({l,r}=={164,165} and i%2==0 for i,l,r in diff)
        log.append((label,len(selected),len(target)-len(native),len(diff),ok,digest(target)))
        if not ok:break
        body[label]={j for j,_,_ in diff}
        if stop:break
    if stage!='audit':
        with (folder/('all.csv' if stop else 'codes.csv')).open('w') as out:
            w=csv.writer(out);w.writerow('label calls delta changes clean sha'.split());w.writerows(log)
    if not ok:return 'nonlocal',len(choices),len(diff)
    if stop:return 'joint',len(choices),len(diff)
    sites=[]
    if set.union(*body.values())!=body['all']:return 'inconsistent',len(choices),len(body['all'])
    for j in sorted(body['all']):
        code=sum((j in body['bit'+str(b)])<<b for b in range(len(choices).bit_length()))
        if code not in names_idx or not all(bool(bit(code))==(j in body[label]) for label,bit in rounds(len(choices))):
            return 'checksum',len(choices),len(body['all'])
        m=names_idx[code]
        if names[m[2]]!=native[j]:return 'opcode',len(choices),len(body['all'])
        sites.append([m[1],code,m[2],j,native[j-6:j+4].hex()])
    if (folder/'sites.csv').exists():
        expected={(x['name'],int(x['first'])) for x in csv.DictReader((folder/'sites.csv').open()) if x['category']=='single'}
        assert expected<=set((n,j) for n,_,_,j,_ in sites)
    if stage!='audit':
        with (folder/'map.csv').open('w') as out:
            w=csv.writer(out);w.writerow('name index op selector context'.split());w.writerows(sites)
    else:
        assert list(csv.reader((folder/'map.csv').open()))[1:]==[list(map(str,q)) for q in sites]
    return 'matched',len(choices),len(sites)
if __name__=='__main__':
    for prefix in sys.argv[1].split(','):
        h,=[z for z in meta if z.startswith(prefix)]
        for path in sys.argv[2].split(','):print(h,path,attempt(h,path,sys.argv[3],'joint' in sys.argv),flush=True)
