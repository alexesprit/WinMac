"""Cost isolation for independent MatMul inputs. Retain group memory and rendezvous."""
from scope import *
def build_parts(name):
    f=str(d/name)
    text=Path(f+'.ll').read_text()
    check(text)
    for tag,mask,scope in [('device',3,3),('texture',6,3),('shared',2,3),('s2',7,2),('s1',7,1)]:
        new=broad.replace('i32 7, i32 4, i32 3',f'i32 {mask}, i32 4, i32 {scope}')
        write(f,f+'-bar-'+tag,'verify',text.replace(broad,new))
if __name__=='__main__':
    for name in sys.argv[1:]:build_parts(name)
