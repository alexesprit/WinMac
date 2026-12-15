"""Small selected transfer panel. Build only isolated diagnostic variants."""
from upper_air import *
import upper_census as uc
from functools import lru_cache
import csv
from collections import Counter
work=out/'intact';screens=raw/'intact'
for p in (work,screens):p.mkdir(exist_ok=True)
@lru_cache(None)
def paths():return {(h,stage):p for h,family,stage,p in uc.paths()}
def cases():
    # Includes two known replay fixtures, a large Resolve, and the two
    # different maxima for numbers of single uses and simultaneous exposure.
    for key in ('A-ha','776d','9a6e','2302','d432'):
        for h,s in paths():
            if h[:4]==key:yield h,s
def lib(h,s):
    if s=='direct':return root/'direct/artifacts/rt'/(h+'-rt.metallib')
    if h=='A-hair':return root/'replay/artifacts/A-hair.metallib'
    return file(h,'.metallib')
def geometry(h):
    if h=='A-hair':return ['8','8','1']
    q,=[v for v in series if v['hash']==h]
    return q['geometry'].split('x')
def scene(h,s,tag):return work/f'{h}-{s}-{tag}.metallib'
def plans(h):return ('copy','all') if h.startswith('776d') else ('copy','sole','split','all')
def rewrite(text,sites,tag):
    assert 'target triple = "air64' in text and '%hi16.' not in text
    allow={'copy':set(),'sole':{'sole'},'split':{'split'},'all':{'sole','shared','split'}}[tag]
    live={v:u for v,(u,t) in sites.items() if t in allow}
    assert live or tag=='copy'
    out_lines=[];seen=set()
    for line in text.splitlines(keepends=True):
        key=line.strip().split(' =',1)[0]
        if key not in live:
            out_lines.append(line)
            continue
        src=live[key]
        assert key not in seen and line==f'  {key} = lshr i32 {src}, 16\n'
        seen.add(key);i=len(seen)
        out_lines.extend([f'  %hi16.vec{i} = bitcast i32 {src} to <2 x i16>\n',
                          f'  %hi16.part{i} = extractelement <2 x i16> %hi16.vec{i}, i32 1\n',
                          f'  {key} = zext i16 %hi16.part{i} to i32\n'])
    assert set(live)==seen
    alt=''.join(out_lines)
    assert (alt==text)==(tag=='copy')
    return alt,len(live)
def process(mode,h,s):
    p=paths()[h,s];text=p.read_text()
    sites=uc.screen(uc.live_graph(text))
    row,=[q for q in rows(raw/'census.csv') if q['key']==h and q['stage']==s]
    assert sha(p)==row['ir'] and len(sites)==int(row['device'])
    original=lib(h,s);src=original.read_bytes()
    results=[]
    for tag in plans(h):
        alt,count=rewrite(text,sites,tag);dest=scene(h,s,tag)
        if mode=='run' and not dest.exists():
            if s=='direct':
                j=root/'air/scripts'
                b=sp.check_output([j/'py',j/'upper_writer.py'],input=alt.encode())
                t=alt
            else:b,t=passes.optimize(src,'verify',alt)
            dest.write_bytes(b);dest.with_suffix('.ll').write_text(t)
        t=dest.with_suffix('.ll').read_text()
        assert len(re.findall(r'^  %hi16\.part\d+ = extractelement',t,re.M))==count
        assert t.count(' = load ')==text.count(' = load ')
        sig=lambda txt:[line for line in txt.splitlines() if line.startswith('define void @main(')]
        # Apple may canonicalize attribute strings. The controlled textual
        # edits must preserve the entire original kernel signature.
        assert sig(text)==sig(alt)
        passes.unwrap(dest.read_bytes())
        results.append([h,s,tag,count,sha(original),sha(dest),sha(dest.with_suffix('.ll')),hashlib.sha256(alt.encode()).hexdigest()])
        print(h[:4],s,tag,count,flush=True)
    save(screens/f'{h}-{s}-build.csv','hash stage tag count original library edited input',results,mode)
if __name__=='__main__':
    for h,s in cases():process(sys.argv[1],h,s)
