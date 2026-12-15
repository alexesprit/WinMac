
// Only in a private compiler. Requires a runtime guarantee that each selected
// view is valid and immutable for this dispatch, with no aliases of any writer.
pub(super) fn readers(x: &Parts<'_>, synced: bool) -> Set<Site> {
    if std::env::var("STUDY_READERS").as_deref()!=Ok("disjoint") {
        return Set::default();
    }
    if x.native.stage!=HwStage::Cs || synced {
        eprintln!("readviews 0 stage-or-order");
        return Set::default();
    }
    let nodes=match graph(x) {
        Ok(nodes)=>nodes,
        Err(why)=>{
            eprintln!("readviews 0 {why}");
            return Set::default();
        }
    };
    let writes: BTreeSet<_> = nodes.iter().flat_map(|n|n.operations.iter()).filter_map(|v| {
        if let Event::Write(t)=v.1 {Some(t)} else {None}
    }).collect();
    let mut sites=Set::default();
    for (b,n) in nodes.iter().enumerate() {
        for &(i,op) in &n.operations {
            let Event::Read(t)=op else {continue};
            let inst=&x.p.blocks[b].insts[i];
            if !writes.contains(&t) && inst.name().starts_with("buffer_load_format_") {
                sites.insert((b,i));
            }
        }
    }
    eprintln!("readviews {} eligible",sites.len());
    sites
}
