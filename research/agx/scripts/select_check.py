"""Independent execution-site records and the unchanged public decoder at those exact offsets."""
from select_posrun import *
from selector_fields import select_site
sys.path.insert(0,str(a/'tools/m5-agx-decoder'))
import isadb
def public(b,pc):
    try:
        r,n=isadb.decode_one(b,pc)
        return [r['mnemonic'],n,r['fields'].get('samp_slot',''),r['fields'].get('tex_slot','')]
    except ValueError:return ['unknown',0,'','']
def idsite(group,row,key):
    if group=='high-bits':return int(row['rel'])-8,0,int(row['rank']),True,False
    if group=='texbits':return int(row['rel'])-6,0,int(row['site']),False,False
    if group=='narrow':return int(row['rel'])-5,int(row['site']),0,False,True
    if group=='position-edits':return int(row['pc']),int(row['site']),0 if row['via']=='0' else None,False,False
    return int(row['rel'])-5,int(row['site']),0 if row['via']=='0' else None,False,False
def certified():
    for group,bit in [('bits',1),('narrow',0),('texbits',1),('high-bits',16),('position-edits',0)]:
        for row in rows(logs/(group+'.csv')):
            if bit and int(row['rank_bit' if group=='texbits' else 'bit'])!=bit:continue
            key=row['source'];pc,s,t,l,h=idsite(group,row,key)
            yield group,key,info(key),pc,row.get('op','sample'),s,t,l,h
def program(key):
    return pp.info(root/'air/artifacts/slots'/(key+'.metallib.archive.obj'))
def lighting_cases():
    cases=rows(root/'air/raw/slots/lighting-sites.csv')
    for key in ('hair','two','nohair'):
        q=program(key+'-slots')
        for v in cases:
            if v['program']!=key:continue
            pc=int(v['pc'])
            assert q['main'][pc:pc+8].hex()==v['window']
            yield 'lighting',key,q,pc,'compare' if int(v['direct'])==1 else 'sample',int(v['direct']),None,False,False
def report(task):
    data=[]
    for group,key,z,pc,op,s,t,l,h in itertools.chain(certified(),lighting_cases()):
        base=base_of(z)
        b=z['main'];p=base[48]//2
        decoded=select_site(b,pc,p,direct_texture=t!=None,long_sample=l)
        assert decoded and (decoded.operation,decoded.sampler_rank,decoded.texture_rank,decoded.narrow)==(op,s,t,h),(key,pc,op,s,t,h,decoded)
        data.append([group,key,pc,b[pc:pc+(9 if l else 8)].hex(),p,op,s,t,int(l),int(h),*public(b,pc)])
    save(logs/'known.csv','group key pc window position op sampler texture high half public bytes public_s public_t',data,task)
    print(Counter((r[0],r[-4]=='m5_tex') for r in data))
    assert len(set((x[1],x[2]) for x in data))==len(data)==528+241
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    report(task)
