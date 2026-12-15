//! Post-analysis study only. The disjoint mode is a specialization contract
//! supplied by the replay harness. Distinct descriptors alone never imply it.
use super::*;
use std::collections::BTreeSet;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Event {
    Read(u32),
    Write(u32),
    Sync,
}
struct Node {
    operations: Vec<(usize, Event)>,
    next: Vec<usize>,
}

// All paths, including backedges and zero-iteration paths. As soon as a
// possibly relevant memory effect occurs, every subsequent sync stays broad.
// A fence is deliberately not a kill. No dependence on block layout.
fn choose(nodes: &[Node], disjoint: bool) -> Set<Site> {
    let writers: BTreeSet<_> = nodes
        .iter()
        .flat_map(|b| b.operations.iter())
        .filter_map(|o| {
            if let Event::Write(t) = o.1 {
                Some(t)
            } else {
                None
            }
        })
        .collect();
    if writers.is_empty() {
        return Set::default();
    }
    let conflicts = |op| match op {
        Event::Write(_) => true,
        Event::Read(id) => !disjoint || writers.contains(&id),
        Event::Sync => false,
    };
    let mut dirty = vec![false; nodes.len()];
    let mut pending: Vec<usize> = Vec::new();
    for b in nodes {
        if b.operations.iter().any(|e| conflicts(e.1)) {
            pending.extend(&b.next);
        }
    }
    while let Some(b) = pending.pop() {
        if !dirty[b] {
            dirty[b] = true;
            pending.extend(&nodes[b].next);
        }
    }
    let mut result = Set::default();
    for (b, node) in nodes.iter().enumerate() {
        if dirty[b] {
            continue;
        }
        for &(i, op) in &node.operations {
            if conflicts(op) {
                break;
            }
            if op == Event::Sync {
                result.insert((b, i));
            }
        }
    }
    result
}

