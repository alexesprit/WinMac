"""Why do the same nine reads survive the ordinary resource waterfall proof?"""
from first_panel import *
context=tree/'context'
def main():
    context.mkdir(exist_ok=True)
    src0=(root/'msc/src/first_reach.rs').read_text()
    src0=src0[:src0.index('                    if st.guards[b][j].is_some() {')]+'''                    if st.guards[b][j].is_some() {
                        println!("READ {} {} {} {:?} preds={:?} reach={:?} mask={:?}",b,j,i.machine.offset,block.exit,block.preds,st.reach[b],mask);
                        for q in b.saturating_sub(1)..=(b+1).min(p.blocks.len()-1) {
                        let block=&p.blocks[q];
                        println!("BLOCK {q} {:?} preds={:?} reach={:?}",block.exit,block.preds,st.reach[q]);
                        for (k,op) in block.insts.iter().enumerate() {
                            let why=res.descriptors.iter().find(|d| d.site==(q,k)).map(|d|&d.source);
                            let sampler=res.descriptors.iter().filter(|d| d.site==(q,k)).nth(1).map(|d|&d.source);
                            let addr=res.scalar.iter().find(|d| d.0==(q,k)).map(|d|&d.1);
                            println!("{k} {} {} guard={:?} from={:?} to={:?} desc={:?} addr={:?}",op.machine.offset,op.name(),st.guards[q][k],op.reads,op.writes,(why,sampler),addr);
                        }
                        }
                    }
                }
                None => (),
            }
        }
    }
    Ok(counts)
}
fn main(){
    inspect(Path::new(&env::args().nth(1).unwrap()),&env::args().nth(2).unwrap()).unwrap();
}
'''
    (tree/'crates/winmac-shader/examples/first_context.rs').write_text(src0)
    r=tree/'crates/winmac-shader/src/resource.rs'
    r.write_bytes(sp.check_output(['git','show','781f76d:crates/winmac-shader/src/resource.rs'],cwd=root.parent))
    mark='        if let Ok(proof) = t.waterfall(block, &accesses, &reads) {'
    edit(r,mark,'''        if let Err(reason) = t.waterfall(block, &accesses, &reads) {
            println!("unproved {block} {:?} {:?} {reason}",accesses,reads);
        }
'''+mark)
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','first_context'],cwd=tree,check=True)
    for row in table:
        h=row['hash']
        with (context/(h+'.trace')).open('w') as log:sp.run([tree/'target/release/examples/first_context',data,h],check=True,stdout=log)
if __name__=='__main__':main()
