"""Read-only cross-capture census. Treat a shader name as a lead, not an eligibility test."""
from matrix_inputs import *
def inventory(task):
    work={r['hash']:r for r in rows(reports/'work.csv')}
    ops=defaultdict(Counter);stage={}
    with (reports/'census.csv').open()as f:
        for h,s,wave,op,n in csv.reader(f):
            assert op not in ops[h] and stage.setdefault(h,s)==s
            ops[h][op]=int(n)
    tables=[];unidentified=[]
    for h in sorted(work):
        if work[h]['stage']!='Cs':continue
        assert stage.get(h)=='Cs'
        p=reports/'containers'/(h+'.cdxil')
        blob=p.read_bytes()
        options=list(dict.fromkeys(re.findall(rb'CS_[A-Za-z0-9_.$]+?_Wrapped',blob)))
        label=options[0].decode()[:-8] if len(options)==1 else ''
        if not label:unidentified.append([h,len(options)])
        o=ops[h]
        def count(pat):return sum(n for k,n in o.items()if re.fullmatch(pat,k))
        fields=[o[s]for s in 'v_pk_mul_f16 v_pk_fma_f16 v_pk_add_f16 v_add_f16 v_mul_f16 v_fma_f16 v_fma_f32 v_mul_f32 v_add_f32 s_barrier'.split()]
        extra=[count(s)for s in ['ds_read.*','ds_write.*','buffer_load_format_d16.*','buffer_store_format_d16.*','.*dot.*','.*[wm]mma.*','image.*']]
        # The filter is determined only by decoded operations. No name or dispatch key.
        tiled=fields[0]>=8 and fields[1]>=8 and extra[0]>0 and extra[1]>0 and extra[3]>0
        dense=fields[0:4]==[32,32,8,64] and extra[0:2]==[16,8] and extra[3]>0
        vector=fields[0]>=1 and fields[1]>=1 and extra[3]>0 and not tiled
        broad=(fields[1]*2+fields[5]+fields[6]>=16 and extra[0]+extra[1]>0)
        tables.append([h,label,float(work[h]['touch']),*fields,*extra,int(tiled),int(dense),int(vector),int(broad),hashlib.sha256(blob).hexdigest()])
    columns='hash program outdoor pk_mul pk_fma pk_add add16 mul16 fma16 fma32 mul32 add32 barriers ds_read ds_write typed_read typed_write dot mma image tiled signature smaller other digest'
    save(raw/'compute.csv',columns,tables,task)
    save(raw/'unnamed.csv','hash names',unidentified,task)
    info=rows(raw/'compute.csv')
    print('inventory',len(work),len(ops),len(info),'Cs, unnamed',len(unidentified),'active',sum(float(r['outdoor'])>0 for r in info))
    print('all-stage dot/mma',Counter(k for h,o in ops.items()for k in o if re.search('dot|[wm]mma',k)))
    for key in ['tiled','signature','smaller','other','dot','mma']:
        selected=[r for r in info if int(r[key])]
        print(key,len(selected),sum(float(r['outdoor'])>0 for r in selected),
              ','.join((r['program'] or r['hash'])[:30]for r in selected[:10]))
    named=[r for r in info if re.search(r'matmul|matrix|(^|_)gem[vm]|tensor|convol|(^|_)conv\d|neural|(^|_)mlp',r['program'],re.I)]
    save(raw/'keywords.csv',columns,[list(r.values())for r in named],task)
    print('name candidates',len(named))
    for r in named[:24]:print(r['hash'][:4],r['program'],r['outdoor'],r['signature'],r['smaller'])
    return info
if __name__=='__main__':
    task,=sys.argv[1:];locations(task);inventory(task)
