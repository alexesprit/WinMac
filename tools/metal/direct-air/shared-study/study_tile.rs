// Disposable bitcode submodule. Request unroll count two without adjusting any instruction.
use super::{Bin, Const, Module, Op, Plan, Term, TypeDef, V, pred};

fn integer(m: &Module, v: V) -> Option<u32> {
    let V::Const(i) = v else { return None };
    let (ty, c) = &m.consts[i as usize];
    if !matches!(m.types[ty.0 as usize], TypeDef::Int(32)) {
        return None;
    }
    let Const::Int(x) = *c else { return None };
    u32::try_from(x).ok()
}

fn op(m: &Module, v: V) -> Option<&Op> {
    let V::Inst(i) = v else { return None };
    Some(&m.insts[i as usize].op)
}

fn trips(m: &Module, plan: &Plan, b: usize, test: V) -> Option<u32> {
    let &Op::Cmp(p, step, limit) = op(m, test)? else { return None };
    let n = integer(m, limit)?;
    let &Op::Bin(Bin::Add, phi, add) = op(m, step)? else { return None };
    let stride = integer(m, add)?;
    let V::Inst(i) = phi else { return None };
    if !m.blocks[b].phis.contains(&i) || !plan.live[i as usize] || n == 0 || stride == 0 {
        return None;
    }
    let Op::Phi(args) = op(m, phi)? else { return None };
    let &[(first, enter), (next, back)] = args.as_slice() else { return None };
    if integer(m, first)? != 0 || enter == b || next != step || back != b
        || !plan.edge_fast(enter,b) || !plan.edge_fast(b,b)
    {
        return None;
    }
    match p {
        pred::EQ if n % stride == 0 => Some(n / stride),
        pred::IUGE => n.checked_add(stride - 1).map(|x| x / stride),
        pred::IUGT => n.checked_add(stride).map(|x| x / stride),
        _ => None,
    }
}

fn candidate(m: &Module, plan: &Plan, b: usize) -> Option<(u32, usize, usize)> {
    let Term::CondBr(cond, exit, back) = plan.terms[b]? else { return None };
    if back != b || plan.to(exit) == b || plan.to(back) != b {
        return None;
    }
    let count = match op(m, cond)? {
        &Op::Bin(Bin::Or, x, y) => trips(m, plan, b, x)?.min(trips(m, plan, b, y)?),
        _ => trips(m, plan, b, cond)?,
    };
    if !matches!(count, 4 | 8 | 16 | 32) {
        return None;
    }
    let mut lds = 0;
    let mut mad = 0;
    let mut cost = 0;
    for &i in &m.blocks[b].body {
        if !plan.live[i as usize] { continue; }
        cost += 1;
        match &m.insts[i as usize].op {
            Op::Bin(..) | Op::Cast(..) | Op::Cmp(..) | Op::Select(..)
            | Op::Extract(..) | Op::Gep(..) => {}
            Op::Load(p) if matches!(m.types[m.type_of(*p).0 as usize], TypeDef::Ptr(_,3)) => {
                lds += 1;
            }
            Op::Call(f, args) => {
                match (m.funcs[*f as usize].name.as_str(), integer(m,*args.first()?)?, args.len()) {
                    ("dx.op.tertiary.f32", 46, 4) => mad += 1,
                    ("dx.op.legacyF16ToF32", 131, 2) => {}
                    _ => return None,
                }
            }
            _ => return None,
        }
    }
    (lds > 0 && mad >= 8 && cost <= 8192).then_some((count, lds, mad))
}

pub(super) fn select(m: &Module, plan: &Plan) -> Option<(u64, V, usize)> {
    if !m.study_tile || std::env::var("STUDY_TILE").as_deref() != Ok("2") {
        return None;
    }
    let mut result = None;
    let mut index = 0;
    for &b in &plan.layout {
        let block = &m.blocks[b];
        index += block.phis.iter().chain(&block.body).filter(|&&i| plan.live[i as usize]).count() as u64;
        if let Some((n, lds, mad)) = candidate(m,plan,b) {
            if result.is_some() { return None; }
            result = Some((index,n,lds,mad,b));
        }
        index += 1; // terminator
    }
    let (target,n,lds,mad,block) = result?;
    let two = (0..m.consts.len() as u32).map(V::Const).find(|&v| integer(m,v) == Some(2))?;
    eprintln!("tile {target} {n} {lds} {mad}");
    Some((target,two,block))
}
