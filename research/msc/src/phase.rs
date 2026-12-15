// Diagnostic only. Emit one compact description of the front-end's decisions.
use super::*;
pub(super) fn observe(x: &Parts<'_>, group: u32, words: u32, locked: bool,
                      selected: &Set<(usize, usize)>) {
    if std::env::var("STUDY_PHASE_LOG").is_err() {return;}
    let p=x.p;
    let mut sites=selected.iter().copied().collect::<Vec<_>>();
    sites.sort();
    let same=split_wave_barriers(p,x.st).is_some_and(|orig|orig==*selected);
    eprintln!("plan group={group} wave64={} words={words} locked={locked} split={same} barriers={} sites={sites:?}",p.wave64,sites.len());
    let step=barriers::in_step(p,x.st);
    for (b,node) in p.blocks.iter().enumerate() {
        eprintln!("block {b} {} {} {} {:?}",node.offset,step[b],node.insts.len(),node.exit.successors());
        for (i,op) in node.insts.iter().enumerate(){
            let kind=op.name();
            if kind.starts_with("ds_") || kind=="s_barrier" || selected.contains(&(b,i)){
                eprintln!("site {b} {i} {} {kind} {} {:?}",op.machine.offset,selected.contains(&(b,i)),op.fields);
            }
        }
    }
}
