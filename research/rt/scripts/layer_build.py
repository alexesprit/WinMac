"""Use the exact six-slot producer for every alternate consumer."""
from depth_tail import *
options={'voxel':(1,0),'tiles':(4,1),'bands':(17,1),'pick':(68,2),'walk':(68,3)}
def metal():
    for k,(tile,policy) in options.items():
        p=samples/(k+'.metal')
        p.write_text(f'#define TILE {tile}\n#define POLICY {policy}\n'+(root/'rt/src/layers.metal').read_text())
        compile_msl(p,k);print(k,sha(p.with_suffix('.metallib'))[:10],flush=True)
def host():
    s=(samples/'span6t_host.mm').read_text()
    lo=s.index('    NSError *why=nil;')
    end=s.index('    constexpr U nbytes=',lo)
    base=s[lo:end].replace('NSString *post=[dest stringByAppendingPathComponent:@"post.metallib"];','NSString *post=postPath;')
    setup='''    NSMutableArray<id<MTLComputePipelineState>> *writers=[NSMutableArray array];
    std::vector<U> heights;
    for(unsigned i=0;i<count;i++){
        NSString *file=[[@(argv[6+i]) lastPathComponent] stringByDeletingPathExtension];
        NSString *name=[file componentsSeparatedByString:@"-"].lastObject;
        NSString *postPath=[dest stringByAppendingPathComponent:@"post.metallib"];
        U height=1;
'''
    for k,(t,p) in options.items():
        setup+=f'        if([name isEqualToString:@"{k}"]){{postPath=[dest stringByAppendingPathComponent:@"post-{k}.metallib"];height={(68+t-1)//t};}}\n'
    s=s[:lo]+setup+base+'''        [writers addObject:writer];heights.push_back(height);
    }
'''+s[end:]
    # Reuse one PSO whenever multiple cases request the same post library.
    s=s.replace('    std::vector<U> heights;','    std::vector<U> heights;\n    NSMutableDictionary *postStates=[NSMutableDictionary dictionary];')
    s=s.replace('    NSError *why=nil;', '''    if(postStates[postPath]){
        [writers addObject:postStates[postPath]];heights.push_back(height);continue;
    }
    NSError *why=nil;''')
    s=s.replace('        [writers addObject:writer];','        postStates[postPath]=writer;\n        [writers addObject:writer];')
    s=s.replace('setComputePipelineState:writer]','setComputePipelineState:writers[i]]')
    s=s.replace('MTLSizeMake(116,1,1)','MTLSizeMake(116,heights[i],1)')
    assert 'heights[i]' in s
    make_driver(s,'span6layers_host')
    shutil.copyfile(samples/'spans.metallib',samples/'span6layers.metallib')
def prepare(dest,kinds):
    for name in sorted({k.split('-')[-1] for k in kinds}&set(options)):
        shutil.copyfile(samples/(name+'.metallib'),dest/f'post-{name}.metallib')
def postfile(dest,k):
    name=k.split('-')[-1]
    if name not in options:return dest/'post.metallib.archive.bin'
    p=dest/f'post-{name}.metallib'
    assert sha(p)==sha(samples/(name+'.metallib'))
    return Path(str(p)+'.archive.bin')
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()
