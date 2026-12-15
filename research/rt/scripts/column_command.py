"""Separate compute-only command buffers for the physical layout experiment."""
from column import *
def host():
    axes=(out/'axis.mm').read_text()
    prefix=axes[:axes.index('#ifdef WHOLE_COUNTERS')]
    start=axes.index('            NSString *path=[dest stringByAppendingPathComponent')
    stop=axes.index('\n        }',start)
    shot=axes[start:stop]
    body=(root/'rt/src/column_command.inc').read_text().replace('@COLUMN_CAPTURE@',shot)
    source=prefix+body+'}}\n'
    (out/'isolated.mm').write_text(source)
    for priv in (0,1):
        sp.run(['xcrun','clang++','-fobjc-arc','-O2','-std=c++17',f'-DSTUDY_PRIVATE={priv}','-I',root/'rt/src','-framework','Foundation','-framework','Metal',out/'isolated.mm','-o',out/f'iso{priv}'],check=True)
def validate(rows,exe,note):
    last=0
    assert f'private {exe[-1]} copies 8' in note
    for row in rows:
        a,b,t=map(float,(row['begin'],row['end'],row['us']))
        assert 0<=last<=a<b and 1e9*(b-a)<1.02*int(row['wall'])
        assert abs(t-1e6*(b-a)/8)<0.0001
        last=b
    return True
if __name__=='__main__':host()
