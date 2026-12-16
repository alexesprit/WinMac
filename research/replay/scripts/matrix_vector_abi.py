"""Use real typed strides, nonzero physical view origins, signed views and sparse poisons."""
from matrix_vector_diag import *
def mirrored():
    t=variant_driver()
    for old,new in [
        ('integer<=1','integer<=2'),
        ('MTLPixelFormat fmt=integer?', '''MTLPixelFormat fmt=integer==2?(pack==1?MTLPixelFormatR16Sint:MTLPixelFormatRGBA16Sint):integer?'''),
        ('(integer?0x80000000u:0u)|words*2','(integer==2?0xc0000000u:integer?0x80000000u:0u)|pack*2'),
        ('        res[a]=buf(words*2);','''        // Aligned offsets into different backing objects. Each view still starts
        // at element zero from the point of view of the shader.
        unsigned prefix=256*(a+1);
        res[a]=buf(words*2+prefix);'''),
        ('memset(res[a].contents,0x5a,words*2);','memset(res[a].contents,0x5a,res[a].length);'),
        ('items[a]=(H*)res[a].contents+off[a];','items[a]=(H*)res[a].contents+off[a]+prefix/2;'),
        ('dataWithBytes:res[a].contents length:words*2','dataWithBytes:res[a].contents length:res[a].length'),
        ('desc offset:0 bytesPerRow:words*2','desc offset:prefix bytesPerRow:words*2'),
        ('{res[a].gpuAddress,tex[a]','{res[a].gpuAddress+prefix,tex[a]'),
        ('keep[2].bytes,off[2]*2','keep[2].bytes,off[2]*2+768'),
        ('int end=(off[2]+n)*2;','int end=(off[2]+n)*2+768;'),
        ('e[3]=(Entry){cfg.gpuAddress,0,32};','e[3]=(Entry){cfg.gpuAddress,0,32};\n    ((uint32_t*)flags.contents)[slot+3]=4;'),
        ('      default:abort();','''      case 12:case 13:case 14:case 15:case 16:case 17:{
        if(role==2)return 0;
        uint16_t corpus[]={0x7c00,0xfc00,0x7e51,0x7c01,0x7c00,0xfc00};
        if(t==0&&role==(mode>=16?0:1)){
            H f;memcpy(&f,corpus+mode-12,2);return f;
        }
        return 1;
      }
      default:abort();''')]:
        t=once(t,old,new)
    return t
def choose(label,n):
    if label=='sparse':
        return [[h,256,32,0,m,19,flag,0,1] for h in range(3)for m in range(12,18)for flag in range(3)]
    if label=='views':
        return [[h,256*(s+1),32,s,m,73,flag,0,1]for h in range(3)for s in (0,1)
                for m in (0,1,4,5,7,8,10,11)for flag in range(3)]
    return vector_plan(label,n)
def check_abi(task,metal,tag,label,build=False,keys=variants,msl='matrix_vector_diag.metal',
              includes=('matrix_vector.metal',),inputs=None):
    if inputs is None:inputs=choose(label,len(keys))
    out,_=version(task,metal,'26.2',msl,includes)
    assert all(n%16==k%4==0 and s*256<k<=512 and (h==1 or k-s*256==256)for h,k,n,s,*_ in inputs)
    result=run_fixtures(task,tag,inputs,keys,out/'shader.metallib',build,'vectorStudy2',mirrored)
    if build:return
    checks,times=result
    if label=='sparse':
        table=[]
        for k in keys:
            for mode in range(12,18):
                g=[q for q in checks if q[5]==mode and q[8]==k]
                table.append([k,mode,*[sum(row[j]for row in g)for j in (3,12)]])
        save(raw/tag/'special.csv','path mode words changed',table,task)
    else:
        stats(task,tag,keys,inputs,checks)
    if label in ('sweep','edges'):
        previous=raw/('diag'+label.title())/'diff.csv'
        cmp=[]
        if previous.exists():
            for q,r in zip(checks,rows(previous),strict=True):
                assert str(q[0])==r['case'] and q[8]==r['path']
                cmp.append([q[0],q[8],q[3],int(q[-1]!=r['digest'])])
            save(raw/tag/'abi.csv','case name n changed_block',cmp,task)
            print('baseline ABI changes',sum(r[-1]for r in cmp),'/',len(cmp),'blocks')
    return result
if __name__=='__main__':
    task,metal,tag,label,*extra=sys.argv[1:];locations(task)
    check_abi(task,metal,tag,label,bool(extra))
