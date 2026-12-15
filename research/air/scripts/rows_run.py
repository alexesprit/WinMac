"""Reuse the original strict mask runner, moving only experiment outputs."""
from rows_model import *
import slice_run as sr
from slice_short import counts,mixed
from slice_cpu import host
sr.slice_dir=dest;sr.r=log
original=sr.mask_run.run
sr.mask_run.run=lambda label,paths:original(str(log/label),paths)
def run(label,limit,probe=False,n=4096):
    programs=[k+v for k in ['union','lane'] for v in ['','-scalar','-vector','-peel']+(['-wrong'] if probe else [])]
    assert re.fullmatch('[-a-z0-9]+',label)
    sr.run(label,label.endswith('-rev'),512 if probe else n,1 if probe else 12,
           counts(limit) if limit else mixed,modes=programs)
    host(log/label)
if __name__=='__main__':
    tag=sys.argv[1]
    for lim in map(int,sys.argv[2:]):
        for suffix in (['probe'] if tag=='probe' else ['fwd','rev']):
            label=f'{tag}{lim}-{suffix}'
            print(label,flush=True)
            run(label,lim,tag=='probe')
