from gather_run import *
def host():
    out=folder/'ftz';out.mkdir(exist_ok=True)
    sp.run(['clang++','-std=c++17','-O2','-ffp-contract=off',root/'rt/src/gather_cpu.cpp',folder/'host.ll','-o',out/'cpu'],check=True)
    with (r/'gather-ftz.csv').open('w') as f:sp.run([out/'cpu',out,'32768','ftz'],stdout=f,check=True)
    for file in input_files('0123456'):
        if not file.name.startswith('ref-'):assert sha(file)==sha(out/file.name)
def compare(label):
    out=folder/'ftz'
    dest=r/label
    with (dest/'ftz.csv').open('w') as f:
        w=csv.writer(f);w.writerow('case words_different flags zero_sign nan_bits nonfinite_error large_error max_error'.split())
        for c in json.loads((dest/'manifest.json').read_text())['cases']:
            gpu=(dest/(c+'-original.bin')).read_bytes()
            cpu=(out/f'ref-{c}.bin').read_bytes()
            stats=score(gpu,cpu)
            w.writerow([c,*stats]);print(c,*stats)
if __name__=='__main__':
    for label in sys.argv[1:]:
        if label=='build':host()
        else:compare(label)
