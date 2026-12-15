use std::{env, fs, path::Path};
use winmac_shader::{
    Container, FourCC, HwStage,
    gfx10::{Fields, Operand},
    ir::{EXEC, Reg},
    native_programs, range, resource,
    structure::Bool,
};

fn inspect(root: &Path, id: &str) -> Result<[usize; 9], Box<dyn std::error::Error>> {
    let bytes = fs::read(root.join(format!("{id}.cdxil")))?;
    let c = Container::parse(&bytes)?;
    let data = c.part(FourCC::DXIL).or(c.part(FourCC::ACCC)).unwrap().data;
    let n = native_programs(data)?
        .into_iter()
        .find(|n| n.stage == HwStage::Cs)
        .unwrap();
    let (p, st) = range::build(&n.patched_code(), n.wave64, n.vgprs)?;
    let st = st?;
    let mut counts = [0usize; 9];
    counts[0] = if n.wave64 { 64 } else { 32 };
    let res = resource::track(&p, &n.layout, n.stage, Some(&st))?;
    for (b, block) in p.blocks.iter().enumerate() {
        for (j, i) in block.insts.iter().enumerate() {
            if i.name() != "v_readfirstlane_b32" {
                continue;
            }
            counts[1] += 1;
            if !matches!(&i.fields,Fields::Valu(v) if matches!(v.src.first(),Some(Operand::Vector{..})))
            {
                continue;
            }
            counts[2] += 1;
            if i.writes
                .first()
                .is_some_and(|w| res.waterfall.reads.contains(&w.1))
            {
                counts[3] += 1;
                continue;
            }
            let mask = i.read(Reg::S(EXEC)).and_then(|a| st.masks.get(&a).copied());
            match mask {
                Some(Bool::TRUE) => counts[4] += 1,
                Some(_) => {
                    counts[5] += 1;
                    if st.guards[b][j].is_some() {
                        counts[6] += 1;
                    }
                    if st.reach[b] != Bool::TRUE {
                        counts[7] += 1;
                    }
                }
                None => counts[8] += 1,
            }
        }
    }
    Ok(counts)
}
fn main() {
    let dir = env::args().nth(1).unwrap();
    let dir = Path::new(&dir);
    let table = fs::read_to_string(dir.join("work.csv")).unwrap();
    println!("hash,touch,width,first,vector,waterfall,full,narrow,guarded,conditional,unknown");
    for s in table.lines().skip(1) {
        let f = s.split(',').collect::<Vec<_>>();
        if f[1] != "Cs" {
            continue;
        }
        match inspect(&dir.join("containers"), f[0]) {
            Err(e) => eprintln!("{} {e:?}", f[0]),
            Ok(row) => println!("{},{},{}", f[0], f[3], row.map(|n| n.to_string()).join(",")),
        }
    }
}
