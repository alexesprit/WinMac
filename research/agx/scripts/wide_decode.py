from tg_decode import mask
# Distinguish the forms by fixed data and extension fields. Check high six bits.
layouts={'r':'1f0003001a0510a0410080000000','w':'1f00030003051020000000000000'}
def encode(mode,k):
    assert 0<=k<4096
    word=int.from_bytes(bytes.fromhex(layouts[mode]),'little')
    word|=(k&63)<<55
    extended=mode=='r' or k>=64
    if extended:word|=(k>>6)<<104
    if mode=='w' and extended:word|=3<<63
    return word.to_bytes(14,'little')[:14 if extended else 8]
def hits(code):
    for i in range(0,len(code)-7,2):
        if code[i:i+4]!=b'\x1f\0\x03\0':continue
        k=int.from_bytes(code[i+6:i+8],'little')>>7&63
        if code[i+7]&128:
            if len(code)<i+14:continue
            k|=(code[i+13]&63)<<6
        for mode in layouts:
            if code.startswith(encode(mode,k),i):yield i,mode,k
def predict(code,mode,k):
    [(pos,tag,orig)]=hits(code)
    assert tag==mode
    return code[:pos]+encode(mode,k)+code[pos+len(encode(mode,orig)):]
