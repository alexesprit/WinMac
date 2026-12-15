"""Allow descriptor loads in either order and diagnose all remaining refusals."""
from inner_scan import *
out=tree/'reordered'
def emit():
    out.mkdir(exist_ok=True)
    with (raw/'inner-order.csv').open('w',buffering=1) as log:
        w=csv.writer(log);w.writerow('hash accepted escaped other changed'.split())
        for row in table:
            h=row['hash']
            dst=out/(h+'-order.dxil')
            proc=sp.run([tree/'target/release/examples/vote_emit',data/(h+'.cdxil'),dst],env=dict(os.environ,STUDY_INNER='1',STUDY_REORDER='1',EXPLAIN_ESCAPE='1'),stderr=sp.PIPE,check=True,text=True)
            (out/(h+'.log')).write_text(proc.stderr)
            changed=dst.read_bytes()!=(work/(h+'-inner.dxil')).read_bytes()
            w.writerow([h,proc.stderr.count('inner accepted'),proc.stderr.count('skip escape'),proc.stderr.count('skip operand'),int(changed)])
if __name__=='__main__':emit()
