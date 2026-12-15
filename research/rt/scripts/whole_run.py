from whole_code import *
def cpu_build():
    build()
    sp.run(['xcrun','clang++','-O3','-std=c++17','-ffp-contract=off','-I',a,root/'rt/src/whole_cpu.cpp','-o',a/'cpu'],check=True)
def cpu(p=g,mode=0,n=1,tag='first',watch=0,save=False):
    folder=a/tag;folder.mkdir(exist_ok=True)
    args=[a/'cpu',a/(p+'.ops'),a/(p+'.slots'),str(mode),str(n),folder if save else '-',str(watch)]
    z=sp.run(args,capture_output=True,text=True,timeout=150)
    (r/(tag+'.csv')).write_text(z.stdout)
    (r/(tag+'.txt')).write_text(' '.join(map(str,args))+'\n'+str(z.returncode)+'\n'+z.stderr)
    print(tag,z.returncode,z.stderr[:680])
    return z
def negative():
    for m,needle in enumerate(['cross-lane-alias','texture-bounds','float-to-uint','cross-lane-alias'],90):
        z=cpu(g,m,2,'reject'+str(m))
        assert z.returncode==2 and needle in z.stderr
if __name__=='__main__':
    if 'build' in sys.argv:cpu_build()
    if 'pilot' in sys.argv:
        for mode in [0,1]:cpu(mode=mode,tag='pilot'+str(mode))
    if 'negative' in sys.argv:negative()
