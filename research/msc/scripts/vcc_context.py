"""Observe the producer and both successor blocks at the simple candidate sites."""
from halves import *
import csv,collections
r=root/'msc/raw'
out=root/'msc/artifacts/vcc-context'
out.mkdir(exist_ok=True)
src=(root/'msc/src/vcc_reach.rs').read_text()
src=src[:src.index('        let exec=')] + '''
        if b!=touch.parse::<usize>()?{continue;}
        let mut live:std::collections::HashSet<_>=inst.reads.iter().map(|v|v.1).collect();
        println!("branch {b} taken {taken} fallthrough {not_taken} reach {:?}",st.reach[b]);
        for i in bb.insts.iter().rev().skip(1){
            if i.writes.iter().any(|v|live.contains(&v.1)){
                println!("def {} {:?}",i.machine.text(n.wave64),i.reads);
                for v in &i.reads{if matches!(v.0,Reg::V(_)){live.insert(v.1);}}
            }
        }
        let mut seen=std::collections::HashSet::new();
        let mut todo:Vec<_>=live.into_iter().map(|v|(v,0)).collect();
        while let Some((v,depth))=todo.pop(){
            if depth>7 || !seen.insert(v){continue;}
            for (i,block) in p.blocks.iter().enumerate(){
                for phi in &block.phis{
                    if phi.value==v{
                        println!("trace {:?} block {} PHI {:?}",v,i,phi.args);
                        for &x in &phi.args{todo.push((x,depth+1));}
                    }
                }
                for op in &block.insts{
                    if op.writes.iter().any(|pair|pair.1==v){
                        println!("trace {:?} block {} {} {:?}",v,i,op.machine.text(n.wave64),op.reads);
                        for &(r,x) in &op.reads{if matches!(r,Reg::V(_)){todo.push((x,depth+1));}}
                    }
                }
            }
        }
        for id in [b,not_taken,taken]{
            let a=&p.blocks[id];
            println!("block {id} {} {:?} {:?} reach {:?}",a.insts.len(),a.exit,a.preds,st.reach[id]);
            for (j,i) in a.insts.iter().enumerate(){
                if (id==b && j+14<a.insts.len())||(id==taken && j>=14){continue;}
                println!("{} {:?} {:?}",i.machine.text(n.wave64),st.guards[id][j],i.reads);
            }
        }
    }
    Ok(())
}
fn main(){
    let args=env::args().collect::<Vec<_>>();
    inspect(Path::new(&args[1]),&args[2],&args[3]).unwrap();
}
'''
src=src.replace('    let mut rows=Vec::new();','')
(tree/'crates/winmac-shader/examples/vcc_context.rs').write_text(src)
sp.run(['cargo','build','--offline','-q','--release','-p','winmac-shader','--example','vcc_context'],cwd=tree,check=True)
for x in csv.DictReader((r/'vcc-reach.csv').open()):
    if x['form']=='form=form' and x['producer'].startswith('v_cmp') and x['skip']=='true' and x['writes_exec']=='false':
        h,b=x['hash'],x['block']
        with (out/f'{h}-{b}.log').open('w') as log:
            sp.run([tree/'target/release/examples/vcc_context',Path.home()/'WinMac/reports/compiler-next',h,b],stdout=log,check=True)
