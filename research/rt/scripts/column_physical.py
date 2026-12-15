"""Check actual byte order before host normalization, including untouched layers."""
from column_replay import *
def physical(tag):
    d=out/tag;meta=json.loads((log/tag/'meta.json').read_text())
    orig,j=prev(meta['hash'],meta['mode']);n=0
    for i,k in enumerate(meta['order']):
        for slot in [283,284]:
            full=(d/f'gpu-{i}-{slot}.bin.physical').read_bytes()
            ref=(orig/f'gpu-{j}-{slot}.bin').read_bytes()
            assert len(full)==86*43*86*16 and len(ref)==86*43*72*16
            empty=struct.pack('<4f',*(.25+(slot%7+c)/32 for c in range(4)))
            want=ref+empty*(86*43*14)
            if k.endswith('-axis'):
                assert full!=want
                # Logical X row becomes a physical Z column. Compare 16
                # strided byte streams so the host's in-place swap is not reused.
                stride=16*43*86
                for z in range(86):
                    for y in range(43):
                        x=16*86*(z*43+y)
                        base=(y*86+z)*16
                        for b in range(16):
                            assert want[x+b:x+b+86*16:16]==full[base+b::stride]
            else:assert full==want
            n+=1
    print(tag,n,'physical images')
if __name__=='__main__':
    for tag in sys.argv[1:]:physical(tag)
