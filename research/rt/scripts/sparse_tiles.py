"""Keep only eight candidate XY locations per dispatched group. Requires a
checked coordinate map and the same no-alias and ownership guarantees as before.
"""
from sparse_grid import *
size=8192
def layout_index(gid,x,y):
    assert 0<=gid<1024 and 0<=x<8192 and 0<=y<8192
    return 8*gid+(x%4)+4*(y%2)
def proof_tiles():
    # Every possible 8x4 footprint spans at most four X and two Y bins.
    # Several invocations may point to the same column, still require a
    # separate unique elected writer for that column.
    shapes=Counter()
    for v in range(32):
        for u in range(32):
            cells={((8*u+x)//3,(4*v+y)//3) for y in range(4) for x in range(8)}
            pos={layout_index(u+32*v,x,y) for x,y in cells}
            assert len(cells)==len(pos)<=8
            shapes[len(pos)]+=1
    assert set(shapes)=={6,8}
    return shapes
def tagged(s,route):
    num=one(s,r'^!\d+ = !\{i32 (\d+), !"air.threadgroup_position_in_grid", !"air.arg_type_name", !"uint3", !"air.arg_name", !"(?:tg_id|group)"\}$')
    gid='%group' if route=='direct' else '%'+num
    assert '<3 x i32> '+gid in one(s,r'^define void @main\(.*$')
    for p in ['before','after']:
        row=one(s,r'^  %'+p+r'\.y = mul i32 %[\w.]+, 86\n  %'+p+r'\.i = add i32 %'+p+r'\.y, %[\w.]+$')
        y,x=args(row)[1::3]
        # Divide the original grid into 32-record blocks for the consumer.
        instr=f'''  %P.g = extractelement <3 x i32> {gid}, i64 0
  %P.base = shl i32 %P.g, 3
  %P.xx = and i32 {x}, 3
  %P.yy = and i32 {y}, 1
  %P.tile = shl i32 %P.yy, 2
  %P.localid = or i32 %P.xx, %P.tile
  %P.i = or i32 %P.base, %P.localid
  %P.region = lshr i32 %P.i, 5
  %P.page = mul i32 %P.region, 384
  %P.lane = and i32 %P.i, 31
  %P.data = add i32 %P.page, %P.lane
  %P.u = shl i32 {x}, 4
  %P.v = shl i32 {y}, 17
  %P.uv = or i32 %P.u, %P.v'''.replace('%P.',f'%{p}.')
        s=model.replace(s,row,instr)
        expr=one(s,r'^  %'+p+r'\.offset = mul i32 %queue.count.\d+, 7424$')
        s=model.replace(s,expr,expr.replace('7424','64'))
        s=model.replace(s,f'%{p}.pos = add i32 %{p}.offset, %{p}.i',f'%{p}.pos = add i32 %{p}.offset, %{p}.data')
        for j in (0,1):
            prefix=f'%{p}.off{j} = add i32 %{p}.pos, '
            s=model.replace(s,prefix+str((j+1)*3712),prefix+str(size+32*j))
        for k in ('next','blocked'):
            prefix=f'  store i32 %{p}.{k}, i32 addrspace(1)* %{p}.count, align 16'
            tmp=f'%{p}.{k}.packed'
            s=model.replace(s,prefix,f'  {tmp} = or i32 %{p}.{k}, %{p}.uv\n'+prefix.replace(f'%{p}.{k},',tmp+','))
    return s
def compact(h,route,mode):
    p=library(h,route,'audit')
    text=tagged(p.with_suffix('.ll').read_text(),route)
    return compile_air(h,route,text,h+'-'+route+'-compact',mode)
def writer():
    s=(root/'rt/src/layers.metal').read_text()
    s=s[:s.index('#if POLICY == 0')]+s[s.index('    // Find the most'):s.index('#elif POLICY == 1')]+'}\n'
    s=model.replace(s,'head.x&0x7fffffffu','head.x&15u')
    s=model.replace(s,'uint2 xy=uint2(i%cfg.x,i/cfg.x);','''uint2 xy=uint2((head.x>>4)&8191,(head.x>>17)&8191);
    const uint start=8192+(i>>5)*384+(i&31);''')
    s=model.replace(s,'(2*j-1)*cfg.y+i','start+(2*j-2)*32')
    s=model.replace(s,'2*j*cfg.y+i','start+(2*j-1)*32')
    return s
def metal():
    p=samples/'compact.metal';p.write_text(writer())
    compile_msl(p,'compact')
def compile_all(mode):
    print('tile geometries',proof_tiles())
    assert writer()==(samples/'compact.metal').read_text()
    for h in [family[i] for i in (0,1,3)]:
        for route in ('msc','direct'):
            print(compact(h,route,mode).name,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':metal()
    compile_all(sys.argv[1])
