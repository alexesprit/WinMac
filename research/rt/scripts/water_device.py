"""Dispatch only cases accepted by the synthetic host checker, with exact guards."""
from water_air import *
from contextlib import redirect_stdout
import io
def sources(routes=routes,which=('stock','round','width','mip','pair','local','combined')):
    return {route+'-'+kind:library(route,kind) for route in routes for kind in which}
def submission(way,t,k,n,pool,clock=False,reps=1):
    if any(tag.endswith('-wrong') for tag in pool):assert k=='u32'
    d=l/t
    if way=='run' and not d.exists():
        device.run7(t,k,n,reps=reps,timer=clock,pool=pool,admission=proof,strict=False)
    s=json.loads((d/'run.json').read_text())
    assert s['proof']==proof(k,n) and s['n']==n and s['key']==k and s['timer']==clock and s['reps']==reps
    with redirect_stdout(io.StringIO()):rows=device.check7(t,False)
    assert [q[1] for q in rows]==list(pool)
    for row in rows:
        assert sha(d/(row[1]+'.metallib'))==sha(pool[row[1]]) and row[13]==0
    return rows
def first(way):
    tag='pilot2'
    return submission(way,tag,'u32',1,sources(which=('stock','round','width','mip','pair','local','combined','wrong')))
if __name__=='__main__':
    if sys.argv[1]=='pilot':
        rows=first(sys.argv[2])
        for r in rows:print(r[1],*r[5:7],*r[8:10],r[11],r[12][:14])
