"""Compile, serialize and require strict pipeline archive hits, save native fingerprints."""
from writer_suite import *
study=base/'attributes'
logs=base.parent/'raw/attributes'
threads={v['key']:v['threadgroup'].split()[1:4] for v in json.loads((raw/'from-ssa.json').read_text())}
def path(key,tag):return study/key/(tag+'.metallib')
def archive(task,f,geom):
    a=Path(str(f)+'.archive')
    stamp=logs/(f.parent.name+'-'+f.stem+'.limits')
    if task=='run' and not stamp.exists():
        z=subprocess.run([lab/'msc/artifacts/archive-panel',*geom,f],text=True,capture_output=True,timeout=90)
        if z.returncode:
            stamp.with_suffix('.refusal').write_text(z.stdout+'\n'+z.stderr)
            z.check_returncode()
        subprocess.run([lab/'agx/scripts/extract',a],stdout=subprocess.DEVNULL,check=True)
        stamp.write_text(z.stdout)
    simd,tg=map(int,stamp.read_text().strip().split(','))
    assert simd==32
    obj=u.native_path(f).with_suffix('.obj')
    info=u.info(obj)
    assert a.read_bytes().count(info['main'])==1 and u.native_path(f).read_bytes()==info['main']
    return [sha(a),simd,tg,*u.identify(f),len(info['prefix']),hashlib.sha256(info['prefix']).hexdigest(),len(info['relocs']),sha(obj)]
def capture(task,tag='control'):
    records=u.rows(logs/(tag+'.csv'))
    data=[]
    for key in dict.fromkeys(t['key'] for t in records):
        geom=threads[key.split('-')[0]]
        labels={}
        for item in records:
            if key!=item['key']:continue
            arm=item['variant']
            f=path(key,arm)
            assert sha(f)==item['lib']
            row=archive(task,f,geom)
            same=labels.setdefault(row[3],arm)
            data.append([key,arm,same,sha(f),*row])
            print(key,arm,('='+same if arm!=same else '*'),*row[4:7],flush=True)
        for ident in [key]+(['all'] if key==records[-1]['key'] else []):
            u.save(logs/(tag+'-native-'+ident+'.csv'),'key variant same lib archive simd tg main bytes f0 f14 prefix_bytes prefix relocs obj',
                   data if ident=='all' else [r for r in data if r[0]==key],task)
if __name__=='__main__':capture(*sys.argv[1:])
