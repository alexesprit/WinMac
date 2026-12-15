"""Follow escaping scalar phis through other phis to actual instruction users."""
from inner_order import *
def run():
    s=(root/'msc/src/first_reach.rs').read_text()
    s=s[:s.index('    let mut counts =')]+'''    let mut counts=[0;9];
    let lines=fs::read_to_string(env::args().nth(3).unwrap())?;
    for line in lines.lines().filter(|s|s.starts_with("phi ")) {
        let id=line.split("Value(").nth(1).unwrap().split(')').next().unwrap().parse::<u32>().unwrap();
        let mut values=std::collections::BTreeSet::from([id]);
        loop {
            let n=values.len();
            for q in &p.blocks {
                for phi in &q.phis {
                    if phi.args.iter().any(|v|values.contains(&v.0)) {values.insert(phi.value.0);}
                }
            }
            if n==values.len(){break}
        }
        let mut users=std::collections::BTreeSet::new();
        for q in &p.blocks {
            for i in &q.insts {
                if i.reads.iter().any(|r|r.1!=winmac_shader::ir::Value(id)&&values.contains(&r.1.0)) {
                    users.insert(i.name());
                }
            }
        }
        counts[0]+=1;
        println!("{id},{},{}",values.len()-1,users.into_iter().collect::<Vec<_>>().join("|"));
    }
    Ok(counts)
}
fn main(){inspect(Path::new(&env::args().nth(1).unwrap()),&env::args().nth(2).unwrap()).unwrap();}
'''
    f=tree/'crates/winmac-shader/examples/inner_escapes.rs'
    f.write_text(s)
    sp.run(['cargo','build','--offline','--release','-q','-p','winmac-shader','--example','inner_escapes'],cwd=tree,check=True)
    with (raw/'inner-escapes.csv').open('w',buffering=1) as log:
        print('hash,value,phis,consumers',file=log)
        for row in table:
            h=row['hash']
            for x in sp.check_output([tree/'target/release/examples/inner_escapes',data,h,out/(h+'.log')],text=True).splitlines():
                print(h+','+x,file=log)
if __name__=='__main__':run()
