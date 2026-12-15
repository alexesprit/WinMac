"""Reconcile GPU archives, table changes, host entry counts and numerical limits."""
from slice_check import *
from slice_cpu import compare_cpu
from slice_spread import full_check
from slice_partial import verify
def table(name):return list(csv.DictReader((r/(name+'.csv')).open()))
def density():
    d=a/'density'
    origin={x['hash']:x for x in table('mask-selected')}
    choices=table('density-selection')
    builds=table('density-native')
    assert len(origin)==len(choices)==131 and len(builds)==53
    assert {x['hash'] for x in builds}=={k for k,x in origin.items() if x['count']!='0'}
    for item in choices:
        old=origin[item['hash']]
        assert item['sites']==old['sites'] and item['count']==old['count']
        if item['count']=='0':assert item['sha']==old['original']
        else:assert item['sha']==sha(d/(item['hash']+'.metallib'))
    for item in builds:
        h=item['hash']
        assert item['width']=='32' and item['tg']=='0'
        for key,ext in [('library',''),('archive','.archive'),('native','.archive.bin')]:
            p=d/(h+'.metallib'+ext)
            assert sha(p)==item[key]
        assert p.stat().st_size-file(h,'.metallib.archive.bin').stat().st_size==int(item['delta'])
    diffs=[int(item['delta']) for item in builds]
    print('Density native bytes, min/median/max/grew',min(diffs),statistics.median(diffs),max(diffs),sum(x>0 for x in diffs))
def controls():
    tags=['slice','mix','short','mid','full','full4','part','part16','cap','cap4']
    allmodes={}
    good=bad=0
    with (r/'slice-results.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow('experiment outputs controls negative_changed_words'.split())
        for key in tags:
            name='slice-'+('main' if key=='slice' else key)
            if key.startswith('full'):full_check(key)
            elif key.startswith('part'):verify(key)
            else:check([key+'-fwd',key+'-rev'],name+'.csv')
            for row in table(key+'-fwd/hashes'):
                assert allmodes.setdefault(row['mode'],row['native'])==row['native']
            rows=table(name)
            valid=sum(x['mode']!='unguarded' for x in rows)
            changed=sum(int(x['different']) for x in rows)
            w.writerow([key,len(rows),valid,changed]);good+=valid;bad+=changed
    print('Valid comparisons',good,'negative differences',bad)
    print('Compiler body equality for two ways to emit 2x',allmodes['adaptive']==allmodes['two'])
    for position in range(12):
        inp=read(r/'slice-fwd'/f'input-{position}.bin')
        for tag in ['mix','short','mid','cap','cap4']:
            assert inp==read(r/(tag+'-fwd')/f'input-{position}.bin')
        for left,right in [('cap','mix'),('cap4','short')]:
            assert read(r/(left+'-fwd')/f'output-{position}-0.bin')==read(r/(right+'-fwd')/f'output-{position}-0.bin')
    def words(key):return memoryview(read(r/(key+'-fwd')/'table.bin')).cast('I')
    start=words('slice')
    for k in ['mix','short','mid','cap','cap4','part','part16','full','full4']:
        t=words(k)
        if k in ['mix','cap','part','full']:assert t==words('mix')
        elif k in ['short','cap4','full4']:assert t==words('short')
        else:assert t==words('mid')
        for i,(x,y) in enumerate(zip(start,t)):
            if i<248*128 and i%128==6:assert (x^y)&0x3fffffff==0 and y>>30==i//128%4
            elif i<248*128 and i%128==15 and k not in ['mix','cap','part','full']:
                assert (x^y)&0xffffff==0 and y>>24<(16 if k in ['mid','part16'] else 4)
            else:assert x==y
    with (r/'slice-host.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow('table calls nested path0 path1 path2 path3 exact words max_relative max_abs'.split())
        for name in tags[:4]:
            folder=r/(name+'-fwd')
            compare_cpu(folder)
            main=table(folder.name+'/cpu')
            calls=table(folder.name+'/cpu-calls')
            assert len(calls)==len(main)==12
            for row in calls:
                masks=memoryview(read(folder/('input-'+row['case']+'.bin'))).cast('I')
                n=sum((mask if i%8 else mask&0xffffff00).bit_count() for i,mask in enumerate(masks))
                assert n==int(row['calls'])
            totals=[sum(int(x[k]) for x in calls) for k in ['calls','nested','path0','path1','path2','path3']]
            assert all(x['nonfinite']=='0' and float(x['max_error'])<1e-5 for x in main)
            w.writerow([name,*totals,sum(int(x['exact']) for x in main),sum(int(x['words']) for x in main),
                max(float(x['max_error']) for x in main),max(float(x['max_abs']) for x in main)])
if __name__=='__main__':
    controls()
    if 'density' in sys.argv:density()
