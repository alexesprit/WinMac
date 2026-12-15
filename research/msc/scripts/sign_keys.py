"""Compile and replay the Rust key tests against the actual 20 frozen certificates."""
from sign_build import *
def run(task):
    exe=art/'key-test'
    if task=='run' and not exe.exists():sp.run(['rustc','--edition','2024','-O',src/'view_key_test.rs','-o',exe],check=True)
    data=sp.check_output([exe,logs,*lp.targets])
    dst=logs/'key-test.csv'
    if task=='run' and not dst.exists():dst.write_bytes(data)
    assert data==dst.read_bytes()
    rec=rows(dst)
    assert [r['hash']for r in rec]==lp.targets
    write(logs/'key-identity.csv','source check exe result',[[sha(p) for p in (src/'view_key.rs',src/'view_key_test.rs',exe,dst)]],task)
    for name in ('origins','slots','all_bits','missing_words','missing_roots','mixed_keys'):
        print(name,sum(int(r[name])for r in rec))
if __name__=='__main__':
    task,=sys.argv[1:];assert task in ('run','audit')
    run(task)