// Narrow acceptance rule for the study. One static table. Every slot must
// have an exact origin and one compatible declared four-dword range.
fn graph(x: &Parts<'_>) -> Result<Vec<Node>, &'static str> {
    let layout = &x.native.layout;
    let first = layout.first().ok_or("no-table")?;
    if layout.iter().any(|p| {
        p.slot != first.slot
            || p.user_data != first.user_data
            || p.root != RootType::Table
            || p.sgprs != 1
    }) {
        return Err("layout");
    }
    let table = |site| {
        let (_, a) = x.res.scalar.iter().find(|a| a.0 == site).ok_or("address")?;
        let base = layout.get(a.param).ok_or("root")?;
        if a.dynamic.is_some() || a.offset % 4 != 0 || base.table_offset_dwords != 0 {
            return Err("dynamic");
        }
        let dword = a.offset / 4;
        let mut candidates = x.native.used.iter().filter(|d| {
            d.root == RootType::Table
                && d.slot == base.slot
                && d.user_data == base.user_data
                && d.table_offset_dwords == dword
        });
        let resource = candidates.next().ok_or("range")?;
        if candidates.next().is_some()
            || resource.dwords != 4
            || !layout
                .iter()
                .any(|p| p.table_offset_dwords == dword && p.base_register == resource.lower_bound)
        {
            return Err("range");
        }
        Ok((dword, resource.kind))
    };
    let desc = |site| {
        let d = x
            .res
            .descriptors
            .iter()
            .find(|d| d.site == site && d.role == Role::Resource)
            .ok_or("descriptor")?;
        let Source::Loaded { load, first: 0 } = d.source else {
            return Err("indirect");
        };
        if x.p.blocks[load.0].insts[load.1].name() != "s_load_dwordx4" {
            return Err("width");
        }
        table(load)
    };
    let mut nodes = Vec::new();
    for (b, block) in x.p.blocks.iter().enumerate() {
        if matches!(block.exit, Exit::Indirect) {
            return Err("control");
        }
        let mut operations = Vec::new();
        for (i, inst) in block.insts.iter().enumerate() {
            let name = inst.name();
            let site = (b, i);
            let op = match &inst.fields {
                Fields::Sopp { .. } if name == "s_barrier" => Event::Sync,
                Fields::Flat { .. } | Fields::Image { .. } | Fields::Exp { .. } => {
                    return Err("other-memory");
                }
                Fields::Smem { cache, .. } if *cache == Default::default() => {
                    if name == "s_load_dwordx4" {
                        table(site)?;
                        continue; // Descriptor metadata is immutable under the contract.
                    }
                    if !name.starts_with("s_buffer_load_dword") {
                        return Err("scalar");
                    }
                    let (t, kind) = desc(site)?;
                    if kind != ResourceType::Cbv {
                        return Err("cbv");
                    }
                    Event::Read(t)
                }
                Fields::Buffer {
                    cache,
                    tfe: false,
                    lds: false,
                    ..
                } if *cache == Default::default() => {
                    let (t, kind) = desc(site)?;
                    if name.starts_with("buffer_load_format_")
                        && matches!(kind, ResourceType::Srv | ResourceType::Uav)
                    {
                        Event::Read(t)
                    } else if name.starts_with("buffer_store_format_") && kind == ResourceType::Uav
                    {
                        Event::Write(t)
                    } else {
                        return Err("buffer");
                    }
                }
                Fields::Smem { .. } | Fields::Buffer { .. } => return Err("cache-or-flags"),
                _ if name.contains("atomic")
                    || name.contains("store")
                    || name.contains("cache")
                    || name == "s_waitcnt_vscnt"
                    || name.contains("sendmsg") =>
                {
                    return Err("other-effects");
                }
                _ => continue,
            };
            operations.push((i, op));
        }
        nodes.push(Node {
            operations,
            next: block.exit.successors(),
        });
    }
    Ok(nodes)
}

pub(super) fn select(
    x: &Parts<'_>,
    writes: bool,
    synced: bool,
    locked: bool,
    split: bool,
) -> Set<Site> {
    let mode = std::env::var("STUDY_SCOPE").unwrap_or_default();
    if !writes || mode == "off" {
        return Set::default();
    }
    let barriers =
        x.p.blocks
            .iter()
            .flat_map(|b| &b.insts)
            .filter(|i| i.name() == "s_barrier")
            .count();
    if barriers == 0 {
        return Set::default();
    }
    let result = match (x.native.stage, synced, locked, split) {
        (HwStage::Cs, false, false, false) => graph(x),
        _ => Err("existing-ordering"),
    };
    let nodes = match result {
        Ok(nodes) => nodes,
        Err(why) => {
            eprintln!("specialize {barriers} 0 {why}");
            return Set::default();
        }
    };
    let local = choose(&nodes, mode == "disjoint");
    if std::env::var("STUDY_DETAIL").as_deref() == Ok("1") {
        for (b, node) in nodes.iter().enumerate() {
            eprintln!("events {b} {:?} -> {:?}", node.operations, node.next);
        }
        eprintln!("selected {local:?}");
    }
    eprintln!("specialize {barriers} {} static", local.len());
    if mode == "disjoint" {
        local
    } else {
        Set::default()
    }
}

#[cfg(test)]
mod scope_graph_tests {
    use super::*;
    // Independent path predicate via non-empty transitive closure, including self loops.
    #[test]
    fn all_three_block_graphs() {
        let choices = [
            Event::Read(0),
            Event::Read(1),
            Event::Write(0),
            Event::Write(1),
            Event::Sync,
        ];
        let mut checked = 0;
        for bits in 0..512 {
            let mut path = [[false; 3]; 3];
            for a in 0..3 {
                for b in 0..3 {
                    path[a][b] = bits & (1 << (a * 3 + b)) != 0;
                }
            }
            let direct = path;
            for k in 0..3 {
                for i in 0..3 {
                    for j in 0..3 {
                        path[i][j] |= path[i][k] && path[k][j];
                    }
                }
            }
            for key in 0..125 {
                let op = [choices[key % 5], choices[key / 5 % 5], choices[key / 25]];
                let nodes: Vec<Node> = (0..3)
                    .map(|i| Node {
                        operations: vec![(1, op[i])],
                        next: (0..3).filter(|&k| direct[i][k]).collect(),
                    })
                    .collect();
                for disjoint in [false, true] {
                    let got = choose(&nodes, disjoint);
                    let writes = op.iter().any(|e| matches!(e, Event::Write(_)));
                    for b in 0..3 {
                        let ok = writes
                            && op[b] == Event::Sync
                            && !(0..3).any(|j| {
                                path[j][b]
                                    && match op[j] {
                                        Event::Sync => false,
                                        Event::Write(_) => true,
                                        Event::Read(t) => {
                                            !disjoint || op.contains(&Event::Write(t))
                                        }
                                    }
                            });
                        assert_eq!(got.contains(&(b, 1)), ok);
                    }
                    checked += 1;
                }
            }
        }
        assert_eq!(checked, 128000);
    }

    #[test]
    fn program_order_and_loop_carried_conflicts() {
        use Event::*;
        let mut node = Node {
            operations: vec![
                (0, Read(3)),
                (1, Sync),
                (2, Read(4)),
                (3, Sync),
                (4, Write(4)),
                (5, Sync),
            ],
            next: vec![],
        };
        assert!(choose(std::slice::from_ref(&node), false).is_empty());
        assert_eq!(
            choose(std::slice::from_ref(&node), true),
            [(0, 1)].into_iter().collect()
        );
        node.next.push(0);
        assert!(choose(&[node], true).is_empty());
    }
}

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
