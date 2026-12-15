"""Prepare packaged, thin and device-built archives. No GPU work in audit or build."""
from tt_device import *
from corpus import run as run_probe,extract
from tt_cache import recognize
import re
c=a/'cross';reduction=c/'rsum.metallib';pack=e/'rsum.archive'
def cmd(args,log,*,ok=True):
    with log.open('w') as out:
        result=sp.run(args,stdout=out,stderr=out,timeout=150,check=ok)
    return result.returncode
def read_pipeline(key):
    path,=(e/key).glob('*/*.mtlp-json')
    json0=json.loads(path.read_text())
    ref,=json0['libraries']['paths']
    test,=json0['pipelines']['compute_pipelines']
    assert test['compute_function']=='alias:'+ref['label']+'#main'
    assert sha(Path(ref['path']))==sha(lib)
    assert test['max_total_threads_per_threadgroup']==32 and 'required_threads_per_threadgroup' not in test
    return path,json0
def archives(mode):
    e.mkdir(exist_ok=True);l.mkdir(exist_ok=True)
    assert sha(lib)==sha(uf.with_suffix(''))
    rows0=[]
    for orig,script,path,log in [
        (reduction,c/'rsum.mtlp-json',pack,l/'build.log'),
        (lib,c/(focus+'.mtlp-json'),e/'resolve.archive',l/'resolve.log')]:
        if mode=='build' and not path.exists():
            cmd(['metal-tt','-target','air64-apple-macosx26.6','-arch','applegpu_g17s','-pack-metallibs','-pack-scripts',
                 '-disable-disk-cache','-verbose',script,orig,'-o',path],log)
            extract(path)
        raw=path.with_suffix('.bin')
        assert sha(raw)==sha(c/(orig.stem+'-g17s.bin'))
        rows0.append([path.name,sha(path),sha(orig),sha(script),sha(raw)])
    for key,path in [('rt',rt),('uf',uf),('nt',src),('tt',e/'resolve.archive')]:
        dest=e/key
        if mode=='build' and not dest.exists():
            dest.mkdir()
            cmd(['metal-source','--extract=metal-scripts','--flatbuffers=json','-o='+str(dest),path],l/('export-'+key+'.log'),ok=False)
        assert dest.is_dir() and len(list(dest.glob('**/*.mtlp-json')))==int(key in ('rt','uf'))
    export,j=read_pipeline('rt')
    _,v=read_pipeline('uf')
    for data in [v,json.loads(export.read_text())]:
        data.pop('libraries')
        data['pipelines']['compute_pipelines'][0]['compute_function']='main'
        if data is v:normalized=data
        else:assert data==normalized
    for name in ['fixed','exported','restored']:
        script=e/(name+'.mtlp-json') if name!='exported' else export
        out=e/(name+'.gpu')
        if name!='exported':
            obj=json.loads((c/(focus+'.mtlp-json')).read_text()) if name=='fixed' else j
            obj['pipelines']['compute_pipelines'][0]['required_threads_per_threadgroup']=[32,1,1]
            if mode=='build' and not script.exists():script.write_text(json.dumps(obj))
            assert json.loads(script.read_text())==obj
        if mode=='build' and not out.exists():
            cmd(['metal-nt','-arch','applegpu_g17s','-platform_version','macos','26.6','27.0','-N',script,
                 *([lib] if name=='fixed' else []),'-o',out],l/(name+'.log'))
            extract(out)
        raw=out.with_suffix('.bin')
        assert sha(raw)==sha(src.with_suffix('.bin'))
        rows0.append([out.name,sha(out),sha(lib),sha(script),sha(raw)])
    if mode=='build' and not (e/'hit').exists():
        sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17','-framework','Foundation','-framework','Metal',
                root/'agx/src/tt_hit.mm','-o',e/'hit'],check=True)
    save(l/'prepare.csv','target sha library descriptor main',rows0,'run' if mode=='build' else 'audit')
def controls():
    yield 'hit',[pack,e/'resolve.archive',rt,src],[-1,1,2,1]
    yield 'extra',[uf,c/(focus+'-g17g.gpu'),d/'platform'/(focus+'-unbound.gpu')],[1,-1,0]
    yield 'fixed',[e/'fixed.gpu'],[2]
    yield 'recover',[e/'exported.gpu',e/'restored.gpu'],[1,2]
def check_keys(log,path,hits):
    fields=re.findall(r'archive (\d+) descriptor (\d+).*?\n.*?\n (\w+) Function hash\n (\w+) air-nt *\n (\w+) air-nt plugin',log.read_text())
    b=path.read_bytes();at=b.index(b'HASH')+6
    fn=b[at:at+32].hex().upper()
    keys={}
    misses=[(str(i),str(k)) for i,hit in enumerate(hits) for k in range(3) if hit!=k]
    assert [(v[0],v[1]) for v in fields]==misses
    for x,y,h,nt,plugin in fields:
        assert h==fn and (nt=='0'*64)==(y!='2')
        assert (plugin==hashlib.sha256(b'').hexdigest().upper())==(y=='0')
        assert keys.setdefault(int(y),(nt,plugin))==(nt,plugin)
    if 2 in keys:assert keys[2][1]==keys[1][1]
    return fields
def lookup(mode):
    if mode=='run' and not pack.with_suffix('.out').exists():run_probe('rsum',pack,'load','rsum')
    assert recognize(pack.with_suffix('.out').read_bytes())=='rsum'
    result=[]
    for name,files,hits in controls():
        path=l/(name+'.csv')
        log=l/(('fixed-hit' if name=='fixed' else name)+'.log')
        if mode=='run' and not path.exists():
            with path.open('w') as data,log.open('w') as err:
                sp.run([e/'hit',lib,'32',*files],check=True,timeout=60,stdout=data,stderr=err)
        values=rows(path)
        assert len(values)==3*len(files)
        for i,q in enumerate(values):
            hit=i%3==hits[i//3]
            assert list(map(int,q.values()))==[i//3,i%3,1,int(hit),32 if hit else 0,0 if hit else 3]
            result.append([name,files[i//3].name,i%3,int(hit),sha(files[i//3])])
        check_keys(log,lib,hits)
    save(l/'controls.csv','test archive descriptor hit sha',result,mode)
    print('strict lookups',len(result),'hits',sum(q[3] for q in result))
def go(mode):
    archives(mode)
    if mode!='build':lookup(mode)
if __name__=='__main__':go(sys.argv[1])
