"""Overlay the private compiler and isolated AIR arms. Keep raw pairings separate."""
from prefix_gpu import *
import coeff_rollup as base
import coeff_screen as screen
from statistics import median
def rows_of(path):return list(csv.DictReader(path.open()))
def write(mode,name,fields,data):
    FunctionType(screen.write.__code__,dict(vars(screen),results=log))(mode,name.replace('early/',''),fields,data)
def compare(mode):
    fn=FunctionType(base.audit.__code__,dict(vars(base),loc=gpu,prepare=admit,write=write))
    fn(mode)
    ref={q['kernel']:q for q in rows_of(old.loc/'native.csv')}
    bodies=rows_of(log/'native.csv')
    table=[]
    for x in bodies:
        k=x['kernel'];a=ref[k]
        eq=x['sha']==a['sha']
        table.append([k,int(x['bytes'])-int(a['bytes']),int(x['f14'])-int(a['f14']),int(eq),a['sha'],x['sha']])
        if k.endswith('-parent'):assert eq
    write(mode,'air_native.csv','kernel delta_bytes delta_private same original_air winmac',table)
    print('exact native matches with AIR edits',[k for k,_,_,same,*_ in table if same])
    air={(q['case'],q['kernel']):q for q in rows_of(old.loc/'combined.csv')}
    overlay=[]
    for row in rows_of(log/'combined.csv'):
        x=row['case'];k=row['kernel'];ref=air[x,k]
        overlay.append([x,k,ref['us'],row['us'],ref['vs_owner'],row['vs_owner']])
    write(mode,'overlay.csv','case kernel air_us winmac_us air_change winmac_change',overlay)
    for k in ['msc-stock-joint','direct-stock-joint','msc-both-joint','direct-both-joint']:
        vals=[float(q[-1]) for q in overlay if q[1]==k]
        print(k,'paired',min(vals),median(vals),max(vals))
if __name__=='__main__':compare(sys.argv[1])
