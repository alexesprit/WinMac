"""Conservative A4/A5 recognition for aligned observed *regions*, not a stream decoder.
Freeze these constraints before checking new joint compiles.
"""
import re
pat=re.compile(rb'(?=([\x27\x37\x47\x57\xa7\xb7\xc7\xd7][\x00\x02][\x04\x0c\x84\x9c].[\x22\x2a][\x03\x04\x05\x07\x20\x40\x60][\xa4\xa5].[\x30\x31][\0\x80]))',re.S)
def scan(blob):
    for m in pat.finditer(blob):
        p=m[1]
        if m.start()&1:continue
        if p[3]&15!=10 and p[3]!=18:continue
        if p[7] not in range(2,67,8):continue
        yield (m.start()+6,'log2' if p[6]==164 else 'exp2')
