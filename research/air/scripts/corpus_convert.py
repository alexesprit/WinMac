"""Reuse byte-identical experiment inputs, otherwise use the PR58 driver and local MSC."""
from corpus_make import *
from collections import Counter
def index(task):
    sources=['replay/artifacts','replay/artifacts/shapes','rt/artifacts','rt/artifacts/series']
    sources+=['msc/artifacts/'+s for s in ('stock-panel','panel','first-panel/programs','lds-panel','reader-panel',
             'demand-panel','reuse-panel','loop','scope-panel','coeff','coeff/transfer','signs','waves','inner/panel')]
    path=record/'plan.csv'
    if not path.exists():
        assert task=='run'
        prior={}
        for location in sources:
            for p in sorted((root/location).glob('*.dxil')):
                dest=p.with_suffix('.metallib')
                if not dest.is_file():continue
                prior.setdefault(sha(p),str(dest.relative_to(root)))
        data=[]
        for row in rows(record/'programs.csv'):
            h=row['hash'];d=row['dxil']
            data.append([h,d,prior.get(d,'MSC')])
            prior.setdefault(d,str((local/(h+'.metallib')).relative_to(root)))
        write(path,'hash dxil source',data,task)
    data=rows(path)
    assert len(data)==770
    for r in data:
        assert sha(local/(r['hash']+'.dxil'))==r['dxil']
        if r['source']!='MSC':assert sha((root/r['source']).with_suffix('.dxil'))==r['dxil']
    print('sources',Counter('/'.join(x['source'].split('/')[:-1]) or 'MSC' for x in data),flush=True)
    return data
def build(task):
    cmd=sp.check_output(['sed','-n',r'/^{$/,/ -o "\$work\/convert"$/p','tools/macos/matmul-convert.sh'],cwd=root.parent,text=True)
    start=cmd.index('        if (data.length!=66612')
    end=cmd.index('        IRCompiler *compiler=',start)
    sizes=sorted({int(row['length']) for row in rows(record/'programs.csv')})
    cmd=cmd[:start]+'''        switch (data.length) {
            '''+' '.join('case '+str(n)+':' for n in sizes)+''' break;
            default: return 1;
        }
'''+cmd[end:]
    recipe=local/'compile.inc';exe=local/'convert'
    if task=='run' and not exe.exists():
        recipe.write_text(cmd)
        sp.run(['bash','-eu',recipe],env=dict(os.environ,root=str(root.parent),work=str(local)),cwd=root.parent,check=True)
    assert recipe.read_text()==cmd
    write(record/'driver.csv','recipe converter msc',[[sha(recipe),sha(exe),sha(conv)]],task)
def convert(task,plan):
    env=dict(os.environ,WINMAC_MSC_LIB=str(conv))
    out=record/'libraries.csv'
    have={row['hash']:row for row in rows(out)} if out.is_file() else {}
    with (out.open('a',buffering=1) if task=='run' else open(os.devnull,'w')) as f:
        w=csv.writer(f)
        if not have:w.writerow('hash source library air size'.split())
        for i,row in enumerate(plan):
            h=row['hash'];s=row['source']
            p=local/(h+'.dxil');m=p.with_suffix('.metallib')
            if task=='run' and not m.exists():
                if s!='MSC':shutil.copyfile(root/s,m)
                else:
                    proc=sp.run([local/'convert',m],env=env,input=p.read_bytes(),capture_output=True,timeout=180)
                    (record/(h+'.msc')).write_bytes(proc.stderr+proc.stdout)
                    proc.check_returncode()
            if s!='MSC':assert sha(m)==sha(root/s)
            else:assert 'family=1010' in (record/(h+'.msc')).read_text()
            b=unwrap(m.read_bytes())
            entry=[h,s,sha(m),sha(b),str(len(b))]
            if h in have:assert entry==list(have[h].values())
            else:assert task=='run';w.writerow(entry)
            if (i+1)%40==0:print(i+1,flush=True)
    seq=rows(out);assert len(seq)==770
    print('all',len(seq),'distinct AIR',len({r['air'] for r in seq}))
if __name__=='__main__':
    guard=lock()
    task,*steps=sys.argv[1:]
    assert task in ('run','audit')
    inputs=index(task)
    if 'build' in steps:build(task)
    if 'convert' in steps:convert(task,inputs)
