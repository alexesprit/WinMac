"""Differential admission tests and three CPU-only refusals."""
from resolve_device import *
def check(stage):
    data=[]
    for m in [0,1,2,3,4,90,91,92]:
        key='admit-'+str(m)
        if stage=='build':cpu(key,m,256 if m<10 else 1,0,m<10)
        text=(out/(key+'.txt')).read_text()
        rc=int(text.splitlines()[1])
        if m<10:
            assert rc==0 and 'bad=0 nonuniform=0' in text
            actual=(dest/key/'ref-294.bin').read_bytes()
            assert actual==reference(256,m)
            count=sum(actual[j:j+16]==struct.pack('<4f',0,0,0,1) for j in range(0,len(actual),16))
            data.append([m,rc,count,sha(dest/key/'ref-294.bin')])
        else:
            reason={90:'cross-lane-alias',91:'typed-view',92:'unsafe itinerary b78'}[m]
            assert rc in [2,3] and reason in text
            data.append([m,rc,'',reason])
    print(data)
    with (out/'admission.csv').open('w') as f:
        w=csv.writer(f);w.writerow('fixture exit writes sha_or_reason'.split());w.writerows(data)
if __name__=='__main__':check(sys.argv[1])
