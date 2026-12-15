"""Repeat the target-vs-runtime control on an independent frontend for the same programs."""
from nt_align import *
if __name__=='__main__':
    if sys.argv[1]=='run':generate(direct,'direct')
    compare(sys.argv[1],direct,'direct')
