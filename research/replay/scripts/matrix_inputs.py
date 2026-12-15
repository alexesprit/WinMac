"""Location overrides for the local hardware-matrix study. Never fetch game data."""
import csv,hashlib,os,sys,re,json,math,subprocess as sp,tempfile,shutil
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'air/scripts'))
from fc_control import assign,sha,rows,save
def folder(var,p):return Path(os.getenv(var,p)).resolve()
scratch=Path.home()/'Library/Application Support/orca/chat-scratch'
original=folder('MATRIX_PRIOR',scratch/'08b545c5672523363ba3e275c86b4828')
old=original/'matrix';abc=original/'native-abc'
study=folder('MATRIX_ISOLATION',scratch/'972f9fd460e24cf8743fc98ddd49454d/matrix')
scale=folder('MATRIX_SCALE',study.parent/'scale')
reports=folder('MATRIX_NEXT',Path.home()/'WinMac/reports/compiler-next')
trace=folder('MATRIX_RT',Path.home()/'Development/other/WinMac/bench-logs/rt-profile-stock-20261214-125816')
data=root/'replay/artifacts/matrix-hardware'
raw=root/'replay/raw/matrix-hardware'
replay=root/'replay/artifacts/shapes'
src=root/'replay/src'
programs=['f8425d3c03df62a0','e4576c6eca0f8ce3','0709e8356abd9082']
vectors=['7de0f9db96ddd295','b22a16a178976e1b','3d65925d7cd4a39a']
def locations(task):
    assert task in ('run','audit')
    if task=='run':
        data.mkdir(exist_ok=True)
        raw.mkdir(exist_ok=True)
def workload(task):
    sources=[old/'frequency.csv',abc/'frequency.csv',replay/'frequency.csv']
    assert len(set(map(sha,sources)))==1
    freq=Counter();frames=defaultdict(Counter)
    for row in rows(sources[0]):
        f,h,m,k,n,z,num=map(int,row.values())
        assert z==0 and k==[128,32,32][h] and n in [[32,128],[3],[32]][h]
        freq[h,m,k,n,z]+=num
        frames[f][h]+=num
    assert len(frames)==24 and len(freq)==68 and sum(freq.values())==2592
    assert all(r[1]==r[2] and 11*r[0]==5*r[1]for r in frames.values())
    return freq,frames
def mean(rows):return sum(rows)/len(rows)
def fraction(v,d):return round(v/d,6)if d else ''
