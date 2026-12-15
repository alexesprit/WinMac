"""Use typed MSL argument-buffer stores for synthetic sampler states."""
import sampler_values as val
from sampler_values import *
def case(way,tags):
    return 'report-'+way+'-'+'-'.join(tags)
def shader_values(way,tags):
    t,ref=val.shader_values(way,tags)
    t=t.replace('kernel void test(','struct Report { sampler value; };\nkernel void test(device Report *report [[buffer(5)]],')
    t,count=re.subn(r'\(\(device ulong \*\)out\)\[(\d+)\]=as_type<ulong>\((.+)\);',
              lambda m:'report['+str(int(m[1])-320)+'].value='+m[2]+';',t)
    assert count==len(tags)+1
    return t,ref
def pilot(task):
    g=dict(vars(val),case=case,shader_values=shader_values)
    def save_report(p,*args):return save(results/'report-pilot.csv',*args)
    g['save']=save_report
    FunctionType(val.compile_values.__code__,g)(task)
if __name__=='__main__':
    task=sys.argv[1];assert task in ('run','audit')
    pilot(task)
