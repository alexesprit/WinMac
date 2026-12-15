"""2x2 build panel. The new private llc must reproduce the exact input on both controls."""
from attr_native import *
def generate_panel(task):
    tool=out/'attr-probe/llc'
    rows=[];todo=[];toolhash=sha(tool)
    for key,geom,l,r in jobs():
        src=(r.parent/'input.bc' if key.endswith('-msc') or key in ('mat','hair')
             else (out/'from-ssa'/(key+'.ll')).relative_to(lab))
        seen={}
        for tag,lsr,prop in [('repeat',1,1),('repeat0',0,1),('nofold',1,0),('neither',0,0)]:
            dst=path(key,tag);log=logs/(key+'-'+tag+'.log');pre=dst.with_suffix('.pre')
            if task=='run' and not log.exists():
                args=[tool,'-march=air','-O2']+([] if lsr else ['-disable-lsr'])+['-filetype=obj',src,'-o',dst]
                env=dict(os.environ,METAL_DUMP_PREWRITE=str(pre))
                env.pop('STUDY_NO_SCCP',None)
                if not prop:env['STUDY_NO_SCCP']='1'
                with log.open('w') as f:
                    print('STUDY_NO_SCCP' if not prop else 'control',shlex.join(map(str,args)),file=f,flush=True)
                    subprocess.run(args,env=env,cwd=lab,check=True,stdout=f,stderr=subprocess.STDOUT)
                    subprocess.run(['metal-opt','-passes=verify','-disable-output','-'],input=unwrap(dst.read_bytes()),
                                   stdout=f,stderr=subprocess.STDOUT,check=True)
                    print('verified',toolhash,sha(lab/src),sha(pre),sha(dst),file=f)
            assert log.read_text().splitlines()[-1]==' '.join(['verified',toolhash,sha(lab/src),sha(pre),sha(dst)])
            fingerprint=sha_bytes(unwrap(dst.read_bytes()))
            if prop:
                control=path(key,'loop-base' if lsr else 'loop-nolsr')
                assert fingerprint==sha_bytes(unwrap(control.read_bytes())),key
            same=seen.setdefault(fingerprint,tag)
            view=read(dst)
            assert calls(view)==calls(read(l))
            fields='icmp and select lshr shl br phi bitcast'.split()
            stat=Counter(re.findall(r'^\s+(?:%[^= ]+ = )?([a-z]+) ',view,re.M))
            rows.append([key,tag,sha(dst),sha(log),sha(pre),fingerprint,lsr,prop,same,*[stat[x] for x in fields]])
            if same==tag and not prop:todo.append(rows[-1][:3])
            print(key,tag,*rows[-1][8:],flush=True)
        assert len(seen)>=2
    u.save(logs/'fold-all.csv','key variant lib log pre bc lsr sccp match '+' '.join(fields),rows,task)
    u.save(logs/'fold.csv','key variant lib',todo,task)
if __name__=='__main__':generate_panel(sys.argv[1])
