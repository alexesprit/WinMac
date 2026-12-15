"""Use Apple's typed pass manager directly on the MSC route, with closed-SSA controls."""
from attr_pointer import *
replay=lab/'replay/artifacts'
def msc():
    yield 'mat-current',replay/'current.metallib'
    yield 'mat-srv',replay/'shapes/h0-srcsrv.metallib'
    yield 'hair-msc',replay/'A-hair.metallib'
    yield 'hair-votes',replay/'hair-v2.metallib'
    for name,h in keys.items():yield name+'-msc',u.lib(h,'msc')
def apple(task):
    target=shutil.which('metal-opt');digest=sha(Path(target))
    data=[];jobs=[]
    for key,l in msc():
        s=read(l)
        expected=calls(s)
        def append(tag,p,t,count):
            data.append([key,tag,sha(p),sha(l),digest,sha_bytes(unwrap(p.read_bytes())),
                         sum(calls(t).values()),calls(t)['air.wg.barrier'],count,t.count('\n  br '),
                         t.count(' = phi '),len(re.findall(r'^(?!\d+:)[-\w.$]+:',t,re.M))])
            jobs.append(data[-1][:3])
        dst=path(key,'apple-orig')
        if task=='run' and not dst.exists():
            dst.parent.mkdir(exist_ok=True)
            shutil.copyfile(l,dst)
        assert sha(dst)==sha(l)
        append('apple-orig',dst,s,0)
        for tag,chain in [('copy','verify'),('closed','loop-simplify,lcssa'),('lsr','loop-reduce')]:
            arm='apple-'+tag
            dest=path(key,arm);trace=logs/(key+'-'+arm+'.trace')
            if task=='run' and not dest.exists():
                cmd=[target,'-debug-pass-manager','-passes='+chain,'-o','-','-']
                z=subprocess.run(cmd,input=unwrap(l.read_bytes()),capture_output=True)
                trace.write_bytes(z.stderr)
                z.check_returncode()
                body=z.stdout
                if body[:4]==bytes.fromhex('dec0170b'):
                    start,size=struct.unpack_from('<II',body,8)
                    body=body[start:start+size]
                dest.write_bytes(pack(l.read_bytes(),body))
                subprocess.run([target,'-passes=verify','-disable-output','-'],input=body,check=True)
            report=trace.read_text()
            count=report.count('Running pass: LoopStrengthReducePass')
            assert bool(count)==(tag=='lsr')
            assert report.count('Running pass: LCSSAPass')==int(tag!='copy')
            assert 'Running pass: VerifierPass' in report
            t=read(dest)
            assert calls(t)==expected and attrs(t)==attrs(s)
            append(arm,dest,t,count)
            # Canonicalize labels on every arm. Verify full round trip, keeping globals.
            tag2=arm+'-anon';dst2=path(key,tag2)
            canonical=assemble(style(t))
            if task=='run' and not dst2.exists():dst2.write_bytes(pack(l.read_bytes(),canonical))
            view=read(dst2)
            assert unwrap(dst2.read_bytes())==canonical and assemble(style(view))==canonical
            append(tag2,dst2,view,count)
        print(key,[(x[1],*x[-4:]) for x in data[-7:] if 'anon' not in x[1]],flush=True)
    u.save(logs/'oldloop-build.csv','key variant lib original metalopt bc calls wg lsr branches phi named_blocks',data,task)
    u.save(logs/'oldloop.csv','key variant lib',jobs,task)
if __name__=='__main__':apple(sys.argv[1])
