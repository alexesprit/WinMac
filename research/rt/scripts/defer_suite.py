"""Initial zero-start panel. Avoid overwriting earlier runs."""
from defer_run import *
root_cases=[
    'pilot 776d 0 0 row 8 msc msc-clear msc-first msc-half msc-emit',
    'heavy 776d 3 0 row 8 direct-emit direct msc-emit msc',
    'sibling 8bbc 3 1 row 8 msc msc-emit direct direct-emit',
    'reverse 776d 0 1 row 8 msc-emit direct direct-emit msc',
    'dense 776d 3 0 morton 8 msc msc-emit direct direct-emit',
    'stride 8bbc 3 1 random 8 msc-emit msc direct-emit direct',
    'mode1 776d 1 0 row 8 msc direct msc-emit direct-emit',
    'mode2 8bbc 2 0 row 8 direct-emit msc-emit direct msc',
    'mode4 776d 4 1 row 8 msc direct msc-emit direct-emit',
    'mode5 8bbc 5 1 row 8 direct-emit msc-emit direct msc']
def suite(mode):
    rr=[]
    for case in root_cases:
        tag,h,m,p,order,n,*kinds=case.split()
        if mode=='run' and not (tmp/tag).exists():
            run(tag,{q[:4]:q for q in (g,other)}[h],int(m),int(p),order,int(n),kinds)
        data=compare(tag,'audit' if (result/tag/'scores.csv').exists() else mode)
        assert [r[5] for r in data]==kinds
        assert all(r[1].startswith(h) and [str(x) for x in r[2:5]]==[m,p,order] and str(r[7])==n for r in data)
        rr.extend(data)
    path=result/'original.csv'
    vals=[['tag','hash','mode','private','order','build','sent','samples','us','paired_pct','main_size','main']]+[list(map(str,row)) for row in rr]
    if mode=='audit':assert list(csv.reader(path.open()))==vals
    else:
        with path.open('w') as file:csv.writer(file).writerows(vals)
    print(len(rr),'build runs,',len(rr)*10,'images,',sum(x[7] for x in rr),'timings')
if __name__=='__main__':suite(sys.argv[1])
